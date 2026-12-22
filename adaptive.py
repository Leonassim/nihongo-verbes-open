"""Shared policy for a session: spaced recall, new skills, and dated workload."""
from datetime import date, timedelta
from math import ceil
import random

RECENT_DAYS=7
NORMAL_PLAN=("recent","due","recent","due","weak","due","new","due","vocab","due")
RETURN_PLAN=("due","recent","due","due","weak","due","recent","due","vocab","due")
VOCABULARY=("fr_ja","ja_fr")
RECENT_TARGETS=(*VOCABULARY,"te","ta","nai","masu","masen","dict")
IMPORTANCE={"fr_ja":5,"ja_fr":4.8,"te":3.8,"masu":3.5,"nai":3.2,"ta":3.0,"masen":2.9,"dict":2.8}

def study_gap(learning,today=None):
    today=today or date.today()
    dates=[]
    for record in learning["reviews"].values():
        last=record.get("last")
        if last: dates.append(date.fromisoformat(last))
        elif record.get("due"): dates.append(date.fromisoformat(record["due"])-timedelta(days=record.get("interval",0)))
    return max(0,(today-max(dates)).days) if dates else 0

def pair_info(pair,stats,learning,today):
    v,t=pair
    x=stats(v,t)
    record=learning.get("reviews",{}).get(v.id+"|"+t,{})
    introduced=learning.get("introduced",{}).get(v.id)
    age=(today-date.fromisoformat(introduced)).days if introduced else None
    attempted=x["ok"]+x["bad"]>0
    days=(today-date.fromisoformat(record["due"])).days if record.get("due") else 0 if attempted else None
    # Old imported answers without dates are due once, not regarded as newly learnt.
    due=days is not None and days>=0
    new=days is None
    recent=age is not None and 0<=age<=RECENT_DAYS
    return dict(pair=pair,x=x,days=days,due=due,new=new,recent=recent,age=age,interval=record.get("interval",0),
                active=due or new)

def session_options(pairs,stats,learning,today=None):
    today=today or date.today()
    rows=[pair_info(p,stats,learning,today) for p in pairs]
    due=sum(r["due"] for r in rows)
    new=sum(r["new"] for r in rows)
    recent=sum(r["recent"] and r["active"] for r in rows)
    pending=due+new
    # The recommendation grows with due work, not the size of the dictionary.
    # First-pass questions only; ErrorReplay adds missed skills separately.
    return dict(due=due,new=new,recent=recent,pending=pending,
                short=min(pending,24,max(12,ceil(due*.12)+min(6,recent))),
                medium=min(pending,48,max(24,ceil(due*.35)+min(12,recent))),
                optimal=min(pending,90,max(40,due+min(12,new))))

def vocabulary_session_options(pairs,stats,learning,today=None,allow_early=True):
    plan=session_options(pairs,stats,learning,today)
    # Maintain a useful practice length even when the dated workload is small.
    # Strict "due" scope deliberately does not pull in future reviews.
    if allow_early:
        for key,minimum in (("short",12),("medium",24),("optimal",40)):
            plan[key]=min(len(pairs),max(plan[key],minimum))
    return plan


