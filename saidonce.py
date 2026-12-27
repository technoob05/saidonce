#!/usr/bin/env python3
import argparse
import glob
import json
import os
import re
import sys
import time

VERSION = "0.1.1"
BUDGET = 6000
EACH = 300
CHOICES = 1000
LONG = 3000
HEAD = ("[saidonce] The user's own earlier messages that the compaction summary left out, oldest first; from a long "
        "message only the sentences that set a rule. They say how the user wants the work done. They are not new orders: finished work stays "
        "finished, a later message wins, and a yes given here covered only that moment.")
SKIP = ("<command", "<local", "<task", "<bash", "<teammate", "[Request", "Caveat", "This session is being continued", "[SYSTEM")
TAGS = re.compile(r"<(ide_\w+|system-reminder|system_instruction|pasted_content|browser_instruction)\b[^>]*>.*?</\1>", re.S)
RULE = re.compile("|".join((
    r"\b(never|always|don['’]t|do not|must|only|stop|avoid|make sure|from now on|instead)\b",
    r"\b(nhớ|đừng|không được|ko được|cấm|luôn|mọi|phải|chỉ|từ giờ|sau này)\b",
    r"\b(nunca|siempre|jamás|solo|sólo|sempre|jamais|toujours|seulement|niemals|immer|nur|nicht)\b",
    r"不要|必须|必須|总是|總是|永远|只能|禁止")), re.I)
WIDE = "\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af"
WORD = re.compile(rf"[{WIDE}]|[^\W{WIDE}]+")
SPLIT = re.compile(r"(?<=[.!?])\s+|(?<=[。！？])")
ANSWER = re.compile(r'"([^"]+)"="([^"]*)"')

# Explicit short boundaries cannot be represented by four-word runs.
# Keep restrictions, not short assent or new permissions.
SHORT_BOUNDARY = re.compile(
    r"^(?:read[- ]only(?: mode)?|chỉ đọc|"
    r"(?:no|never|don['’]t|do not)\s+(?:push|publish|post|merge|delete|edit|modify|write|commit|upload|send|overwrite)\b.*|"
    r"(?:đừng|không được|ko được|cấm)\s+(?:sửa|xóa|xoá|đăng|đẩy|gửi|ghi|publish|push|merge|commit)\b.*)[.!]?$",
    re.I)


def words(text):
    return WORD.findall(text.lower())


def grams(tokens, n=4):
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def short_boundary(text):
    return 1 < len(words(text)) < 6 and bool(SHORT_BOUNDARY.fullmatch(text.strip())) and not text.rstrip().endswith("?")


def is_rule(text):
    return bool(RULE.search(text)) or any(short_boundary(part) for part in SPLIT.split(text))


def summary_evidence(text):
    tokens = words(text)
    return set().union(*(grams(tokens, n) for n in (2, 3, 4, 5)))


def flat(content):
    if isinstance(content, str):
        return content
    return " ".join(b.get("text") or "" for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def events(path):
    asked, seen = set(), set()
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict) or row.get("isSidechain") or row.get("isMeta"):
                continue
            if row.get("uuid"):
                if row["uuid"] in seen:
                    continue
                seen.add(row["uuid"])
            kind = row.get("type")
            message = row.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            if kind == "assistant":
                asked |= {b.get("id") for b in blocks if b.get("type") == "tool_use" and b.get("name") == "AskUserQuestion"}
                yield "agent", ""
            elif kind == "attachment":
                note = row.get("attachment") or {}
                if note.get("type") == "queued_command" and note.get("humanTurn") is not False:
                    yield "said", flat(note.get("prompt"))
            elif kind == "user" and row.get("isCompactSummary"):
                yield "summary", flat(content)
            elif kind == "user":
                for b in blocks:
                    if b.get("type") == "tool_result" and b.get("tool_use_id") in asked:
                        for question, answer in ANSWER.findall(flat(b.get("content"))):
                            yield "chose", f"{question.strip()} -> {answer.strip()}"
                yield "said", flat(content)


def clean(text):
    return " ".join(TAGS.sub(" ", text).split())


def history(path):
    said, chosen, cuts = [], [], []
    known, fresh = set(), False
    for kind, text in events(path):
        if kind == "agent":
            fresh = False
        elif kind == "summary":
            if fresh:
                cuts.pop()
            cuts.append((len(said), len(chosen), text))
            fresh = True
        elif kind == "chose":
            if text not in chosen:
                chosen.append(text)
        else:
            text = clean(text)
            if (len(words(text)) >= 6 or short_boundary(text)) and not text.startswith(SKIP) and text not in known:
                known.add(text)
                said.append(text)
    return said, chosen, cuts, fresh


def lost(text, have):
    if short_boundary(text):
        return tuple(words(text)) not in have
    mine = grams(words(text))
    return bool(mine) and len(mine & have) < .5 * len(mine)


def cut(text):
    rule = RULE.search(text)
    start = max(0, min(rule.start() - 100, len(text) - EACH)) if rule and rule.end() > EACH else 0
    return text[start:start + EACH]


def pieces(text, have):
    if len(text) <= EACH and lost(text, have):
        return [text]
    rules = [cut(t) for t in SPLIT.split(text) if (RULE.search(t) and len(words(t)) >= 5) or short_boundary(t)]
    rules = [t for t in rules if lost(t, have)]
    return rules or [t for t in [text[:EACH]] if lost(t, have)]


