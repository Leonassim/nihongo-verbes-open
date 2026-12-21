import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from nihongo import Trainer, save_json, answer_matches, read_kanji, kanji_hint, kana_romaji, read_bank, ROOT, wrapped_label_lines
from adaptive import adaptive_question, study_gap


class LearningTests(unittest.TestCase):
    def test_kanji_hints_cover_current_vocabulary(self):
        dictionary=read_kanji()
        bank=read_bank(ROOT/"verbes.tsv")
        characters={character for verb in bank.values() for character in verb.japonais if "一"<=character<="龯"}
        import csv
        for name in ("discovery.tsv","sens.tsv","mnemos.tsv"):
            with (ROOT/name).open(encoding="utf-8",newline="") as source:
                characters.update(character for row in csv.DictReader(source,delimiter="\t") for value in row.values() for character in value if "\u3400"<=character<="\u9fff")
        self.assertEqual(characters-set(dictionary),set())
        for c in characters:
            info=dictionary[c]
            self.assertTrue(info["sens"],c)
            self.assertTrue(info["on"] or info["kun"],c)
            for field in ("on","kun"):
                if info[field]: self.assertRegex(kana_romaji(info[field]),r"^[a-z, ]+$",c)
        self.assertIn("Nom du radical",kanji_hint("亻",dictionary))
        self.assertEqual(kana_romaji("つづく、つづける"),"tsuzuku, tsuzukeru")
        self.assertIn("ベン",kanji_hint("勉",dictionary))
        self.assertIn("つよい",kanji_hint("強",dictionary))
        self.assertEqual(kana_romaji("キョウ、ゴウ"),"kyou, gou")
        self.assertEqual(kana_romaji("つよい、しいる"),"tsuyoi, shiiru")
        self.assertIsNone(kanji_hint("す",dictionary))

    def test_wrapped_hover_lines(self):
        self.assertEqual(wrapped_label_lines("日本語の勉強",3,len),["日本語","の勉強"])
        self.assertEqual(wrapped_label_lines("mot mot 日本語",7,len),["mot mot","日本語"])
        self.assertEqual(wrapped_label_lines("A\nB",20,len),["A","B"])

    def test_migration_and_daily_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "progression.json"
            old = {"version": 1, "custom": {}, "settings": {"length": "5"},
                   "stats": {"iku|te": {"ok": 8, "bad": 2, "streak": 4}}}
            save_json(path, old)
            trainer = Trainer(path)
            self.assertEqual(trainer.state["stats"], old["stats"])
            self.assertEqual(trainer.state["settings"], old["settings"])
            today = date.today()
            trainer.prioritize(trainer.verbs["kizuku"])
            self.assertEqual(trainer.discovery(today)[0].id, "kizuku")
            for verb in trainer.discovery(today):
                self.assertTrue(trainer.introduce(verb, today))
            self.assertEqual(Trainer(path).discovery(today), [])
            self.assertEqual(len(Trainer(path).discovered_today(today)), 3)
            self.assertEqual(Trainer(path).discovered_today(today)[0].id, "kizuku")
            self.assertEqual(Trainer(path).discovered_today(today + timedelta(days=1)), [])
            self.assertEqual(len(Trainer(path).discovery(today + timedelta(days=1))), 3)

    def test_spaced_recall_and_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer = Trainer(Path(directory) / "progression.json")
            verb = trainer.discovery()[0]
            trainer.introduce(verb)
            today = date.today()
            self.assertIn((verb, "fr_ja"), trainer.due_reviews(today))
            trainer.record(verb, "fr_ja", True)
            self.assertNotIn((verb, "fr_ja"), trainer.due_reviews(today))
            trainer.schedule_review(verb, "fr_ja", True, today)
            self.assertEqual(trainer.learning["reviews"][verb.id+"|fr_ja"]["interval"], 1)
            trainer.schedule_review(verb, "fr_ja", True, today + timedelta(days=1))
            self.assertEqual(trainer.learning["reviews"][verb.id+"|fr_ja"]["interval"], 2)
            trainer.schedule_review(verb, "fr_ja", False, today + timedelta(days=3))
            self.assertIn((verb, "fr_ja"), trainer.due_reviews(today + timedelta(days=3)))
            self.assertEqual(trainer.learning_metrics()["Rappel actif"], (1, 0))
            self.assertEqual(trainer.learning_metrics()["Compréhension"], (0, 0))

    def test_vocabulary_review_directions_and_scopes(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            today=date.today()
            first,second=trainer.discovery(today)[:2]
            for verb in (first,second):
                trainer.introduce(verb,today)
            trainer.record(first,"fr_ja",True)
            trainer.record(second,"fr_ja",False)
            trainer.record(second,"te",True)
            self.assertEqual(trainer.vocabulary_reviews("fr_ja","due",None,today),[(second,"fr_ja")])
            self.assertEqual(trainer.vocabulary_reviews("fr_ja","seen",1,today),[(second,"fr_ja")])
            self.assertEqual(set((v.id,t) for v,t in trainer.vocabulary_reviews("ja_fr","due",None,today)),
                             {(first.id,"ja_fr"),(second.id,"ja_fr")})
            self.assertEqual(len(trainer.vocabulary_reviews("fr_ja","all",None,today)),2)
            with self.assertRaises(ValueError):
                trainer.vocabulary_reviews("te")
            trainer.record(first,"ja_fr",True)
            self.assertEqual(trainer.learning_metrics()["Compréhension"],(1,0))
            self.assertEqual(trainer.learning_metrics()["Rappel actif"],(1,1))
            self.assertEqual(trainer.learning_metrics()["Conjugaison"],(1,0))
            self.assertEqual(trainer.vocabulary_reviews("ja_fr","due",None,today),[(second,"ja_fr")])

    def test_conjugation_attempt_is_not_vocabulary_knowledge(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            today=date.today()
            wrong,conjugated,discovered,confirmed,failed_vocab=(
                trainer.verbs[key] for key in ("iku","kuru","kizuku","yomu","matsu"))
            trainer.record(wrong,"te",False)
            trainer.record(conjugated,"te",True)
            trainer.record(failed_vocab,"fr_ja",False)
            trainer.learning["limit"]=4
            trainer.prioritize(discovered)
            self.assertTrue(trainer.introduce(discovered,today))
            trainer.record(confirmed,"ja_fr",True)
            self.assertEqual(trainer.vocabulary_reviews("fr_ja",limit=None,today=today),
                             [(confirmed,"fr_ja")])
            learned={v.id for v,t in trainer.vocabulary_reviews("ja_fr","learned",None,today)}
            self.assertEqual(learned,{discovered.id,confirmed.id})
            due={v.id for v,t in trainer.due_reviews(today)}
            self.assertEqual(due,learned)
            for verb in (wrong,conjugated,failed_vocab):
                self.assertFalse(trainer.vocabulary_learned(verb))
                trainer.prioritize(verb)
                self.assertIn(verb,trainer.discovery(today))
            self.assertTrue(trainer.seen(wrong)) # Optimized mode retains historical information.
            trainer.record(confirmed,"ja_fr",False)
            self.assertTrue(trainer.vocabulary_confirmed(confirmed))
            saved=Trainer(trainer.path)
            self.assertEqual(saved.vocabulary_reviews("fr_ja",limit=None,today=today),
                             [(confirmed,"fr_ja")])

    def test_french_capitalization_and_measured_table_widths(self):
        from nihongo import french_title, measured_column_widths
        self.assertEqual(french_title("écouter de la musique"),"Écouter de la musique")
        self.assertEqual(french_title("se lever"),"Se lever")
        self.assertEqual(french_title(""),"")
        verb=read_bank(ROOT/"verbes.tsv")["iku"]
        self.assertTrue(answer_matches(french_title(verb.francais),verb,"ja_fr"))
        headers=("Mot","日本語","Sens")
        rows=[("Iku","行く","Aller"),("Benkyou suru","勉強する","Étudier la robotique")]
        measure=lambda text:sum(14 if ord(c)>127 else 7 for c in text)
        widths=measured_column_widths(headers,iter(rows),measure,measure)
        for i,heading in enumerate(headers):
            self.assertGreaterEqual(widths[i],measure(heading+"  ▼")+24)
            self.assertEqual(widths[i],max(measure(heading+"  ▼"),*(measure(row[i]) for row in rows))+24)
        self.assertGreater(widths[2],widths[0])
        self.assertEqual(measured_column_widths(headers,[],measure,measure),
                         [measure(h+"  ▼")+24 for h in headers])

    def test_sort_headers_toggle_and_reset_direction(self):
        from nihongo import sortable_headers
        from unittest.mock import Mock
        tree,refresh=Mock(),Mock()
        state=sortable_headers(tree,("word","score"),("Mot","Score"),"word",refresh)
        self.assertEqual(state,["word",False])
        commands={c.args[0]:c.kwargs["command"] for c in tree.heading.call_args_list}
        commands["score"]()
        self.assertEqual(state,["score",False])
        commands["score"]()
        self.assertEqual(state,["score",True])
        commands["word"]()
        self.assertEqual(state,["word",False])
        self.assertEqual(refresh.call_count,3)

    def test_combined_vocabulary_and_display_metrics(self):
        from nihongo import completion_bar, roman_title, ui_form, ui_rule, rule
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            for verb in trainer.discovery():
                trainer.introduce(verb)
            series=trainer.vocabulary_session("both","learned",4)
            self.assertEqual([target for _,target in series],["fr_ja","ja_fr","fr_ja","ja_fr"])
            self.assertEqual(len(set((v.id,t) for v,t in series)),4)
            v=trainer.verbs["iku"]
            self.assertEqual(ui_form(v,"dict","Romaji"),"Iku")
            self.assertTrue(answer_matches("Iku",v,"fr_ja"))
            self.assertIn("Iku → Itte",ui_rule(rule(v,"te"),v))
            self.assertEqual(roman_title("benkyou suru"),"Benkyou suru")
            self.assertEqual(trainer.completion(v,("fr_ja","ja_fr")),(0,2))
            for _ in range(3): trainer.record(v,"fr_ja",True)
            self.assertEqual(trainer.completion(v,("fr_ja","ja_fr")),(1,2))
            self.assertTrue(completion_bar(1,2).endswith("1/2"))
            self.assertEqual(trainer.vocabulary_session("both","confirmed",None),
                             [(v,"fr_ja"),(v,"ja_fr")])

    def test_manual_conjugation_correction_and_spaces(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            verb=trainer.verbs["benkyou"]
            for answer in ("benkyou suru","benkyousuru","benkyou  suru","benkyō suru"):
                self.assertTrue(answer_matches(answer,verb,"fr_ja","Romaji"))
            trainer.record(verb,"te",True)
            before=trainer.learning["reviews"][verb.id+"|te"].copy()
            trainer.record(verb,"te",False)
            self.assertTrue(trainer.accept_last_synonym(verb,"te",1))
            self.assertFalse(trainer.accept_last_synonym(verb,"te",1))
            self.assertEqual(trainer.stats(verb,"te"),{"ok":2,"bad":0,"streak":2})
            self.assertEqual(trainer.learning["reviews"][verb.id+"|te"],before)
    def test_learning_sync_migrates_and_merges_offline_discoveries(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            today=date.today()
            verb=trainer.discovery(today)[0]
            trainer.introduce(verb,today)
            pending=trainer.cloud_payload()["learning"]
            record=next(row for row in pending if row["key"]=="introduced|"+verb.id)
            other=next(v for v in trainer.verbs.values() if v!=verb)
            trainer.apply_cloud({"stats":{},"learning":[record,{"key":"introduced|"+other.id,"value":today.isoformat(),"changed":99}]},[],[],False,0)
            self.assertEqual({v.id for v in trainer.discovered_today(today)},{verb.id,other.id})
            self.assertNotIn(record,trainer.cloud_payload()["learning"])
    def test_adaptive_mode_promotes_recent_verbs_and_overdue_reviews(self):
        with tempfile.TemporaryDirectory() as directory:
            trainer=Trainer(Path(directory)/"progression.json")
            new=trainer.verbs["kizuku"]
            old=trainer.verbs["iku"]
            today=date.today()
            trainer.learning["introduced"][new.id]=today.isoformat()
            trainer.learning["reviews"][old.id+"|fr_ja"]={"interval":1,"due":(today-timedelta(days=3)).isoformat(),"last":(today-timedelta(days=4)).isoformat()}
            pairs=[(verb,target) for verb in (old,new) for target in ("fr_ja","ja_fr","te")]
            self.assertEqual(study_gap(trainer.learning,today),4)
            self.assertEqual(adaptive_question(pairs,trainer.stats,trainer.learning,[],0,0,today),(new,"fr_ja"))
            self.assertEqual(adaptive_question(pairs,trainer.stats,trainer.learning,[],0,4,today),(old,"fr_ja"))
            trainer.record(old,"fr_ja",True)
            self.assertEqual(study_gap(trainer.learning,today),0)
            self.assertEqual(trainer.choose_optimized()[0],new)


if __name__ == "__main__":
    unittest.main()
