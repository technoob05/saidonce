import collections
import json
import random
import sys

import analyse as a


def main(path, users_path, sample_path):
    import pandas as pd
    t = pd.read_parquet(users_path, columns=["session_id", "user_id", "repo_id"])
    user = {k: u if isinstance(u, str) and u else f"repo:{r}" for k, u, r in zip(t.session_id, t.user_id, t.repo_id)}
    seen, rows, pool = set(), [], []
    for line in open(path):
        d = json.loads(line)
        sid = d["p"].split("/")[-1].removesuffix(".jsonl")
        said, cuts = a.session(d["ev"])
        if not cuts or cuts[0][2] in seen:
            continue
        seen.add(cuts[0][2])
        who = user.get(sid) or "unknown:" + sid
        have = [a.grams(a.words(c[1])) for c in cuts]
        for text, mine, _ in said[:cuts[0][0]]:
            if not a.RULE.search(text) or len(mine) < 6:
                continue
            g = a.grams(a.words(text))
            kept = [len(g & h) >= .5 * len(g) for h in have]
            rows.append((who, sid, kept))
            if len(text) < 600:
                pool.append({"user": who, "wish": text, "summary": cuts[0][1], "kept": kept[0]})
    out = {}
    for n in (2, 3, 4):
        same = [r for r in rows if len(r[2]) >= n]
        by = collections.defaultdict(list)
        for who, _, kept in same:
            by[who].append(kept[:n])
        people = sorted(by)
        point = [sum(k[i] for _, _, k in same) / len(same) for i in range(n)]
        random.seed(n)
        falls = []
        for _ in range(2000):
            x = [k for u in random.choices(people, k=len(people)) for k in by[u]]
            falls.append(sum(k[0] - k[n - 1] for k in x) / len(x))
        out[f"chats with {n} or more compactions"] = {
            "wishes": len(same), "users": len(people), "chats": len({r[1] for r in same}),
            "still in summary 1..n": [round(p, 3) for p in point], "fall": round(point[0] - point[-1], 3), "95 %": a.interval(falls)}
    print(json.dumps(out, indent=1))
    random.seed(20261227)
    picks = []
    for kept in (False, True):
        by = collections.defaultdict(list)
        for p in pool:
            if p["kept"] == kept:
                by[p["user"]].append(p)
        for u in random.sample(sorted(by), min(50, len(by))):
            picks.append(random.choice(by[u]))
    with open(sample_path, "w") as f:
        f.write("\n".join(json.dumps(p) for p in picks))


if __name__ == "__main__":
    main(*sys.argv[1:4])
