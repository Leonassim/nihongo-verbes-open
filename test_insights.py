import unittest
from types import SimpleNamespace
from insights import bank_insights, level_coverage, forecast

class TestInsights(unittest.TestCase):
    def test_bank(self):
        a,b,c=[SimpleNamespace(id=k,groupe=g) for k,g in [('a',1),('b',2),('c',1)]]
        st={'a|te':{'ok':3,'streak':3},'a|ta':{'ok':1,'bad':3},
            'b|ta':{'bad':1},'c|te':{'bad':2}}
        learning={'mastery':{'a|fr_ja':True,'a|ja_fr':True},'introduced':{'b':'2026-12-01'}}
        r=bank_insights([a,b,c],[a,b],['te','ta'],st,learning,lambda v,t:True)
        self.assertEqual((r['remaining'],r['percent'],r['weak']),(1,50,('ta',1,3,4)))
        r=bank_insights([a,b,c],[a,b],['te','ta'],{}, {},lambda v,t:True)
        self.assertIsNone(r['percent']);self.assertIsNone(r['weak'])
        learning['mastery']['a|ta']=True
        self.assertEqual(bank_insights([a,b,c],[a,b],['te','ta'],st,learning,lambda v,t:True)['percent'],100)
    def test_coverage_and_forecast(self):
        vs=[SimpleNamespace(id=k) for k in ('a','b','c')]
        meta={'a':{'difficulte':'N5'},'b':{'difficulte':'N5'},'c':{'difficulte':'N4'}}
        st={'a|ja_fr':{'ok':1},'b|fr_ja':{'ok':1}}
        self.assertEqual(level_coverage(vs,meta,'N5',st,{'a|fr_ja':True}),{'known':1,'total':2,'percent':50})
        self.assertIsNone(level_coverage(vs,meta,'N1',st,{})['percent'])
        self.assertEqual(forecast([(0,2),(30,7)],10,True),10)
        self.assertIsNone(forecast([(0,2),(30,7)],10,False))
