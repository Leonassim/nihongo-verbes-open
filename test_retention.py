import unittest
from datetime import datetime
from retention import last_discovery, resume_ids, retention

class RetentionTest(unittest.TestCase):
    def test_previous_and_short_resume(self):
        ids=['a','b','c','d','e','f','g']
        introduced={'a':'2026-12-12','b':'2026-12-12','c':'2026-12-20'}
        today='2026-12-20'
        self.assertEqual(last_discovery(introduced,ids,today),('2026-12-12',['a','b']))
        reviews={f'a|{t}':{'last':today,'interval':1,'due':'2026-12-21'} for t in ('ja_fr','fr_ja')}
        q=resume_ids(introduced,ids,ids,reviews,today)
        self.assertEqual(q[0],'b');self.assertNotIn('a',q);self.assertLessEqual(len(q),6)
    def test_spaced_and_error(self):
        def at(d):return datetime(2026,12,d,12).timestamp()*1000
        history=[dict(kind='answer',id=str(i),verb='a',form=t,at=at(d),ok=1,bad=0) for i,(t,d) in enumerate((('ja_fr',17),('ja_fr',17),('fr_ja',17),('fr_ja',17),('ja_fr',18),('fr_ja',18)))]
        stats={'a|ja_fr':{'ok':3},'a|fr_ja':{'ok':3}}
        def check(d,h=history):return retention(h,{'a':'2026-12-17'},['a','b'],stats,now=at(d)+1)['counts']
        self.assertEqual(check(17)['known'],1);self.assertEqual(check(18)['consolidated'],1)
        self.assertEqual(check(19,history+[dict(kind='answer',id='fail',verb='a',form='fr_ja',at=at(19),ok=0,bad=1)])['consolidated'],0)
