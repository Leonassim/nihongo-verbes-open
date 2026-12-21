"""Personal study programme. Declarations are separate from measured answers."""
VOCAB = ("fr_ja", "ja_fr")
LEVELS = ("N5", "N4", "N3", "N2", "N1")

def selected(verbs, metadata, preset, levels=()):
    verbs = list(verbs)
    if preset == "all": return verbs
    if preset == "jlpt":
        return [v for v in verbs if metadata.get(v.id, {}).get("difficulte") in levels]
    if preset in ("beginner", "daily"):
        return sorted(verbs, key=lambda v: (int(metadata.get(v.id, {}).get("frequence", 3)), not v.essentiel, v.lecon, v.id))[:100 if preset == "beginner" else 500]
    return verbs

def in_program(learning, v, verbs, metadata, custom=()):
    p = learning.get("program")
    return not p or v.id in custom or learning.get("added",{}).get(v.id,False) or v.id in {x.id for x in selected(verbs, metadata, p["preset"], p.get("levels", []))}

def enabled(learning, v, target):
    p = learning.get("program")
    return (not p or target in p["forms"]) and not learning.get("mastery", {}).get(v.id+"|"+target, False)

def known(learning, v):
    return all(learning.get("mastery", {}).get(v.id+"|"+t, False) for t in VOCAB)

def declare(learning, verbs, targets, value, allowed):
    records = learning.setdefault("mastery", {})
    for v in verbs:
        for t in targets:
            if allowed(v,t):
                records[v.id+"|"+t] = bool(value)
