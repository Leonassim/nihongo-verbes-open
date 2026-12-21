"""Independent private GitHub progress transport. No dependency on a server."""
import base64, json, re, time, urllib.request, urllib.error, subprocess, os
from pathlib import Path
from dashboard import merge_history
from cloud_sync import overlay

FILE="progress.json"
def parse(config):
    if config.startswith("gh:"):
        repo=config[3:]
        if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+",repo): raise ValueError("Dépôt GitHub invalide.")
        return repo,None
    repo,sep,token=config.partition(":")
    if not sep or not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+",repo) or not re.fullmatch(r"[A-Za-z0-9_]+",token):
        raise ValueError("Format attendu : propriétaire/dépôt:jeton GitHub")
    return repo,token
def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))
def empty():
    return dict(schema=1,events=[],learning=[],custom=[],settings=None,changed=0)
def merge(doc,payload):
    if doc.get("schema")!=1: raise ValueError("Version de progression incompatible.")
    def by(rows,key): return {v[key]:v for v in rows}
    events=by(doc["events"],"id")
    for e in payload.get("events",[]):
        old=events.get(e["id"])
        if not old or (e.get("rev",0),canonical(e))>(old.get("rev",0),canonical(old)): events[e["id"]]=e
    learning=by(doc["learning"],"key")
    for e in payload.get("learning",[]):
        old=learning.get(e["key"])
        if not old or (e["value"]<old["value"] if e["key"].startswith("introduced|") else (e["changed"],canonical(e["value"]))>(old["changed"],canonical(old["value"]))): learning[e["key"]]=e
    custom=by(doc["custom"],"id")
    for e in payload.get("custom",[]):
        old=custom.get(e["id"])
        if not old or canonical(e)>canonical(old): custom[e["id"]]=e
    settings,changed=doc["settings"],doc["changed"]
    if payload.get("settings") is not None and (payload.get("changed",0),canonical(payload["settings"]))>(changed,canonical(settings)):
        settings,changed=payload["settings"],payload["changed"]
    return dict(schema=1,events=sorted(events.values(),key=lambda e:(e["at"],e["id"])),learning=sorted(learning.values(),key=lambda e:e["key"]),custom=sorted(custom.values(),key=lambda e:e["id"]),settings=settings,changed=changed)
def snapshot(doc):
    return dict(stats=overlay({},doc["events"]),history=doc["events"],learning=doc["learning"],custom=doc["custom"],verbs=[],settings=doc["settings"],changed=doc["changed"])
class HTTPError(RuntimeError):
    def __init__(self,status):
        self.status=status
        super().__init__(f"GitHub : HTTP {status}. Vérifie le dépôt privé et les permissions.")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def api(token,path,body=None):
    req=urllib.request.Request("https://api.github.com"+path,data=None if body is None else canonical(body).encode(),headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","Content-Type":"application/json","User-Agent":"Nihongo-Open","X-GitHub-Api-Version":"2022-11-28"},method="GET" if body is None else "PUT")
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as r:return json.load(r)
    except urllib.error.HTTPError as e:raise HTTPError(e.code) from None
def gh_api(_token,path,body=None):
    """Use the existing GitHub CLI session; never export its credential."""
    args=["gh","api","--hostname","github.com","--method","GET" if body is None else "PUT",path]
    if body is not None: args+=["--input","-"]
    try:
        result=subprocess.run(args,input=None if body is None else canonical(body),text=True,
            capture_output=True,timeout=30,env={**os.environ,"GH_PROMPT_DISABLED":"1"})
    except (OSError,subprocess.TimeoutExpired):
        raise RuntimeError("GitHub CLI indisponible. Vérifie gh auth status et ta connexion.") from None
    if result.returncode:
        status=re.search(r"HTTP (\d{3})",result.stderr)
        if status: raise HTTPError(int(status.group(1)))
        raise RuntimeError("GitHub CLI : connexion impossible. Vérifie gh auth status.")
    return json.loads(result.stdout)
def sync(config,payload=None,transport=None,require_empty=False):
    repo,token=parse(config); root="/repos/"+repo
    if transport is None: transport=gh_api if token is None else api
    metadata=transport(token,root)
    if metadata.get("private") is not True: raise ValueError("Refus : le dépôt de progression doit être privé.")
    path=root+"/contents/"+FILE
    for attempt in range(5):
        try:
            remote=transport(token,path)
            doc=json.loads(base64.b64decode(remote["content"]).decode())
            sha=remote["sha"]
        except HTTPError as e:
            if e.status!=404:raise
            doc=empty();sha=None
        if require_empty and doc!=empty(): raise ValueError("Migration refusée : le dépôt contient déjà une progression.")
        merged=merge(doc,payload or {})
        if merged==doc:return snapshot(doc)
        body={"message":"Synchroniser la progression","content":base64.b64encode(canonical(merged).encode()).decode()}
        if sha:body["sha"]=sha
        try:
            transport(token,path,body)
            return snapshot(merged)
        except HTTPError as e:
            if e.status not in (409,422) or attempt==4:raise
            time.sleep(.15*(attempt+1))
