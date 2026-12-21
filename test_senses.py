import unittest
from nihongo import ROOT, read_bank, SENSES, extra_senses, answer_matches, expected_answer, conjugate

class TestSenses(unittest.TestCase):
    def test_bank(self):
        verbs=read_bank(ROOT/"verbes.tsv")
        self.assertTrue(set(SENSES)<=set(verbs))
        for id in SENSES:
            self.assertIsNotNone(extra_senses(verbs[id]))
        t=verbs["tateru"]
        self.assertEqual(expected_answer(t,"ja_fr"),t.francais)
        self.assertTrue(answer_matches("dresser",t,"ja_fr"))
        self.assertTrue(answer_matches("faire du bruit",t,"ja_fr"))
        self.assertFalse(answer_matches("faire",t,"ja_fr"))
        self.assertFalse(answer_matches("se lever",t,"ja_fr"))
        self.assertTrue(answer_matches("se lever",verbs["tatsu"],"ja_fr"))
        self.assertEqual(conjugate(verbs["tatsu"])["te"],"tatte")
        self.assertEqual(conjugate(verbs["okiru"])["te"],"okite")