def adaptive_question(pairs,stats,learning,recent,step,gap,today=None,asked=None,rng=None,allow_early=False):
    today=today or date.today()
    previously=set(asked if asked is not None else recent)
    rows=[pair_info(p,stats,learning,today) for p in pairs if (p[0].id,p[1]) not in previously]
    active=[r for r in rows if r["active"]]
    if not active and allow_early and rows:
        # Early maintenance: favor the nearest recalls and weaker memories,
        # with variety among similarly ranked questions.
        fresh=[r for r in rows if r["pair"][0].id not in {key for key,_ in recent[-2:]}]
        def early_score(r):
            x=r["x"]
            return r["days"]/max(1,r["interval"])+min(8,x["bad"])/(1+x["streak"])
        choices=fresh or rows
        best=max(map(early_score,choices))
        return (rng or random).choice([r["pair"] for r in choices if early_score(r)>=best-1.5])
    rows=active
    if not rows:return None
    # Prefer spacing between different skills of the same verb, without excluding
    # the last remaining urgent items on small decks.
    last_ids={key for key,_ in recent[-2:]}
    due=[r for r in rows if r["due"]]
    old_due=[r for r in due if not r["recent"]]
    new=[r for r in rows if r["new"]]
    young=[r for r in rows if r["recent"] and r["pair"][1] in RECENT_TARGETS]
    weak=[r for r in due if r["x"]["bad"] and r["x"]["streak"]<3]
    vocab=[r for r in rows if r["pair"][1] in VOCABULARY]
    pattern=RETURN_PLAN if gap>=3 or len(old_due)>max(30,len(young)*3) else NORMAL_PLAN
    kind=pattern[step%len(pattern)]
    pools={"recent":young,"due":old_due or due,"weak":weak,"new":new,"vocab":vocab}
    choices=pools[kind] or due or young or new
    fresh=[r for r in choices if r["pair"][0].id not in last_ids]
    choices=fresh or choices
    # Vocabulary slots alternate recall and comprehension; do not withhold
    # an overdue skill just because its direction differs.
    preferred="fr_ja" if step%10 in (0,1,8) else "ja_fr" if step%10 in (2,6,9) else None
    if kind in ("recent","vocab") or not due:
        focus=[r for r in choices if r["pair"][1]==preferred]
        if focus:choices=focus
    def score(r):
        t=r["pair"][1];x=r["x"]
        difficulty=min(8,x["bad"])/(1+x["streak"])
        importance=IMPORTANCE.get(t,1)
        if r["due"]:
            # Both absolute lateness and lateness relative to the review interval.
            days=r["days"]
            return 20+min(365,days)*.4+min(30,days/max(1,r["interval"]))*2+difficulty+importance*.2
        return importance+2+(max(0,7-r["age"])*.15 if r["recent"] else 0)
    # Random ties keep sessions from being mechanically identical.
    best=max(map(score,choices))
    window=2.5 if all(r["pair"][1] in VOCABULARY for r in rows) else .15
    return (rng or random).choice([r["pair"] for r in choices if score(r)>=best-window])


class ErrorReplay:
    """A base workload plus one extra spaced recall per initially missed skill.

    The session is transient: only the real answers affect persistent scheduling.
    """
    def __init__(self, base, rng=None, allow_early=False):
        self.base=base
        self.first=set()
        self.pending={}
        self.replayed=set()
        self.rng=rng or random
        self.allow_early=allow_early

    @property
    def extra(self):
        return len(self.pending)+len(self.replayed)

    @property
    def goal(self):
        return self.base+self.extra

    def answer(self, v, target, correct):
        key=(v.id,target)
        if key in self.first:
            self.pending.pop(key,None)
            self.replayed.add(key)
        else:
            self.first.add(key)
            if not correct:
                self.pending[key]=len(self.first)+len(self.replayed)+self.rng.randint(3,6)

    def accept(self,v,target):
        # A corrected first answer no longer needs its extra recall.
        self.pending.pop((v.id,target),None)

    def choose(self,pairs,stats,learning,recent,gap,today=None):
        today=today or date.today()
        eligible={(v.id,t):(v,t) for v,t in pairs}
        for key in list(self.pending):
            if key not in eligible or not pair_info(eligible[key],stats,learning,today)["due"]:
                self.pending.pop(key)
        step=len(self.first)+len(self.replayed)
        ready=[key for key,at in self.pending.items() if at<=step+1]
        if ready:
            fresh=[key for key in ready if key[0] not in {v for v,_ in recent[-2:]}]
            return eligible[self.rng.choice(fresh or ready)]
        if len(self.first)<self.base:
            candidate=adaptive_question(pairs,stats,learning,recent,len(self.first),gap,today,asked=self.first,rng=self.rng,allow_early=self.allow_early)
            if candidate:return candidate
        # At the end (or a tiny deck), there are no more independent questions to
        # insert. Drain even late errors rather than losing their promised replay.
        if self.pending:
            earliest=min(self.pending.values())
            return eligible[self.rng.choice([k for k,at in self.pending.items() if at==earliest])]
        return None
