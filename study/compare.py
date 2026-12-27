import collections
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import analyse as a
import saidonce as s

NODE = """
const m = require(process.argv[1]); const fs = require('fs');
const out = fs.readFileSync(0, 'utf8').split('\\n').filter(Boolean).map(f => { const b = m.buildNote(f); return b ? b.note : ''; });
fs.writeFileSync(process.argv[2], JSON.stringify(out));
"""


def row(event, i):
    kind, uid, text = event[0], event[1] if len(event) > 1 else str(i), event[3] if len(event) > 3 else ""
    if kind == "a":
        return {"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}, {"type": "tool_use", "id": "ask", "name": "AskUserQuestion"}]}}
    if kind == "q":
        return {"type": "attachment", "uuid": uid, "attachment": {"type": "queued_command", "prompt": text}}
    if kind == "d":
        return {"type": "user", "uuid": uid + "d", "message": {"content": [{"type": "tool_result", "tool_use_id": "ask", "content": text}]}}
    return dict({"type": "user", "uuid": uid, "message": {"content": text}}, **({"isCompactSummary": True} if kind == "s" else {}))


def rules(text):
    parts = [(p, a.RULE.search(p)) for p in re.split(r"(?<=[.!?])\s+", text) if len(a.words(p)) >= 5]
    return [p[max(0, m.start() - 40):m.end() + 80] for p, m in parts if m]


def newest(said, summary):
    have, out, used = s.grams(s.words(summary)), [], 0
    for text in reversed(said):
        if used + len(text[:s.EACH]) + 3 > s.BUDGET:
            break
        out.append(text[:s.EACH])
        used += len(text[:s.EACH]) + 3
    return "\n".join(out)


def half(who):
    return "dev" if zlib.crc32(who.encode()) % 2 else "test"


def main(data, rival, users_path, part):
    import pandas as pd
    t = pd.read_parquet(users_path, columns=["session_id", "user_id", "repo_id"])
    user = {k: u if isinstance(u, str) and u else f"repo:{r}" for k, u, r in zip(t.session_id, t.user_id, t.repo_id)}
    cases, seen = [], set()
    with tempfile.TemporaryDirectory() as tmp:
        for line in open(data):
            d = json.loads(line)
            who = user.get(d["p"].split("/")[-1].removesuffix(".jsonl"), d["p"])
            if half(who) != part:
                continue
            ends = [i for i, e in enumerate(d["ev"]) if e[0] == "s"]
            i = ends[-1]
            if d["ev"][i][1] in seen:
                continue
            seen.add(d["ev"][i][1])
            path = os.path.join(tmp, f"{len(cases)}.jsonl")
            with open(path, "w") as f:
                f.write("\n".join(json.dumps(row(e, j)) for j, e in enumerate(d["ev"][:i + 1])))
            cases.append((path, who))
        out = os.path.join(tmp, "notes.json")
        subprocess.run(["node", "-e", NODE, os.path.abspath(rival), out], input="\n".join(p for p, _ in cases), text=True, check=True)
        notes = json.load(open(out))
        score = collections.defaultdict(lambda: collections.Counter())
        size = collections.defaultdict(list)
        for (path, who), theirs in zip(cases, notes):
            said, chosen, cuts, fresh = s.history(path)
            summary = cuts[-1][2]
            have = s.grams(s.words(summary))
            arms = {"summary alone": "", "saidonce": s.note(path), "asisaid 0.3.1": theirs, "newest messages": newest(said, summary)}
            for name, text in arms.items():
                size[name].append(len(text))
            packs = {name: s.grams(s.words(text)) for name, text in arms.items()}
            for wish in {r for m in said for r in rules(m) if s.lost(r, have)}:
                score[who]["n"] += 1
                for name, pack in packs.items():
                    score[who][name] += not s.lost(wish, pack)
    people = sorted(u for u in score if score[u]["n"])
    random.seed(1)
    draws = [random.choices(people, k=len(people)) for _ in range(1000)]
    result = {"half": part, "summaries": len(cases), "users": len(people), "lost rule sentences": sum(score[u]["n"] for u in people)}
    for name in size:
        each = {u: score[u][name] / score[u]["n"] for u in people}
        spread = sorted(sum(each[u] for u in d) / len(d) for d in draws)
        chars = sorted(size[name])
        result[name] = {"back, mean per user": round(sum(each.values()) / len(each), 3), "95 %": [round(spread[25], 3), round(spread[974], 3)],
                        "back, pooled": round(sum(score[u][name] for u in people) / result["lost rule sentences"], 3),
                        "characters, median": chars[len(chars) // 2], "characters, max": chars[-1]}
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
