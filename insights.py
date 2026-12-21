"""Actionable indicators, independent of UI and stored answer counts."""
from program import VOCAB, known

def known_vocabulary(v, stats, mastery):
    return all(mastery.get(v.id+"|"+t,False) or stats.get(v.id+"|"+t,{}).get("ok",0)>0 for t in VOCAB)

def bank_insights(verbs, personal, forms, stats, learning, allowed):
    mastery=learning.get("mastery",{})
    introduced=learning.get("introduced",{})
    remaining=sum(not (v.id in introduced or learning.get("added",{}).get(v.id,False) or known(learning,v) or any(stats.get(v.id+"|"+t,{}).get("ok",0)>0 for t in VOCAB)) for v in verbs)
    scope={v.id for v in verbs}
    done=total=0; weaknesses={}
    for v in personal:
        if v.id not in scope:continue
        for t in forms:
            if not allowed(v,t):continue
            key=v.id+"|"+t; x=stats.get(key,{})
            mastered=mastery.get(key,False) or x.get("streak",0)>=3
            if known_vocabulary(v,stats,mastery):
                total+=1;done+=int(bool(mastered))
            if mastered:continue
            row=weaknesses.setdefault((t,v.groupe),[0,0])
            row[0]+=x.get("bad",0);row[1]+=x.get("ok",0)+x.get("bad",0)
    candidates=[(t,g,b,n) for (t,g),(b,n) in weaknesses.items() if b and n]
    reliable=[r for r in candidates if r[3]>=3]
    weak=max(reliable or candidates,key=lambda r:(r[2]/r[3],r[2],r[3],r[0],-r[1]),default=None)
    return {"remaining":remaining,"done":done,"total":total,"weak":weak,"percent":int(100*done/total+0.5) if total else None}

def level_coverage(verbs, metadata, level, stats, mastery):
    words=[v for v in verbs if metadata.get(v.id,{}).get("difficulte")==level]
    n=sum(known_vocabulary(v,stats,mastery) for v in words)
    return {"known":n,"total":len(words),"percent":int(100*n/len(words)+0.5) if words else None}

def forecast(points,total,has_history):
    """Net change over the previous 30 days, clamped to the catalogue."""
    if not has_history or len(points)<2:return None
    current=points[-1][1];previous=points[0][1]
    return max(0,min(total,2*current-previous))
