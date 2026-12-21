import tempfile
import unittest
from pathlib import Path
from dataclasses import asdict
import cloud_sync
from nihongo import Trainer, Verb

class CloudTests(unittest.TestCase):
    def test_import_and_answer(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"progression.json"
            trainer=Trainer(p)
            v=trainer.verbs["tsukau"]
            trainer.record(v,"te",False)
            trainer.record(v,"te",True)
            snapshot={"stats":{},"custom":[],"verbs":[],"settings":None,"changed":0}
            trainer.enable_cloud("owner/private:github_pat_test",snapshot)
            events=trainer.cloud_payload()["events"]
            self.assertEqual(len(events),2)
            self.assertTrue(all(e["kind"]=="answer" and e["at"]>0 for e in events))
            self.assertEqual(trainer.stats(v,"te"),{"ok":1,"bad":1,"streak":1})
            trainer.record(v,"te",True)
            snapshot["stats"]=cloud_sync.overlay({},events)
            trainer.apply_cloud(snapshot,events,[],False,0)
            self.assertEqual(trainer.stats(v,"te"),{"ok":2,"bad":1,"streak":2})
            self.assertEqual(len(trainer.cloud_payload()["events"]),1)
            trainer2=Trainer(p)
            self.assertEqual(trainer2.stats(v,"te"),trainer.stats(v,"te"))
            self.assertEqual(trainer2.token,"owner/private:github_pat_test")
    def test_cloud_vocabulary_is_available_offline(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"progression.json"
            t=Trainer(p)
            extra=Verb("hagemasu","hagemasu","励ます","encourager",1,8,0)
            t.apply_cloud({"stats":{},"verbs":[asdict(extra)]},[],[],False,0)
            self.assertEqual(Trainer(p).verbs[extra.id],extra)

if __name__=="__main__": unittest.main()
