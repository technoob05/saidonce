import collections
import json
import random
import re
import sys

TAGS = re.compile(r"<(ide_\w+|system-reminder|system_instruction|pasted_content|browser_instruction)\b[^>]*>.*?</\1>", re.S)
SKIP = ("<command", "<local", "<task", "<bash", "[Request", "Caveat", "This session is being continued", "[SYSTEM", "<teammate")
RULE = re.compile(r"\b(never|always|don't|do not|must|only|stop|avoid|make sure|from now on|instead)\b", re.I)
STOP = set("the and for you that this with are was not but have has can will just all from what your please should would could "
           "its it's they them then than there here when how why who out now get let use one also into some any our".split())
BANDS = ((0, 4), (5, 11), (12, 24))


def words(text):
    return re.findall(r"\w+", text.lower())


def grams(tokens, n=4):
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def content(text):
    return {w for w in words(text) if len(w) > 2 and w not in STOP}


def clean(text):
    return " ".join(TAGS.sub(" ", text).split())


def holds(wish, later):
    return any(len(wish & c) >= .5 * len(wish) for c in later)


def session(events):
    said, seen, cuts = [], set(), []
    for e in events:
        if e[0] == "s":
            if cuts and cuts[-1][0] == len(said):
                cuts[-1] = (len(said), e[3], e[1])
            else:
                cuts.append((len(said), e[3], e[1]))
        elif e[0] in "uq":
            text = clean(e[3])
            if len(words(text)) >= 6 and not text.startswith(SKIP) and text not in seen:
                seen.add(text)
                said.append((text, content(text), e[1]))
    return said, cuts


def wishes(said, cuts):
    for n, (at, summary, mark) in enumerate(cuts, 1):
        have = grams(words(summary))
        after = [c for _, c, _ in said[at:at + 15]]
        for i in range(max(0, at - 25), at):
            text, mine, uid = said[i]
            if not RULE.search(text) or len(mine) < 6:
                continue
            g = grams(words(text))
            yield {"cut": mark, "n": n, "uid": uid, "dist": at - 1 - i, "lost": len(g & have) < .5 * len(g),
                   "again": holds(mine, after) if len(after) >= 5 else None,
                   "before": holds(mine, [c for _, c, _ in said[max(0, i - 15):i]]), "size": len(mine)}


def gap(rows, key):
    total = weight = 0
    for lo, hi in BANDS:
        a = [r[key] for r in rows if lo <= r["dist"] <= hi and r["lost"]]
        b = [r[key] for r in rows if lo <= r["dist"] <= hi and not r["lost"]]
        if a and b:
            total += len(a) * (sum(a) / len(a) - sum(b) / len(b))
            weight += len(a)
    return total / weight if weight else float("nan")


def interval(values):
    v = sorted(x for x in values if x == x)
    return [round(v[int(.025 * len(v))], 3), round(v[int(.975 * len(v)) - 1], 3)]


def table(rows):
    cells = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        band = next(i for i, (lo, hi) in enumerate(BANDS) if lo <= r["dist"] <= hi)
        c = cells[band, r["lost"]]
        c[0] += 1
        c[1] += r["again"]
        c[2] += r["before"]
    return cells


def quick(cells):
    out = []
    for k in (1, 2):
        total = weight = 0
        for band in range(3):
            a, b = cells.get((band, True), (0, 0, 0)), cells.get((band, False), (0, 0, 0))
            if a[0] and b[0]:
                total += a[0] * (a[k] / a[0] - b[k] / b[0])
                weight += a[0]
        out.append(total / weight if weight else float("nan"))
    return out


def main(path, users_path):
    import pandas as pd
    s = pd.read_parquet(users_path, columns=["session_id", "user_id", "repo_id"])
    user = {k: u if isinstance(u, str) and u else f"repo:{r}" for k, u, r in zip(s.session_id, s.user_id, s.repo_id)}
    rows, seen, sessions = [], set(), 0
    for line in open(path):
        d = json.loads(line)
        sid = d["p"].split("/")[-1].removesuffix(".jsonl")
        said, cuts = session(d["ev"])
        sessions += 1
        for r in wishes(said, cuts):
            key = (r["cut"], r["uid"])
            if key in seen:
                continue
            seen.add(key)
            r["user"] = user.get(sid) or "unknown:" + sid
            rows.append(r)
    test = [r for r in rows if r["again"] is not None]
    by = collections.defaultdict(list)
    for r in test:
        by[r["user"]].append(r)
    cells = {u: table(v) for u, v in by.items()}
    names, draws = sorted(cells), []
    random.seed(20261227)
    for _ in range(2000):
        c = collections.defaultdict(lambda: [0, 0, 0])
        for u in random.choices(names, k=len(names)):
            for k, v in cells[u].items():
                for i in range(3):
                    c[k][i] += v[i]
        draws.append(quick(c))
    main_gap, placebo = gap(test, "again"), gap(test, "before")
    ci, ci_p = interval([d[0] for d in draws]), interval([d[1] for d in draws])
    ci_d = interval([d[0] - d[1] for d in draws])
    rate = {name: {str(l): [sum(r[name] for r in test if r["lost"] == l), sum(r["lost"] == l for r in test)] for l in (True, False)}
            for name in ("again", "before")}
    loss = {}
    for n in (1, 2, 3, 4):
        x = [r["lost"] for r in rows if (r["n"] == n if n < 4 else r["n"] >= 4)]
        loss[n] = [sum(x), len(x)]
    cuts = len({r["cut"] for r in test})
    print(json.dumps({"sessions": sessions, "users": len(names), "compactions": cuts, "wishes": len(test), "rate": rate,
                      "main": [round(main_gap, 3), ci], "placebo": [round(placebo, 3), ci_p],
                      "main_minus_placebo": [round(main_gap - placebo, 3), ci_d], "lost_by_compaction_number": loss,
                      "GO": len(names) >= 100 and cuts >= 300 and ci[0] > 0 and ci_d[0] > 0}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
