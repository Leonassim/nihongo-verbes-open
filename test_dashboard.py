import unittest, tempfile
from pathlib import Path
from datetime import datetime
from dashboard import summarize, merge_history, migration_seed
from cloud_sync import overlay
from nihongo import Trainer
NOW=datetime(2026,12,18,12).timestamp()*1000
DAY=86400000
def answer(id,age,verb="iku",form="fr_ja",ok=1,rev=0):
    return dict(id=id,at=NOW-age*DAY,verb=verb,form=form,ok=ok,bad=1-ok,streak=ok,rev=rev,kind="answer")
class DashboardTests(unittest.TestCase):
    def test_periods_and_deduplication(self):
        a=answer("a",.2,ok=0);fixed=answer("a",.2,ok=1,rev=1);b=answer("b",2,"taberu","te",0)
        events=[a,fixed,b,answer("c",29),answer("d",180),answer("e",364),answer("outside",367),dict(a,id="import",kind="import",at=0)]
        days={"iku":"2026-12-18","taberu":"2026-12-17"}
        expected={"24h":1,"7j":2,"30j":3,"6m":4,"1a":5}
        for period,count in expected.items():
            d=summarize(events,days,period,NOW)
            self.assertEqual(d["total"],count)
            self.assertEqual(sum(b["ok"]+b["bad"] for b in d["bins"]),count)
        d=summarize(events,days,"7j",NOW)
        self.assertEqual((d["rate"],d["vocab"],d["conj"],d["discovered"]),(50,1,1,2))
        self.assertEqual(d["errors"],[("taberu","te",1)])
        self.assertEqual(d["categories"],[{"form":"te_family","ok":0,"bad":1,"rate":0},{"form":"fr_ja","ok":1,"bad":0,"rate":100},{"form":"ja_fr","ok":0,"bad":0,"rate":None}])
        self.assertTrue(all(c["rate"] is None for c in summarize([],{},"24h",NOW)["categories"]))
        self.assertEqual(summarize([],{},"24h",NOW)["rate"],None)
    def test_three_essential_categories_are_weighted_by_attempts(self):
        events=[answer("te",.1,form="te"),answer("ta",.1,form="ta",ok=0),answer("tari",.1,form="tari"),answer("tara",.1,form="tara"),answer("masu",.1,form="masu",ok=0)]
        d=summarize(events,{},"24h",NOW)
        self.assertEqual(d["categories"][0],{"form":"te_family","ok":3,"bad":1,"rate":75})
        self.assertEqual(len(d["categories"]),3)
        self.assertEqual(d["total"],5)
    def test_pairing_migrates_only_undated_remainder(self):
        stats={"iku|fr_ja":{"ok":5,"bad":2,"streak":2}}
        events=[answer("a",.2),answer("b",.1)]
        merged=migration_seed(stats,events)
        self.assertEqual(overlay({},merged),stats)
        self.assertEqual(sum(e["kind"]=="answer" for e in merged),2)
        self.assertEqual(sum(e["ok"] for e in merged if e["kind"]=="import"),3)
    def test_offline_and_sync_history(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"progression.json"
            t=Trainer(path);v=t.verbs["iku"]
            t.record(v,"fr_ja",False)
            self.assertTrue(t.accept_last_synonym(v,"fr_ja",0));self.assertEqual(len(t.history),1)
            self.assertEqual(t.history[0]["ok"],1)
            t=Trainer(path);self.assertEqual(len(t.history),1)
            t.enable_cloud("nv_"+"1"*64,{"stats":{},"history":[]})
            events=t.cloud_payload()["events"];self.assertEqual(len(t.history),1)
            t.apply_cloud({"stats":overlay({},events),"history":events},events,[],False,0)
            self.assertEqual(len(t.history),1);self.assertEqual(t.cloud_payload()["events"],[])
if __name__=="__main__": unittest.main()
