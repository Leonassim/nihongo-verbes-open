import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cloud_sync import event
from git_progress import parse, sync, gh_api, merge, empty, snapshot
from onboard import build_migration, validate_result
from test_git_progress import Fake

class OnboardTests(unittest.TestCase):
    def test_gh_uses_existing_session(self):
        self.assertEqual(parse("gh:user/private"),("user/private",None))
        with patch("git_progress.subprocess.run", return_value=subprocess.CompletedProcess([],0,'{"private":true}',"")) as run:
            self.assertEqual(gh_api(None,"/repos/user/private"),{"private":True})
            args=run.call_args.args[0]
            self.assertEqual(args,["gh","api","--hostname","github.com","--method","GET","/repos/user/private"])
            self.assertNotIn("Authorization",str(args))
        with patch("git_progress.gh_api",side_effect=Fake()) as transport:
            self.assertEqual(sync("gh:user/private")["stats"],{})
            self.assertTrue(transport.called)

    def test_full_migration_and_empty_requirement(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/"progression.json"
            a=event("iku","te",True)
            b=event("iku","te",False)
            a["at"]=100;b["at"]=200
            state={"stats":{"iku|te":{"ok":3,"bad":1,"streak":0}},"history":[a,b],
                   "custom":{},"settings":{"length":"10"},
                   "learning":{"limit":3,"introduced":{"iku":"2026-12-21"},"priority":[],"reviews":{}},
                   "cloud":{"pending":[]}}
            old.write_text(json.dumps(state),encoding="utf-8")
            before=old.read_bytes()
            payload,stats,hist=build_migration(old)
            server=Fake()
            result=sync("gh:user/private",payload,server,require_empty=True)
            validate_result(result,payload,stats,hist)
            self.assertEqual(result["stats"],state["stats"])
            self.assertEqual(old.read_bytes(),before)
            self.assertEqual(len([x for x in result["history"] if x["kind"]=="answer"]),2)
            with self.assertRaises(ValueError):sync("gh:user/private",payload,server,require_empty=True)
            self.assertEqual(server.writes,1)

    def test_migration_refuses_inconsistent_backup(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/"progression.json"
            a=event("iku","te",True);a["at"]=100
            old.write_text(json.dumps({"stats":{"iku|te":{"ok":0,"bad":1,"streak":0}},"history":[a]}))
            with self.assertRaises(ValueError):build_migration(old)
            old.write_text(json.dumps({"stats":{},"cloud":{"pending":[a]}}))
            with self.assertRaises(ValueError):build_migration(old)

if __name__=="__main__":unittest.main()
