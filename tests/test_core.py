import unittest
from fractions import Fraction as F

from grader_lab.core import (
    GRADERS, bug_survival, corpus, eval_surface, format_decimal,
    grader_stats, human_rate, make_rounding, make_tolerance_abs,
    model_score, pairwise_disagreement, parse_expression, parse_literal,
    round_frac, strip_decorations, surface_forms,
)

ROWS = corpus()


class TestParsing(unittest.TestCase):
    def test_literal(self):
        self.assertEqual(parse_literal("3/6"), F(1, 2))
        self.assertEqual(parse_literal("0.50"), F(1, 2))
        self.assertIsNone(parse_literal("1/0"))
        self.assertIsNone(parse_literal("boxed"))

    def test_expression_exact(self):
        self.assertEqual(parse_expression("(1+2)/6"), F(1, 2))
        self.assertEqual(parse_expression("2**10"), F(1024))
        self.assertIsNone(parse_expression("__import__('os')"))
        self.assertIsNone(parse_expression("1/0"))

    def test_strip(self):
        self.assertEqual(strip_decorations(r"\boxed{1/2}"), "1/2")
        self.assertEqual(strip_decorations("$3$"), "3")
        self.assertEqual(strip_decorations("5 cm"), "5")

    def test_decimal_format(self):
        self.assertEqual(format_decimal(F(1, 8)), "0.125")
        self.assertEqual(format_decimal(F(-3, 2)), "-1.5")
        self.assertEqual(round_frac(F(1, 3), 2), F(33, 100))


class TestCensus(unittest.TestCase):
    def test_corpus_size_and_human(self):
        self.assertEqual(len(ROWS), 202)
        self.assertEqual(human_rate(ROWS), F(137, 202))

    def test_no_label_conflicts(self):
        for ref in [F(0), F(2), F(1, 3), F(1000)]:
            forms = dict(surface_forms(ref))
            self.assertEqual(len(forms), len(surface_forms(ref)))

    def test_acceptance_spread(self):
        rates = {n: grader_stats(g, ROWS)["accept_rate"]
                 for n, g in GRADERS.items()}
        self.assertEqual(rates["string_exact"], F(20, 202))
        self.assertEqual(rates["full"], F(137, 202))
        self.assertLess(rates["string_exact"], human_rate(ROWS))

    def test_exact_graders_never_false_accept(self):
        for name in ("string_exact", "numeric_exact", "decorated_exact",
                     "expression", "percent_aware", "full"):
            self.assertEqual(grader_stats(GRADERS[name], ROWS)["false_accept"], 0, name)

    def test_full_grader_perfect_on_own_census(self):
        s = grader_stats(GRADERS["full"], ROWS)
        self.assertEqual((s["false_accept"], s["false_reject"]), (0, 0))

    def test_tolerance_buys_false_accepts(self):
        tight = grader_stats(make_tolerance_abs(F(1, 1000)), ROWS)
        loose = grader_stats(make_tolerance_abs(F(1, 10)), ROWS)
        self.assertLess(tight["false_accept"], loose["false_accept"])
        # tolerance cannot fix format blindness: same false rejects
        self.assertEqual(tight["false_reject"], loose["false_reject"])

    def test_boundary_is_inclusive(self):
        g = make_tolerance_abs(F(1, 100))
        self.assertTrue(g("1/2", "0.51"))       # exactly eps away: accepted
        self.assertFalse(make_tolerance_abs(F(1, 1000))("1/2", "0.51"))

    def test_rounding(self):
        g = make_rounding(2)
        self.assertTrue(g("1/3", "0.33"))
        self.assertFalse(g("1/3", "0.34"))

    def test_pairwise_disagreement(self):
        d = pairwise_disagreement(GRADERS["string_exact"], GRADERS["full"], ROWS)
        self.assertEqual(d, F(117, 202))

    def test_unreduced_fraction_split(self):
        self.assertFalse(GRADERS["string_exact"]("1/2", "2/4"))
        self.assertTrue(GRADERS["numeric_exact"]("1/2", "2/4"))

    def test_percent_split(self):
        self.assertFalse(GRADERS["expression"]("1/2", "50%"))
        self.assertTrue(GRADERS["percent_aware"]("1/2", "50%"))
        self.assertFalse(GRADERS["percent_aware"]("1/2", "50"))


class TestRankingAndCopies(unittest.TestCase):
    def test_ranking_flip_by_grader(self):
        # fraction-style model: perfect or zero depending only on grader
        self.assertEqual(model_score(GRADERS["string_exact"], "fraction"), F(0))
        self.assertEqual(model_score(GRADERS["numeric_exact"], "fraction"), F(1))
        # decimal2 model beats fraction model under string grading only
        self.assertGreater(model_score(GRADERS["string_exact"], "decimal2"),
                           model_score(GRADERS["string_exact"], "fraction"))
        self.assertLess(model_score(GRADERS["numeric_exact"], "decimal2"),
                        model_score(GRADERS["numeric_exact"], "fraction"))

    def test_bug_survival(self):
        p1, e1 = bug_survival(1, F(1, 5), 4)
        self.assertEqual(p1, F(256, 625))
        p25, e25 = bug_survival(25, F(1, 20), 4)
        self.assertGreater(p25, F(999, 1000))
        self.assertGreater(e25, 20)

    def test_eval_surface(self):
        res = dict(eval_surface())
        self.assertTrue(res["1+1"])
        self.assertFalse(res["__import__('os')"])
        self.assertFalse(res["open('x')"])


if __name__ == "__main__":
    unittest.main()