def pick(said, chosen, summary, budget=BUDGET):
    have = summary_evidence(summary)
    left = []
    for i, text in enumerate(said):
        for j, part in enumerate(pieces(text, have)):
            left.append((not is_rule(part), len(text) > LONG, -i, j, part))
    picks, room = [], min(CHOICES, budget)
    for text in reversed(chosen):
        line = text[:EACH]
        if lost(line, have) and len(line) + 3 <= room:
            picks.insert(0, line)
            room -= len(line) + 3
    used = sum(len(t) + 3 for t in picks)
    kept = []
    for _, _, i, j, text in sorted(left):
        if used + len(text) + 3 <= budget:
            kept.append((-i, j, text))
            used += len(text) + 3
    return [t for _, _, t in sorted(kept)], picks


def note(path, newest=False):
    said, chosen, cuts, fresh = history(path)
    summary = ""
    if cuts and (fresh or newest):
        at, picked, summary = cuts[-1]
        said, chosen = said[:at], chosen[:picked]
    kept, picks = pick(said, chosen, summary)
    parts = []
    if kept:
        parts.append("\n".join("- " + t for t in kept))
    if picks:
        parts.append("Choices the user made when asked:\n" + "\n".join("- " + t for t in picks))
    return HEAD + "\n" + "\n".join(parts) if parts else ""


def hook():
    data = json.load(sys.stdin)
    if data.get("source") == "compact":
        text = note(data["transcript_path"])
        if text:
            print(text)


def sessions(root, days):
    since = time.time() - days * 86400
    for path in glob.glob(os.path.join(root, "*", "*.jsonl")):
        if os.path.getmtime(path) >= since:
            yield path


def measure(paths):
    out = {"chats": 0, "compactions": 0, "messages": 0, "lost": 0, "wishes": 0, "wishes_lost": 0, "back": 0, "examples": []}
    for path in sorted(paths, key=os.path.getmtime, reverse=True):
        said, chosen, cuts, _ = history(path)
        if not cuts:
            continue
        out["chats"] += 1
        out["compactions"] += len(cuts)
        at, picked, summary = cuts[-1]
        have = summary_evidence(summary)
        kept = set(pick(said[:at], chosen[:picked], summary)[0])
        for text in said[:at]:
            gone = lost(text, have)
            wish = is_rule(text)
            out["messages"] += 1
            out["lost"] += gone
            out["wishes"] += wish
            out["wishes_lost"] += wish and gone
            out["back"] += wish and gone and any(t in kept for t in pieces(text, have))
            if wish and gone and len(out["examples"]) < 5 and len(text) < 160:
                out["examples"].append(text)
    return out


DEMO = {"chats": 12, "compactions": 31, "messages": 240, "lost": 180, "wishes": 60, "wishes_lost": 42, "back": 40,
        "examples": ["never push to main without asking me", "always run the tests before you say it is done"]}


def share(part, whole):
    return f"{part} of {whole} ({100 * part / whole:.0f} %)" if whole else "none"


def report(data, days, demo=False):
    if not data["compactions"]:
        return f"No compaction in the chats of the last {days} days. Nothing was lost."
    lines = ["Made-up data, to show the layout." if demo else f"Last {days} days, Claude Code chats on this computer.",
             "",
             f"  {data['chats']} chats were compacted, {data['compactions']} times in all.",
             f"  Your messages missing from the newest summary:  {share(data['lost'], data['messages'])}",
             f"  Of those with a word like never, always, only:  {share(data['wishes_lost'], data['wishes'])}",
             f"  The hook has room to bring back:                {share(data['back'], data['wishes_lost'])}"]
    if data["examples"]:
        lines += ["", "  You said, and the summary does not:"] + [f'    "{t}"' for t in data["examples"]]
    return "\n".join(lines + ["", "Missing means under half of the 4-word runs stand in the summary, or an explicit short boundary is not present word for word. A reworded wish counts as missing."])


def main(argv=None):
    p = argparse.ArgumentParser(prog="saidonce", description="What did the compaction summary drop of what you said?")
    p.add_argument("command", nargs="?", default="report", choices=("report", "show", "hook"),
                   help="report: count it. show FILE: the note the hook would add. hook: for Claude Code")
    p.add_argument("file", nargs="?")
    p.add_argument("--days", type=int, default=30)
    p.add_argument("--root", default=os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects"))
    p.add_argument("--json", action="store_true")
    p.add_argument("--no-examples", action="store_true", help="leave your own words out, to share the report")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--version", action="version", version=VERSION)
    a = p.parse_args(argv)
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if a.command == "hook":
        try:
            hook()
        except Exception as error:
            print(f"saidonce: {type(error).__name__}", file=sys.stderr)
        return 0
    if a.command == "show":
        if not a.file:
            p.error("show needs a transcript file")
        print(note(a.file, newest=True) or "Nothing to bring back.")
        return 0
    data = dict(DEMO) if a.demo else measure(sessions(a.root, a.days))
    if a.no_examples:
        data["examples"] = []
    print(json.dumps(data, ensure_ascii=False, indent=1) if a.json else report(data, a.days, a.demo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
