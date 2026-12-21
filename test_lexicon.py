import unittest
from nihongo import ROOT, read_bank
from lexicon import load, matching, common, detail
from import_jmdict import verb_pos

class LexiconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.rows = load()
    def test_full_dictionary(self):
        self.assertGreater(len(self.rows), 20000)
        self.assertEqual(len(self.rows), len({r[0] for r in self.rows}))
        self.assertEqual(self.manifest["entries"], len(self.rows))
        self.assertEqual(self.manifest["common"], sum(map(common, self.rows)))
        bank = read_bank(ROOT/"verbes.tsv")
        self.assertTrue(all(set(r[5]) <= set(bank) for r in self.rows))
        self.assertTrue(all(r[2] and r[3] and all(verb_pos(s[0]) for s in r[3]) for r in self.rows))
        self.assertTrue(all(not r[5] or r[0].isdigit() for r in self.rows))
    def test_filters_and_homophones(self):
        found = list(matching(self.rows,"akeru","all"))
        self.assertTrue(any("開ける" in r[1] and any(x[0]=="あける" for x in r[2]) for r in found))
        self.assertTrue(all(common(r) for r in matching(self.rows,"","common")))
        self.assertTrue(all(r[5] for r in matching(self.rows,"","ready")))
        self.assertTrue(any("akeru" in r[5] for r in matching(self.rows,"ouvrir","ready",{"akeru":"ouvrir"})))
        self.assertTrue(any("Limité à" in detail(r) for r in found))
    def test_pos(self):
        for name in ["Godan verb with 'ru' ending","Ichidan verb","noun or participle which takes the aux. verb suru","Kuru verb - special class","auxiliary verb"]:
            self.assertTrue(verb_pos([name]),name)
        self.assertFalse(verb_pos(["noun or verb acting prenominally","noun (common) (futsuumeishi)"]))
