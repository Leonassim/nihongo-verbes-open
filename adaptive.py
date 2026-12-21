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
    # Actual retries count as questions and the series may end early.
    return dict(due=due,new=new,recent=recent,pending=pending,
                short=min(pending,24,max(12,ceil(due*.12)+min(6,recent))),
                medium=min(pending,48,max(24,ceil(due*.35)+min(12,recent))),
                optimal=min(pending,90,max(40,due+min(12,new))))

def adaptive_question(pairs,stats,learning,recent,step,gap,today=None,asked=None):
    today=today or date.today()
    previously=set(asked if asked is not None else recent)
    rows=[pair_info(p,stats,learning,today) for p in pairs if (p[0].id,p[1]) not in previously]
    rows=[r for r in rows if r["active"]]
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
    return random.choice([r["pair"] for r in choices if score(r)>=best-.15])
