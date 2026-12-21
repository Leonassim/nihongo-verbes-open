"""Vocabulary retention from dated practice, without changing stored progress."""
from datetime import date, datetime
from collections import defaultdict
from dashboard import merge_history

DIRECTIONS=("ja_fr","fr_ja")
DAY=86400000

def last_discovery(introduced, ids, today=None):
    today=today or date.today().isoformat()
    groups=[(i,d) for i,d in introduced.items() if i in ids and isinstance(d,str) and d<=today]
    last=max((d for _,d in groups if d<today),default=max((d for _,d in groups),default=None))
    return last,[i for i,d in groups if d==last]

def resume_ids(introduced, ids, learned, reviews, today=None, limit=6):
    today=today or date.today().isoformat()
    _,recent=last_discovery(introduced,ids,today)
    def done(i):
        return all(reviews.get(i+"|"+t,{}).get("last")==today and reviews.get(i+"|"+t,{}).get("interval",0)>0 for t in DIRECTIONS)
    recent=[i for i in recent if not done(i)]
    def due(i):
        return min(reviews.get(i+"|"+t,{}).get("due","") for t in DIRECTIONS)
    known=[i for i in learned if i in ids and i not in recent and not done(i) and due(i)<=today]
    return (sorted(recent,key=lambda i:(due(i),i))+sorted(known,key=lambda i:(due(i),i)))[:limit]

def retention(history,introduced, ids, stats, now=None, days=30):
    now=now if now is not None else datetime.now().timestamp()*1000
    ids=set(ids)
    events=sorted((e for e in merge_history(history) if e["verb"] in ids and e["form"] in DIRECTIONS and e["at"]<=now),key=lambda e:(e["at"],e["id"]))
    learned=set(i for i in ids if i in introduced or any(stats.get(i+"|"+t,{}).get("ok",0)>0 for t in DIRECTIONS))
    successes=defaultdict(set)
    points=[]; index=0
    def level(i):
        if all(len(successes[i,t])>=2 for t in DIRECTIONS):return "consolidated"
        if all(stats.get(i+"|"+t,{}).get("ok",0)>0 for t in DIRECTIONS):return "known"
        return "learning" if i in learned else "new"
    for step in range(7):
        at=now-days*DAY+days*DAY*step/6
        while index<len(events) and events[index]["at"]<=at:
            e=events[index]; index+=1
            key=e["verb"],e["form"]
            if e["bad"]:successes[key].clear()
            else:successes[key].add(datetime.fromtimestamp(e["at"]/1000).date().isoformat())
        points.append((at,sum(all(len(successes[i,t])>=2 for t in DIRECTIONS) for i in ids)))
    levels={i:level(i) for i in ids}
    return {"levels":levels,"counts":{k:sum(v==k for v in levels.values()) for k in ("new","learning","known","consolidated")},"points":points}
