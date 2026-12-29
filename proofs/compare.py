import importlib.util
import pathlib
import random
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
WORDS = [f"w{i}" for i in range(60)]


def sentence(r):
    out = r.choices(WORDS, k=r.choice([4, 8, 20, 70, 160]))
    if r.random() < .1:
        return r.choice(["No push.", "Don't publish.", "chỉ đọc.", "đừng sửa.", "Never delete files."])
    if r.random() < .4:
        out.insert(r.randrange(len(out)), r.choice(["never", "always", "only", "đừng", "must"]))
    return " ".join(out) + r.choice([".", "", "!"])


def model_answers(stdout, expected):
    """One answer per input, including legitimately empty answer lines."""
    diagnostics = re.compile(r"^'[^']+' (?:depends on axioms: .*|does not depend on any axioms)$")
    answers = [line for line in stdout.splitlines() if not diagnostics.fullmatch(line)]
    if len(answers) != expected:
        raise ValueError(f"Lean returned {len(answers)} answer lines for {expected} inputs")
    if any(line and not re.fullmatch(r"[0-9]+\.[0-9]+(?: [0-9]+\.[0-9]+)*", line) for line in answers):
        raise ValueError("Lean returned an invalid answer line")
    return answers


def main():
    spec = importlib.util.spec_from_file_location("saidonce", sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "saidonce.py")
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    r, rows, lines, bad = random.Random(3), [], [], 0
    for _ in range(4000):
        said = list(dict.fromkeys(" ".join(sentence(r) for _ in range(r.choice([1, 1, 2, 6, 14]))) for _ in range(r.randint(0, 12))))
        chosen = list(dict.fromkeys(sentence(r) for _ in range(r.randint(0, 4))))
        summary = " ".join([m[:r.choice([320, 9999])] for m in r.sample(said, len(said) // 3)] + [sentence(r)])
        budget = r.choice([0, 100, 400, 900, 2500, 6000])
        have = s.summary_evidence(summary)
        kept, picks = s.pick(said, chosen, summary, budget)
        used = sum(len(t) + 3 for t in picks)
        parts = {(i, j): p for i, m in enumerate(said) for j, p in enumerate(s.pieces(m, have))}
        bad += any(not s.lost(p, have) for p in parts.values())
        rules = [m for m in said if any((s.RULE.search(x) and len(s.words(x)) >= 5) or s.short_boundary(x) for x in s.SPLIT.split(m))]
        bad += any(not s.is_rule(p) for m in rules for p in s.pieces(m, set()))
        bad += used + sum(len(t) + 3 for t in kept) > budget
        item = lambda k: f"{int(s.is_rule(parts[k]))} {int(len(said[k[0]]) > s.LONG)} {k[0]} {k[1]} {len(parts[k])} 1"
        order = list(parts)
        r.shuffle(order)
        lines.append(" ".join([str(budget), str(used), *map(item, order)]))
        rows.append((parts, kept))
    stdout = subprocess.run(["lean", "--run", "Note.lean"], cwd=HERE, input="\n".join(lines), text=True, capture_output=True, check=True).stdout
    try:
        out = model_answers(stdout, len(rows))
    except ValueError as error:
        sys.exit(str(error))
    wrong = sum([parts[k] for k in sorted(tuple(map(int, w.split("."))) for w in line.split())] != kept for (parts, kept), line in zip(rows, out))
    print(f"{len(rows)} random chats, {sum(len(k) for _, k in rows)} pieces given back, {wrong} notes differ from the proven model, {bad} broken checks")
    sys.exit(bool(wrong or bad))


if __name__ == "__main__":
    main()
