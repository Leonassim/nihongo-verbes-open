"""Prepare a fresh native profile or migrate one authoritative legacy backup."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys

import cloud_sync
import dashboard
import git_progress
import learning_sync
from nihongo import DATA, ROOT, Trainer, Verb, QUESTION_LABELS, read_bank

def normalized_stats(stats):
    if not isinstance(stats,dict): raise ValueError("Statistiques illisibles.")
    result={}
    for key,row in stats.items():
        if not isinstance(key,str) or "|" not in key or not isinstance(row,dict):
            raise ValueError("Statistiques illisibles.")
        verb,form=key.split("|",1)
        if not verb or form not in QUESTION_LABELS:
            raise ValueError("Une forme ancienne n'est pas reconnue : "+key)
        values={k:row.get(k,0) for k in ("ok","bad","streak")}
        if any(type(v) is not int or v<0 for v in values.values()) or values["streak"]>values["ok"]:
            raise ValueError("Statistiques invalides : "+key)
        if values["ok"]+values["bad"]: result[key]=values
    return result

def history_map(events):
    return {e["id"]:e for e in dashboard.merge_history(events)}

def build_migration(source, bank=None):
    """Read only the old backup; do not copy cloud credentials or transport state."""
    source=Path(source)
    obj=json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(obj,dict) or "stats" not in obj: raise ValueError("Sauvegarde non reconnue.")
    if obj.get("cloud",{}).get("pending"):
        raise ValueError("L'ancienne application a des réponses en attente. Synchronise-la puis ferme-la.")
    stats=normalized_stats(obj["stats"])
    hist=obj.get("history",[])
    if not isinstance(hist,list): raise ValueError("Historique illisible.")
    events=dashboard.migration_seed(stats,hist)
    if normalized_stats(cloud_sync.overlay({},events))!=stats:
        raise ValueError("La vérification des statistiques a échoué. Aucun transfert effectué.")
    if history_map(events)!=history_map(hist):
        raise ValueError("L'historique et les statistiques ne concordent pas. Aucun transfert effectué.")
    learning={"limit":3,"introduced":{},"priority":[],"reviews":{}}
    learning.update(obj.get("learning",{}))
    if not isinstance(learning["introduced"],dict) or not isinstance(learning["reviews"],dict) or not isinstance(learning["priority"],list) or type(learning["limit"]) is not int:
        raise ValueError("Données d'apprentissage invalides.")
    records={}
    now=cloud_sync.now_ms()
    learning_sync.capture(learning,records,now)
    custom={}
    for key,row in obj.get("custom",{}).items():
        v=Verb.parse(row)
        if v.id!=key: raise ValueError("Identifiant de verbe personnalisé incorrect.")
        custom[key]=v
    available=dict(bank if bank is not None else read_bank(ROOT/"verbes.tsv"))
    refs=set(k.split("|",1)[0] for k in stats)
    refs.update(learning["introduced"])
    refs.update(learning["priority"])
    refs.update(k.split("|",1)[0] for k in learning["reviews"])
    # Preserve referenced legacy vocabulary not present in the new public catalogue.
    missing=refs-set(available)-set(custom)
    if missing:
        for name in ("verbes-synchronises.tsv","verbes-cloud.tsv"):
            path=source.with_name(name)
            if path.exists():
                cache=read_bank(path)
                for key in sorted(missing & set(cache)):
                    custom[key]=cache[key]
                missing-=set(cache)
        if missing: raise ValueError("Verbes absents de la sauvegarde : "+", ".join(sorted(missing)))
    settings=obj.get("settings",{})
    if not isinstance(settings,dict): raise ValueError("Réglages invalides.")
    payload={"events":events,"learning":[{k:v[k] for k in ("key","value","changed")} for v in records.values()],
             "custom":[asdict(v) for v in custom.values()],"settings":settings or None,"changed":now}
    return payload,stats,history_map(hist)

def validate_result(result,payload,expected_stats,expected_history):
    if normalized_stats(result["stats"])!=expected_stats or history_map(result["history"])!=expected_history:
        raise ValueError("Le contrôle après transfert n'est pas conforme. Conserve l'ancienne sauvegarde.")
    for name,key in (("learning","key"),("custom","id")):
        wanted={row[key]:row for row in payload[name]}
        actual={row[key]:row for row in result[name]}
        if actual!=wanted: raise ValueError("Le contrôle des données "+name+" a échoué.")
    if result.get("settings")!=payload["settings"]:
        raise ValueError("Les préférences ne correspondent pas.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("--migrate",action="store_true")
    parser.add_argument("--source",type=Path,default=Path(os.environ.get("XDG_DATA_HOME",str(Path.home()/".local/share")))/"nihongo-verbes"/"progression.json")
    parser.add_argument("--preview",action="store_true",help="Contrôle local, sans réseau ni modification.")
    args=parser.parse_args()
    config="gh:"+args.repo
    git_progress.parse(config)
    if args.preview:
        payload,stats,hist=build_migration(args.source)
        print("Sauvegarde valide :",sum(v["ok"]+v["bad"] for v in stats.values()),"réponses,",len(hist),"réponses datées,",len(payload["custom"]),"verbes personnalisés.")
        return
    if os.environ.get("NIHONGO_OPEN_PROFILE","default")=="default":
        raise ValueError("Utilise setup.sh : le profil de destination doit être séparé.")
    if args.migrate:
        if DATA.exists() or DATA.with_name("cloud-device.json").exists():
            raise ValueError("Ce profil contient déjà des données. Migration refusée.")
        payload,stats,hist=build_migration(args.source)
        print("Migration :",sum(v["ok"]+v["bad"] for v in stats.values()),"réponses vers",args.repo)
        if input("Confirmer la migration vers le dépôt privé vide (oui/non) ? ").strip().lower()!="oui":
            raise ValueError("Migration annulée.")
        result=git_progress.sync(config,payload,require_empty=True)
        # Read back independently before selecting the new profile.
        result=git_progress.sync(config)
        validate_result(result,payload,stats,hist)
        print("Migration vérifiée : mêmes statistiques, historique, apprentissage et réglages.")
    else:
        result=git_progress.sync(config)
    trainer=Trainer()
    if trainer.token and git_progress.parse(trainer.token)[0].lower()!=args.repo.lower():
        raise ValueError("Ce profil est déjà relié à un autre dépôt.")
    trainer.enable_cloud(config,result)
    print("Profil associé :",args.repo)

if __name__=="__main__":
    try: main()
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as e:
        print("Installation interrompue :",e,file=sys.stderr)
        sys.exit(1)
