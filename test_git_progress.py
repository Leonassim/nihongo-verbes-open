import base64,json,unittest,subprocess,tempfile
from pathlib import Path
from git_progress import empty,merge,snapshot,sync,HTTPError
from cloud_sync import event
from nihongo import Trainer
class Fake:
    def __init__(self,private=True):self.private=private;self.doc=None;self.sha=0;self.conflict=None;self.writes=0
    def __call__(self,token,path,body=None):
        if "/contents/" not in path:return {"private":self.private}
        if body is None:
            if self.doc is None:raise HTTPError(404)
            return {"sha":str(self.sha),"content":base64.b64encode(json.dumps(self.doc).encode()).decode()}
        if self.conflict:
            self.doc=merge(self.doc or empty(),self.conflict);self.sha+=1;self.conflict=None;raise HTTPError(409)
        if body.get("sha")!=(str(self.sha) if self.doc is not None else None):raise HTTPError(409)
        self.doc=json.loads(base64.b64decode(body["content"]));self.sha+=1;self.writes+=1
class GitTests(unittest.TestCase):
    def test_offline_and_retry(self):
        api=Fake();cfg="user/private:github_pat_example"
        a=event("iku","te",False);b=event("miru","fr_ja",True);a["at"]=100;b["at"]=200
        api.conflict={"events":[b],"learning":[{"key":"introduced|miru","value":"2026-12-20","changed":200}]}
        p={"events":[a],"learning":[{"key":"introduced|iku","value":"2026-12-21","changed":100}]}
        first=sync(cfg,p,api);self.assertEqual(len(first["history"]),2)
        corrected=dict(a,rev=1,ok=1,bad=0,streak=1)
        result=sync(cfg,{"events":[corrected]},api)
        self.assertEqual(result["stats"]["iku|te"],{"ok":1,"bad":0,"streak":1})
        self.assertEqual(len(result["learning"]),2)
        writes=api.writes
        self.assertEqual(sync(cfg,p,api),result);self.assertEqual(api.writes,writes)
    def test_public_refused(self):
        api=Fake(False)
        with self.assertRaises(ValueError):sync("user/public:fake",{"events":[event("iku","te",True)]},api)
        self.assertEqual(api.writes,0)
    def test_deck_and_native_sync(self):
        api=Fake();cfg="user/private:fake"
        with tempfile.TemporaryDirectory() as d:
            a=Trainer(Path(d)/"a.json");b=Trainer(Path(d)/"b.json")
            self.assertEqual(a.personal_verbs(),[])
            v=a.discovery()[0];self.assertTrue(a.introduce(v));a.record(v,"fr_ja",True)
            a.enable_cloud(cfg,sync(cfg,transport=api))
            p=a.cloud_payload();result=sync(cfg,p,api);a.apply_cloud(result,p["events"],p["custom"],p["settings"] is not None,p["changed"])
            b.enable_cloud(cfg,sync(cfg,transport=api))
            self.assertEqual([x.id for x in b.personal_verbs()],[v.id])
            self.assertEqual(b.stats(v,"fr_ja")["ok"],1)
            self.assertEqual(a.cloud_payload()["events"],[])
    def test_cross_language(self):
        payloads=[{"events":[dict(event("iku","te",False),id="a",at=1)],"learning":[{"key":"introduced|iku","value":"2026-12-21","changed":1}]},{"events":[dict(event("iku","te",True),id="a",at=1,rev=1)],"learning":[{"key":"introduced|iku","value":"2026-12-20","changed":2}],"settings":{"length":"10"},"changed":3}]
        expected=empty()
        for p in payloads:expected=merge(expected,p)
        code='import {empty,merge,snapshot} from "./docs/git-progress.mjs";let d=empty();for(const p of JSON.parse(process.argv[1]))d=merge(d,p);console.log(JSON.stringify(snapshot(d)));'
        out=subprocess.check_output(["node","--input-type=module","-e",code,json.dumps(payloads)],cwd=Path(__file__).parent,text=True)
        self.assertEqual(json.loads(out),snapshot(expected))
if __name__=="__main__":unittest.main()
