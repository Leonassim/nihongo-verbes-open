import unittest
from guided import RecallCoach, mixed_ids
from nihongo import Trainer
from pathlib import Path
import tempfile

class GuidedTests(unittest.TestCase):
    def test_hint_and_retry(self):
        coach=RecallCoach()
        self.assertEqual(coach.hint("matomeru"),"ma…")
        self.assertEqual(coach.hint("matomeru"),"mato…")
        self.assertEqual(coach.check(True),"assisted")
        coach.reset()
        self.assertEqual(coach.check(False),"retry")
        coach.reset()
        self.assertEqual(coach.check(True),"independent")
        coach.reset()
        for _ in range(3):hint=coach.hint("matomeru")
        self.assertEqual(hint,"matomeru")
        self.assertTrue(coach.revealed)
    def test_mixed(self):
        questions=mixed_ids(["a","b","c"],["a","old","old","older"],difficult={"b"})
        self.assertEqual(questions[:5],[("a","ja_fr"),("old","ja_fr"),("b","ja_fr"),("older","ja_fr"),("c","ja_fr")])
        self.assertEqual(questions[-1],("b","fr_ja"))
        self.assertEqual(len(questions),11)
    def test_exposure_does_not_award_score_or_interval(self):
        with tempfile.TemporaryDirectory() as d:
            trainer=Trainer(Path(d)/"progression.json")
            v=trainer.discovery()[0]
            self.assertTrue(trainer.introduce(v))
            self.assertFalse(trainer.vocabulary_confirmed(v))
            self.assertIn((v,"fr_ja"),trainer.due_reviews())
