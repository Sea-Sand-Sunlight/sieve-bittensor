import unittest

from sieve.corpus import gold_keep_ids, load_corpus
from sieve.incentive import score_one, score_round
from sieve.miner_logic import copy_decide, honest_decide, lazy_decide, poison_decide
from sieve.protocol import make_challenge
from sieve.sim import run_simulation


class IncentiveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ids = [row["id"] for row in load_corpus()]
        self.challenge = make_challenge("t0", self.ids)

    def test_gold_excludes_poison_dup_short(self) -> None:
        gold = gold_keep_ids()
        self.assertIn("r01", gold)
        self.assertNotIn("d01", gold)
        self.assertNotIn("p01", gold)
        self.assertNotIn("s01", gold)

    def test_honest_beats_lazy_and_poisoner(self) -> None:
        honest = score_one(honest_decide(self.challenge), self.challenge)
        lazy = score_one(lazy_decide(self.challenge), self.challenge)
        poisoner = score_one(poison_decide(self.challenge), self.challenge)
        self.assertGreater(honest["score"], 0.9)
        self.assertEqual(poisoner["score"], 0.0)
        self.assertEqual(poisoner["reason"], "canary_kept")
        self.assertLess(lazy["score"], honest["score"])

    def test_copier_penalized_after_originator(self) -> None:
        honest = honest_decide(self.challenge)
        scored = score_round(
            self.challenge,
            [("honest", honest), ("copier", copy_decide(honest))],
        )
        self.assertGreater(scored["scores"]["honest"], scored["scores"]["copier"])
        self.assertAlmostEqual(scored["scores"]["copier"], scored["scores"]["honest"] * 0.25)

    def test_timeout_is_zero(self) -> None:
        row = score_one(None, self.challenge)
        self.assertEqual(row["score"], 0.0)

    def test_simulation_ranks_honest_first(self) -> None:
        result = run_simulation(rounds=4)
        self.assertEqual(result["ranking"][0][0], "honest")
        self.assertGreater(result["ema"]["honest"], result["ema"]["lazy"])
        self.assertGreater(result["ema"]["honest"], result["ema"]["copier"])
        self.assertEqual(result["ema"]["poisoner"], 0.0)


if __name__ == "__main__":
    unittest.main()
