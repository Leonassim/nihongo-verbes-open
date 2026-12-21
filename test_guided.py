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

    def test_daily_quota_and_explicit_extra_discoveries(self):
        from datetime import date
        with tempfile.TemporaryDirectory() as d:
            trainer=Trainer(Path(d)/"progression.json")
            day=date(2026,12,21);trainer.learning["limit"]=3
            first=trainer.discovery(day)
            self.assertEqual(len(first),3)
            for v in first:self.assertTrue(trainer.introduce(v,day))
            self.assertEqual(trainer.discovery(day),[])
            extra=trainer.discovery(day,limit=5)
            self.assertEqual(len(extra),2)
            self.assertFalse(trainer.introduce(extra[0],day))
            for v in extra:self.assertTrue(trainer.introduce(v,day,limit=5))
            self.assertEqual(trainer.discovery(day,limit=5),[])
            self.assertEqual(trainer.discovery(day),[])
            self.assertEqual(trainer.learning["limit"],3)
            self.assertEqual(len(trainer.discovered_today(day)),5)
            self.assertEqual(trainer.state["stats"],{})
    def test_daily_queue_shuffles_directions_and_respects_program(self):
        import random
        from datetime import date, timedelta
        with tempfile.TemporaryDirectory() as d:
            trainer=Trainer(Path(d)/"progression.json")
            day=date(2026,12,21);yesterday=day-timedelta(days=1)
            verbs=trainer.discovery(yesterday)
            for v in verbs:trainer.introduce(v,yesterday)
            a=trainer.daily_questions(day,random.Random(1))
            b=trainer.daily_questions(day,random.Random(2))
            self.assertEqual(set(a),set(b));self.assertNotEqual(a,b)
            self.assertEqual(len(a),6)
            for v in verbs:
                for t in ("fr_ja","ja_fr"):trainer.schedule_review(v,t,True,day)
            self.assertEqual(trainer.daily_questions(day),[])
