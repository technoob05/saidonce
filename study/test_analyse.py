import unittest

import analyse as a

WISH = "never push directly onto the production branch without running every integration check"
KEPT = "always write database migrations using reversible scripts inside schema folder please"
FILL = ["look at item number {} and tell me what the parser module returns".format(w) for w in
        "alpha bravo charlie delta echo foxtrot golf hotel india juliet".split()]


def u(text, i):
    return ["u", str(i), "", text]


class Measure(unittest.TestCase):
    def rows(self, later):
        ev = [u(WISH, 1), u(KEPT, 2), ["a"], ["s", "s1", "", "Summary: " + KEPT]] + [u(t, 10 + i) for i, t in enumerate(later)]
        return {r["uid"]: r for r in a.wishes(*a.session(ev))}

    def test_lost_and_kept(self):
        r = self.rows(FILL[:6])
        self.assertTrue(r["1"]["lost"])
        self.assertFalse(r["2"]["lost"])
        self.assertFalse(r["1"]["again"])

    def test_said_again_is_seen(self):
        r = self.rows(FILL[:5] + ["i told you never push onto the production branch without running integration check"])
        self.assertTrue(r["1"]["again"])
        self.assertFalse(r["2"]["again"])

    def test_too_few_later_messages_gives_no_outcome(self):
        self.assertIsNone(self.rows(FILL[:4])["1"]["again"])

    def test_both_gap_formulas_agree(self):
        import random
        random.seed(3)
        rows = [{"dist": random.randrange(25), "lost": random.random() < .5, "again": random.random() < .4,
                 "before": random.random() < .2} for _ in range(400)]
        got = a.quick(a.table(rows))
        self.assertAlmostEqual(got[0], a.gap(rows, "again"))
        self.assertAlmostEqual(got[1], a.gap(rows, "before"))


if __name__ == "__main__":
    unittest.main()
