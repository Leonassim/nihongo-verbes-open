import tempfile
import unittest
from unittest.mock import patch
import base64
import json
from pathlib import Path
from nihongo import *

class Tests(unittest.TestCase):
    def setUp(self):
        self.bank=read_bank(ROOT/"verbes.tsv")
    def test_macos_light_appearance_tk_compatibility(self):
        from unittest.mock import Mock, call
        class TclError(Exception):
            pass
        for system, legacy in (("x11", False), ("aqua", False), ("aqua", True)):
            with self.subTest(system=system, legacy=legacy):
                window=Mock()
                window.tk.call.return_value=system
                window._w="."
                if legacy:
                    window.wm_attributes.side_effect=TclError()
                mac_light_window(window, TclError)
                if system=="x11":
                    window.wm_attributes.assert_not_called()
                    window.bind.assert_not_called()
                    continue
                window.wm_attributes.assert_called_once_with("-appearance","light")
                if legacy:
                    self.assertIn(call("::tk::unsupported::MacWindowStyle","appearance",".","aqua"),
                                  window.tk.call.call_args_list)
                event, handler=window.bind.call_args.args
                self.assertEqual(event,"<Map>")
                handler(Mock(widget=object()))
                self.assertEqual(window.wm_attributes.call_count,1)
                handler(Mock(widget=window))
                self.assertEqual(window.wm_attributes.call_count,2)

    def test_macos_native_appearance_noop_elsewhere(self):
        with patch("nihongo.sys.platform","linux"):
            self.assertFalse(mac_light_application())

    def test_search_conjugated_forms(self):
        cases={"taberu":["Tabemashita","食べた","たべなかった","タベマシタ","tabe mashita","食べられる","MANGER"],
               "iku":["行って","itta","ikanai"],"kuru":["来なかった","KIMASU","きて"],
               "aru":["arimasu","なかった"],"iru":["imasu","いました"],
               "suru":["shita","seyo","せよ"],"benkyou":["勉強しました","benkyou shimashita"]}
        for ident,queries in cases.items():
            for query in queries:
                with self.subTest(ident=ident,query=query):
                    self.assertTrue(verb_search_matches(self.bank[ident],query))
        self.assertEqual(verb_search_rank(self.bank["iru"],"imasu"),0)
        self.assertEqual(verb_search_rank(self.bank["aru"],"imasu"),2)
        self.assertFalse(verb_search_matches(self.bank["taberu"],"nomimashita"))
        self.assertTrue(verb_search_matches(self.bank["taberu"],""))

    def test_enter_binding_consumes_event(self):
        from unittest.mock import Mock
        widget, action=Mock(), Mock()
        bind_enter(widget,action)
        bindings=dict(call.args for call in widget.bind.call_args_list)
        self.assertEqual(set(bindings),{"<Return>","<KP_Enter>"})
        for handler in bindings.values():
            action.reset_mock()
            self.assertEqual(handler(None),"break")
            action.assert_called_once_with()

    def test_conjugations(self):
        examples={
          "tsukau":("tsukatte","tsukawanai","tsukaimasu","tsukatta","tsukaou","tsukawaseru","tsukae"),
          "tsukuru":("tsukutte","tsukuranai","tsukurimasu","tsukutta","tsukurou","tsukuraseru","tsukure"),
          "hataraku":("hataraite","hatarakanai","hatarakimasu","hataraita","hatarakou","hatarakaseru","hatarake"),
          "isogu":("isoide","isoganai","isogimasu","isoida","isogou","isogaseru","isoge"),
          "yomu":("yonde","yomanai","yomimasu","yonda","yomou","yomaseru","yome"),
          "asobu":("asonde","asobanai","asobimasu","asonda","asobou","asobaseru","asobe"),
          "shinu":("shinde","shinanai","shinimasu","shinda","shinou","shinaseru","shine"),
          "matsu":("matte","matanai","machimasu","matta","matou","mataseru","mate"),
          "hiku":("hiite","hikanai","hikimasu","hiita","hikou","hikaseru","hike"),
          "naosu":("naoshite","naosanai","naoshimasu","naoshita","naosou","naosaseru","naose"),
          "kaeru":("kaette","kaeranai","kaerimasu","kaetta","kaerou","kaeraseru","kaere"),
          "iku":("itte","ikanai","ikimasu","itta","ikou","ikaseru","ike"),
          "kuru":("kite","konai","kimasu","kita","koyou","kosaseru","koi"),
          "suru":("shite","shinai","shimasu","shita","shiyou","saseru","shiro"),
          "matomeru":("matomete","matomenai","matomemasu","matometa","matomeyou","matomesaseru","matomero"),
          "kowareru":("kowarete","kowarenai","kowaremasu","kowareta","kowareyou","kowaresaseru","kowarero"),
        }
        for key,vals in examples.items():
            f=conjugate(self.bank[key])
            self.assertEqual(tuple(f[k] for k in ("te","nai","masu","ta","vol","caus","imp")),vals,key)
        self.assertEqual(conjugate(self.bank["aru"])["nai"],"nai")
        self.assertEqual(conjugate(self.bank["aru"])["nakatta"],"nakatta")
        self.assertEqual(conjugate(self.bank["kenkyuu"])["masendeshita"],"kenkyuu shimasen deshita")
        self.assertEqual(conjugate(self.bank["kaeru"])["tara"],"kaettara")
        self.assertEqual(conjugate(self.bank["naosu"])["tari"],"naoshitari")
    def test_all_rules(self):
        for v in self.bank.values():
            for f in FORMS:
                if allowed(v,f):
                    self.assertTrue(rule(v,f))
                    self.assertTrue(answer_matches(conjugate(v)[f],v,f))
        self.assertTrue(answer_matches("kaerō",self.bank["kaeru"],"vol"))
        self.assertFalse(answer_matches("kaero",self.bank["kaeru"],"vol"))
        self.assertTrue(answer_matches("kenkyūshite",self.bank["kenkyuu"],"te"))
        self.assertTrue(answer_matches("groupe 1",self.bank["kaeru"],"group"))
        family=family_rule(self.bank["tsukau"],"te")
        for row in ("う・つ・る","む・ぶ・ぬ","く →","ぐ →","す →"):
            self.assertIn(row,family)
        for target in FORMS:
            text=family_rule(self.bank["tsukau"],target)
            self.assertTrue(len(text)>15,target)
    def test_japanese_writing_and_derived_rules(self):
        for verb in self.bank.values():
            for target, value in conjugate(verb).items():
                if target=="group": continue
                reading=hiragana(value)
                self.assertNotRegex(reading,r"[a-z]")
                self.assertTrue(answer_matches(reading,verb,target,"Japonais"),(verb.id,target))
                self.assertTrue(all(answer_matches(spelling,verb,target,"Japonais")
                                    for spelling in japanese_forms(verb,target)))
        kuru=self.bank["kuru"]
        self.assertEqual(display_form(kuru,"caus","Kanji / kana"),"来させる")
        self.assertEqual(display_form(kuru,"caus","Kanji + furigana"),"来させる（こさせる）")
        self.assertEqual(display_parts(kuru,"caus","Kanji + furigana"),("来させる","こさせる"))
        self.assertFalse(answer_matches("kosaseru",kuru,"caus","Japonais"))
        self.assertFalse(answer_matches("こさせる",kuru,"caus","Romaji"))
        self.assertTrue(answer_matches("kosaseru",kuru,"caus","Romaji"))
        self.assertTrue(answer_matches("godan",self.bank["kaeru"],"group"))
        self.assertIn("iku → itte / itta",family_rule(self.bank["iku"],"tara"))
        self.assertIn("kaku → kaite → kaita → kaitara",family_rule(self.bank["kaku"],"tara"))
        self.assertIn("Groupe 1".lower(),family_rule(self.bank["kaeru"],"ta").lower())
        self.assertIn("saseru / kosaseru",family_rule(kuru,"caus"))

    def test_group_and_targeted_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            trainer.learning["introduced"]={v.id:"2026-01-01" for v in trainer.verbs.values()}
            self.assertEqual(trainer.choose("Tous les verbes",["te"],"dict",groups=(2,))[0].groupe,2)
            self.assertIsNone(trainer.choose("Tous les verbes",["te"],"dict",groups=()))
            bank=targeted_verbs(trainer.verbs.values(),TARGETED[0])
            self.assertEqual({v.romaji for v in bank},{"suru","kuru"})
            for _ in range(20):
                verb,source,target=trainer.choose("Tous les verbes",targeted_forms(TARGETED[0]),"dict",bank=bank)
                self.assertIn(verb.romaji,("suru","kuru"))
            self.assertEqual(targeted_forms(TARGETED[2]),("te","ta","tara","tari"))
            self.assertNotIn("group",targeted_forms(TARGETED[0]))

    def test_persistence_and_update(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"progression.json"
            t=Trainer(p)
            v=t.verbs["tsukau"]
            t.record(v,"te",False)
            t.record(v,"te",True)
            new=Verb("kasu","kasu","貸す","prêter",1,8,1)
            t.upsert([new])
            t2=Trainer(p)
            self.assertEqual(t2.stats(v,"te"),{"ok":1,"bad":1,"streak":1})
            self.assertEqual(t2.verbs["kasu"],new)
            t2.upsert([Verb("tsukau","tsukau","使う","employer",1,2,1)])
            self.assertEqual(Trainer(p).stats(v,"te")["ok"],1)
            export=Path(d)/"all.tsv"
            write_bank(export,t2.verbs.values())
            self.assertEqual(read_bank(export),t2.verbs)
    def test_remote_cache_and_local_priority(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"progression.json"
            t=Trainer(p)
            original=t.verbs["tsukau"]
            t.record(original,"te",True)
            edited=Verb(original.id,original.romaji,original.japonais,"mon sens",1,2,1)
            t.upsert([edited])
            new=Verb("test_tsuzukeru","tsuzukeru","続ける","continuer",2,8,1)
            count, _ = t.apply_remote({original.id:original,new.id:new})
            self.assertEqual(count,1)
            t2=Trainer(p)
            self.assertEqual(t2.verbs["tsukau"],edited)
            self.assertEqual(t2.verbs[new.id],new)
            self.assertEqual(t2.stats(original,"te")["ok"],1)
            self.assertNotIn(new,t2.pool("Jamais révisés"))
            t2.learning["introduced"][new.id]="2026-01-01";t2.save()
            self.assertIn(edited,t2.pool("En apprentissage"))
            t2.apply_remote({original.id:original})
            self.assertIn(new,Trainer(p).pool("Nouveaux verbes"))
    def test_fetch_gh_and_reject_bad_data(self):
        self.assertEqual(fetch_remote(),self.bank)
        with self.assertRaises(ValueError): validate_remote(b"not a TSV")
        with self.assertRaises(ValueError): validate_remote(b"")
    def test_vocabulary_answers(self):
        v=self.bank["naosu"]
        self.assertTrue(answer_matches("reparer",v,"ja_fr"))
        self.assertTrue(answer_matches(" Corriger ! ",v,"ja_fr"))
        self.assertFalse(answer_matches("se casser",v,"ja_fr"))
        self.assertFalse(answer_matches("répare",v,"ja_fr"))
        self.assertTrue(answer_matches("naosu",v,"fr_ja"))
        self.assertTrue(answer_matches("直す",v,"fr_ja"))
        self.assertFalse(answer_matches("naoshimasu",v,"fr_ja"))
        self.assertTrue(answer_matches("prendre une photo",self.bank["toru"],"ja_fr"))
        self.assertTrue(answer_matches("prendre des notes",self.bank["toru"],"ja_fr"))
        self.assertFalse(answer_matches("photo",self.bank["toru"],"ja_fr"))
        self.assertEqual(expected_answer(v,"fr_ja"),"naosu")
        self.assertEqual(expected_answer(v,"ja_fr"),v.francais)
    def test_mixed_schedule_and_sources(self):
        slots=[scheduled_targets(i,20,["te","nai"]) for i in range(10)]
        self.assertEqual(slots[4],["fr_ja"])
        self.assertEqual(slots[9],["ja_fr"])
        self.assertEqual(sum(x[0] in VOCAB for x in slots),2)
        self.assertEqual(scheduled_targets(0,100,["te"]),["fr_ja"])
        self.assertEqual(scheduled_targets(1,100,["te"]),["ja_fr"])
        self.assertEqual(scheduled_targets(0,0,["te"]),["te"])
        self.assertEqual(scheduled_targets(0,20,[]),["fr_ja"])
        self.assertEqual(scheduled_targets(4,20,["te"],True),["ja_fr"])
        with tempfile.TemporaryDirectory() as d:
            t=Trainer(Path(d)/"p.json")
            t.learning["introduced"]={v.id:"2026-01-01" for v in t.verbs.values()}
            for target,expected_source in [("ja_fr","dict"),("fr_ja","fr")]:
                v,source,kind=t.choose("Mes essentiels",[target],"mix")
                self.assertEqual((source,kind),(expected_source,target))
                t.record(v,target,False)
                self.assertEqual(t.category(v),"En apprentissage")
                self.assertEqual(t.choose("Mes essentiels",[target],"mix",True)[0],v)
    def test_optimized_dictionary_hub_and_due_error(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trainer(Path(d)/"p.json")
            t.learning["introduced"]={v.id:"2026-01-01" for v in t.verbs.values()}
            v,source,target=t.choose_optimized()
            self.assertEqual((source,target),("fr","fr_ja"))
            t.step=0;t.recent=[]
            broken=t.verbs["naosu"]
            t.retries=[(1,broken.id,"te")]
            v,source,target=t.choose_optimized()
            self.assertEqual((v.id,source,target),(broken.id,"dict","te"))
    def test_optimized_writing_switch_keeps_verb_and_target(self):
        verb=self.bank["kuru"]
        question=(verb,"fr","dict")
        self.assertEqual(optimized_prompt(question,"Romaji"),question)
        for script in ("Hiragana","Kanji / kana","Kanji + furigana"):
            self.assertEqual(optimized_prompt(question,script),(verb,"masu","dict"))
            self.assertEqual(optimized_prompt((verb,"fr","fr_ja"),script),(verb,"fr","fr_ja"))
            self.assertEqual(optimized_prompt((verb,"dict","te"),script),(verb,"dict","te"))
    def test_optimized_forms_unlock_progressively(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trainer(Path(d)/"p.json");t.learning["introduced"]={v.id:"2026-01-01" for v in t.verbs.values()};bank=t.pool("Mes essentiels");v=bank[0]
            self.assertEqual(t.optimized_targets(bank,v),["dict","te","ta","nai","masu","masen"])
            for candidate in bank:
                for target in ("dict","te","ta","nai","masu","masen"):
                    t.state["stats"][candidate.id+"|"+target]={"ok":1,"bad":0,"streak":1}
            middle=t.optimized_targets(bank,v)
            for target in ("mashita","nakatta","masendeshita","vol","tara","tari"):self.assertIn(target,middle)
            self.assertNotIn("caus",middle)
            for candidate in bank:
                for target in ("mashita","nakatta","tara"):
                    t.state["stats"][candidate.id+"|"+target]={"ok":1,"bad":0,"streak":1}
            self.assertIn("caus",t.optimized_targets(bank,v));self.assertIn("imp",t.optimized_targets(bank,v))
    def test_synonym_regrade(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.json"
            t=Trainer(p); v=self.bank["naosu"]
            t.record(v,"ja_fr",True)
            t.record(v,"ja_fr",False)
            self.assertTrue(t.accept_last_synonym(v,"ja_fr",1))
            self.assertFalse(t.accept_last_synonym(v,"ja_fr",1))
            self.assertEqual(Trainer(p).stats(v,"ja_fr"),{"ok":2,"bad":0,"streak":2})
            self.assertIsNone(t.choose("Mes essentiels",["ja_fr"],"mix",True))
            self.assertTrue(all(q[1:]!=(v.id,"ja_fr") for q in t.retries))
    def test_explicit_update(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/".git").mkdir()
            calls=[]
            def fake_git(args,**kw):
                cmd=args[3:]; calls.append(cmd)
                out=""
                if cmd==["rev-parse","--show-toplevel"]: out=str(root)
                if cmd==["remote","get-url","origin"]: out="git@github.com:example-owner/nihongo-verbes-open.git"
                if cmd==["symbolic-ref","--short","HEAD"]: out="main"
                if cmd==["rev-parse","HEAD"]: out="bbb" if any("pull" in c for c in calls) else "aaa"
                return subprocess.CompletedProcess(args,0,stdout=out,stderr="")
            with patch("nihongo.shutil.which",return_value="/usr/bin/git"),patch("nihongo.subprocess.run",side_effect=fake_git):
                self.assertTrue(update_app(root))
            pull=[c for c in calls if "pull" in c][0]
            self.assertIn("--ff-only",pull)
            calls.clear()
            def dirty(args,**kw):
                if args[3:]==["status","--porcelain","--untracked-files=no"]:
                    return subprocess.CompletedProcess(args,0,stdout=" M nihongo.py",stderr="")
                return fake_git(args,**kw)
            with patch("nihongo.shutil.which",return_value="/usr/bin/git"),patch("nihongo.subprocess.run",side_effect=dirty):
                with self.assertRaises(RuntimeError): update_app(root)
            self.assertFalse(any("pull" in c for c in calls))
    def test_drill_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trainer(Path(d)/"p.json")
            t.learning["introduced"]={v.id:"2026-01-01" for v in t.verbs.values()}
            for source in ("dict","masu","mix","all","fr"):
                for target in ("dict","masu","te"):
                    v,s,f=t.choose("Mes essentiels",[target],source)
                    self.assertNotEqual(s,f)
                    self.assertEqual(f,target)
            v=t.verbs["tsukau"]
            t.record(v,"te",False)
            self.assertEqual(t.choose("Mes essentiels",["te"],"mix",True)[0].id,"tsukau")
            for _ in range(3):t.record(v,"te",True)
            self.assertIsNone(t.choose("Mes essentiels",["te"],"mix",True))

if __name__=="__main__": unittest.main(verbosity=2)


