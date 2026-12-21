import tempfile
import unittest
from pathlib import Path
from nihongo import Trainer, conjugate, allowed, japanese_forms
import learning_sync
import program

class ProgramTests(unittest.TestCase):
    def test_presets_and_declarations_keep_history(self):
        with tempfile.TemporaryDirectory() as temp:
            trainer=Trainer(Path(temp)/"progress.json")
            suru=trainer.verbs["suru"];v=trainer.verbs["hataraku"]
            self.assertEqual(len(program.selected(trainer.verbs.values(),trainer.discovery_metadata,"beginner")),100)
            n5=program.selected(trainer.verbs.values(),trainer.discovery_metadata,"jlpt",["N5"])
            self.assertIn(suru,n5);self.assertIn(v,n5)
            trainer.record(v,"te",True);before=dict(trainer.state["stats"])
            trainer.learning["program"]={"preset":"jlpt","levels":["N5"],"forms":["te","fr_ja","ja_fr"]}
            trainer.declare([v],["te"])
            self.assertEqual(before,trainer.state["stats"])
            self.assertFalse(trainer.enabled(v,"te"))
            self.assertIsNone(trainer.choose("Tous les verbes",["te"],"dict"))
            for _ in range(10):
                q=trainer.choose_optimized()
                self.assertIn(q[2],program.VOCAB)
            trainer.declare([v],program.VOCAB)
            self.assertIsNone(trainer.choose_optimized())
            self.assertEqual(before,trainer.state["stats"])
            trainer.declare([v],["te"],False)
            self.assertEqual(trainer.choose_optimized()[2],"te")
            self.assertNotIn(v,trainer.discovery())
            trainer.save()
            later=Trainer(trainer.path)
            self.assertTrue(later.enabled(v,"te"));self.assertFalse(later.enabled(v,"fr_ja"))

    def test_records_merge_independently_and_reactivation(self):
        l={"limit":3,"priority":[],"introduced":{},"reviews":{},"mastery":{"a|te":True},"program":{"preset":"all","forms":["te"],"levels":[]}}
        records={};learning_sync.capture(l,records,10)
        other={"limit":3,"priority":[],"introduced":{},"reviews":{}}
        other_records={};learning_sync.merge(other,other_records,learning_sync.pending(records))
        self.assertEqual(other["program"],l["program"])
        self.assertEqual(other["mastery"],l["mastery"])
        other["mastery"]["a|te"]=False;other["mastery"]["b|te"]=True
        learning_sync.capture(other,other_records,20)
        learning_sync.merge(l,records,learning_sync.pending(other_records))
        self.assertEqual(l["mastery"],{"a|te":False,"b|te":True})
    def test_new_forms(self):
        with tempfile.TemporaryDirectory() as temp:
            t=Trainer(Path(temp)/"progress.json")
            for id,answers in {
                "iku":("ikeru","ikareru","ikasaserareru","ikeba"),
                "taberu":("taberareru","taberareru","tabesaserareru","tabereba"),
                "suru":("dekiru","sareru","saserareru","sureba"),
                "kuru":("korareru","korareru","kosaserareru","kureba"),
                "kau":("kaeru","kawareru","kawaserareru","kaeba")
            }.items():
                # Godan causative: ikaseru → ikaserareru, not ikasaseru.
                answers=tuple("ikaserareru" if x=="ikasaserareru" else x for x in answers)
                v=t.verbs[id];self.assertEqual(tuple(conjugate(v)[k] for k in ("pot","pass","causpass","ba")),answers)
            self.assertIn("来られる",japanese_forms(t.verbs["kuru"],"pot"))
