from datetime import date, timedelta
import random


RECENT_DAYS=7
NORMAL_PLAN=("recent","due","recent","mixed","due","recent","mixed","due","recent","mixed")
RETURN_PLAN=("due","recent","due","mixed","due","recent","due","recent","due","due")
VOCABULARY=("fr_ja","ja_fr")
RECENT_TARGETS=(*VOCABULARY,"te","ta","nai","masu","masen")


def study_gap(learning,today=None):
    today=today or date.today()
    dates=[]
    for record in learning["reviews"].values():
        last=record.get("last")
        if last: dates.append(date.fromisoformat(last))
        elif record.get("due"): dates.append(date.fromisoformat(record["due"])-timedelta(days=record.get("interval",0)))
    return max(0,(today-max(dates)).days) if dates else 0


def adaptive_question(pairs,stats,learning,recent,step,gap,today=None):
    today=today or date.today()
    if not pairs: return None
    fresh=[pair for pair in pairs if (pair[0].id,pair[1]) not in recent[-4:] and pair[0].id not in [key for key,_ in recent[-2:]]]
    pool=fresh or [pair for pair in pairs if (pair[0].id,pair[1]) not in recent[-4:]] or pairs
    def age(verb):
        introduced=learning["introduced"].get(verb.id)
        return (today-date.fromisoformat(introduced)).days if introduced else None
    def review(pair):
        return learning["reviews"].get(pair[0].id+"|"+pair[1])
    def attempted(pair):
        counts=stats(*pair)
        return counts["ok"]+counts["bad"]>0
    def overdue(pair):
        entry=review(pair)
        return (today-date.fromisoformat(entry["due"])).days if entry else 0 if attempted(pair) else None
    due=[pair for pair in pool if overdue(pair) is not None and overdue(pair)>=0]
    learned=[pair for pair in pool if pair[1] in RECENT_TARGETS and age(pair[0]) is not None and 0<=age(pair[0])<=RECENT_DAYS]
    pattern=RETURN_PLAN if gap>=3 else NORMAL_PLAN
    kind=pattern[step%len(pattern)]
    choices=(learned if kind=="recent" else due if kind=="due" else pool) or due or learned or pool
    preferred=VOCABULARY[0] if step%5==0 else VOCABULARY[1] if step%5==2 else None
    focused=[pair for pair in choices if pair[1]==preferred] if preferred else [pair for pair in choices if pair[1] not in VOCABULARY]
    choices=focused or choices
    def score(pair):
        verb,target=pair
        counts=stats(verb,target)
        days=overdue(pair)
        recent_age=age(verb)
        urgency=0 if days is None else 5+min(20,days)*.65 if days>=0 else -min(6,-days)*.7
        weakness=min(6,counts["bad"])*.6/(1+counts["streak"])
        novelty=3 if not attempted(pair) else 0
        recent_bonus=max(0,6-recent_age*.75) if recent_age is not None and recent_age>=0 else 0
        importance={"dict":1.8,"fr_ja":1.6,"ja_fr":1.4,"te":1.6,"ta":1.4,"nai":1.3,"masu":1.15}.get(target,.8)
        return max(.1,2+importance+urgency+weakness+novelty+recent_bonus-counts["streak"]*.25)
    return random.choices(choices,weights=[score(pair)**2 for pair in choices],k=1)[0]
