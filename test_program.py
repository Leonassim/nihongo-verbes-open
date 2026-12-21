import tempfile
import unittest
from pathlib import Path
from nihongo import Trainer, conjugate, allowed, japanese_forms
import learning_sync
import program

class ProgramTests(unittest.TestCase):
    def test_web_entrypoints_match(self):
        docs=Path(__file__).parent/"docs"
        self.assertEqual((docs/"index.html").read_bytes(),(docs/"study.html").read_bytes())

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
            targets={trainer.choose_optimized()[2] for _ in range(2)}
            self.assertEqual(targets,set(program.VOCAB))
            self.assertIsNone(trainer.choose_optimized())
            trainer.declare([v],program.VOCAB)
            self.assertIsNone(trainer.choose_optimized())
            self.assertEqual(before,trainer.state["stats"])
            trainer.declare([v],["te"],False)
            # Reactivating a skill preserves its existing future schedule.
            self.assertIsNone(trainer.choose_optimized())
            from datetime import date
            trainer.learning["reviews"][v.id+"|te"]["due"]=date.today().isoformat()
            self.assertEqual(trainer.choose_optimized()[2],"te")
            self.assertNotIn(v,trainer.discovery())
            trainer.save()
            later=Trainer(trainer.path)
            self.assertTrue(later.enabled(v,"te"));self.assertFalse(later.enabled(v,"fr_ja"))

    def test_catalogue_addition_is_synced_without_fake_discovery(self):
        with tempfile.TemporaryDirectory() as temp:
            trainer=Trainer(Path(temp)/"progress.json")
            trainer.learning["program"]={"preset":"jlpt","levels":["N5"],"forms":["te","fr_ja","ja_fr"]}
            before=trainer.discovery()
            self.assertNotIn(trainer.verbs["hiraku"],trainer.program_verbs())
            self.assertEqual(trainer.add_catalogue(["hiraku","sasou","hiraku","unknown"]),2)
            self.assertEqual(trainer.add_catalogue(["hiraku"]),0)
            self.assertEqual(trainer.discovery(),before)
            self.assertEqual(trainer.discovered_today(),[])
            self.assertEqual(trainer.state["stats"],{})
            self.assertEqual({v.id for v in trainer.personal_verbs()},{"hiraku","sasou"})
            self.assertTrue(set(trainer.personal_verbs()).issubset(trainer.program_verbs()))
            self.assertEqual({v.id for v,t in trainer.vocabulary_reviews("fr_ja","due")},{"hiraku","sasou"})
            self.assertEqual(trainer.vocabulary_reviews("fr_ja","confirmed"),[])
            other=Trainer(Path(temp)/"other.json")
            learning_sync.merge(other.learning,other.learning_records,learning_sync.pending(trainer.learning_records))
            self.assertEqual({v.id for v in other.personal_verbs()},{"hiraku","sasou"})
            self.assertEqual({v.id for v,t in other.due_reviews()},{"hiraku","sasou"})
            self.assertEqual(other.learning["introduced"],{})
            self.assertEqual(Trainer(trainer.path).learning["added"],{"hiraku":True,"sasou":True})

    def test_bulk_mastery_adds_selected_words_and_preserves_history(self):
        with tempfile.TemporaryDirectory() as temp:
            trainer=Trainer(Path(temp)/"progress.json")
            trainer.learning["program"]={"preset":"jlpt","levels":["N5"],"forms":["te","masu","nai","fr_ja","ja_fr"]}
            trainer.record(trainer.verbs["iku"],"nai",True)
            before=dict(trainer.state["stats"]);history=list(trainer.history)
            ids=["hiraku","sasou","aru","hiraku","unknown"]
            self.assertEqual(trainer.bulk_mastery(ids,["te","masu","fr_ja","ja_fr","bogus"]), (3,12))
            self.assertEqual(trainer.bulk_mastery(ids,["te","masu"]), (3,0))
            self.assertEqual(trainer.discovered_today(),[])
            self.assertEqual(trainer.state["stats"],before);self.assertEqual(trainer.history,history)
            self.assertEqual(set(trainer.learning["added"]),{"hiraku","sasou","aru"})
            self.assertTrue({"hiraku","sasou","aru"}.issubset({v.id for v in trainer.program_verbs()}))
            for ident in ("hiraku","sasou","aru"):
                v=trainer.verbs[ident]
                self.assertFalse(trainer.enabled(v,"te"))
                self.assertTrue(trainer.enabled(v,"nai"))
                self.assertEqual(trainer.completion(v,["te","masu"],True),(2,2))
            self.assertEqual(trainer.bulk_mastery(ids,["pot"]), (2,2))
            self.assertNotIn("aru|pot",trainer.learning["mastery"])
            other=Trainer(Path(temp)/"other.json")
            learning_sync.merge(other.learning,other.learning_records,learning_sync.pending(trainer.learning_records))
            self.assertEqual(other.learning["mastery"],trainer.learning["mastery"])
            self.assertEqual(other.learning["added"],trainer.learning["added"])
            self.assertEqual(trainer.bulk_mastery(ids,["te"],False),(3,3))
            self.assertTrue(trainer.enabled(trainer.verbs["hiraku"],"te"))
            self.assertFalse(trainer.enabled(trainer.verbs["hiraku"],"masu"))
            self.assertTrue(trainer.learning["added"]["hiraku"])

    def test_mastery_editor_preserves_mixed_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            trainer=Trainer(Path(temp)/"progress.json")
            ids=["hiraku","sasou"]
            trainer.bulk_mastery(ids,["masu"],True)
            trainer.bulk_mastery(["hiraku"],["te"],True)
            states=trainer.mastery_states(ids)
            self.assertIsNone(states["te"])
            self.assertIs(states["masu"],True)
            self.assertIs(states["nai"],False)
            self.assertNotIn("pot",trainer.mastery_states(["aru"]))
            self.assertEqual(trainer.edit_mastery(ids,{"masu":False,"nai":True,"te":None}),(2,4))
            states=trainer.mastery_states(ids)
            self.assertIsNone(states["te"])
            self.assertIs(states["masu"],False)
            self.assertIs(states["nai"],True)
            self.assertIs(trainer.learning["mastery"]["hiraku|te"],True)
            self.assertNotIn("sasou|te",trainer.learning["mastery"])
            self.assertEqual(trainer.state["stats"],{})
            self.assertEqual(trainer.learning["introduced"],{})
            self.assertEqual(set(trainer.learning["added"]),set(ids))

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
