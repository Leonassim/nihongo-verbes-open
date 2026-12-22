import tempfile
import unittest
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from adaptive import adaptive_question, session_options
from nihongo import Trainer

class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.trainer=Trainer(Path(self.temp.name)/"progress.json")
        self.today=date(2026,12,22)
        self.words=list(self.trainer.verbs.values())

    def fixture(self):
        # 60 overdue old skills, 12 new skills across three newly discovered words,
        # 5 already successful and scheduled in the future.
        old=self.words[:60];young=self.words[60:63];future=self.words[63:68]
        l=self.trainer.learning;stats=self.trainer.state["stats"]
        for v in old:
            l["reviews"][v.id+"|te"]={"interval":4,"due":"2026-12-14","last":"2026-12-10"}
            stats[v.id+"|te"]={"ok":3,"bad":0,"streak":3}
        for v in young:l["introduced"][v.id]=self.today.isoformat()
        for v in future:
            l["reviews"][v.id+"|te"]={"interval":8,"due":"2026-12-29","last":"2026-12-21"}
            stats[v.id+"|te"]={"ok":4,"bad":0,"streak":4}
        pairs=[(v,"te") for v in old+future]+[(v,t) for v in young for t in ("fr_ja","ja_fr","te","masu")]
        return pairs,old,young,future

    def test_recommended_length_and_balance(self):
        pairs,old,young,future=self.fixture()
        l=self.trainer.learning
        plan=session_options(pairs,self.trainer.stats,l,self.today)
        self.assertEqual(plan,dict(due=60,new=12,recent=12,pending=72,short=14,medium=33,optimal=72))
        asked=[]
        for i in range(plan["short"]):
            v,t=adaptive_question(pairs,self.trainer.stats,l,asked[-5:],i,4,self.today,asked)
            asked.append((v.id,t))
        self.assertEqual(len(set(asked)),len(asked))
        self.assertGreaterEqual(sum(i in {v.id for v in old} for i,t in asked),6)
        self.assertGreaterEqual(sum(i in {v.id for v in young} for i,t in asked),2)
        self.assertFalse(any(i in {v.id for v in future} for i,t in asked))
        self.assertTrue({"fr_ja","ja_fr"}<=set(t for i,t in asked))
        for i in range(len(asked),plan["pending"]):
            v,t=adaptive_question(pairs,self.trainer.stats,l,asked[-5:],i,4,self.today,asked)
            asked.append((v.id,t))
        self.assertIsNone(adaptive_question(pairs,self.trainer.stats,l,asked[-5:],len(asked),4,self.today,asked))
        self.assertEqual(len(set(asked)),72)

    def test_due_intervals_and_new_day(self):
        v=self.words[0];t=self.trainer
        t.learning["introduced"][v.id]=self.today.isoformat()
        pairs=[(v,"fr_ja")]
        self.assertEqual(session_options(pairs,t.stats,t.learning,self.today)["short"],1)
        t.schedule_review(v,"fr_ja",True,self.today)
        self.assertEqual(session_options(pairs,t.stats,t.learning,self.today)["pending"],0)
        tomorrow=self.today+timedelta(days=1)
        self.assertEqual(session_options(pairs,t.stats,t.learning,tomorrow)["due"],1)
        t.schedule_review(v,"fr_ja",True,tomorrow)
        self.assertEqual(t.learning["reviews"][v.id+"|fr_ja"]["interval"],2)
        self.assertEqual(session_options(pairs,t.stats,t.learning,tomorrow)["pending"],0)

    def test_personal_only_and_retry_cap(self):
        t=self.trainer;words=self.words[:5]
        t.learning["program"]={"preset":"all","levels":[],"forms":["fr_ja","ja_fr","te"]}
        t.learning["introduced"]={v.id:date.today().isoformat() for v in words}
        t.declare([words[0]],["te"])
        self.assertEqual(t.optimized_plan()["pending"],14)
        count=Counter()
        for _ in range(40):
            q=t.choose_optimized()
            if q is None:break
            v,_,target=q
            self.assertIn(v,words)
            self.assertTrue(t.enabled(v,target))
            count[v.id,target]+=1
            t.record(v,target,False)
        self.assertEqual(len(count),14)
        self.assertLessEqual(max(count.values()),2)
        self.assertGreater(sum(count.values()),14)
        self.assertIsNone(t.choose_optimized())

    def test_error_replay_preserves_base_workload_and_repeats_late_failure(self):
        from adaptive import ErrorReplay
        t=self.trainer;words=self.words[:12]
        t.learning["program"]={"preset":"all","levels":[],"forms":["te"]}
        t.learning["introduced"]={v.id:date.today().isoformat() for v in words}
        replay=ErrorReplay(8)
        seen=[];first_missed=[]
        while True:
            q=t.choose_optimized(replay=replay)
            if not q:break
            v,_,target=q;key=(v.id,target);first=key not in replay.first
            correct=not(first and len(replay.first) in (0,7))
            if not correct:first_missed.append(key)
            t.record(v,target,correct);replay.answer(v,target,correct);seen.append(key)
            self.assertLessEqual(len(seen),16)
        self.assertEqual(len(replay.first),8)
        self.assertEqual(replay.replayed,set(first_missed))
        self.assertEqual(replay.goal,10);self.assertEqual(len(seen),10)
        self.assertGreaterEqual(seen.index(first_missed[0],1),3)
        self.assertEqual(seen[-1],first_missed[-1])

    def test_error_replay_all_wrong_and_synonym_cancellation(self):
        from adaptive import ErrorReplay
        t=self.trainer;words=self.words[:4]
        t.learning["program"]={"preset":"all","levels":[],"forms":["te"]}
        t.learning["introduced"]={v.id:date.today().isoformat() for v in words}
        replay=ErrorReplay(4)
        count=Counter()
        for _ in range(9):
            q=t.choose_optimized(replay=replay)
            if not q:break
            v,_,target=q;t.record(v,target,False);replay.answer(v,target,False);count[v.id,target]+=1
        self.assertEqual(replay.goal,8);self.assertEqual(sum(count.values()),8);self.assertEqual(set(count.values()),{2})
        self.assertEqual(t.optimized_plan()["due"],4)
        single=ErrorReplay(1);v=words[0]
        single.answer(v,"te",False);self.assertEqual(single.goal,2)
        single.accept(v,"te");self.assertEqual(single.goal,1)

    def test_optimized_vocabulary_keeps_directions_and_personal_deck_separate(self):
        from adaptive import ErrorReplay
        t=self.trainer;words=self.words[:16]
        t.learning["introduced"]={v.id:self.today.isoformat() for v in words}
        t.learning["program"]={"preset":"all","levels":[],"forms":["fr_ja","ja_fr","te"]}
        t.declare([words[0]],["fr_ja"])
        t.schedule_review(words[1],"fr_ja",True,self.today)
        for direction,expected in (("fr_ja",14),("ja_fr",16)):
            pairs=t.vocabulary_session(direction,"learned",None,self.today)
            self.assertEqual(session_options(pairs,t.stats,t.learning,self.today)["pending"],expected)
            r=ErrorReplay(4);recent=[]
            for n in range(9):
                q=r.choose(pairs,t.stats,t.learning,recent,0,self.today)
                if not q:break
                v,target=q
                self.assertEqual(target,direction);self.assertIn(v,words)
                if direction=="fr_ja":self.assertNotIn(v,words[:2])
                correct=bool(r.first)
                t.schedule_review(v,target,correct,self.today);r.answer(v,target,correct)
                recent.append((v.id,target))
            self.assertEqual(r.goal,5);self.assertEqual(len(recent),5)
        self.assertEqual(t.learning["reviews"][words[1].id+"|fr_ja"]["due"],"2026-12-23")

    def test_vocabulary_randomizes_nearby_priorities(self):
        import random
        t=self.trainer;words=self.words[:5]
        pairs=[(v,"fr_ja") for v in words]
        for i,v in enumerate(words):
            t.learning["reviews"][v.id+"|fr_ja"]={"interval":4,"due":"2026-12-22"}
            t.state["stats"][v.id+"|fr_ja"]={"ok":1,"bad":i,"streak":1}
        results={adaptive_question(pairs,t.stats,t.learning,[],1,0,self.today,[],random.Random(seed))[0].id for seed in range(20)}
        self.assertGreater(len(results),1)

    def test_vocabulary_maintenance_when_all_up_to_date(self):
        from adaptive import ErrorReplay, vocabulary_session_options
        t=self.trainer;words=self.words[:45];target="fr_ja"
        t.learning["introduced"]={v.id:self.today.isoformat() for v in words}
        for v in words:t.schedule_review(v,target,True,self.today)
        pairs=t.vocabulary_session(target,"learned",None,self.today)
        plan=vocabulary_session_options(pairs,t.stats,t.learning,self.today)
        self.assertEqual((plan["pending"],plan["short"],plan["medium"],plan["optimal"]),(0,12,24,40))
        self.assertEqual(vocabulary_session_options(pairs,t.stats,t.learning,self.today,False)["short"],0)
        self.assertEqual(vocabulary_session_options([],t.stats,t.learning,self.today)["medium"],0)
        replay=ErrorReplay(plan["short"],allow_early=True);recent=[]
        first=None
        for i in range(14):
            q=replay.choose(pairs,t.stats,t.learning,recent,0,self.today)
            if not q:break
            v,target=q
            if i==0:first=v
            correct=i!=0
            old=t.learning["reviews"][v.id+"|"+target]["due"]
            t.schedule_review(v,target,correct,self.today)
            if correct and v!=first:self.assertEqual(t.learning["reviews"][v.id+"|"+target]["due"],old)
            replay.answer(v,target,correct);recent.append((v.id,target))
        self.assertEqual(len(recent),13)
        self.assertEqual(len(set(recent)),12)
        self.assertEqual(replay.replayed,{(first.id,"fr_ja")})
        # Due questions precede early maintenance.
        t.schedule_review(words[0],"fr_ja",False,self.today)
        r=ErrorReplay(12,allow_early=True)
        self.assertEqual(r.choose(pairs,t.stats,t.learning,[],0,self.today),(words[0],"fr_ja"))

    def test_personal_vocabulary_includes_conjugation_history_but_not_catalogue(self):
        from adaptive import vocabulary_session_options
        t=self.trainer;v,w=self.words[:2]
        t.record(v,"te",True)
        t.record(w,"ja_fr",False)
        for direction in ("fr_ja","ja_fr"):
            pairs=t.vocabulary_session(direction,"personal",None)
            self.assertEqual({(x.id,k) for x,k in pairs},{(v.id,direction),(w.id,direction)})
            self.assertEqual(vocabulary_session_options(pairs,t.stats,t.learning)["short"],2)
        self.assertEqual(t.vocabulary_session("fr_ja","learned",None),[])
        t.learning["program"]={"preset":"all","levels":[],"forms":["ja_fr"]}
        self.assertEqual(t.vocabulary_session("fr_ja","personal",None),[])
        t.declare([v],["ja_fr"])
        self.assertEqual(t.vocabulary_session("ja_fr","personal",None),[(w,"ja_fr")])
