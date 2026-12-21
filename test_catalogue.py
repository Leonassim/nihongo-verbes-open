import csv
import json
import re
import unittest
from pathlib import Path
from nihongo import ROOT, read_bank, allowed, conjugate, japanese_forms

def table(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))

def module(name):
    text = (ROOT / "docs" / name).read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(text.split("=", 1)[1].lstrip())[0]

class CatalogueTests(unittest.TestCase):
    def test_metadata_and_web_parity(self):
        bank = read_bank(ROOT / "verbes.tsv")
        metadata = table("discovery.tsv")
        self.assertEqual(len(metadata), len(bank))
        self.assertEqual({r["id"] for r in metadata}, set(bank))
        for row in metadata:
            self.assertIn(row["difficulte"], {"N5", "N4", "N3", "N2", "N1"})
            self.assertIn(row["frequence"], {"0", "1", "2", "3"})
            self.assertTrue(row["exemple"] and row["traduction"] and row["contexte"])
        expected = [dict(vars(v)) for v in bank.values()]
        self.assertEqual(module("catalogue.mjs"), expected)
        self.assertEqual(module("discovery-data.mjs"), {r["id"]: r for r in metadata})
        for tsv, js in [("mnemos.tsv", "mnemos.mjs"), ("sens.tsv", "senses.mjs")]:
            rows = table(tsv)
            self.assertEqual(len(rows), len({r["id"] for r in rows}))
            self.assertEqual(module(js), {r["id"]: {k:v for k,v in r.items() if k != "id"} for r in rows})
            for r in rows:
                self.assertEqual(r["japonais"], bank[r["id"]].japonais)

    def test_kanji_coverage(self):
        rows = table("kanji.tsv")
        bank = {r["kanji"]: r for r in rows}
        self.assertEqual(len(rows), len(bank))
        js = module("kanji-data.mjs")
        self.assertEqual(set(js), set(bank))
        for char, r in bank.items():
            self.assertTrue(r["sens"])
            self.assertTrue(r["on"] or r["kun"])
            self.assertEqual([js[char][i] for i in (0,1,3)], [r["sens"],r["on"],r["kun"]])
        for name in ("verbes.tsv","discovery.tsv","mnemos.tsv","sens.tsv"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertEqual(set(re.findall(r"[一-龯]", text)) - set(bank), set(), name)

    def test_new_verb_conjugations(self):
        bank = read_bank(ROOT / "verbes.tsv")
        for ident, expected in {"yobu": ("yonde","yobimasu"),"kaeru_change": ("kaete","kaemasu"),"kawaru": ("kawatte","kawarimasu"),"kanjiru": ("kanjite","kanjimasu"),"torikumu": ("torikunde","torikumimasu"),"todokooru": ("todokootte","todokoorimasu"),"yurusu": ("yurushite","yurushimasu"),"kooru": ("kootte","koorimasu")}.items():
            v=bank[ident]
            self.assertEqual((conjugate(v)["te"],conjugate(v)["masu"]),expected)
            for t in conjugate(v):
                if t!="group" and allowed(v,t):
                    self.assertTrue(japanese_forms(v,t))
