"""Rolling activity statistics. Undated legacy totals are not charted."""
from datetime import datetime, timedelta
from collections import Counter
import math

PERIODS={"24h":(1,6),"7j":(7,7),"30j":(30,10),"6m":(183,12),"1a":(365,12)}
DAY=86400000
CATEGORY_ORDER=("te_family","fr_ja","ja_fr")
TE_FAMILY={"te","ta","tari","tara"}

def merge_history(*sources):
    unique={}
    for source in sources:
        for e in source or []:
            if not isinstance(e,dict) or e.get("kind")!="answer" or not isinstance(e.get("id"),str) or not e["id"]:
                continue
            if not isinstance(e.get("at"),(int,float)) or not math.isfinite(e["at"]) or e["at"]<=0 or e.get("ok") not in (0,1) or e.get("bad") not in (0,1) or e["ok"]+e["bad"]!=1:
                continue
            if not isinstance(e.get("verb"),str) or not isinstance(e.get("form"),str): continue
            prev=unique.get(e["id"])
            if prev is None or e.get("rev",0)>=prev.get("rev",0): unique[e["id"]]=e
    return list(unique.values())

def summarize(history,introduced,period="24h",now=None):
    if now is None: now=datetime.now().timestamp()*1000
    days,count=PERIODS[period]; start=now-days*DAY; span=(now-start)/count
    bins=[{"start":start+i*span,"end":start+(i+1)*span,"ok":0,"bad":0} for i in range(count)]
    errors=Counter(); forms=Counter(); categories={k:{"ok":0,"bad":0} for k in CATEGORY_ORDER}; verbs=set(); ok=bad=vocab=0
    for e in merge_history(history):
        if not start<=e["at"]<=now: continue
        b=bins[min(count-1,int((e["at"]-start)/span))]
        b["ok"]+=e["ok"]; b["bad"]+=e["bad"]
        ok+=e["ok"]; bad+=e["bad"]; verbs.add(e["verb"])
        vocab+=int(e["form"] in ("fr_ja","ja_fr"))
        key="te_family" if e["form"] in TE_FAMILY else e["form"]
        if key in categories:
            categories[key]["ok"]+=e["ok"]; categories[key]["bad"]+=e["bad"]
        if e["bad"]: errors[e["verb"],e["form"]]+=e["bad"]; forms[e["form"]]+=e["bad"]
    today=datetime.fromtimestamp(now/1000).date(); first=today-timedelta(days=days-1)
    discovered=sum(first.isoformat()<=d<=today.isoformat() for d in introduced.values() if isinstance(d,str))
    return dict(start=start,now=now,bins=bins,ok=ok,bad=bad,total=ok+bad,distinct=len(verbs),discovered=discovered,
                vocab=vocab,conj=ok+bad-vocab,rate=int(100*ok/(ok+bad)+.5) if ok+bad else None,
                errors=[(v,f,n) for (v,f),n in sorted(errors.items(),key=lambda x:(-x[1],x[0][1],x[0][0]))],
                forms=sorted(forms.items(),key=lambda x:(-x[1],x[0])),
                categories=[dict(form=f,**categories[f],rate=int(100*categories[f]["ok"]/(categories[f]["ok"]+categories[f]["bad"])+.5) if categories[f]["ok"]+categories[f]["bad"] else None)
                            for f in CATEGORY_ORDER])

def migration_seed(stats,history):
    """Subtract dated suffix events from old totals before pairing, so they aren't counted twice."""
    from cloud_sync import migration_events
    remaining={k:dict(v) for k,v in stats.items()}
    dated=sorted(merge_history(history),key=lambda e:(e["at"],e["id"]))
    groups={}
    for e in dated: groups.setdefault(e["verb"]+"|"+e["form"],[]).append(e)
    # Only migrate events represented in current totals (e.g. reset verbs are not resurrected).
    valid=[]
    for key,events in groups.items():
        s=remaining.get(key)
        k=sum(e["ok"] for e in events); b=sum(e["bad"] for e in events)
        if not s or s["ok"]<k or s["bad"]<b: continue
        s["ok"]-=k;s["bad"]-=b
        s["streak"]=0 if b else max(0,min(s["ok"],s["streak"]-k))
        valid.extend(events)
    return migration_events(remaining)+sorted(valid,key=lambda e:(e["at"],e["id"]))
