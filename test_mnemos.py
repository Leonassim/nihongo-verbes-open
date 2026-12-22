import unittest
from nihongo import ROOT,read_bank,MNEMOS,memory_tip,error_memory_tip,conjugate,Trainer,validate_mnemos,read_mnemos
from nihongo import recall_cue,recall_context,french_prompt
from guided import RecallCoach
from pathlib import Path
import tempfile

class TestMnemos(unittest.TestCase):
    def test_curated_hints(self):
        bank=read_bank(ROOT/"verbes.tsv")
        validate_mnemos(bank,MNEMOS)
        self.assertEqual(set(MNEMOS),set(bank))
        for id,row in MNEMOS.items():
            self.assertEqual(bank[id].japonais,row["japonais"])
            self.assertTrue(memory_tip(bank[id],curated_only=True))
            self.assertIn(row["kind"], {"Son-image","Repère","Rappel actif"})
            self.assertGreater(len(row["astuce"]), 40)
        self.assertIn("DOA O AKERU",memory_tip(bank["akeru"])[1])
        self.assertIn("DOA GA AKU",memory_tip(bank["aku"])[1])
        self.assertTrue(bank["iru"].essentiel and bank["aru"].essentiel)
        self.assertEqual(memory_tip(bank["wasureru"])[0],"Expression")
        v=bank["tateru"]
        self.assertIn("TATSU",memory_tip(v)[1])
        self.assertTrue(error_memory_tip(v,"ja_fr",False))
        self.assertTrue(error_memory_tip(v,"fr_ja",False))
        self.assertIsNone(error_memory_tip(v,"ja_fr",True))
        self.assertIsNone(error_memory_tip(v,"te",False))
        self.assertEqual(conjugate(bank["kureru"])["imp"],"kure")
        self.assertEqual(conjugate(bank["shiru"])["te"],"shitte")
    def test_future_verbs_require_a_valid_tip(self):
        bank=read_bank(ROOT/"verbes.tsv")
        from dataclasses import replace
        bank["future_verb"]=replace(bank["akeru"],id="future_verb",japonais="新しい")
        with self.assertRaisesRegex(ValueError,"future_verb : aide manquante"):
            validate_mnemos(bank,MNEMOS)
        hints=dict(MNEMOS,future_verb={**MNEMOS["akeru"],"japonais":"新しい"})
        with self.assertRaisesRegex(ValueError,"aide identique"):
            validate_mnemos(bank,hints)
        hints["future_verb"]={"japonais":"新しい","kind":"Rappel actif","astuce":"Un repère distinct à vérifier pour ce verbe de test uniquement."}
        with self.assertRaisesRegex(ValueError,"indice ou expression"):
            validate_mnemos(bank,hints)
        hints["future_verb"].update(indice="Tu vois AKERU dans la question.",amorce="Doa o",traduction="Ouvrir une porte")
        with self.assertRaisesRegex(ValueError,"réponse visible"):
            validate_mnemos(bank,hints)
        hints["future_verb"]["indice"]="Une porte secrète est devant toi."
        validate_mnemos(bank,hints)

    def test_clues_and_context(self):
        bank=read_bank(ROOT/"verbes.tsv")
        self.assertEqual(len(set(map(french_prompt,bank.values()))),len(bank))
        for v in bank.values():
            cue=recall_cue(v)
            coach=RecallCoach()
            self.assertEqual(coach.hint(v.romaji,cue),cue)
            self.assertFalse(coach.revealed)
            self.assertNotIn(v.romaji,coach.hint(v.romaji,cue))
            self.assertEqual(coach.hint(v.romaji,cue),v.romaji)
            self.assertTrue(coach.revealed)
            self.assertIn(cue,error_memory_tip(v,"fr_ja",False)[1])
            self.assertIn(MNEMOS[v.id]["amorce"]+" "+v.romaji,memory_tip(v)[1])
        for script,attr in (("Romaji","romaji"),("Kanji seuls","japonais")):
            self.assertEqual(len({(recall_context(v,script),getattr(v,attr)) for v in bank.values()}),len(bank))

    def test_duplicate_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"mnemos.tsv"
            p.write_text("id\tjaponais\tkind\tastuce\na\tあ\tRepère\tA\na\tあ\tRepère\tB\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"Astuce dupliquée"):
                read_mnemos(p)

    def test_daily_priority(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trainer(Path(d)/"progression.json")
            self.assertTrue(all(t.discovery_metadata[v.id]["frequence"]=="0" for v in t.discovery()))
            t.prioritize(t.verbs["sasou"])
            self.assertEqual(t.discovery()[0].id,"sasou")
