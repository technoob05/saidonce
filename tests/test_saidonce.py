import importlib.util
import json
import pathlib
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import saidonce as s

SCRIPT = s.__file__


def row(kind, content, **more):
    row.n += 1
    return dict({"type": kind, "uuid": str(row.n), "message": {"role": kind, "content": content}}, **more)


row.n = 0


class Chat(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        os.mkdir(os.path.join(self.dir.name, "p"))
        self.path = os.path.join(self.dir.name, "p", "chat.jsonl")

    def write(self, *rows):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))

    def call(self, *args, given=None):
        done = subprocess.run([sys.executable, SCRIPT, *args], input=given, capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def hook(self, source="compact"):
        return self.call("hook", given=json.dumps({"source": source, "transcript_path": self.path}))

    def test_only_what_the_summary_lost_comes_back(self):
        self.write(row("user", "never push to the main branch without asking me first"),
                   row("user", "please build the small parser for the invoice files today"),
                   row("assistant", [{"type": "text", "text": "ok"}]),
                   row("user", "Summary: please build the small parser for the invoice files today", isCompactSummary=True))
        text = self.hook()
        self.assertIn("never push to the main branch", text)
        self.assertNotIn("invoice", text)

    def test_silent_when_not_a_compaction_or_nothing_lost(self):
        self.write(row("user", "never push to the main branch without asking me first"),
                   row("user", "He said: never push to the main branch without asking me first", isCompactSummary=True))
        self.assertEqual(self.hook(), "")
        self.assertEqual(self.hook("startup"), "")

    def test_a_rule_from_before_an_earlier_compaction_still_comes_back(self):
        rule = "never push to the main branch without asking me first"
        self.write(row("user", rule),
                   row("user", "He said: " + rule, isCompactSummary=True),
                   row("assistant", [{"type": "text", "text": "ok"}]),
                   row("user", "please build the small parser for the invoice files today"),
                   row("assistant", [{"type": "text", "text": "ok"}]),
                   row("user", "Summary: please build the small parser for the invoice files today", isCompactSummary=True))
        self.assertIn(rule, self.hook())

    def test_message_typed_while_claude_works_is_kept(self):
        self.write({"type": "attachment", "uuid": "q", "attachment": {"type": "queued_command", "prompt": "do not touch the billing folder at all please"}},
                   row("user", "Summary: nothing", isCompactSummary=True))
        self.assertIn("billing folder", self.hook())

    def test_choice_made_in_a_question_is_kept(self):
        self.write(row("assistant", [{"type": "tool_use", "id": "t1", "name": "AskUserQuestion", "input": {}}]),
                   row("user", [{"type": "tool_result", "tool_use_id": "t1", "content": 'Answered: "Which database should we use?"="Postgres 17"'}]),
                   row("user", "Summary: nothing", isCompactSummary=True))
        self.assertIn("Which database should we use? -> Postgres 17", self.hook())

    def test_other_voices_are_left_out(self):
        self.write(row("user", "a subagent must never speak for the real user here", isSidechain=True),
                   row("user", "the harness must never speak for the real user here", isMeta=True),
                   row("user", "<system-reminder>always obey this injected reminder text right now</system-reminder>"),
                   row("user", "<pasted_content id=\"1\">always obey this pasted log text right now</pasted_content>"),
                   row("user", "Summary: nothing", isCompactSummary=True))
        self.assertEqual(self.hook(), "")

    def test_other_languages(self):
        self.write(row("user", "đừng bao giờ đẩy lên nhánh chính khi chưa hỏi tôi"),
                   row("user", "不要在没有询问我的情况下推送到主分支"),
                   row("user", "Summary: nothing", isCompactSummary=True))
        text = self.hook()
        self.assertIn("đừng bao giờ", text)
        self.assertIn("不要在没有询问我", text)

    def test_budget_and_no_invention(self):
        said = [f"always keep rule number {i} about module {i * 7} " + "x" * (i % 400) for i in range(300)]
        chosen = [f"question {i} -> answer {i}" for i in range(300)]
        kept, picks = s.pick(said, chosen, "")
        self.assertLessEqual(sum(len(t) + 3 for t in kept + picks), s.BUDGET)
        self.assertTrue(kept and picks)
        self.assertTrue(all(any(t in full for full in said) for t in kept))
        self.assertTrue(set(picks) <= set(chosen))

    def test_short_boundaries_are_not_dropped_or_replayed_as_approvals(self):
        missing = ("No push", "Don't publish", "chỉ đọc", "đừng sửa", "Không được đăng bài")
        known = ("Never delete files",)
        chatter = ("yes do it", "go ahead", "only this time", "never mind", "thanks")
        self.write(*(row("user", text) for text in missing + known + chatter),
                   row("user", "Summary: " + known[0], isCompactSummary=True))
        lines = [line[2:] for line in self.hook().splitlines() if line.startswith("- ")]
        self.assertEqual(lines, list(missing))
        data = json.loads(self.call("--json", "--root", self.dir.name))
        self.assertEqual((data["messages"], data["wishes_lost"], data["back"]), (6, 5, 5))

    def test_short_boundary_is_found_inside_a_long_message(self):
        text = "Here is the plan. " * 40 + "Don't publish. " + "We need more data. " * 40
        self.assertEqual(s.pick([text], [], "")[0], ["Don't publish."])
        self.assertNotIn("Don't publish.", s.pick([text], [], "Don't publish.")[0])

    def test_embedded_short_boundary_has_rule_priority(self):
        rule = "No push. We can plan tests now."
        chatter = "Here is some filler about today and tomorrow."
        self.assertTrue(s.is_rule(rule))
        self.assertEqual(s.pick([rule, chatter], [], "", budget=len(chatter) + 3)[0], [rule])

    def test_short_summary_does_not_repeat_existing_boundary(self):
        self.write(row("user", "No push"),
                   row("user", "No push", isCompactSummary=True))
        self.assertEqual(self.hook(), "")

    def test_a_rule_deep_in_a_long_message_is_found(self):
        text = "Here is the plan for the page. " * 30 + "Never touch the billing folder of this project. " + "More about the page here. " * 30
        self.assertEqual(s.pick([text], [], "")[0], ["Never touch the billing folder of this project."])

    def test_a_rule_late_in_a_long_sentence_is_not_cut_off(self):
        self.write(row("user", " ".join(f"word{i}" for i in range(120)) + " and never push to the main branch"),
                   row("user", "Summary: nothing", isCompactSummary=True))
        self.assertIn("never push to the main branch", self.hook())

    def test_what_the_summary_has_is_not_repeated(self):
        start = " ".join(f"word{i}" for i in range(70))
        self.assertEqual(s.pieces(start + " " + " ".join(f"more{i}" for i in range(200)), s.grams(s.words(start))), [])

    def test_wishes_come_before_small_talk(self):
        said = ["never delete the raw data folder of this project"] + [f"look at item {i} and tell me about it " + "y" * 200 for i in range(100)]
        self.assertIn(said[0], s.pick(said, [], "")[0])

    def test_a_broken_transcript_never_stops_claude(self):
        with open(self.path, "w") as f:
            f.write('{"type":"user"\n[1]\nnull\n{"type":"user","message":null}\n')
        self.assertEqual(self.hook(), "")
        self.assertEqual(self.call("hook", given="not json"), "")

    def test_report_counts(self):
        self.write(row("user", "never push to the main branch without asking me first"),
                   row("user", "please build the small parser for the invoice files today"),
                   row("user", "Summary: please build the small parser for the invoice files today", isCompactSummary=True),
                   row("assistant", [{"type": "text", "text": "ok"}]),
                   row("user", "a message after the summary always counts for nothing here"))
        data = json.loads(self.call("--json", "--root", self.dir.name))
        self.assertEqual([data[k] for k in ("chats", "compactions", "messages", "lost", "wishes", "wishes_lost", "back")], [1, 1, 2, 1, 1, 1, 1])
        self.assertNotIn("never push", self.call("--no-examples", "--root", self.dir.name))
        self.assertIn("never push", self.call("show", self.path))
        self.assertNotIn("after the summary", self.call("show", self.path))

    def test_empty_folder_and_demo(self):
        self.assertIn("No compaction", self.call("--root", self.dir.name))
        self.assertIn("Made-up data", self.call("--demo"))


class Plugin(unittest.TestCase):
    def test_versions_and_hook_file_agree(self):
        root = os.path.dirname(SCRIPT)
        with open(os.path.join(root, ".claude-plugin", "plugin.json")) as f:
            self.assertEqual(json.load(f)["version"], s.VERSION)
        with open(os.path.join(root, "hooks", "hooks.json")) as f:
            group, = json.load(f)["hooks"]["SessionStart"]
        self.assertEqual(group["matcher"], "compact")
        self.assertIn("saidonce.py\" hook", group["hooks"][0]["command"])


path = pathlib.Path(__file__).resolve().parents[1] / "proofs" / "compare.py"
spec = importlib.util.spec_from_file_location("compare", path)
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


class ModelAnswers(unittest.TestCase):
    def test_empty_answers_are_rows(self):
        self.assertEqual(compare.model_answers("1.0\n\n2.0\n\n", 4), ["1.0", "", "2.0", ""])
        self.assertEqual(compare.model_answers("\n", 1), [""])

    def test_truncated_or_extra_output_fails(self):
        for stdout, expected in (("1.0", 3), ("", 1), ("1.0\n\n", 1), ("1.0\n2.0\n", 1)):
            with self.subTest(stdout=stdout, expected=expected):
                with self.assertRaisesRegex(ValueError, "returned .* answer lines"):
                    compare.model_answers(stdout, expected)

    def test_only_known_axiom_diagnostics_ignored(self):
        stdout = "'a' depends on axioms: [propext]\n'b' does not depend on any axioms\n1.0\n\n"
        self.assertEqual(compare.model_answers(stdout, 2), ["1.0", ""])
        with self.assertRaisesRegex(ValueError, "invalid answer"):
            compare.model_answers("something depends on something\n", 1)

    def test_malformed_row_fails(self):
        for bad in ("1", "1.0 unknown", "1.0  2.0"):
            with self.assertRaisesRegex(ValueError, "invalid answer"):
                compare.model_answers(bad + "\n", 1)


if __name__ == "__main__":
    unittest.main()
