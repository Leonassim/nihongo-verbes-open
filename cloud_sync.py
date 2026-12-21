"""Paired-device transport. No GitHub or ChatGPT credentials are stored here."""
from __future__ import annotations
import hashlib, json, re, time, urllib.request, urllib.error, uuid
from pathlib import Path
def now_ms(): return time.time_ns()//1_000_000
def read_token(path):
    try:
        from git_progress import parse
        value=json.loads(path.read_text(encoding="utf-8"))["token"]
        parse(value)
        return value
    except (OSError,ValueError,KeyError,TypeError): return ""
def request(token,path,body=None):
    from git_progress import sync
    if path!="/api/sync": raise ValueError("Synchronisation du catalogue non prise en charge.")
    return sync(token,body)
def migration_events(stats):
    ordered=[]
    for key,s in sorted(stats.items()):
        if "|" not in key: continue
        ok,bad,streak=(s.get(k,0) for k in ("ok","bad","streak"))
        if all(isinstance(n,int) and 0<=n<=100000 for n in (ok,bad,streak)) and streak<=ok and ok+bad:
            ordered.append([key,ok,bad,streak])
    digest=hashlib.sha256(json.dumps(ordered,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    return [dict(id=f"import_{digest}_{i}",verb=k.split("|")[0],form=k.split("|")[1],ok=ok,bad=bad,streak=streak,rev=0,at=0,kind="import") for i,(k,ok,bad,streak) in enumerate(ordered)]
def event(verb,form,correct):
    return dict(id=str(uuid.uuid4()),verb=verb,form=form,ok=int(correct),bad=int(not correct),streak=int(correct),rev=0,at=now_ms(),kind="answer")
def overlay(base,events):
    result={k:dict(v) for k,v in base.items()}
    for e in events:
        key=e["verb"]+"|"+e["form"];s=result.setdefault(key,{"ok":0,"bad":0,"streak":0})
        s["ok"]+=e["ok"];s["bad"]+=e["bad"]
        s["streak"]=(e["streak"] if e["bad"] else s["streak"]+e["streak"]) if e["kind"]=="import" else s["streak"]+1 if e["ok"] else 0
    return result
