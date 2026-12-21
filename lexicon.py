"""Read-only reference lexicon. Data is intentionally outside user progress."""
import base64
import gzip
import json
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parent / "docs" / "lexicon-data"
COMMON = {"news1", "ichi1", "spec1", "spec2", "gai1"}

@lru_cache(maxsize=1)
def load():
    manifest = json.loads((ROOT/"manifest.json").read_text())
    if manifest["schema"] != 1:
        raise ValueError("Version de lexique non reconnue.")
    result = []
    for part in manifest["parts"]:
        result.extend(json.loads(gzip.decompress(base64.b64decode((ROOT/part).read_bytes()))))
    if len(result) != manifest["entries"]:
        raise ValueError("Lexique incomplet.")
    return manifest, result

def common(row):
    return bool(COMMON.intersection(row[4]))

def label(row):
    return " / ".join(row[1] or [row[2][0][0]])

def matching(rows, query="", scope="common", french=None):
    query = query.casefold().strip()
    french = french or {}
    for r in rows:
        if scope == "common" and not common(r) or scope == "ready" and not r[5]:
            continue
        if query and not any(query in value.casefold() for value in
                [*r[1], *(x[0] for x in r[2]), *r[6], *(g for s in r[3] for g in s[4]),
                 *(french.get(i, "") for i in r[5])]):
            continue
        yield r

def detail(row, french=None):
    french = french or {}
    lines = [label(row), "Lectures : " + " / ".join(r[0] + (" ("+", ".join(r[1])+")" if r[1] else "") + (" (kana seulement)" if r[2] else "") for r in row[2]),
             "Romaji indicatif : " + " / ".join(row[6]), "Priorité JMdict : " + (", ".join(row[4]) or "non renseignée"),
             "Fiche pédagogique associée : " + (", ".join(french.get(i, i) for i in row[5]) or "à préparer · JLPT non évalué"), ""]
    for pos, tags, forms, readings, gloss in row[3]:
        lines.extend([" / ".join(pos), " ; ".join(tags), " / ".join(gloss) or "Sens anglais non renseigné",
                      ("Limité à : "+", ".join(forms+readings)) if forms or readings else "", ""])
    return "\n".join(lines)
