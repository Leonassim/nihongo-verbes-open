#!/usr/bin/env python3
"""Nihongo Verbes — application locale, Python 3 + Tkinter."""
from __future__ import annotations
import csv
import json
import os
import random
import re
import sys
import tempfile
import unicodedata
import base64
import queue
import shutil
import subprocess
import threading
import webbrowser
import hashlib
import cloud_sync
import learning_sync
import dashboard
import retention
import guided
import program
import insights
from adaptive import adaptive_question, study_gap, session_options, vocabulary_session_options, ErrorReplay
from datetime import date, timedelta, datetime
from pathlib import Path
from dataclasses import dataclass, asdict
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
STORE = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "nihongo-verbes-open"
PROFILE = os.environ.get("NIHONGO_OPEN_PROFILE", "default")
if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", PROFILE):
    raise SystemExit("Profil invalide : lettres, chiffres, tirets et underscores uniquement.")
if PROFILE != "default":
    STORE = STORE / "profiles" / PROFILE
DATA = STORE / "progression.json"
REPOSITORY = ""
APP_VERSION = "5.14.0-open-beta"
REMOTE_FILE = "verbes.tsv"
MAX_BANK_BYTES = 2_000_000
FIELDS = ("id", "romaji", "japonais", "francais", "groupe", "lecon", "essentiel")
FORMS = {
    "dict": "Dictionnaire", "te": "TE", "masu": "MASU", "nai": "NAI (négatif simple)",
    "masen": "MASEN (négatif poli)", "ta": "TA (passé non poli)",
    "mashita": "MASHITA (passé poli)", "masendeshita": "MASEN DESHITA (passé négatif poli)",
    "nakatta": "NAKATTA (passé négatif simple)", "vol": "Volitif (〜ou / 〜you)",
    "caus": "Causatif", "imp": "Impératif", "tara": "TARA", "tari": "TARI",
    "pot": "Potentiel", "pass": "Passif", "causpass": "Causatif-passif", "ba": "Conditionnel BA",
    "group": "Groupe du verbe"
}
CORE = ("dict", "te", "masu", "nai", "masen", "ta")
VOCAB = {"fr_ja":"Vocabulaire · français → japonais", "ja_fr":"Vocabulaire · japonais → français"}
QUESTION_LABELS = {**FORMS, **VOCAB}
VOCAB_RATES = ("0 %", "20 %", "40 %", "60 %", "100 %")
GROUPS = {1:"1 · Godan (五段)",2:"2 · Ichidan (一段)",3:"3 · Irréguliers (不規則)"}
SCRIPTS = ("Romaji","Kanji + furigana","Kanji seuls","Kanji + furigana + français")
ANSWER_SCRIPTS = ("Toutes les écritures","Romaji","Japonais")
TARGETED = ("Irréguliers · suru / kuru","Exceptions du groupe 1","Famille TE / TA","Formes polies","Famille NAI","Causatif / impératif / volitif")

def scheduled_targets(total, rate, forms, reverse=False):
    """Spread vocabulary slots regularly and alternate translation direction."""
    if not forms and rate:
        rate = 100
    before, after = total*rate//100, (total+1)*rate//100
    if after > before:
        order = ("ja_fr","fr_ja") if reverse else ("fr_ja","ja_fr")
        return [order[before%2]]
    return list(forms)

LESSONS = {1:"1 · Se présenter", 2:"2 · Recherche", 3:"3 · Projets", 4:"4 · Problèmes",
           5:"5 · Permissions", 6:"6 · Instructions", 7:"Pratique personnelle", 8:"Nouveaux verbes"}
FILTERS = ["Mes essentiels", "Tous les verbes", "Jamais révisés", "En apprentissage", "Consolidés"] + list(LESSONS.values())
SOURCES = {"Dictionnaire":"dict", "MASU":"masu", "Mélange dictionnaire / MASU":"mix", "Toutes les formes connues":"all", "Français (vocabulaire)":"fr"}
ENDINGS = {
    "tsu":("chi","ta","to","te","tte"), "ru":("ri","ra","ro","re","tte"),
    "u":("i","wa","o","e","tte"), "ku":("ki","ka","ko","ke","ite"),
    "gu":("gi","ga","go","ge","ide"), "su":("shi","sa","so","se","shite"),
    "nu":("ni","na","no","ne","nde"), "bu":("bi","ba","bo","be","nde"),
    "mu":("mi","ma","mo","me","nde")
}
# Match longest ending before the standalone u.
ENDINGS_ORDER = sorted(ENDINGS, key=len, reverse=True)
LONG_VOWELS = str.maketrans({"ā":"aa","ī":"ii","ū":"uu","ē":"ee","ō":"ou",
                             "â":"aa","î":"ii","û":"uu","ê":"ee","ô":"ou"})

def normalize(s):
    s = unicodedata.normalize("NFKC", s).lower().translate(LONG_VOWELS)
    return re.sub(r"[\s\-‐‑–’']", "", s)

def read_kanji(path=ROOT/"kanji.tsv"):
    with path.open(encoding="utf-8",newline="") as source:
        return {row["kanji"]:row for row in csv.DictReader(source,delimiter="\t")}

def kanji_hint(character, dictionary):
    info=dictionary.get(character)
    if not info: return None
    readings="\n".join(f"{name} : {info[key]}\n{kana_romaji(info[key])}" for name,key in (("On","on"),("Nom du radical" if character=="亻" else "Kun","kun")) if info[key])
    return f"{character}  ·  {info['sens']}\n{readings}".strip()

KANA = dict(zip(
    "a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo ya yu yo ra ri ru re ro wa wo ga gi gu ge go za ji zu ze zo da de do ba bi bu be bo pa pi pu pe po".split(),
    "あ い う え お か き く け こ さ し す せ そ た ち つ て と な に ぬ ね の は ひ ふ へ ほ ま み む め も や ゆ よ ら り る れ ろ わ を が ぎ ぐ げ ご ざ じ ず ぜ ぞ だ で ど ば び ぶ べ ぼ ぱ ぴ ぷ ぺ ぽ".split()))
for roman,kana in (("ky","き"),("sh","し"),("ch","ち"),("ny","に"),("hy","ひ"),
                   ("my","み"),("ry","り"),("gy","ぎ"),("j","じ"),("by","び"),("py","ぴ")):
    for vowel,small in (("a","ゃ"),("u","ゅ"),("o","ょ")):
        KANA[roman+vowel]=kana+small

def hiragana(romaji):
    remaining=normalize(romaji)
    result=[]
    while remaining:
        if remaining.startswith("tch") or (len(remaining)>1 and remaining[0]==remaining[1] and remaining[0] in "bcdfghjkpqrstvwxyz"):
            result.append("っ"); remaining=remaining[1:]; continue
        syllable=next((remaining[:size] for size in (3,2,1) if remaining[:size] in KANA),None)
        if remaining.startswith("n") and (len(remaining)==1 or remaining[1] not in "aiueoy"):
            result.append("ん"); remaining=remaining[1:]; continue
        if not syllable:
            return romaji
        result.append(KANA[syllable]); remaining=remaining[len(syllable):]
    return "".join(result)

def kana_text(text):
    return "".join(chr(ord(char)-96) if "ァ"<=char<="ヶ" else char for char in text)

def wrapped_label_lines(text, max_width, measure):
    """Reconstruct the visual label lines for hover hit testing."""
    result=[]
    for paragraph in text.splitlines():
        if not max_width or measure(paragraph)<=max_width:
            result.append(paragraph); continue
        rest=paragraph
        while rest:
            if measure(rest)<=max_width:
                result.append(rest); break
            end=1
            while end<len(rest) and measure(rest[:end+1])<=max_width: end+=1
            # Prefer a word boundary, or a boundary between Japanese characters.
            boundary=next((i for i in range(end,0,-1) if i<len(rest) and
                (rest[i].isspace() or rest[i-1].isspace() or
                 ("\u3000"<=rest[i-1]<="\u9fff" and "\u3000"<=rest[i]<="\u9fff"))),end)
            result.append(rest[:boundary].rstrip())
            rest=rest[boundary:].lstrip()
    return result or [""]

def kana_romaji(text):
    syllables={kana:roman for roman,kana in KANA.items()}
    syllables.update({"ん":"n","づ":"zu","ぢ":"ji"})
    remaining=kana_text(text)
    result=[]
    while remaining:
        if remaining.startswith("っ"):
            following=syllables.get(remaining[1:3],syllables.get(remaining[1:2],""))
            result.append(following[:1]); remaining=remaining[1:]; continue
        if remaining.startswith("、"):
            result.append(", "); remaining=remaining[1:]; continue
        match=next((remaining[:size] for size in (2,1) if remaining[:size] in syllables),None)
        if match:
            result.append(syllables[match]); remaining=remaining[len(match):]
        else:
            result.append(remaining[0]); remaining=remaining[1:]
    return "".join(result)

def japanese_forms(v,target):
    roman=conjugate(v)[target]
    reading=hiragana(roman)
    if target=="group": return (roman,)
    dictionary=hiragana(v.romaji)
    values=[]
    for spelling in v.japonais.split("/"):
        spelling=spelling.strip()
        if not spelling: continue
        if target=="dict": values.append(spelling); continue
        if v.romaji=="kuru" and spelling=="来る":
            values.append("来"+reading[1:]); continue
        suffix=re.search(r"[ぁ-ゖ]+$",spelling)
        if suffix and dictionary.endswith(kana_text(suffix.group())):
            prefix=dictionary[:-len(suffix.group())]
            if reading.startswith(prefix):
                values.append(spelling[:suffix.start()]+reading[len(prefix):])
    return tuple(dict.fromkeys(values or [reading]))

def display_form(v,target,script):
    if target=="group": return GROUPS[v.groupe]
    roman=conjugate(v)[target]
    reading=hiragana(roman)
    written=" / ".join(japanese_forms(v,target))
    with_reading=written if written==reading else f"{written}（{reading}）"
    return {"Romaji":roman,"Hiragana":reading,"Kanji / kana":written,
            "Kanji + furigana":with_reading,"Kanji seuls":written,"Kanji + furigana + français":with_reading}[script]

def display_parts(v,target,script):
    """Main text and optional small reading for interfaces that support real furigana."""
    if script not in ("Kanji + furigana","Kanji + furigana + français") or target=="group": return display_form(v,target,script),""
    reading=hiragana(conjugate(v)[target])
    written=" / ".join(japanese_forms(v,target))
    return written,(reading if written!=reading else "")

def roman_title(text):
    return text[:1].upper()+text[1:] if text else text


def french_title(text):
    """Capitalize a displayed French gloss, without modifying the stored vocabulary."""
    return roman_title(text)


def measured_column_widths(headings,rows,measure_header,measure_cell,padding=24):
    """Natural widths in pixels, including an allowance for the sort arrow."""
    widths=[measure_header(h+"  ▼")+padding for h in headings]
    for values in rows:
        for i,value in enumerate(values):
            widths[i]=max(widths[i],measure_cell(str(value))+padding)
    return widths


def ui_form(v,target,script):
    text=display_form(v,target,script)
    return roman_title(text) if script=="Romaji" and target!="group" else text


def ui_parts(v,target,script):
    text,reading=display_parts(v,target,script)
    return (roman_title(text) if script=="Romaji" and target!="group" else text),reading


def ui_rule(text,v):
    forms=set(conjugate(v).values())|{"suru","kuru","iku","itte","itta","aru","nai","aranai","iite"}
    words=sorted((f for f in forms if isinstance(f,str) and f.isascii() and f.replace(" ","").isalpha()),key=len,reverse=True)
    if not words: return text
    pattern=r"(?<![\w-])(?:"+"|".join(map(re.escape,words))+r")(?![\w-])"
    return re.sub(pattern,lambda m:roman_title(m.group()),text)


def completion_bar(done,total):
    """Text bar plus exact count, usable in a native sortable table."""
    filled=round(5*done/total) if total else 0
    return f"{'▰'*filled}{'▱'*(5-filled)}  {done}/{total}"


def optimized_prompt(question,script):
    if not question: return None
    verb,source,target=question
    if source=="fr" and target=="dict" and script!="Romaji":
        return verb,"masu",target
    return question

def targeted_verbs(bank,topic):
    if topic==TARGETED[0]: return [v for v in bank if v.romaji in ("suru","kuru")]
    if topic==TARGETED[1]:
        return [v for v in bank if v.groupe==1 and (v.romaji.endswith(("iru","eru")) or v.romaji in ("iku","aru","irassharu","ossharu","kudasaru","nasaru","gozaru"))]
    return list(bank)

def targeted_forms(topic):
    return {
        TARGETED[0]:tuple(k for k in FORMS if k!="group"),TARGETED[1]:("te","ta","nai","masu","tara","tari"),
        TARGETED[2]:("te","ta","tara","tari"),TARGETED[3]:("masu","masen","mashita","masendeshita"),
        TARGETED[4]:("nai","nakatta"),TARGETED[5]:("caus","imp","vol")
    }[topic]

@dataclass(frozen=True)
class Verb:
    id: str
    romaji: str
    japonais: str
    francais: str
    groupe: int
    lecon: int
    essentiel: int

    @classmethod
    def parse(cls, row):
        try:
            v = cls(row["id"].strip(), row["romaji"].strip().lower().translate(LONG_VOWELS),
                row["japonais"].strip(), row["francais"].strip(), int(row["groupe"]),
                int(row["lecon"]), int(row["essentiel"]))
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise ValueError("Champs manquants ou groupe/leçon non numérique.") from e
        if not re.fullmatch(r"[a-z0-9_-]+", v.id) or not re.fullmatch(r"[a-z]+(?: [a-z]+)*", v.romaji):
            raise ValueError("Identifiant ou romaji invalide (utilise a-z, et des espaces dans le romaji).")
        if not v.francais or v.groupe not in (1,2,3) or v.lecon not in LESSONS or v.essentiel not in (0,1):
            raise ValueError("Sens français, groupe (1/2/3), leçon (1–8) et essentiel (0/1) requis.")
        conjugate(v)
        return v

def conjugate(v):
    d, g = v.romaji, v.groupe
    if g == 3:
        if d.endswith("suru"):
            p = d[:-4]
            stem, te, nai, vol, caus, imp = [p+s for s in ("shi","shite","shinai","shiyou","saseru","shiro")]
        elif d == "kuru":
            stem, te, nai, vol, caus, imp = "ki","kite","konai","koyou","kosaseru","koi"
        else:
            raise ValueError("Groupe 3 : suru (éventuellement précédé d'un nom) ou kuru.")
    elif g == 2:
        if not d.endswith(("iru","eru")):
            raise ValueError("Groupe 2 : le verbe doit se terminer en -iru ou -eru (ex. miru, taberu).")
        b = d[:-2]
        stem, te, nai, vol, caus, imp = b, b+"te", b+"nai", b+"you", b+"saseru", b+"ro"
    elif g == 1:
        end = next((e for e in ENDINGS_ORDER if d.endswith(e)), None)
        if not end or len(d) <= len(end):
            raise ValueError("Groupe 1 : terminaison en -u, -ku, -gu, -su, -tsu, -nu, -bu, -mu ou -ru requise.")
        b = d[:-len(end)]
        i,a,o,e,t = ENDINGS[end]
        stem, te, nai, vol, caus, imp = b+i, b+t, b+a+"nai", b+o+"u", b+a+"seru", b+e
        if d == "iku": te = "itte"
        if d == "aru": nai = "nai"
        # Honorific exceptions (should these be added later).
        if d in ("irassharu","ossharu","kudasaru","nasaru","gozaru"):
            stem = d[:-2]+"i"
            if d != "gozaru": imp = d[:-2]+"i"
    else:
        raise ValueError("Groupe inconnu.")
    if g==1: pot,passive,condition=b+e+"ru",b+a+"reru",b+e+"ba"
    elif g==2: pot=passive=b+"rareru"; condition=b+"reba"
    elif d=="kuru": pot=passive="korareru";condition="kureba"
    else: pot=p+"dekiru";passive=p+"sareru";condition=p+"sureba"
    if d == "kureru": imp="kure"
    ta = te[:-1]+"a"
    result = {"dict":d,"te":te,"masu":stem+"masu","nai":nai,"masen":stem+"masen",
              "ta":ta,"mashita":stem+"mashita","masendeshita":stem+"masen deshita",
              "nakatta":nai[:-3]+"nakatta","vol":vol,"caus":caus,"imp":imp,
              "tara":ta+"ra","tari":ta+"ri","pot":pot,"pass":passive,"causpass":caus[:-2]+"rareru","ba":condition,"group":str(g)}
    return result

def allowed(v, target):
    # Avoid unusual conjugations of stative verbs when drilling intentions/commands.
    if target in ("pot","pass","causpass") and v.romaji in ("aru","dekiru","wakaru","mieru","kikoeru"):return False
    if target in ("vol","caus","imp","causpass") and v.romaji in ("aru","dekiru","wakaru","nakunaru","shinu","umareru","kowareru","mieru"):
        return False
    return True

def rule(v, target):
    if target in ("pot","pass","causpass","ba"):return construction_rule(v,target)
    f = conjugate(v)
    d = v.romaji
    if target == "group":
        return (f"Groupe {v.groupe}. " + ("Attention : un verbe en -iru ou -eru peut aussi être du groupe 1."
                if v.groupe==1 and d.endswith(("iru","eru")) else "Apprends le groupe avec le verbe."))
    if target == "dict":
        return f"Apprends le duo {f['dict']} ↔ {f['masu']} (groupe {v.groupe})."
    if target in ("tara","tari"):
        return f"Forme TA ({f['ta']}) + {'ra' if target=='tara' else 'ri'}."
    if target == "ta":
        return f"Forme TE ({f['te']}) : -te → -ta, -de → -da."
    if target in ("masen","mashita","masendeshita"):
        return f"Forme MASU ({f['masu']}) : remplacer -masu par -"+{"masen":"masen","mashita":"mashita","masendeshita":"masen deshita"}[target]+"."
    if target == "nakatta":
        return f"Forme NAI ({f['nai']}) : remplacer -nai par -nakatta."
    if d == "kureru" and target=="imp": return "Exception : kureru → kure (くれ)."
    if d == "aru" and target=="nai":
        return "Exception : aru → nai (et non aranai)."
    if d == "iku" and target=="te":
        return "Exception : iku → itte (et non iite)."
    if v.groupe == 3:
        return f"Groupe 3, forme irrégulière : {d} → {f[target]}."
    if v.groupe == 2:
        suffix = {"te":"te","masu":"masu","nai":"nai","vol":"you","caus":"saseru","imp":"ro"}[target]
        return f"Groupe 2 : retirer -ru de {d}, ajouter -{suffix}."
    end = next(e for e in ENDINGS_ORDER if d.endswith(e))
    i,a,o,e,t = ENDINGS[end]
    suffix = {"te":t,"masu":i+"masu","nai":a+"nai","vol":o+"u","caus":a+"seru","imp":e}[target]
    return f"Groupe 1 : remplacer -{end} par -{suffix}. {d} → {f[target]}."

def family_rule(v, target):
    detail=construction_rule(v,target)
    note=""
    if v.groupe==3:
        note="Irréguliers · する / 来る (suru / kuru)\n"
        suru=conjugate(Verb("suru","suru","する","faire",3,1,1))
        kuru=conjugate(Verb("kuru","kuru","来る","venir",3,1,1))
        for key in FORMS:
            if key!="group":
                note+=f"{FORMS[key]} : {suru[key]} / {kuru[key]}\n"
    elif v.groupe==1 and v.romaji.endswith(("iru","eru")):
        note=f"Attention : {v.romaji} se termine en -iru/-eru, mais appartient au groupe 1 (Godan)."
    return f"{GROUPS[v.groupe]}\n{detail}"+("\n\n"+note.rstrip() if note else "")

def construction_rule(v, target):
    """Return the general construction rule, followed by the current example."""
    f=conjugate(v);d=v.romaji
    if target in VOCAB:return "Apprends le sens et la forme dictionnaire : "+v.francais+" · "+v.romaji
    if target=="group":return ("Repère général\nG1 : terminaison en -u (certains -iru/-eru aussi)\n"
        "G2 : souvent -iru/-eru ; enlever -ru\nG3 : suru et kuru\n"+f"Ici : {d} est du groupe {v.groupe}")
    if target=="dict":return f"La forme dictionnaire est la base. Apprends le duo dictionnaire ↔ MASU.\nIci : {d} ↔ {f['masu']} (groupe {v.groupe})"
    if target in ("tara","tari"):return construction_rule(v,"ta")+f"\nPuis ajoute -{'ra' if target=='tara' else 'ri'} à TA.\n{d} → {f['te']} → {f['ta']} → {f[target]}"
    if target=="nakatta":return construction_rule(v,"nai")+f"\nRemplace -nai par -nakatta.\n{d} → {f['nai']} → {f['nakatta']}"
    if target in ("te","ta") and v.groupe==1:
        rows=("う・つ・る → って / った\n"
              "む・ぶ・ぬ → んで / んだ\n"
              "く → いて / いた\n"
              "ぐ → いで / いだ\n"
              "す → して / した")
        exception="\nException : iku → itte / itta (行って / 行った)."
        return f"Familles TE / TA · groupe 1\n{rows}{exception}\nIci : {d} → {f['te']} / {f['ta']}"
    if target in ("te","ta"):
        return (f"Groupe 2 : enlève -ru, puis ajoute -te / -ta.\nIci : {d} → {f['te']} / {f['ta']}" if v.groupe==2
                else f"Groupe 3 : forme irrégulière à retenir.\nIci : {d} → {f['te']} / {f['ta']}")
    polite={"masu":"-masu","masen":"-masen","mashita":"-mashita","masendeshita":"-masen deshita"}
    if target in polite:
        if d in ("irassharu","ossharu","kudasaru","nasaru","gozaru"):
            return f"Exception honorifique : {d} prend -i et non -ri avant la terminaison polie.\n{d} → {f[target]}"
        if v.groupe==1:return ("Formes polies · groupe 1\nU → I : u→i · ku→ki · gu→gi · su→shi · tsu→chi\n"
            f"nu→ni · bu→bi · mu→mi · ru→ri\nPuis ajoute {polite[target]}.\nIci : {d} → {f[target]}")
        if v.groupe==2:return f"Formes polies · groupe 2\nEnlève -ru, puis ajoute {polite[target]}.\nIci : {d} → {f[target]}"
        return f"Formes polies · groupe 3\nsuru → shi-… · kuru → ki-…\nIci : {d} → {f[target]}"
    if target=="nai":
        if d=="aru":return "Exception : aru → nai."
        if v.groupe==1:return ("Forme NAI · groupe 1\nU → A : ku→ka · gu→ga · su→sa · tsu→ta · nu→na\n"
            f"bu→ba · mu→ma · ru→ra · u→wa, puis -nai.\nIci : {d} → {f['nai']}")
        if v.groupe==2:return f"Forme NAI · groupe 2\nEnlève -ru, puis ajoute -nai.\nIci : {d} → {f['nai']}"
        return f"Forme NAI · groupe 3\nsuru → shinai · kuru → konai.\nIci : {d} → {f['nai']}"
    if d=="kureru" and target=="imp": return "Exception : kureru → kure (くれ)."
    if target in ("pot","pass","causpass","ba"):
        rules={"pot":("U → E + ru","enlève -ru puis ajoute -rareru","suru → dekiru, kuru → korareru"),
               "pass":("U → A + reru","enlève -ru puis ajoute -rareru","suru → sareru, kuru → korareru"),
               "causpass":("forme causative : remplace -ru par -rareru",)*3,
               "ba":("U → E + ba","enlève -ru puis ajoute -reba","suru → sureba, kuru → kureba")}
        return f"{FORMS[target]} · {rules[target][v.groupe-1]}.\nIci : {d} → {f[target]}"
    if target=="vol":base="U → O, puis ajoute -u" if v.groupe==1 else "enlève -ru, puis ajoute -you" if v.groupe==2 else "suru → shiyou · kuru → koyou"
    elif target=="caus":base="U → A, puis ajoute -seru (u → wa)" if v.groupe==1 else "enlève -ru, puis ajoute -saseru" if v.groupe==2 else "suru → saseru · kuru → kosaseru"
    elif target=="imp":base="U → E" if v.groupe==1 else "enlève -ru, puis ajoute -ro" if v.groupe==2 else "suru → shiro · kuru → koi"
    else:return rule(v,target)
    return f"{FORMS[target]} · groupe {v.groupe}\n{base}.\nIci : {d} → {f[target]}"

def read_senses(path=ROOT/"sens.tsv"):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as source:
        return {row["id"]: row for row in csv.DictReader(source, delimiter="\t")}

SENSES = read_senses()

def extra_senses(v):
    row = SENSES.get(v.id)
    return row if row and row["japonais"] == v.japonais else None

def read_mnemos(path=ROOT/"mnemos.tsv"):
    if not path.exists(): return {}
    with path.open(encoding="utf-8",newline="") as source:
        rows={}
        for row in csv.DictReader(source,delimiter="\t"):
            key=row["id"]
            if key in rows:
                raise ValueError("Astuce dupliquée : "+key)
            rows[key]=row
        return rows

def validate_mnemos(bank, mnemos):
    """Validate editorial completeness for the bundled bank, not user additions."""
    errors=[]
    for key in sorted(set(bank)-set(mnemos)):
        errors.append(f"{key} : aide manquante")
    for key in sorted(set(mnemos)-set(bank)):
        errors.append(f"{key} : verbe inconnu")
    previous={}
    for key in sorted(set(bank)&set(mnemos)):
        row=mnemos[key]
        if row.get("japonais")!=bank[key].japonais:
            errors.append(f"{key} : écriture japonaise incorrecte")
        if row.get("kind") not in {"Son-image","Repère","Rappel actif"}:
            errors.append(f"{key} : type d’aide invalide")
        cue=(row.get("indice") or "").strip()
        if len(cue)<12 or not all((row.get(field) or "").strip() for field in ("amorce","traduction")):
            errors.append(f"{key} : indice ou expression manquants")
        if bank[key].romaji.casefold() in cue.casefold() or bank[key].japonais in cue:
            errors.append(f"{key} : réponse visible dans l’indice")
        tip=(row.get("astuce") or "").strip()
        if len(tip)<=40:
            errors.append(f"{key} : aide vide ou trop courte")
        if tip in previous:
            errors.append(f"{key} : aide identique à {previous[tip]}")
        previous[tip]=key
    if errors:
        raise ValueError("Aides de mémorisation : "+" ; ".join(errors))

MNEMOS=read_mnemos()

def memory_entry(v):
    row=MNEMOS.get(v.id)
    return row if row and row["japonais"]==v.japonais else {}

def recall_cue(v):
    return memory_entry(v).get("indice","")

def french_prompt(v):
    return french_title(memory_entry(v).get("question") or v.francais)

def recall_context(v,script):
    row=memory_entry(v)
    homophones={"kaeru","hiku","nakunaru","naru","tateru","furu","shimeru","kiru","tomeru","tomaru","okoru"}
    if row and ((script=="Kanji seuls" and v.japonais=="開く") or (script=="Romaji" and v.romaji in homophones)):
        return row["amorce"]+" …"
    return ""


def memory_tip(v,metadata=None,curated_only=False):
    row=MNEMOS.get(v.id)
    if row:
        if row["japonais"]!=v.japonais: return None
        label={"Son-image":"Jeu de sons","Repère":"Repère","Rappel actif":"Expression"}[row["kind"]]
        return label,"\n".join((row["indice"],row["astuce"],row["amorce"]+" "+v.romaji+" — "+row["traduction"]))
    if curated_only: return None
    if metadata: return ("Exemple",metadata["exemple"]+" — "+metadata["traduction"])
    extra=extra_senses(v)
    return ("Exemple et usages",extra["note"]) if extra else None

def error_memory_tip(v,target,correct,metadata=None):
    return memory_tip(v,metadata) if not correct and target in VOCAB else None

def normalize_french(text):
    text=unicodedata.normalize("NFKD",text.lower()).replace("œ","oe").replace("æ","ae")
    text="".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+",text))

def french_answers(gloss):
    # Individual senses and the full gloss are accepted, with or without optional context.
    plain=re.sub(r"\([^)]*\)","",gloss)
    entries=[gloss,plain,*re.split(r"[/;]",plain)]
    # Split glosses outside parentheses, preserving parenthetical clarifications in each sense.
    entries.extend(re.split(r"\s*/\s*(?![^()]*\))",gloss))
    for term in re.split(r"\s*/\s*(?![^()]*\))",gloss):
        m=re.fullmatch(r"(.+?)\s*\(([^()]*)\)",term.strip())
        if m:
            entries.extend(m.group(1).strip()+" "+part.strip() for part in m.group(2).split("/"))
    return {normalize_french(x) for x in entries if normalize_french(x)}

def expected_answer(v,target):
    if target=="ja_fr": return v.francais
    if target=="fr_ja": return v.romaji
    return conjugate(v)[target]

def answer_matches(answer, v, target, script="Toutes les écritures"):
    if target=="ja_fr":
        n=normalize_french(answer)
        extra = extra_senses(v)
        alternate = {normalize_french(term) for term in extra["sens"].split(" / ")} if extra else set()
        return bool(n) and n in (french_answers(v.francais) | alternate)
    if target=="fr_ja": target="dict"
    n = normalize(answer)
    expected = normalize(conjugate(v)[target])
    if target == "group":
        return n in (expected,"g"+expected,"groupe"+expected,*{1:("godan","五段","五段動詞"),2:("ichidan","一段","一段動詞"),3:("irregulier","irrégulier","irreguliers","irréguliers","不規則","不規則動詞")}[v.groupe])
    alternatives = {expected}
    # Officially used spellings in Hepburn / Kunrei.
    alternatives.add(expected.replace("shi","si").replace("chi","ti").replace("tsu","tu").replace("fu","hu"))
    if target == "imp" and v.romaji.endswith("suru") and v.groupe==3:
        alternatives.add(normalize(v.romaji[:-4]+"seyo"))
    if script!="Romaji":
        written={normalize(kana_text(x)) for x in japanese_forms(v,target)}
        reading=hiragana(conjugate(v)[target])
        if reading!=conjugate(v)[target]: written.add(normalize(reading))
        if normalize(kana_text(answer)) in written and not re.fullmatch(r"[a-z]+",n):return True
    return script!="Japonais" and n in alternatives

def search_key(text):
    """Normalize conjugated forms without losing Japanese characters."""
    return normalize(kana_text(unicodedata.normalize("NFKC",text)))

@lru_cache(maxsize=4096)
def verb_search_index(v):
    forms=conjugate(v)
    values=[v.romaji,v.japonais,*v.japonais.split("/")]
    for t,roman in forms.items():
        if t=="group" or not allowed(v,t):continue
        values.extend((roman,hiragana(roman),*japanese_forms(v,t)))
        values.append(roman.replace("shi","si").replace("chi","ti").replace("tsu","tu").replace("fu","hu"))
    if v.groupe==3 and v.romaji.endswith("suru"):
        values.extend((v.romaji[:-4]+"seyo",hiragana(v.romaji[:-4]+"seyo")))
        values.extend(x[:-2]+"せよ" for x in japanese_forms(v,"imp") if x.endswith("しろ"))
    extra=extra_senses(v)
    french=normalize_french(v.francais+" "+(extra["sens"] if extra else ""))
    return tuple(dict.fromkeys(search_key(x) for x in values)),french

def verb_search_rank(v,query):
    if not query.strip():return 0
    key=search_key(query)
    french=normalize_french(query)
    forms,gloss=verb_search_index(v)
    if key and key in forms:return 0
    if key and any(form.startswith(key) for form in forms) or french and french in gloss:return 1
    if key and any(key in form for form in forms):return 2
    return None

def verb_search_matches(v,query):
    return verb_search_rank(v,query) is not None

def read_bank(path):
    result = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096); f.seek(0)
        if not sample.strip(): raise ValueError("Le fichier est vide.")
        sep = "\t" if "\t" in sample.splitlines()[0] else ";"
        if "," in sample.splitlines()[0] and ";" not in sample.splitlines()[0] and "\t" not in sample.splitlines()[0]: sep = ","
        reader = csv.DictReader(f, delimiter=sep)
        if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
            raise ValueError("Colonnes requises : "+", ".join(FIELDS))
        for line, row in enumerate(reader, 2):
            try:
                v = Verb.parse(row)
                if v.id in result: raise ValueError("Identifiant dupliqué : "+v.id)
                result[v.id] = v
            except ValueError as e: raise ValueError(f"Ligne {line} : {e}") from e
    if not result: raise ValueError("Le fichier ne contient aucun verbe.")
    return result

def write_bank(path, verbs):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t")
        writer.writeheader()
        for v in verbs: writer.writerow(asdict(v))

def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = f.name
        json.dump(obj,f,ensure_ascii=False,indent=2)
        f.flush(); os.fsync(f.fileno())
    try: os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def validate_remote(raw):
    """Validate downloaded data before updating a local cache; never execute it."""
    if not raw or len(raw) > MAX_BANK_BYTES:
        raise ValueError("Taille du fichier de verbes invalide.")
    with tempfile.TemporaryDirectory(prefix="nihongo-validation-") as temp:
        p = Path(temp) / "verbes.tsv"
        p.write_bytes(raw)
        return read_bank(p)

def fetch_remote(repository=REPOSITORY):
    return read_bank(ROOT/"verbes.tsv")

def write_bank_atomic(path, verbs):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="verbes-",suffix=".tsv",dir=path.parent)
    os.close(fd)
    try:
        p = Path(name)
        write_bank(p,verbs)
        os.replace(p,path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def update_app(root=ROOT):
    """Explicitly update the trusted checkout. No automatic execution of remote code."""
    if not shutil.which("git"):
        raise RuntimeError("Git n’est pas installé.")
    env=dict(os.environ,GIT_TERMINAL_PROMPT="0",GCM_INTERACTIVE="Never")
    def git(*args, timeout=10):
        p=subprocess.run(["git","-C",str(root),*args],env=env,stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
        if p.returncode:
            raise RuntimeError("Git n’a pas pu terminer la mise à jour. Vérifie la connexion et l’état du dépôt.")
        return p.stdout.strip()
    if not (root/".git").exists():
        raise RuntimeError("Installation ZIP : installe d’abord la version Git.")
    if Path(git("rev-parse","--show-toplevel")).resolve()!=root.resolve():
        raise RuntimeError("Le dossier n’est pas le dépôt de l’application.")
    remote=git("remote","get-url","origin").lower().removesuffix(".git")
    if not re.fullmatch(r"(?:https://github.com/|git@github.com:|ssh://git@github.com/)[a-z0-9_.-]+/[a-z0-9_.-]+",remote):
        raise RuntimeError("Le dépôt d’origine doit être un dépôt GitHub.")
    if git("symbolic-ref","--short","HEAD")!="main":
        raise RuntimeError("La branche main doit être sélectionnée.")
    if git("status","--porcelain","--untracked-files=no"):
        raise RuntimeError("Le dépôt contient des modifications locales. Aucune modification n’a été écrasée.")
    before=git("rev-parse","HEAD")
    git("-c","core.sshCommand=ssh -o BatchMode=yes -o ConnectTimeout=5","pull","--ff-only","--no-rebase","origin","main",timeout=35)
    return before!=git("rev-parse","HEAD")

class Trainer:
    def __init__(self, path=DATA, bank=ROOT/"verbes.tsv"):
        self.path = path
        self.base = read_bank(bank)
        self.cache = path.with_name("verbes-synchronises.tsv")
        self.remote = {}
        if self.cache.exists():
            try: self.remote = read_bank(self.cache)
            except (ValueError,OSError): pass  # Keep the bundled base usable.
        self.base.update(self.remote)
        self.cloud_cache=path.with_name("verbes-cloud.tsv")
        if self.cloud_cache.exists():
            try:
                self.base.update(read_bank(self.cloud_cache))
                self.base.update(self.remote)
            except (ValueError,OSError): pass
        self.state = {"version":1,"custom":{},"stats":{},"settings":{}}
        self.warning = None
        if path.exists():
            try:
                obj = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(obj,dict) or not all(isinstance(obj.get(k,{}),dict) for k in ("custom","stats","settings")):
                    raise ValueError("format")
                for key,row in obj.get("custom",{}).items():
                    if Verb.parse(row).id != key: raise ValueError("identifiant incohérent")
                for v in obj.get("stats",{}).values():
                    if not isinstance(v,dict) or any(not isinstance(v.get(k,0),int) or v.get(k,0)<0 for k in ("ok","bad","streak")):
                        raise ValueError("statistiques incorrectes")
                self.state.update(obj)
            except (OSError,ValueError,TypeError):
                from datetime import datetime
                backup = path.with_name("progression-corrompue-"+datetime.now().strftime("%Y%m%d-%H%M%S")+".json")
                path.rename(backup)
                self.warning = f"Progression illisible : une copie a été conservée dans {backup}. Une session neuve est ouverte."
        self.verbs = dict(self.base)
        self.verbs.update({key:Verb.parse(row) for key,row in self.state["custom"].items()})
        self.cloud = self.state.setdefault("cloud", {"initialized":False,"pending":[],"custom_dirty":{},"settings_dirty":False,"changed":0})
        self.cloud.setdefault("pending",[]);self.cloud.setdefault("custom_dirty",{})
        self.device_path=path.with_name("cloud-device.json")
        self.token=cloud_sync.read_token(self.device_path)
        self.history=dashboard.merge_history(self.state.get("history",[]),self.cloud.get("pending",[]))
        self.state["history"]=self.history
        self.last_cloud_event=None
        self.last_failed_answer=None
        self.retries = []
        self.recent = []
        self.step = 0
        self.learning = self.state.setdefault("learning", {"limit":3,"introduced":{},"priority":[],"reviews":{}})
        self.learning_records=self.state.setdefault("learning_records",{})
        learning_sync.capture(self.learning,self.learning_records,0)
        with (ROOT/"discovery.tsv").open(encoding="utf-8",newline="") as source:
            self.discovery_metadata={row["id"]:row for row in csv.DictReader(source,delimiter="\t")}
    def seen(self, v):
        return v.id in self.learning["introduced"] or self.learning.get("added",{}).get(v.id,False) or any(self.stats(v,t)["ok"]+self.stats(v,t)["bad"] for t in QUESTION_LABELS)
    def personal_verbs(self):
        """The catalogue is not a practice deck. Retain all historical attempts and explicit additions."""
        ids=set(self.learning["introduced"]) | set(self.state["custom"]) | {k for k,v in self.learning.get("added",{}).items() if v}
        ids.update(k.split("|",1)[0] for k,v in self.learning.get("mastery",{}).items() if v)
        ids.update(key.split("|",1)[0] for key,value in self.state["stats"].items()
                   if value.get("ok",0)+value.get("bad",0)>0)
        return [v for v in self.verbs.values() if v.id in ids]

    def program_verbs(self):
        p=self.learning.get("program")
        if not p:return list(self.verbs.values())
        ids={v.id for v in program.selected(self.verbs.values(),self.discovery_metadata,p["preset"],p.get("levels",[]))}|set(self.state["custom"])|{k for k,v in self.learning.get("added",{}).items() if v}
        return [v for v in self.verbs.values() if v.id in ids]
    def add_catalogue(self, ids):
        """Include selected IDs without recording a discovery or a correct answer."""
        eligible=set(self.verbs) - ({v.id for v in self.personal_verbs()} & {v.id for v in self.program_verbs()})
        selected=eligible.intersection(ids)
        if not selected:return 0
        added=self.learning.setdefault("added",{})
        for ident in selected:added[ident]=True
        self.learning["priority"]=[ident for ident in self.learning["priority"] if ident not in selected]
        self.save()
        return len(selected)

    def mastery_states(self, ids):
        """True/False when a skill agrees across the selection; None when mixed."""
        ids=set(ids);words=[v for v in self.verbs.values() if v.id in ids]
        records=self.learning.get("mastery",{})
        result={}
        for t in QUESTION_LABELS:
            if t=="group":continue
            values={bool(records.get(v.id+"|"+t,False)) for v in words if allowed(v,t)}
            if values:result[t]=next(iter(values)) if len(values)==1 else None
        return result

    def edit_mastery(self, ids, changes):
        """Apply only explicitly edited skills, retaining all untouched mixed states."""
        changes={t:value for t,value in changes.items() if t in QUESTION_LABELS and t!="group" and isinstance(value,bool)}
        ids=set(ids)
        words=[v for v in self.verbs.values() if v.id in ids and any(allowed(v,t) for t in changes)]
        if not words:return 0,0
        records=self.learning.setdefault("mastery",{})
        changed=0
        selected={v.id for v in words if any(value and allowed(v,t) for t,value in changes.items())}
        if selected:
            added=self.learning.setdefault("added",{})
            for ident in selected:added[ident]=True
            self.learning["priority"]=[ident for ident in self.learning["priority"] if ident not in selected]
        for v in words:
            for t,value in changes.items():
                key=v.id+"|"+t
                if allowed(v,t) and bool(records.get(key,False))!=value:
                    records[key]=value;changed+=1
        self.save()
        return len(words),changed

    def bulk_mastery(self, ids, targets, value=True):
        return self.edit_mastery(ids,{t:bool(value) for t in targets})

    def enabled(self,v,t):
        return program.enabled(self.learning,v,t)
    def declare(self,verbs,targets,value=True):
        program.declare(self.learning,verbs,targets,value,allowed);self.save()
    def vocabulary_confirmed(self,v):
        return any(self.stats(v,t)["ok"]>0 for t in VOCAB)

    def vocabulary_learned(self,v):
        return v.id in self.learning["introduced"] or self.learning.get("added",{}).get(v.id,False) or self.vocabulary_confirmed(v) or program.known(self.learning,v)

    def discovery(self, today=None, limit=None):
        today = today or date.today()
        introduced = self.learning["introduced"]
        remaining = max(0,(self.learning["limit"] if limit is None else limit)-sum(day==today.isoformat() for day in introduced.values()))
        priority = self.learning["priority"]
        candidates = [v for v in self.program_verbs() if not self.vocabulary_learned(v) and (not self.learning.get("program") or any(self.enabled(v,t) for t in self.learning["program"]["forms"]))]
        candidates.sort(key=lambda v: (priority.index(v.id) if v.id in priority else len(priority),
                                       int(self.discovery_metadata.get(v.id,{}).get("frequence",3)),not v.essentiel,v.lecon))
        return candidates[:remaining]
    def introduce(self,v,today=None,limit=None):
        if v not in self.discovery(today,limit): return False
        self.learning["introduced"][v.id]=(today or date.today()).isoformat()
        self.learning["priority"]=[key for key in self.learning["priority"] if key!=v.id]
        self.save()
        return True
    def discovered_today(self,today=None):
        day=(today or date.today()).isoformat()
        return [self.verbs[key] for key,when in self.learning["introduced"].items()
                if when==day and key in self.verbs]
    def previous_discovery(self):
        day,ids=retention.last_discovery(self.learning["introduced"],self.verbs)
        return day,[self.verbs[i] for i in ids]

    def resume_verbs(self):
        ids=retention.resume_ids(self.learning["introduced"],self.verbs,
            [v.id for v in self.verbs.values() if self.vocabulary_learned(v)],self.learning["reviews"])
        return [self.verbs[i] for i in ids]

    def daily_questions(self, today=None, rng=None):
        today=today or date.today()
        ids={v.id for v in self.program_verbs() if any(self.enabled(v,t) for t in VOCAB)}
        keys=retention.resume_ids(self.learning["introduced"],ids,
            [v.id for v in self.verbs.values() if self.vocabulary_learned(v) and v.id in ids],self.learning["reviews"],today.isoformat())
        questions=[(self.verbs[i],t) for i in keys for t in VOCAB if self.enabled(self.verbs[i],t)]
        (rng or random).shuffle(questions)
        return questions

    def retention_summary(self,days=30):
        return retention.retention(dashboard.merge_history(self.history,self.cloud["pending"]),
            {**{k:True for k,v in self.learning.get("added",{}).items() if v},**self.learning["introduced"]},self.verbs,self.state["stats"],days=days)

    def prioritize(self,v):
        if not self.vocabulary_learned(v) and v.id not in self.learning["priority"]:
            self.learning["priority"].append(v.id)
            self.save()
    def due_reviews(self,today=None):
        today=(today or date.today()).isoformat()
        targets=("ja_fr","fr_ja","te")
        return [(v,t) for v in self.program_verbs() if self.vocabulary_learned(v) for t in targets
                if allowed(v,t) and self.enabled(v,t) and self.learning["reviews"].get(v.id+"|"+t,{}).get("due","")<=today]
    def vocabulary_reviews(self,target,scope="confirmed",limit=20,today=None):
        """A single direction of vocabulary practice, independent of conjugation."""
        if target not in VOCAB:
            raise ValueError("Sens de révision du vocabulaire inconnu")
        if scope not in ("confirmed","learned","seen","due","all","personal"):
            raise ValueError("Sélection de vocabulaire inconnue")
        today=(today or date.today()).isoformat()
        # Conjugation attempts, particularly failed ones, are not evidence of vocabulary knowledge.
        personal_ids={v.id for v in self.personal_verbs()} if scope=="personal" else set()
        candidates=[v for v in self.program_verbs()
                    if self.enabled(v,target) and ( (scope=="personal" and v.id in personal_ids) or (scope=="all" and (self.vocabulary_learned(v) or v.id in self.state["custom"])) or (self.vocabulary_confirmed(v) if scope=="confirmed"
                                        else self.vocabulary_learned(v)))]
        def due_date(v):
            return self.learning["reviews"].get(v.id+"|"+target,{}).get("due","")
        if scope=="due":
            candidates=[v for v in candidates if due_date(v)<=today]
        # Randomize ties, but give due and weaker items priority in this direction only.
        random.shuffle(candidates)
        def priority(v):
            due=due_date(v)
            counts=self.stats(v,target)
            return (due>today,due or today,counts["streak"],-counts["bad"])
        candidates.sort(key=priority)
        if limit is not None:
            candidates=candidates[:limit]
        return [(v,target) for v in candidates]

    def schedule_review(self,v,target,correct,today=None):
        today=today or date.today()
        key=v.id+"|"+target
        previous=self.learning["reviews"].get(key,{})
        interval=previous.get("interval",0)
        if not correct: interval=0
        elif previous.get("due","")<=today.isoformat(): interval=min(90,max(1,interval*2))
        else:
            self.learning["reviews"][key]={**previous,"last":today.isoformat()}
            return
        self.learning["reviews"][key]={"interval":interval,"due":(today+timedelta(days=interval)).isoformat(),"last":today.isoformat()}
    def vocabulary_session(self,direction,scope="confirmed",limit=20,today=None):
        if direction in VOCAB:
            return self.vocabulary_reviews(direction,scope,limit,today)
        if direction!="both": raise ValueError("Sens de révision inconnu")
        queues=[self.vocabulary_reviews(t,scope,limit,today) for t in ("fr_ja","ja_fr")]
        # Alternate available directions; the limit counts questions, not verbs.
        pairs=[q[i] for i in range(max(map(len,queues),default=0)) for q in queues if i<len(q)]
        return pairs if limit is None else pairs[:limit]

    def completion(self,v,targets,include_declared=False):
        eligible=[t for t in targets if allowed(v,t)]
        return sum(self.stats(v,t)["streak"]>=3 or (include_declared and self.learning.get("mastery",{}).get(v.id+"|"+t,False)) for t in eligible),len(eligible)

    def learning_metrics(self):
        result={}
        for name,targets in (("Compréhension",("ja_fr",)),("Rappel actif",("fr_ja",)),("Conjugaison",tuple(FORMS))):
            counts=[self.stats(v,t) for v in self.verbs.values() for t in targets if t!="group"]
            result[name]=(sum(s["ok"] for s in counts),sum(s["bad"] for s in counts))
        return result
    def apply_remote(self, verbs):
        # Merge by stable IDs, preserve earlier words and local edits, even offline.
        remote = dict(self.remote); remote.update(verbs)
        before = set(self.verbs)
        changed = sum(self.verbs.get(k) != v and k not in self.state["custom"] for k,v in verbs.items())
        write_bank_atomic(self.cache,remote.values())
        self.remote = remote
        self.base.update(remote)
        for k,v in remote.items():
            if k not in self.state["custom"]:
                self.verbs[k] = v
        return len(set(self.verbs)-before), changed
    def save(self):
        learning_sync.capture(self.learning,self.learning_records,cloud_sync.now_ms())
        save_json(self.path,self.state)
    def enable_cloud(self,token,snapshot):
        if not self.cloud.get("initialized"):
            self.cloud["pending"]=dashboard.migration_seed(self.state["stats"],self.history)
            self.cloud["custom_dirty"]=dict(self.state["custom"])
            self.cloud["settings_dirty"]=bool(self.state["settings"])
            self.cloud["changed"]=cloud_sync.now_ms()
            self.cloud["initialized"]=True
        save_json(self.device_path,{"token":token})
        self.device_path.chmod(0o600)
        self.token=token
        self.apply_cloud(snapshot,[],[],False,0)
    def cloud_payload(self):
        learning_sync.capture(self.learning,self.learning_records,cloud_sync.now_ms())
        return {"events":list(self.cloud["pending"][:400]),"custom":list(self.cloud["custom_dirty"].values()),
                "settings":dict(self.state["settings"]) if self.cloud.get("settings_dirty") else None,
                "changed":self.cloud.get("changed",0),"learning":learning_sync.pending(self.learning_records)}
    def apply_cloud(self,snapshot,events,custom,settings_sent,changed):
        # Exclude exactly the acknowledged revisions, not later corrections of the same answer.
        ack={(x["id"],x.get("rev",0)) for x in events}
        self.cloud["pending"]=[e for e in self.cloud["pending"] if (e["id"],e.get("rev",0)) not in ack]
        for v in custom:
            if self.cloud["custom_dirty"].get(v["id"])==v:self.cloud["custom_dirty"].pop(v["id"],None)
        if settings_sent and changed==self.cloud.get("changed"):self.cloud["settings_dirty"]=False
        if snapshot.get("settings") and not self.cloud.get("settings_dirty"):
            self.state["settings"]=snapshot["settings"]
            self.cloud["changed"]=snapshot.get("changed",0)
        if "history" in snapshot:
            from git_progress import merge,empty
            doc=empty();doc["events"]=snapshot["history"]
            self.state["stats"]=cloud_sync.overlay({},merge(doc,{"events":self.cloud["pending"]})["events"])
        else:
            self.state["stats"]=cloud_sync.overlay(snapshot["stats"],self.cloud["pending"])
        if isinstance(snapshot.get("history"),list):
            self.history=dashboard.merge_history(snapshot["history"],self.cloud["pending"])
        else:
            self.history=dashboard.merge_history(self.history,self.cloud["pending"])
        self.state["history"]=self.history
        if isinstance(snapshot.get("learning"),list):
            learning_sync.capture(self.learning,self.learning_records,cloud_sync.now_ms())
            learning_sync.merge(self.learning,self.learning_records,snapshot["learning"])
        for row in snapshot.get("custom",[]):
            if row["id"] not in self.cloud["custom_dirty"]:
                v=Verb.parse(row); self.state["custom"][v.id]=asdict(v)
        # The server also carries the current shared vocabulary, including newly added words.
        shared = []
        for row in snapshot.get("verbs",[]):
            v=Verb.parse(row)
            if v.id not in self.state["custom"]:
                self.base[v.id]=v
                shared.append(v)
        if shared: write_bank_atomic(self.cloud_cache,shared)
        self.verbs=dict(self.base)
        self.verbs.update({k:Verb.parse(v) for k,v in self.state["custom"].items()})
        self.save()
    def mark_settings(self,new):
        if new!=self.state["settings"]:
            self.state["settings"]=new
            if self.cloud.get("initialized"):
                self.cloud["settings_dirty"]=True
                self.cloud["changed"]=cloud_sync.now_ms()
    def queue_cloud(self,e):
        self.cloud["pending"]=[x for x in self.cloud["pending"] if x["id"]!=e["id"]]
        self.cloud["pending"].append(e)

    def category(self,v):
        counts = [self.stats(v,t) for t in CORE]
        if all(s["streak"]>=3 for s in counts): return "Consolidés"
        if any(self.stats(v,t)["ok"]+self.stats(v,t)["bad"] for t in QUESTION_LABELS): return "En apprentissage"
        return "Jamais révisés"
    def pool(self, selection):
        bank=self.personal_verbs()
        if selection == "Mes essentiels": return [v for v in bank if v.essentiel]
        if selection == "Tous les verbes": return bank
        if selection in ("Jamais révisés", "En apprentissage", "Consolidés"):
            return [v for v in bank if self.category(v)==selection]
        lesson = next((k for k,val in LESSONS.items() if val==selection),None)
        return [v for v in bank if v.lecon==lesson]
    def stats(self,v,target): return self.state["stats"].get(v.id+"|"+target,{"ok":0,"bad":0,"streak":0})
    def record(self,v,target,correct):
        key=v.id+"|"+target
        s = self.state["stats"].setdefault(key,{"ok":0,"bad":0,"streak":0})
        self.last_failed_answer=None if correct else (key,self.learning["reviews"].get(key),s["streak"])
        s["ok" if correct else "bad"] += 1
        s["streak"] = s.get("streak",0)+1 if correct else 0
        self.schedule_review(v,target,correct)
        if not correct:
            self.retries = [q for q in self.retries if q[1:]!=(v.id,target)]
            self.retries.append((self.step+3,v.id,target))
        event=cloud_sync.event(v.id,target,correct)
        # Preserve local answer order even when two events share a millisecond.
        if self.last_cloud_event and 0<=self.last_cloud_event["at"]-event["at"]<1000:
            event["at"]=self.last_cloud_event["at"]+1
        self.last_cloud_event=event
        self.history.append(self.last_cloud_event)
        if self.cloud.get("initialized"):
            self.queue_cloud(self.last_cloud_event)
        self.save()
    def accept_last_synonym(self,v,target,previous_streak):
        """Reclassify the latest failed attempt, without adding a second answer."""
        key=v.id+"|"+target
        stats = self.state["stats"].get(key)
        if not self.last_failed_answer or self.last_failed_answer[0]!=key or not stats or stats["bad"]<1 or stats["streak"]!=0:
            return False
        _,previous_review,previous_streak=self.last_failed_answer
        self.last_failed_answer=None
        stats["bad"]-=1
        stats["ok"]+=1
        stats["streak"]=previous_streak+1
        if previous_review is None: self.learning["reviews"].pop(key,None)
        else: self.learning["reviews"][key]=previous_review
        self.schedule_review(v,target,True)
        self.retries=[q for q in self.retries if q[1:]!=(v.id,target)]
        if self.last_cloud_event and self.last_cloud_event["verb"]==v.id and self.last_cloud_event["form"]==target:
            self.last_cloud_event={**self.last_cloud_event,"ok":1,"bad":0,"streak":1,"rev":1}
            self.history=dashboard.merge_history(self.history,[self.last_cloud_event])
            self.state["history"]=self.history
            if self.cloud.get("initialized"): self.queue_cloud(self.last_cloud_event)
        self.save()
        return True
    def choose(self, selection, targets, mode, only_errors=False, groups=(1,2,3), bank=None):
        bank=self.pool(selection) if bank is None else [v for v in bank if v.id in {x.id for x in self.personal_verbs()}]
        pairs = [(v,t) for v in bank if v.groupe in groups for t in targets if allowed(v,t) and self.enabled(v,t)]
        if self.learning.get("program"):
            ids={v.id for v in self.program_verbs()};pairs=[(v,t) for v,t in pairs if v.id in ids]
        if only_errors: pairs = [(v,t) for v,t in pairs if self.stats(v,t)["bad"]>0 and self.stats(v,t)["streak"]<3]
        if not pairs: return None
        self.step += 1
        existing = {(v.id,t) for v,t in pairs}
        due = next((q for q in self.retries if q[0]<=self.step and (q[1],q[2]) in existing),None)
        if due:
            self.retries.remove(due)
            v,t = self.verbs[due[1]],due[2]
        else:
            eligible = [(v,t) for v,t in pairs if (v.id,t) not in self.recent[-4:] and v.id not in [p[0] for p in self.recent[-2:]]]
            eligible = eligible or pairs
            def weight(q):
                s = self.stats(*q)
                return max(.2, (1 + min(s["bad"],6)*.8)/(1+s["streak"]*1.1))
            v,t = random.choices(eligible, weights=[weight(q) for q in eligible],k=1)[0]
        self.recent.append((v.id,t))
        self.recent = self.recent[-5:]
        if t=="fr_ja": source="fr"
        elif t=="ja_fr": source="dict"
        elif mode=="fr": source="dict" if t=="group" else "fr"
        else:
            candidates = ["dict","masu"] if mode in ("mix","all") else [mode]
            if mode=="all": candidates += ["te","nai","masen","ta","mashita","vol"]
            candidates = [s for s in candidates if s!=t and allowed(v,s)]
            if not candidates: candidates = ["masu" if t=="dict" else "dict"]
            source = random.choice(candidates)
        return v,source,t
    def optimized_targets(self, bank, v, wins=None):
        base=("dict","te","ta","nai","masu","masen")
        intermediate=("mashita","nakatta","masendeshita","vol","tara","tari")
        advanced=("caus","imp")
        if wins is None:
            wins=(sum(self.stats(x,t)["ok"]>0 for x in bank for t in base),
                  sum(self.stats(x,t)["ok"]>0 for x in bank for t in intermediate))
        base_wins,intermediate_wins=wins
        result=[]
        for t in (*base,*intermediate,*advanced):
            own=self.stats(v,t)
            unlocked=(t in base or own["ok"]+own["bad"]>0 or
                      (t in intermediate and base_wins>=6) or
                      (t in advanced and base_wins>=min(14,len(bank)*len(base)) and
                       intermediate_wins>=min(3,len(bank)*len(intermediate))))
            if unlocked and allowed(v,t):result.append(t)
        return result
    def optimized_pairs(self):
        bank=self.personal_verbs()
        if self.learning.get("program"):
            ids={v.id for v in self.program_verbs()};bank=[v for v in bank if v.id in ids]
            return [(v,t) for v in bank for t in self.learning["program"]["forms"] if allowed(v,t) and self.enabled(v,t)]
        wins=(sum(self.stats(v,t)["ok"]>0 for v in bank for t in CORE),
              sum(self.stats(v,t)["ok"]>0 for v in bank for t in ("mashita","nakatta","masendeshita","vol","tara","tari")))
        intermediate=("mashita","nakatta","masendeshita","vol","tara","tari")
        def ready(v,t):
            if t in CORE or t in VOCAB or self.stats(v,t)["ok"]+self.stats(v,t)["bad"] or v.id+"|"+t in self.learning["reviews"]:return True
            def has(form):
                return self.stats(v,form)["ok"]>0 or self.learning.get("mastery",{}).get(v.id+"|"+form,False)
            base=sum(has(form) for form in CORE)
            return base>=2 if t in intermediate else base>=4 and sum(has(form) for form in intermediate)>=2
        return [(v,t) for v in bank for t in dict.fromkeys((*self.optimized_targets(bank,v,wins),*VOCAB,*(t for t in FORMS if t!="group" and (self.stats(v,t)["ok"]+self.stats(v,t)["bad"] or v.id+"|"+t in self.learning["reviews"])))) if allowed(v,t) and self.enabled(v,t) and ready(v,t)]

    def optimized_plan(self,today=None):
        return session_options(self.optimized_pairs(),self.stats,self.learning,today)

    def choose_optimized(self, selection="Mes essentiels", replay=None):
        """Select an eligible, outstanding skill; one spaced retry at most per pair."""
        pairs=self.optimized_pairs()
        if not pairs:return None
        if self.step==0 or not hasattr(self,"optimized_asked"):
            self.optimized_gap=study_gap(self.learning)
            self.optimized_asked=[]
        self.step+=1
        if replay is not None:
            choice=replay.choose(pairs,self.stats,self.learning,self.recent,self.optimized_gap)
            if not choice:return None
            v,t=choice
            self.recent=(self.recent+[(v.id,t)])[-5:]
            return v,"fr" if t=="fr_ja" else "masu" if t=="dict" else "dict",t
        existing={(v.id,t) for v,t in pairs}
        retry=next((q for q in self.retries if q[0]<=self.step and (q[1],q[2]) in existing
                    and self.optimized_asked.count((q[1],q[2]))<2),None)
        choice=adaptive_question(pairs,self.stats,self.learning,self.recent,self.step-1,self.optimized_gap,asked=self.optimized_asked)
        if retry and (self.step%4==0 or self.step==1 or choice is None):
            self.retries.remove(retry);choice=self.verbs[retry[1]],retry[2]
        if not choice:return None
        v,t=choice
        self.optimized_asked.append((v.id,t))
        self.recent=(self.recent+[(v.id,t)])[-5:]
        return v,"fr" if t=="fr_ja" else "masu" if t=="dict" else "dict",t
    def upsert(self, verbs):
        for v in verbs:
            previous = self.verbs.get(v.id)
            if previous and (previous.romaji,previous.groupe)!=(v.romaji,v.groupe):
                for key in list(self.state["stats"]):
                    if key.startswith(v.id+"|"): del self.state["stats"][key]
            self.state["custom"][v.id] = asdict(v)
            if self.cloud.get("initialized"): self.cloud["custom_dirty"][v.id]=asdict(v)
            self.verbs[v.id] = v
        self.save()

if "--update" in sys.argv:
    try:
        updated=update_app()
        print("Nouvelle version récupérée. Relance l’application." if updated else "Application déjà à jour.")
    except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
        print(f"Mise à jour impossible : {exc}",file=sys.stderr)
        sys.exit(1)
    sys.exit(0)

if "--check" in sys.argv:
    bank = read_bank(ROOT/"verbes.tsv")
    try:
        validate_mnemos(bank,MNEMOS)
    except ValueError as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(1)
    print(f"{len(bank)} verbes valides, {len(MNEMOS)} aides de mémorisation vérifiées")
    sys.exit(0)

if "--sync" in sys.argv:
    try:
        trainer = Trainer()
        new, changed = trainer.apply_remote(fetch_remote())
        print(f"Synchronisation réussie : {new} nouveaux verbes, {changed-new} modifications, {len(trainer.verbs)} verbes disponibles.")
    except (OSError,ValueError,RuntimeError) as exc:
        print(f"Synchronisation indisponible : {exc}",file=sys.stderr)
        sys.exit(1)
    sys.exit(0)

def bind_enter(widget,command):
    """Run one action for Return or keypad Enter, without default Tk activation."""
    def keyboard(_event):
        command()
        return "break"
    for key in ("<Return>","<KP_Enter>"):
        widget.bind(key,keyboard)


def sortable_headers(tree,columns,headings,initial,refresh,descending=False):
    state=[initial,descending]
    def update():
        for col,name in zip(columns,headings):
            arrow=("  ▼" if state[1] else "  ▲") if col==state[0] else ""
            tree.heading(col,text=name+arrow,command=lambda c=col:change(c))
    def change(col):
        state[:]=[col,not state[1] if col==state[0] else False]
        update(); refresh()
    update()
    return state


def mac_light_application():
    """Use Cocoa's application-local Aqua appearance, without modifying defaults.

    Called on the main thread after Tk has created its NSApplication, and
    before creating any widgets. No PyObjC dependency is required.
    """
    if sys.platform != "darwin":
        return False
    import ctypes as c
    try:
        appkit = c.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
        objc = c.CDLL("/usr/lib/libobjc.A.dylib")
        ptr = c.c_void_p
        objc.objc_getClass.argtypes = [c.c_char_p]
        objc.objc_getClass.restype = ptr
        objc.sel_registerName.argtypes = [c.c_char_p]
        objc.sel_registerName.restype = ptr
        sel = objc.sel_registerName
        # objc_msgSend must have the correct signature for each call,
        # especially when running on Apple Silicon.
        send = c.CFUNCTYPE(ptr, ptr, ptr)(("objc_msgSend", objc))
        send_arg = c.CFUNCTYPE(ptr, ptr, ptr, ptr)(("objc_msgSend", objc))
        responds = c.CFUNCTYPE(c.c_bool, ptr, ptr, ptr)(("objc_msgSend", objc))
        set_arg = c.CFUNCTYPE(None, ptr, ptr, ptr)(("objc_msgSend", objc))
        app_class = objc.objc_getClass(b"NSApplication")
        appearance_class = objc.objc_getClass(b"NSAppearance")
        aqua_name = ptr.in_dll(appkit, "NSAppearanceNameAqua")
        if not app_class or not appearance_class or not aqua_name.value:
            return False
        app = send(app_class, sel(b"sharedApplication"))
        if not app or not responds(app, sel(b"respondsToSelector:"), sel(b"setAppearance:")):
            return False
        appearance = send_arg(appearance_class, sel(b"appearanceNamed:"), aqua_name)
        if not appearance:
            return False
        set_arg(app, sel(b"setAppearance:"), appearance)
        return True
    except (OSError, AttributeError, ValueError):
        # Older macOS/Tk: the per-window Tk compatibility path remains.
        return False


def mac_light_window(window, tcl_error):
    """Tk 9 and Tk 8.6 use different APIs. Retry when the NSWindow maps."""
    if window.tk.call("tk", "windowingsystem") != "aqua":
        return

    def apply():
        try:
            window.wm_attributes("-appearance", "light")
        except tcl_error:
            try:
                window.tk.call("::tk::unsupported::MacWindowStyle", "appearance", window._w, "aqua")
            except tcl_error:
                pass

    def mapped(event):
        if event.widget is window:
            apply()

    apply()
    window.bind("<Map>", mapped, add="+")



def main():
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog, font as tkfont

    BG="#F3F6F5"; WHITE="#FFFFFF"; INK="#17312F"; MUTED="#5E7371"
    ACCENT="#126D65"; LIGHT="#E2F1ED"; LINE="#DCE6E2"; RED="#AA403D"; GREEN="#166554"
    PALE_GREEN="#E7F5EF"; PALE_ORANGE="#FFF3DC"; PALE_RED="#FBE9E7"; PALE_BLUE="#EAF1F7"
    root = tk.Tk(className="NihongoVerbes")
    aqua = root.tk.call("tk","windowingsystem") == "aqua"
    if aqua:
        root.withdraw()
        mac_light_application()
    families=set(tkfont.families(root))
    FONT=next((f for f in ("Inter","Helvetica Neue","DejaVu Sans","Arial") if f in families),"TkDefaultFont")

    def light_window(window):
        mac_light_window(window, tk.TclError)

    def popup(title,bg=WHITE):
        window = tk.Toplevel(root,bg=bg)
        light_window(window)
        window.title(title)
        window.transient(root)
        return window

    light_window(root)
    root.title("Nihongo · Verbes "+APP_VERSION)
    app_icon=None
    try:
        icon_path=ROOT/"nihongo-icon.png"
        if icon_path.exists():
            app_icon=tk.PhotoImage(file=str(icon_path));root.iconphoto(True,app_icon)
    except tk.TclError: pass
    screen_w,screen_h=root.winfo_screenwidth(),root.winfo_screenheight()
    root.geometry(f"{min(1180,max(860,screen_w-120))}x{min(820,max(620,screen_h-150))}")
    root.minsize(760,580)
    try: root.wm_aspect(4,3,16,9)
    except tk.TclError: pass
    root.configure(bg=BG)
    style = ttk.Style(root); style.theme_use("clam")
    style.configure(".",font=(FONT,11),foreground=INK,background=BG,
                    selectbackground=LIGHT,selectforeground=INK)
    style.map(".",selectbackground=[("!focus",LIGHT)],selectforeground=[("!focus",INK)])
    style.configure("TCombobox",padding=6,fieldbackground=WHITE,background=WHITE,
                    foreground=INK,arrowcolor=ACCENT,bordercolor=LINE)
    style.map("TCombobox",fieldbackground=[("disabled",BG),("readonly","focus",LIGHT),("readonly",WHITE)],
              foreground=[("disabled",MUTED),("readonly",INK)],
              background=[("disabled",BG),("pressed",LIGHT),("active",BG)],
              arrowcolor=[("disabled",MUTED)],bordercolor=[("focus",ACCENT)])
    for option,color in (("background",WHITE),("foreground",INK),
                         ("selectBackground",LIGHT),("selectForeground",INK)):
        root.option_add(f"*TCombobox*Listbox.{option}",color)
    style.configure("Treeview",rowheight=34,background=WHITE,fieldbackground=WHITE,
                    foreground=INK,borderwidth=0,font=(FONT,11))
    style.configure("Treeview.Heading",background="#DFEBE8",foreground=INK,relief="flat",font=(FONT,10,"bold"),padding=(8,8))
    style.map("Treeview.Heading",background=[("active","#CDE2DE")])
    style.map("Treeview",background=[("selected","!background",ACCENT),("selected",LIGHT)],
              foreground=[("selected","!background",WHITE),("selected",INK)],
              bordercolor=[("focus",ACCENT)])
    style.configure("TScrollbar",background="#CBD6DC",troughcolor=BG,arrowcolor=INK,arrowsize=13)
    style.map("TScrollbar",background=[("pressed","#9AADB7"),("active","#B5C4CC")])
    for name,bg,fg,active,padding in (
        ("Action",LIGHT,ACCENT,"#CCE2DE",(14,9)),
        ("Primary",ACCENT,WHITE,"#0E5551",(14,9)),
        ("Nav",INK,WHITE,"#284555",(12,10)),
        ("Current.Nav",LIGHT,INK,"#CCE2DE",(12,10)),
    ):
        button_style = f"{name}.TButton"
        style.configure(button_style,background=bg,foreground=fg,padding=padding,
                        width=0,borderwidth=0,relief="flat",font=(FONT,10,"bold"))
        style.map(button_style,background=[("disabled",BG),("pressed",active),("active",active)],
                  foreground=[("disabled",MUTED)],lightcolor=[],darkcolor=[])

    for name,bg in (("TCheckbutton",BG),("Card.TCheckbutton",WHITE)):
        style.configure(name,background=bg,foreground=INK,font=(FONT,10),
                        indicatorbackground=WHITE,indicatorforeground=ACCENT)
        style.map(name,background=[("active",bg),("disabled",bg)],
                  indicatorbackground=[("disabled",BG),("pressed",LIGHT)])
    try: trainer = Trainer()
    except Exception as e:
        messagebox.showerror("Impossible de démarrer",str(e),parent=root); root.destroy(); return

    kanji_dictionary=read_kanji()
    def hover_kanji(widget,character_at=None,enabled=lambda:True):
        if getattr(widget,"kanji_hover_bound",False): return widget
        widget.kanji_hover_bound=True
        tooltip=None
        current_character=None
        def label_character(event):
            font=tkfont.Font(root=root,font=widget.cget("font"))
            wrap=widget.winfo_pixels(str(widget.cget("wraplength")))
            words=wrapped_label_lines(str(widget.cget("text")),wrap,font.measure)
            line_height=font.metrics("linespace")
            anchor=str(widget.cget("anchor"))
            vertical_padding=int(widget.cget("pady"))+int(widget.cget("borderwidth"))
            top=vertical_padding if anchor in ("n","nw","ne") else max(vertical_padding,widget.winfo_height()-vertical_padding-len(words)*line_height) if anchor in ("s","sw","se") else max(vertical_padding,(widget.winfo_height()-len(words)*line_height)//2)
            line=(event.y-top)//line_height
            if not 0<=line<len(words): return None
            text=words[line]
            padding=int(widget.cget("padx"))+int(widget.cget("borderwidth"))
            width=font.measure(text)
            block_width=max(font.measure(word) for word in words)
            left=padding if anchor in ("w","nw","sw") else widget.winfo_width()-padding-block_width if anchor in ("e","ne","se") else max(padding,(widget.winfo_width()-block_width)//2)
            justify=str(widget.cget("justify"))
            left+=(block_width-width) if justify=="right" else (block_width-width)//2 if justify=="center" else 0
            return character_at_x(text,event.x-left,font)
        def character_at_x(text,x,font):
            return next((character for index,character in enumerate(text)
                         if font.measure(text[:index])<=x<font.measure(text[:index+1])),None)
        def hide(_event=None):
            nonlocal tooltip,current_character
            if tooltip is not None:
                tooltip.destroy(); tooltip=None
            current_character=None
        def motion(event):
            nonlocal tooltip,current_character
            if not enabled():
                hide()
                return
            character=(character_at or label_character)(event)
            if character==current_character: return
            hide()
            if not character or not ("一"<=character<="龯" or character in kanji_dictionary): return
            current_character=character
            tooltip=tk.Toplevel(widget)
            tooltip.overrideredirect(True)
            light_window(tooltip)
            panel=frame(tooltip,WHITE,highlightbackground=LINE,highlightthickness=1)
            panel.pack()
            info=kanji_dictionary.get(character,{"sens":"Fiche à compléter","on":"","kun":""})
            label(panel,f"{character} · {info['sens']}",size=12,bold=True,bg=WHITE,kanji_hover=False).pack(anchor="w",padx=12,pady=(9,4))
            for title,key in (("On","on"),("Nom du radical" if character=="亻" else "Kun","kun")):
                if info[key]:
                    label(panel,f"{title} : {info[key]}",size=11,bg=WHITE).pack(anchor="w",padx=12)
                    label(panel,roman_title(kana_romaji(info[key])),size=9,color=MUTED,bg=WHITE).pack(anchor="w",padx=12,pady=(0,5))
            tooltip.update_idletasks()
            left=max(0,min(event.x_root+14,root.winfo_screenwidth()-tooltip.winfo_reqwidth()))
            top=event.y_root+20
            if top+tooltip.winfo_reqheight()>root.winfo_screenheight(): top=event.y_root-tooltip.winfo_reqheight()-12
            tooltip.geometry(f"+{left}+{max(0,top)}")
        widget.bind("<Motion>",motion,add="+")
        widget.bind("<Leave>",hide,add="+")
        widget.bind("<Unmap>",hide,add="+")
        widget.bind("<Destroy>",hide,add="+")
        widget.hide_kanji_tooltip=hide
        return widget

    def frame(parent,bg=BG,**kw): return tk.Frame(parent,bg=bg,**kw)
    def label(parent,text="",size=11,bold=False,color=INK,bg=BG,kanji_hover=True,**kw):
        widget=tk.Label(parent,text=text,font=(FONT,size,"bold" if bold else "normal"),fg=color,bg=bg,**kw)
        if kanji_hover and any("一"<=character<="龯" for character in str(text)): hover_kanji(widget)
        return widget
    def button(parent,text,cmd,primary=False):
        return ttk.Button(parent,text=text,command=cmd,cursor="hand2",
                          style="Primary.TButton" if primary else "Action.TButton")
    def entry(parent,var=None):
        return tk.Entry(parent,textvariable=var,font=(FONT,14),bg=WHITE,fg=INK,insertbackground=INK,
                        selectbackground=ACCENT,selectforeground=WHITE,
                        readonlybackground=LIGHT,disabledbackground=BG,disabledforeground=MUTED,
                        relief="solid",bd=1,highlightthickness=1,highlightcolor=ACCENT,highlightbackground=LINE)
    def check(parent,text,var,bg=BG,command=None):
        return ttk.Checkbutton(parent,text=text,variable=var,command=command,cursor="hand2",
                               style="Card.TCheckbutton" if bg==WHITE else "TCheckbutton")
    def combo(parent,var,values,width=24):
        c=ttk.Combobox(parent,textvariable=var,values=values,state="readonly",width=width)
        return c

    header=frame(root,INK); header.pack(fill="x")
    brand=frame(header,INK); brand.pack(side="left",padx=24,pady=14)
    label(brand,"日本語  Nihongo",size=17,bold=True,color=WHITE,bg=INK).pack(anchor="w")
    label(brand,"Verbes · entraînement personnel",size=10,color="#B5CDCF",bg=INK).pack(anchor="w")
    nav=frame(header,INK); nav.pack(side="right",padx=20)
    navbuttons={}
    syncbar=frame(root); syncbar.pack(fill="x",padx=24,pady=(5,0))
    sync_label=label(syncbar,f"{len(trainer.verbs)} verbes disponibles · synchronisation prête",size=10,color=MUTED)
    sync_label.pack(side="left",anchor="w")
    sync_button=button(syncbar,"Actualiser le catalogue",lambda: start_sync())
    sync_button.pack(side="right")
    update_button=button(syncbar,"Mettre à jour l’appli",lambda: start_update())
    update_button.pack(side="right",padx=7)
    update_results=queue.Queue()
    def start_update():
        update_button.configure(state="disabled",text="Recherche…")
        def worker():
            try: update_results.put((True,update_app()))
            except Exception as e: update_results.put((False,str(e)))
        threading.Thread(target=worker,daemon=True).start()
        root.after(100,poll_update)
    def poll_update():
        try: ok,result=update_results.get_nowait()
        except queue.Empty:
            root.after(150,poll_update); return
        update_button.configure(state="normal",text="Mettre à jour l’appli")
        if ok:
            if result:
                messagebox.showinfo("Mise à jour","Les fichiers de l’application ont été actualisés. Ferme puis rouvre Nihongo Verbes pour lancer la nouvelle version.",parent=root)
            else:
                messagebox.showinfo("Mise à jour","Tu as déjà la dernière version.",parent=root)
        else:
            messagebox.showwarning("Mise à jour indisponible",str(result),parent=root)
    sync_results=queue.Queue()
    syncing=False
    refresh_bank=None;refresh_learning=None;bank_filter_var=None
    refresh_stats=None
    def start_sync():
        nonlocal syncing
        if syncing:return
        syncing=True
        sync_button.configure(state="disabled")
        sync_label.configure(text="Recherche des nouveaux verbes…")
        def worker():
            try: sync_results.put((True,fetch_remote()))
            except Exception as e: sync_results.put((False,str(e)))
        threading.Thread(target=worker,daemon=True).start()
        root.after(100,poll_sync)
    def poll_sync():
        nonlocal syncing
        try: success,result=sync_results.get_nowait()
        except queue.Empty:
            root.after(150,poll_sync); return
        syncing=False; sync_button.configure(state="normal")
        if success:
            try:
                new,changed=trainer.apply_remote(result)
                msg=(f"+{new} nouveaux verbes · " if new else "")+f"{len(trainer.verbs)} verbes · synchronisé"
                sync_label.configure(text=msg,fg=ACCENT)
                if active=="bank" and refresh_bank: refresh_bank()
            except (OSError,ValueError) as exc:
                sync_label.configure(text=f"Cache non actualisé · {len(trainer.verbs)} verbes locaux",fg=MUTED)
        else:
            sync_label.configure(text=f"Hors ligne / accès GitHub indisponible · {len(trainer.verbs)} verbes",fg=MUTED)
    cloudbar=frame(root); cloudbar.pack(fill="x",padx=24,pady=(3,0))
    cloudlabel=label(cloudbar,"Progression : appareil associé" if trainer.token else "Progression : locale · associer pour synchroniser",size=10,color=MUTED)
    cloudlabel.pack(side="left")
    cloudbutton=button(cloudbar,"Relier GitHub",lambda: pairing()); cloudbutton.pack(side="right")
    button(cloudbar,"Synchroniser la progression",lambda: start_cloud()).pack(side="right",padx=7)
    cloudresults=queue.Queue(); cloudbusy=False;cloud_result_ok=False
    def start_cloud():
        nonlocal cloudbusy,cloud_result_ok
        if not trainer.token or cloudbusy:return
        cloudbusy=True;cloud_result_ok=False;cloudlabel.configure(text="Synchronisation de ta progression…")
        payload=trainer.cloud_payload()
        token=trainer.token
        def work():
            try:cloudresults.put((True,cloud_sync.request(token,"/api/sync",payload),payload,None))
            except Exception as e:cloudresults.put((False,str(e),payload,None))
        threading.Thread(target=work,daemon=True).start();root.after(150,poll_cloud)
    def poll_cloud():
        nonlocal cloudbusy,cloud_result_ok
        try: ok,result,payload,digest=cloudresults.get_nowait()
        except queue.Empty:root.after(150,poll_cloud);return
        cloudbusy=False
        if ok:
            try:
                trainer.apply_cloud(result,payload["events"],payload["custom"],payload["settings"] is not None,payload["changed"])
                cloud_result_ok=True
                if digest:trainer.cloud["vocab_digest"]=digest;trainer.save()
                cloudlabel.configure(text="Progression synchronisée"+(f" · {len(trainer.cloud['pending'])} en attente" if trainer.cloud["pending"] else ""),fg=ACCENT)
                # Refresh other views only; never interrupt the active question.
                if active=="bank" and refresh_bank:refresh_bank()
                if active=="learning" and refresh_learning:refresh_learning()
                if trainer.cloud["pending"] or trainer.cloud["custom_dirty"] or trainer.cloud.get("settings_dirty") or ("learning" in result and learning_sync.pending(trainer.learning_records)):root.after(200,start_cloud)
            except Exception:cloudlabel.configure(text="Progression : synchronisation à réessayer",fg=MUTED)
        else:
            pending=len(trainer.cloud["pending"])
            cloudlabel.configure(text=f"Non synchronisé · {pending} réponse(s) en attente" if pending else "Non synchronisé · données locales",fg=MUTED)
    def pairing():
        pop=popup("Associer cet appareil")
        panel=frame(pop,WHITE);panel.pack(padx=22,pady=20)
        label(panel,"Progression commune",size=18,bold=True,bg=WHITE).pack(anchor="w")
        label(panel,"Saisis propriétaire/dépôt:jeton GitHub (dépôt privé de progression uniquement).",size=11,bg=WHITE,wraplength=440,justify="left").pack(anchor="w",pady=10)
        token=tk.StringVar();field=entry(panel,token);field.configure(show="•",width=40);field.pack(fill="x",pady=(10,6),ipady=4)
        info=label(panel,"Tes résultats locaux seront fusionnés lors de la première association.",size=10,bg=WHITE,wraplength=440,justify="left");info.pack(anchor="w")
        def connect():
            value=token.get().strip()
            from git_progress import parse
            try:
                repo,_=parse(value)
                if trainer.token and parse(trainer.token)[0].lower()!=repo.lower():raise ValueError("Ce profil est déjà lié à un autre dépôt.")
            except ValueError as e:info.configure(text=str(e));return
            action.configure(state="disabled");info.configure(text="Connexion…")
            q=queue.Queue()
            def work():
                try:q.put((True,cloud_sync.request(value,"/api/sync")))
                except Exception as e:q.put((False,str(e)))
            threading.Thread(target=work,daemon=True).start()
            def check():
                if not pop.winfo_exists():return
                try:ok,res=q.get_nowait()
                except queue.Empty:pop.after(150,check);return
                if not ok:info.configure(text=res);action.configure(state="normal");return
                try:trainer.enable_cloud(value,res)
                except Exception as e:info.configure(text=str(e));action.configure(state="normal");return
                token.set("");pop.destroy();start_cloud()
            pop.after(100,check)
        action=button(panel,"Associer cet ordinateur",connect,True);action.pack(fill="x",pady=(12,0))
        if trainer.token:button(panel,"Synchroniser maintenant",lambda:(pop.destroy(),start_cloud())).pack(fill="x",pady=5)
    def periodic_cloud():
        start_cloud()
        pending=bool(trainer.cloud["pending"] or trainer.cloud["custom_dirty"] or trainer.cloud.get("settings_dirty") or learning_sync.pending(trainer.learning_records))
        root.after(15000 if pending else 60000,periodic_cloud)
    content_host=frame(root); content_host.pack(fill="both",expand=True,padx=24,pady=18)
    content=None
    page_frames={}
    active=""; current=None; answered=False; total=0; hits=0
    settings=trainer.state["settings"]
    selection=tk.StringVar(value=settings.get("selection","Mes essentiels"))
    if selection.get() not in FILTERS: selection.set(FILTERS[0])
    source_mode=tk.StringVar(value=settings.get("source","Mélange dictionnaire / MASU"))
    if source_mode.get() not in SOURCES: source_mode.set("Mélange dictionnaire / MASU")
    length=tk.StringVar(value=settings.get("length","10"))
    if length.get() not in ("5","10","20","Libre"): length.set("10")
    vocab_rate=tk.StringVar(value=settings.get("vocab_rate","20 %"))
    if vocab_rate.get() not in VOCAB_RATES: vocab_rate.set("20 %")
    only_errors=tk.BooleanVar(value=False)
    form_vars={k:tk.BooleanVar(value=k in settings.get("targets",list(CORE))) for k in FORMS}
    preferences=trainer.state.get("native_preferences",{})
    group_vars={k:tk.BooleanVar(value=k in preferences.get("groups",[1,2,3])) for k in GROUPS}
    question_script=tk.StringVar(value=preferences.get("question_script","Romaji"))
    answer_script=tk.StringVar(value=preferences.get("answer_script",ANSWER_SCRIPTS[0]))
    if question_script.get() in ("Mixte","Hiragana"): question_script.set("Kanji + furigana")
    if question_script.get()=="Kanji / kana": question_script.set("Kanji seuls")
    if question_script.get() not in SCRIPTS: question_script.set(SCRIPTS[0])
    if answer_script.get() not in ANSWER_SCRIPTS: answer_script.set(ANSWER_SCRIPTS[0])
    topic=tk.StringVar(value=preferences.get("topic",TARGETED[0]))
    if topic.get() not in TARGETED: topic.set(TARGETED[0])
    mode=tk.StringVar(value=preferences.get("mode","optimized"))
    if mode.get() not in ("optimized","targeted","manual"): mode.set("optimized")
    optimized_duration=tk.StringVar(value=preferences.get("optimized_duration","Moyenne"))
    if optimized_duration.get() not in ("Courte","Moyenne","Optimale"): optimized_duration.set("Moyenne")
    session_message=tk.StringVar()

    def save_settings():
        trainer.state["native_preferences"]={"groups":[k for k,v in group_vars.items() if v.get()],
                                             "question_script":question_script.get(),"answer_script":answer_script.get(),
                                             "mode":mode.get(),"topic":topic.get(),"optimized_duration":optimized_duration.get()}
        trainer.mark_settings({"selection":selection.get(),"source":source_mode.get(),"length":length.get(),"vocab_rate":vocab_rate.get(),
             "targets":[k for k,v in form_vars.items() if v.get() and k!="group"]})
        try: trainer.save()
        except OSError as e: messagebox.showerror("Sauvegarde impossible",str(e),parent=root)

    def switch(page):
        nonlocal active,current,answered,content
        if active=="train" and page!="train":
            save_settings()
        active=page
        for k,b in navbuttons.items():
            b.configure(style="Current.Nav.TButton" if k==page else "Nav.TButton")
        if content is not None: content.pack_forget()
        # A training session has its own transient state; lists and charts are safe to cache.
        if page in ("train","learning") and page in page_frames:
            page_frames.pop(page).destroy()
        if page in page_frames:
            content=page_frames[page]
            content.pack(fill="both",expand=True)
            if page=="bank" and refresh_bank: refresh_bank()
            if page=="stats" and refresh_stats: refresh_stats()
            return
        content=frame(content_host)
        page_frames[page]=content
        content.pack(fill="both",expand=True)
        if page=="train": current=None; answered=False; train_page()
        elif page=="bank": bank_page()
        elif page=="learning": learning_page()
        else: stats_page()
    for page,name in [("train","Conjugaison"),("learning","Vocabulaire"),("bank","Mes verbes"),("stats","Progression")]:
        b=ttk.Button(nav,text=name,command=lambda p=page:switch(p),style="Nav.TButton",cursor="hand2")
        b.pack(side="left",padx=3); navbuttons[page]=b

    def program_dialog():
        dialog=popup("Mon programme", BG)
        dialog.grab_set()
        body=frame(dialog);body.pack(fill="both",expand=True,padx=18,pady=12)
        p=trainer.learning.get("program") or {}
        presets={"Programme actuel (sans filtre)":"legacy","Débutant · 100 verbes":"beginner","Vie quotidienne · jusqu’à 500":"daily","Catalogue complet":"all","Niveaux JLPT indicatifs":"jlpt"}
        initial=p.get("preset","legacy" if trainer.personal_verbs() else "beginner")
        preset=tk.StringVar(value=next(k for k,v in presets.items() if v==initial))
        label(body,"Mon programme",size=20,bold=True).pack(anchor="w")
        combo(body,preset,list(presets),42).pack(fill="x",pady=5)
        levels={t:tk.BooleanVar(value=t in p.get("levels",["N5"])) for t in program.LEVELS}
        line=frame(body);line.pack(fill="x")
        for t,var in levels.items():check(line,f"{t} ({len(program.selected(trainer.verbs.values(),trainer.discovery_metadata,'jlpt',[t]))})",var).pack(side="left")
        info=label(body,"",size=10,color=MUTED);info.pack(anchor="w")
        def refresh_count(*_):
            n=len(program.selected(trainer.verbs.values(),trainer.discovery_metadata,presets[preset.get()],[t for t,v in levels.items() if v.get()]))
            info.configure(text=f"{n} verbes disponibles · niveaux et fréquence indicatifs")
        preset.trace_add("write",refresh_count)
        for v in levels.values():v.trace_add("write",refresh_count)
        refresh_count()
        label(body,"Compétences à travailler",bold=True).pack(anchor="w",pady=(8,3))
        keys=[t for t in QUESTION_LABELS if t!="group"]
        vars={t:tk.BooleanVar(value=t in p.get("forms",[*CORE,*VOCAB])) for t in keys}
        grid=frame(body);grid.pack(fill="x")
        names={**FORMS,"fr_ja":"Français → japonais","ja_fr":"Japonais → français"}
        for i,t in enumerate(keys):check(grid,names[t],vars[t]).grid(row=i//2,column=i%2,sticky="w",padx=(0,12))
        toggle=frame(body);toggle.pack(fill="x")
        button(toggle,"Bases",lambda:[v.set(t in (*CORE,*VOCAB)) for t,v in vars.items()]).pack(side="left")
        button(toggle,"Toutes",lambda:[v.set(True) for v in vars.values()]).pack(side="left",padx=4)
        limit=tk.StringVar(value=str(trainer.learning["limit"]))
        line=frame(body);line.pack(fill="x",pady=5)
        label(line,"Nouveaux verbes / jour").pack(side="left")
        combo(line,limit,[str(n) for n in range(21)],5).pack(side="right")
        def forms():return [t for t,v in vars.items() if v.get()]
        def save_program():
            chosen=presets[preset.get()];lv=[t for t,v in levels.items() if v.get()]
            if not forms() or (chosen=="jlpt" and not program.selected(trainer.verbs.values(),trainer.discovery_metadata,chosen,lv)):
                messagebox.showinfo("Programme","Choisis au moins une compétence et, si nécessaire, un niveau.",parent=dialog);return
            trainer.learning["program"]={"preset":chosen,"levels":lv,"forms":forms()};trainer.learning["limit"]=int(limit.get());trainer.save()
            dialog.destroy();switch("learning");root.after(100,start_cloud)
        button(body,"Enregistrer mon programme",save_program,True).pack(fill="x",pady=5)
        def choose_known():
            dialog.destroy();switch("bank");bank_filter_var.set("Catalogue complet");refresh_bank()
        button(body,"Choisir mes verbes connus",choose_known).pack(fill="x",pady=(0,4))
        label(body,"Déclarer des niveaux déjà maîtrisés",bold=True).pack(anchor="w",pady=(8,3))
        label(body,"Utilise les compétences cochées plus haut, puis choisis les niveaux à valider.",size=10,color=MUTED,wraplength=520,justify="left").pack(anchor="w")
        bulk={t:tk.BooleanVar(value=False) for t in program.LEVELS}
        row=frame(body);row.pack(fill="x")
        for t,var in bulk.items():check(row,f"{t} ({len(program.selected(trainer.verbs.values(),trainer.discovery_metadata,'jlpt',[t]))})",var).pack(side="left")
        status=label(body,"",color=MUTED,size=10);status.pack(anchor="w")
        def mastery(value):
            words=program.selected(trainer.verbs.values(),trainer.discovery_metadata,"jlpt",[t for t,v in bulk.items() if v.get()])
            if not words or not forms():status.configure(text="Sélectionne des niveaux renseignés et des compétences.");return
            trainer.declare(words,forms(),value);status.configure(text=f"{len(words)} verbes : compétences "+("déclarées" if value else "réactivées"));root.after(100,start_cloud)
        def reset():
            if messagebox.askyesno("Réactiver","Réactiver toutes les compétences déclarées ? Les réponses sont conservées.",parent=dialog):
                for key in trainer.learning.get("mastery",{}):trainer.learning["mastery"][key]=False
                trainer.save();status.configure(text="Compétences réactivées.");root.after(100,start_cloud)
        row=frame(body);row.pack(fill="x")
        button(row,"Déclarer maîtrisées",lambda:mastery(True)).pack(side="left")
        button(row,"Réactiver",lambda:mastery(False)).pack(side="left",padx=4)
        button(body,"Réactiver toutes les déclarations",reset).pack(anchor="w",pady=5)
        dialog.bind("<Escape>",lambda e:dialog.destroy())
    button(nav,"Mon programme",program_dialog).pack(side="right",padx=3)

    def learning_page():
        nonlocal refresh_learning
        page=content
        # Home and focused study views share the same settings and session state.
        head=frame(content); head.pack(fill="x",pady=(0,8))
        title=label(head,"Vocabulaire",size=22,bold=True)
        title.pack(side="left")
        home_button=button(head,"← Vocabulaire",lambda:show_home())
        canvas=tk.Canvas(content,bg=BG,highlightthickness=0)
        scrollbar=ttk.Scrollbar(content,command=canvas.yview)
        scrollbar.pack(side="right",fill="y"); canvas.pack(side="left",fill="both",expand=True)
        canvas.configure(yscrollcommand=scrollbar.set)
        body=frame(canvas)
        body_window=canvas.create_window((0,0),window=body,anchor="nw")
        body.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(body_window,width=e.width))
        scopes={"Mes verbes":"personal","Confirmés":"confirmed","Découverts / confirmés":"learned","À échéance":"due","Tous les verbes appris":"all"}
        scope=tk.StringVar(value="Mes verbes")
        series_length=tk.StringVar(value="Moyenne")
        vocab_durations={"Courte":"short","Moyenne":"medium","Optimale":"optimal"}
        directions={"Français → japonais":"fr_ja","Japonais → français":"ja_fr","Les deux sens":"both"}
        direction=tk.StringVar(value="Français → japonais")
        limit=tk.StringVar(value=str(trainer.learning["limit"]))
        daily=False
        discovery_cap=None; discovery_before=set(); discovery_day=None;discovery_shown=None;quota_waiting=False
        guided_difficult=set()

        def wheel(event):
            if event.num==4: delta=-1
            elif event.num==5: delta=1
            else: delta=-1 if event.delta>0 else 1
            canvas.yview_scroll(delta,"units")
            return "break"
        def wheel_widgets(widget):
            if isinstance(widget,(tk.Frame,tk.Label,tk.Canvas)):
                for event in ("<MouseWheel>","<Button-4>","<Button-5>"):
                    widget.bind(event,wheel)
            for child in widget.winfo_children(): wheel_widgets(child)
        def layout_done():
            wheel_widgets(body)
            body.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all"))
        for event in ("<MouseWheel>","<Button-4>","<Button-5>"):
            canvas.bind(event,wheel)

        def clear(heading,home=False):
            for child in body.winfo_children(): child.destroy()
            title.configure(text=heading)
            if home: home_button.pack_forget()
            else: home_button.pack(side="right")
            canvas.yview_moveto(0)
        def panel(parent,bg=WHITE,**kwargs):
            return frame(parent,bg,highlightbackground=LINE,highlightthickness=1,**kwargs)
        style.configure("Learning.Horizontal.TProgressbar",background=ACCENT,troughcolor=LINE,
                        bordercolor=LINE,lightcolor=ACCENT,darkcolor=ACCENT,thickness=8)
        def progress(parent,current,total):
            track=ttk.Progressbar(parent,maximum=max(1,total),value=current,mode="determinate",
                                  style="Learning.Horizontal.TProgressbar")
            track.pack(fill="x",pady=(4,10))
        def primary_action(parent,text,command):
            control=button(parent,text,command,True)
            control.pack(fill="x",pady=(8,0))
            bind_enter(control,command); control.focus_set()
            return control
        def note(parent,text,bg=WHITE,color=MUTED):
            return label(parent,text,size=10,color=color,bg=bg,justify="left",anchor="w",wraplength=270)

        def draw_learning_icon(visual,kind,tone):
            # Small native pictograms, drawn at the actual display scale rather than using emoji.
            if kind=="discover":
                visual.create_rectangle(23,13,79,58,fill=WHITE,outline=tone,width=1)
                visual.create_rectangle(13,6,69,51,fill=WHITE,outline=tone,width=2)
                visual.create_text(41,28,text="語",font=(FONT,21,"bold"),fill=tone)
                visual.create_oval(73,36,99,62,fill=tone,outline=tone)
                visual.create_text(86,49,text="+",font=(FONT,16,"bold"),fill=WHITE)
            elif kind=="translate":
                for x,character in ((9,"A"),(77,"あ")):
                    visual.create_rectangle(x,11,x+35,52,fill=WHITE,outline=tone,width=2)
                    visual.create_text(x+17,31,text=character,font=(FONT,18,"bold"),fill=tone)
                visual.create_line(49,26,71,26,arrow="last",fill=tone,width=2)
                visual.create_line(72,39,50,39,arrow="last",fill=tone,width=2)
            else:
                visual.create_rectangle(14,9,91,61,fill=WHITE,outline=tone,width=2)
                visual.create_rectangle(14,9,91,22,fill=tone,outline=tone)
                for x in (34,72): visual.create_line(x,4,x,14,width=3,fill=tone)
                for y in (31,42,53):
                    visual.create_line(23,y,27,y+4,33,y-3,fill=tone,width=2)
                    visual.create_line(40,y,79,y,fill=tone,width=2)

        def show_home():
            nonlocal daily
            daily=False
            clear("Vocabulaire",True)
            questions=trainer.daily_questions()
            n=len({v.id for v,t in questions})
            remaining=len(trainer.discovery())
            caption=f"{n} à revoir · {remaining} à découvrir" if n or remaining else "Objectif du jour atteint"
            grid=frame(body); grid.pack(fill="x",pady=(0,12))
            choices=(("Session du jour",caption,start_daily,PALE_ORANGE,"#955D1C","session"),
                     ("Découvrir","Quantité au choix",show_discovery_setup,PALE_BLUE,"#356784","discover"),
                     ("Réviser","Français ↔ japonais",show_review_setup,PALE_GREEN,"#166554","translate"))
            for i,(name,description,command,bg,tone,icon) in enumerate(choices):
                grid.columnconfigure(i%2,weight=1,uniform="mode")
                tile=panel(grid,bg)
                tile.grid(row=0 if i==0 else 1,column=0 if i==0 else i-1,columnspan=2 if i==0 else 1,sticky="nsew",padx=(0,7 if i==1 else 0),pady=(0,8 if i==0 else 0))
                inner=frame(tile,bg); inner.pack(fill="both",expand=True,padx=14,pady=14)
                visual=tk.Canvas(inner,width=122,height=70,bg=bg,highlightthickness=0)
                visual.pack(anchor="w",pady=(0,9))
                draw_learning_icon(visual,icon,tone)
                label(inner,name,bold=True,size=15,bg=bg,color=INK).pack(anchor="w")
                label(inner,description,size=10,color=MUTED,bg=bg,justify="left",anchor="w").pack(anchor="w",pady=(5,11))
                if i==0:
                    today=trainer.discovered_today()
                    quota=trainer.learning["limit"]
                    count=f"{len(today)} (objectif : {quota})" if len(today)>quota else f"{len(today)} / {quota}"
                    label(inner,f"Découverts aujourd’hui · {count}",size=10,bold=True,color=tone,bg=bg).pack(anchor="w",pady=(0,4))
                    if today:
                        words=frame(inner,bg);words.pack(fill="x",pady=(0,8))
                        for j,v in enumerate(today):
                            word=frame(words,WHITE,highlightbackground=LINE,highlightthickness=1)
                            word.grid(row=j//3,column=j%3,sticky="nsew",padx=(0,5),pady=(0,5));words.columnconfigure(j%3,weight=1)
                            label(word,f"{roman_title(v.romaji)} · {v.japonais}",size=11,bold=True,bg=WHITE,wraplength=230,justify="left").pack(anchor="w",padx=8,pady=(5,0))
                            label(word,french_title(v.francais),size=10,color=MUTED,bg=WHITE,wraplength=230,justify="left").pack(anchor="w",padx=8,pady=(0,5))
                    else:label(inner,"Aucun pour l’instant.",size=10,color=MUTED,bg=bg).pack(anchor="w",pady=(0,8))
                button(inner,"Commencer",command,i==0).pack(side="bottom",fill="x")
            plan=panel(body);plan.pack(fill="x",pady=(0,10))
            details=frame(plan,WHITE);details.pack(side="left",fill="x",expand=True,padx=12,pady=8)
            label(details,"Mon programme",bold=True,bg=WHITE).pack(anchor="w")
            p=trainer.learning.get("program");n=sum(bool(v) for v in trainer.learning.get("mastery",{}).values())
            label(details,f"{len(trainer.program_verbs())} verbes · {len(p['forms'])} compétences · {n} déclarées maîtrisées" if p else "Choisis tes verbes et les formes à travailler.",size=10,color=MUTED,bg=WHITE).pack(anchor="w")
            button(plan,"Personnaliser",program_dialog).pack(side="right",padx=12,pady=8)
            footer=frame(body); footer.pack(fill="x")
            button(footer,"Réglages",show_preferences).pack(side="right")
            layout_done()

        def show_review_setup():
            clear("Réviser le vocabulaire")
            card=panel(body); card.pack(fill="x")
            inner=frame(card,WHITE); inner.pack(fill="x",padx=20,pady=16)
            title_row=frame(inner,WHITE); title_row.pack(fill="x",pady=(0,12))
            label(title_row,"Choisis ta série",size=17,bold=True,bg=WHITE).pack(side="left")
            direction_icon=label(title_row,"A → あ",size=19,bold=True,color=GREEN,bg=PALE_GREEN,padx=12,pady=6)
            direction_icon.pack(side="right")
            fields=frame(inner,WHITE); fields.pack(fill="x")
            fields.columnconfigure(1,weight=1)
            for row,(name,var,values) in enumerate((("Sens",direction,list(directions)),("Verbes",scope,list(scopes)),
                                                   ("Questions",series_length,[*vocab_durations,"10","20","50","Tous"]))):
                label(fields,name,size=11,bold=True,bg=WHITE).grid(row=row,column=0,sticky="w",padx=(0,14),pady=5)
                control=combo(fields,var,values,22); control.grid(row=row,column=1,sticky="ew",pady=5)
                if row==0: direction_control=control
                if row==1: selector=control
                if row==2: length_control=control
            scope_info=note(inner,""); scope_info.pack(fill="x",pady=8)
            launch=primary_action(inner,"Lancer la révision",lambda:review_vocabulary(directions[direction.get()]))
            edit_program=button(inner,"Modifier mon programme",program_dialog)
            def update_setup(_event=None):
                target=directions[direction.get()]
                direction_icon.configure(text={"fr_ja":"A → あ","ja_fr":"あ → A","both":"A ↔ あ"}[target])
                pairs=trainer.vocabulary_session(target,scopes[scope.get()],None)
                plan=vocabulary_session_options(pairs,trainer.stats,trainer.learning,allow_early=scopes[scope.get()]!="due")
                duration=vocab_durations.get(series_length.get())
                if duration:
                    info=f"{plan['due']} rappels à échéance · {plan['new']} non testés"
                    if not pairs:info="À jour ! Choisis Mes verbes pour continuer." if scopes[scope.get()]=="due" else "Aucun verbe disponible. Vérifie la sélection et les sens activés dans ton programme."
                    elif plan[duration]>plan["pending"]:info+=" · Complément de consolidation"
                    scope_info.configure(text=info+f"\nCourte : {plan['short']} · Moyenne : {plan['medium']} · Optimale : {plan['optimal']}\nRappels supplémentaires en cas d’erreur.")
                else:
                    scope_info.configure(text=f"{len(pairs)} questions disponibles · Révision manuelle.")
                launch.configure(state="normal" if (plan[duration] if duration else pairs) else "disabled")
                if not pairs and not edit_program.winfo_manager():edit_program.pack(fill="x",pady=(8,0))
                elif pairs:edit_program.pack_forget()
            for control in (direction_control,selector,length_control):
                control.bind("<<ComboboxSelected>>",update_setup)
            update_setup()
            secondary=frame(body); secondary.pack(fill="x",pady=10)
            button(secondary,"Verbes du jour",review_today).pack(side="left",padx=(0,6))
            if trainer.previous_discovery()[1]: button(secondary,"Dernière découverte",review_previous).pack(side="left",padx=(0,6))
            button(secondary,"Révision espacée complète",review_only).pack(side="left")
            layout_done()

        def show_preferences():
            clear("Préférences de découverte")
            settings=panel(body); settings.pack(fill="x")
            inner=frame(settings,WHITE); inner.pack(fill="x",padx=14,pady=10)
            label(inner,"Découverte : préférences",size=13,bold=True,bg=WHITE).pack(anchor="w",pady=(0,7))
            quota_row=frame(inner,WHITE); quota_row.pack(fill="x",pady=(0,6))
            label(quota_row,"Nouveaux verbes / jour",size=11,bg=WHITE).pack(side="left")
            ttk.Spinbox(quota_row,from_=0,to=20,width=4,textvariable=limit).pack(side="left",padx=8)
            def configure_limit():
                try: value=int(limit.get())
                except ValueError: value=-1
                if 0<=value<=20:
                    trainer.learning["limit"]=value; trainer.save(); show_preferences()
                else:
                    messagebox.showinfo("Quota","Choisis une valeur entre 0 et 20.",parent=root)
            button(quota_row,"Enregistrer",configure_limit).pack(side="left")
            priority_row=frame(inner,WHITE); priority_row.pack(fill="x")
            pending=[v for v in trainer.verbs.values() if not trainer.vocabulary_learned(v)]
            priority_choices={f"{roman_title(v.romaji)} · {french_title(v.francais)}":v for v in sorted(pending,key=lambda v:v.romaji)
                              if v.id not in trainer.learning["priority"]}
            placeholder="Choisir un verbe à découvrir…" if priority_choices else "Aucun autre verbe disponible"
            priority=tk.StringVar(value=placeholder)
            label(priority_row,"À découvrir en priorité",size=11,bg=WHITE).pack(side="left",padx=(0,8))
            priority_menu=combo(priority_row,priority,[placeholder,*priority_choices],24)
            priority_menu.pack(side="left",fill="x",expand=True,padx=(0,6))
            def add_priority():
                if priority.get() in priority_choices:
                    trainer.prioritize(priority_choices[priority.get()]); show_preferences()
            add=button(priority_row,"Prioriser",add_priority); add.pack(side="left")
            add.configure(state="disabled")
            priority_menu.bind("<<ComboboxSelected>>",lambda e:add.configure(state="normal" if priority.get() in priority_choices else "disabled"))
            if not priority_choices: priority_menu.configure(state="disabled")
            layout_done()

        def study_card(heading,caption,done=None,total=None):
            clear(heading)
            surface=panel(body); surface.pack(fill="x")
            card=frame(surface,WHITE); card.pack(fill="x",padx=20,pady=16)
            label(card,caption,size=11,bold=True,color=ACCENT,bg=WHITE,anchor="w").pack(fill="x")
            if done is not None: progress(card,done,total)
            else: label(card,"",size=4,bg=WHITE).pack()
            return card
        def with_fresh_quota(action):
            nonlocal quota_waiting
            if quota_waiting:return
            if not trainer.token:action();return
            quota_waiting=True
            clear("Synchronisation")
            card=panel(body);card.pack(fill="x")
            label(card,"Vérification des découvertes synchronisées…",bg=WHITE,bold=True,wraplength=500).pack(padx=20,pady=20)
            layout_done()
            if not cloudbusy:start_cloud()
            def wait():
                nonlocal quota_waiting
                if active!="learning" or not page.winfo_exists() or title.cget("text")!="Synchronisation":
                    quota_waiting=False;return
                if cloudbusy:root.after(100,wait);return
                quota_waiting=False
                if cloud_result_ok or messagebox.askyesno("Synchronisation indisponible","Continuer avec le quota local ? Les découvertes faites sur un autre appareil peuvent manquer.",parent=root):
                    action()
                else:show_home()
            root.after(100,wait)

        def on_cloud_learning():
            if not page.winfo_exists() or quota_waiting:return
            if title.cget("text")=="Vocabulaire" and not home_button.winfo_manager():
                show_home()
            elif discovery_shown and title.cget("text") in ("Découverte","Mémoriser") and not any(v.id==discovery_shown for v in trainer.discovery(limit=current_discovery_cap())):
                show_discovery()

        def batch_history():
            return [v for v in trainer.discovered_today() if v.id not in discovery_before]

        def current_discovery_cap():
            # A manually chosen batch must not silently roll over to the next day.
            return discovery_cap if discovery_day==date.today() else None

        def open_discovery(extra=None):
            nonlocal discovery_cap,discovery_before,discovery_day,daily,discovery_shown
            daily=False
            today=date.today()
            discovery_before={v.id for v in trainer.discovered_today(today)}
            discovery_cap=None if extra is None else len(discovery_before)+extra
            discovery_day=today;discovery_shown=None
            guided_difficult.clear()
            show_discovery()

        def show_discovery_setup():
            clear("Découvrir")
            surface=panel(body);surface.pack(fill="x")
            card=frame(surface,WHITE);card.pack(fill="x",padx=20,pady=16)
            label(card,"Combien de nouveaux verbes ?",size=17,bold=True,bg=WHITE).pack(anchor="w")
            label(card,"Découverte libre. Ton objectif quotidien reste inchangé.",bg=WHITE,color=MUTED,wraplength=500).pack(anchor="w",pady=(4,12))
            amount=tk.StringVar(value="3")
            combo(card,amount,["1","3","5","10","15","20"],10).pack(anchor="w")
            primary_action(card,"Commencer",lambda:with_fresh_quota(lambda:open_discovery(int(amount.get()))))
            layout_done()

        def show_discovery(index=None):
            nonlocal discovery_shown
            candidates=trainer.discovery(limit=current_discovery_cap())
            history=batch_history()
            if index is None: index=len(history)
            if index>=len(history) and not candidates:
                discovery_shown=None
                card=study_card("Découverte","SÉANCE TERMINÉE")
                label(card,"Découverte terminée" if history else "Aucun nouveau verbe à découvrir",size=18,bold=True,bg=WHITE,wraplength=450).pack(pady=15)
                if history: label(card,"Retrouve maintenant les verbes sans aide, en les mélangeant à quelques mots connus.",bg=WHITE,wraplength=470,justify="left").pack(pady=(0,12))
                if history:
                    button(card,"← Verbe précédent",lambda:show_discovery(len(history)-1)).pack(pady=4)
                    primary_action(card,"Mémoriser ces verbes",practice_discovery)
                button(card,"Retour au vocabulaire",show_home).pack(pady=8)
                layout_done()
                return
            reviewing=index<len(history)
            v=history[index] if reviewing else candidates[0]
            discovery_shown=None if reviewing else v.id
            status=f"Verbe {index+1}/{len(history)} déjà découvert" if reviewing else f"Découverte · {len(candidates)} restant(s)"
            card=study_card("Découverte",status,len(history),len(history)+len(candidates))
            hover_kanji(label(card,v.japonais,size=34,bold=True,bg=WHITE,wraplength=540)).pack(pady=(2,3))
            label(card,f"{roman_title(v.romaji)} · {hiragana(v.romaji)}",size=14,color=MUTED,bg=WHITE).pack()
            label(card,french_title(v.francais),size=22,bold=True,bg=WHITE,wraplength=540).pack(pady=(6,8))
            label(card,f"{GROUPS[v.groupe]} · {LESSONS[v.lecon]}",bg=WHITE,size=10,color=MUTED).pack()
            metadata=trainer.discovery_metadata.get(v.id)
            if metadata:
                example=frame(card,LIGHT); example.pack(fill="x",pady=(12,4))
                label(example,f"{metadata['contexte']} · {metadata['difficulte']}",bg=LIGHT,size=10,color=MUTED).pack(anchor="w",padx=12,pady=(8,2))
                label(example,metadata['exemple'],bg=LIGHT,size=16,bold=True,wraplength=540,justify="left").pack(anchor="w",padx=12)
                label(example,metadata['traduction'],bg=LIGHT,size=12,wraplength=540,justify="left").pack(anchor="w",padx=12,pady=(2,8))
            mem=memory_tip(v,curated_only=True)
            if mem: label(card,mem[0]+" · "+mem[1],bg=LIGHT,color=INK,wraplength=540,justify="left").pack(fill="x",pady=8)
            if not metadata and extra_senses(v) and not mem:
                label(card,extra_senses(v)["note"],bg=LIGHT,wraplength=540,justify="left").pack(fill="x",pady=8)
            label(card,f"Forme polie : {display_form(v,'masu','Kanji + furigana')}    ·    TE : {display_form(v,'te','Kanji + furigana')}",bg=WHITE,size=12,wraplength=540).pack(pady=9)
            def introduce():
                show_initial_recall(v)
            navigation=frame(card,WHITE); navigation.pack(fill="x",pady=(4,0))
            previous=button(navigation,"← Précédent",lambda:show_discovery(index-1))
            previous.pack(side="left")
            if index==0: previous.configure(state="disabled")
            advance=(lambda:show_discovery(index+1)) if reviewing else introduce
            primary=button(navigation,"Verbe suivant →" if reviewing else "Essayer sans regarder  ↵",advance,True)
            primary.pack(side="right")
            bind_enter(primary,advance); primary.focus_set()
            if not reviewing:
                def known_word():
                    trainer.declare([v],VOCAB);root.after(100,start_cloud);show_discovery()
                button(card,"Je connais déjà ce verbe",known_word).pack(anchor="w",pady=5)
            layout_done()

        def show_initial_recall(v):
            coach=guided.RecallCoach()
            def finish():
                nonlocal discovery_shown
                if quota_waiting:return
                # Exposure is persisted only after trying recall or explicitly deferring it.
                # No score or spaced interval is awarded for this immediate practice.
                trainer.introduce(v,limit=current_discovery_cap())
                discovery_shown=None
                with_fresh_quota(show_discovery)
            def render():
                coach.reset()
                card=study_card("Mémoriser","RAPPEL ACTIF")
                label(card,french_prompt(v),size=26,bold=True,bg=WHITE,wraplength=520).pack(pady=(8,5))
                label(card,"Retrouve la forme dictionnaire, en romaji ou en japonais.",color=MUTED,bg=WHITE,wraplength=520).pack(pady=(0,10))
                value=tk.StringVar(); inp=entry(card,value); inp.pack(fill="x",ipady=7)
                response=hover_kanji(label(card,"",size=15,bg=WHITE,wraplength=520,justify="left"),enabled=lambda:coach.revealed); response.pack(fill="x",pady=8)
                controls=frame(card,WHITE); controls.pack(fill="x")
                def reveal(message):
                    guided_difficult.add(v.id)
                    mem=memory_tip(v,trainer.discovery_metadata.get(v.id))
                    response.configure(text=message+"\n"+roman_title(v.romaji)+" · "+v.japonais+("\n\n"+mem[0]+" : "+mem[1] if mem else ""),fg=GREEN)
                    inp.configure(state="disabled"); submit.pack_forget(); hint_button.pack_forget()
                    retry=button(controls,"Réessayer sans aide",render,True); retry.pack(side="left")
                    bind_enter(retry,render); retry.focus_set(); layout_done()
                def check():
                    if not value.get().strip(): inp.focus_set(); return
                    result=coach.check(answer_matches(value.get(),v,"fr_ja"))
                    if result=="independent":
                        response.configure(text="Bien joué ! Tu l’as retrouvé sans aide.",fg=GREEN)
                        inp.configure(state="disabled"); submit.pack_forget(); hint_button.pack_forget()
                        later.pack_forget()
                        nxt=button(controls,"Continuer",finish,True); nxt.pack(side="left")
                        bind_enter(nxt,finish); nxt.focus_set(); layout_done()
                    else: reveal("Bien, essaie une fois sans indice." if result=="assisted" else "Pas grave, regarde le mot puis réessaie.")
                def hint():
                    value_hint=coach.hint(v.romaji,recall_cue(v))
                    if coach.revealed: reveal("Voici le mot. Essaie ensuite de le retrouver sans aide.")
                    else: guided_difficult.add(v.id); response.configure(text="Indice : "+roman_title(value_hint),fg=MUTED); inp.focus_set()
                submit=button(controls,"Vérifier  ↵",check,True); submit.pack(side="left",padx=(0,6))
                hint_button=button(controls,"Indice",hint); hint_button.pack(side="left",padx=(0,6))
                later=button(controls,"À revoir plus tard",lambda:(guided_difficult.add(v.id),finish())); later.pack(side="right")
                bind_enter(inp,check); bind_enter(submit,check); inp.focus_set(); layout_done()
            render()
        def practice_discovery():
            nonlocal daily
            daily=False
            today=batch_history()
            older=[v for v in (*trainer.resume_verbs(),*trainer.verbs.values()) if v not in today and trainer.vocabulary_confirmed(v)]
            ids=guided.mixed_ids([v.id for v in today],[v.id for v in older],difficult=guided_difficult)
            queue=[(trainer.verbs[i],t) for i,t in ids]
            random.shuffle(queue)
            show_review(queue,{"target":None,"total":len(queue),"correct":0,"guided":True})
        def show_review(queue=None,session=None):
            if queue is None: queue=trainer.due_reviews()
            if session is None: session={"target":None,"total":len(queue),"correct":0}
            replay=session.get("replay")
            if replay:
                pairs=trainer.vocabulary_session(session["target"],session["scope"],None)
                choice=replay.choose(pairs,trainer.stats,trainer.learning,session["recent"],session["gap"])
                done=len(replay.first)+len(replay.replayed)
                session["total"]=replay.goal if choice else done
                queue=[choice] if choice else []
            before=len(queue);ids={v.id for v in trainer.program_verbs()};queue=[(v,t) for v,t in queue if v.id in ids and trainer.enabled(v,t)];session["total"]-=before-len(queue)
            heading="Vocabulaire" if session["target"] else "Révision"
            if not queue:
                card=study_card(heading,"SÉRIE TERMINÉE",session["total"],session["total"])
                title_text=f"{session['correct']} / {session['total']} réponses correctes" if session["total"] else "Aucun verbe à réviser"
                label(card,title_text,size=24,bold=True,bg=WHITE,wraplength=480).pack(pady=15)
                if session.get("guided"):
                    label(card,"Les prochaines révisions seront adaptées à tes réponses. Tu peux revenir plus tard.",bg=WHITE,wraplength=480,justify="left").pack(pady=(0,8))
                    primary_action(card,"Retour au vocabulaire",show_home)
                elif session.get("resume"):
                    remaining=len(trainer.discovery())
                    if remaining:
                        primary_action(card,f"Découvrir {remaining} nouveau(x) verbe(s)",lambda:with_fresh_quota(open_discovery))
                        button(card,"Retour au vocabulaire",show_home).pack(pady=8)
                    else:
                        label(card,"Pas de nouvelle découverte prévue aujourd’hui.",bg=WHITE,color=MUTED,wraplength=480).pack(pady=4)
                        primary_action(card,"Terminer la session",show_home)
                elif session["target"]:
                    primary_action(card,"Nouvelle série",lambda:review_vocabulary(session["target"]))
                if daily:
                    primary_action(card,"Continuer en mode optimisé",lambda:(mode.set("optimized"),switch("train")))
                layout_done()
                return
            v,target=queue[0]
            done=len(replay.first)+len(replay.replayed) if replay else session["total"]-len(queue)
            card=study_card(heading,QUESTION_LABELS[target],done,session["total"])
            counter_label=label(card,"",bg=WHITE,size=10,color=MUTED)
            counter_label.pack(anchor="w")
            def update_counter():
                extra=f" (+{replay.extra} rappel{'s' if replay.extra>1 else ''})" if replay and replay.extra else ""
                counter_label.configure(text=f"Question {done+1} / {session['total']}{extra}")
            update_counter()
            if replay:session["recent"]=(session["recent"]+[(v.id,target)])[-5:]
            prompt=french_prompt(v) if target=="fr_ja" else ui_parts(v,"dict",question_script.get())[0]
            reviewed=False
            can_hover=lambda:active=="learning" and reviewed
            if target!="fr_ja":
                context=recall_context(v,question_script.get()) if target=="ja_fr" else ""
                if context: label(card,context,size=13,color=MUTED,bg=WHITE).pack(pady=(9,0))
                _,reading=ui_parts(v,"dict",question_script.get())
                if reading:label(card,reading,size=12,color=MUTED,bg=WHITE).pack(pady=(9,0))
            hover_kanji(label(card,prompt,size=28,bold=True,bg=WHITE,kanji_hover=False,wraplength=540),
                        enabled=can_hover).pack(pady=(15,8))
            if target not in VOCAB and question_script.get()=="Kanji + furigana + français":label(card,french_title(v.francais),bg=WHITE,color=MUTED).pack()
            instruction="Donne le verbe en japonais." if target=="fr_ja" else "Donne le sens en français." if target=="ja_fr" else "Donne : "+FORMS[target]
            label(card,instruction,bg=WHITE,size=11,color=MUTED).pack(pady=(0,6))
            answer=tk.StringVar(); inp=entry(card,answer); inp.pack(fill="x",ipady=7); inp.focus_set()
            controls=frame(card,WHITE); controls.pack(fill="x",pady=(10,4))
            feedback_panel=frame(card,LIGHT)
            feedback=hover_kanji(label(feedback_panel,"",size=14,bg=LIGHT,wraplength=540,justify="left"),enabled=can_hover)
            feedback.pack(fill="x",padx=12,pady=10)
            def correction(prefix):
                expected=expected_answer(v,target)
                text=prefix+(french_title(expected) if target=="ja_fr" else roman_title(expected))
                positive=prefix.startswith(("Correct","Réponse validée"))
                feedback_panel.configure(bg=PALE_GREEN if positive else PALE_RED)
                feedback.configure(bg=PALE_GREEN if positive else PALE_RED,fg=GREEN if positive else RED)
                if target=="fr_ja":
                    text+=f"\n{v.japonais} （{hiragana(v.romaji)}） · {french_title(v.francais)}"
                elif target=="ja_fr":
                    text+=f"\n{v.japonais} （{hiragana(v.romaji)}） · {roman_title(v.romaji)}"
                mem=error_memory_tip(v,target,positive,trainer.discovery_metadata.get(v.id))
                if mem: text+="\n\n"+mem[0]+" : "+mem[1]
                feedback.configure(text=text)
                if not feedback_panel.winfo_manager(): feedback_panel.pack(fill="x",pady=(8,0))
            def advance():
                show_review(queue[1:],session)
            def declare_review(targets):
                if reviewed:return
                trainer.declare([v],targets);root.after(100,start_cloud)
                if replay:
                    if (v.id,target) in replay.first:replay.accept(v,target)
                    else:replay.base=max(len(replay.first),replay.base-1)
                else:session["total"]-=1
                show_review(queue[1:],session)
            def verify(skip=False):
                nonlocal reviewed
                if reviewed: return
                if not skip and not answer.get().strip():
                    inp.focus_set(); return
                correct=not skip and answer_matches(answer.get(),v,target,answer_script.get())
                previous_streak=trainer.stats(v,target)["streak"]
                trainer.record(v,target,correct)
                if replay:
                    replay.answer(v,target,correct);session["total"]=replay.goal;update_counter()
                reviewed=True
                mastery_row.pack_forget()
                if cue_button: cue_button.pack_forget()
                session["correct"]+=int(correct)
                correction("Correct ! · " if correct else "Réponse : ")
                inp.configure(state="disabled"); submit.pack_forget(); skip_button.pack_forget()
                if not correct and not skip:
                    def accept_answer():
                        if trainer.accept_last_synonym(v,target,previous_streak):
                            session["correct"]+=1
                            if replay:
                                replay.accept(v,target);session["total"]=replay.goal;update_counter()
                            correction("Réponse validée ! · ")
                            accept_control.destroy()
                            next_button.focus_set()
                            root.after(1200,start_cloud)
                    accept_control=button(controls,"Valider quand même",accept_answer)
                    accept_control.pack(side="left")
                next_button=button(controls,"Suivant  ↵",advance,True)
                next_button.pack(side="right")
                bind_enter(next_button,advance); next_button.focus_set()
                layout_done(); root.after(1200,start_cloud)
            def keyboard():
                if active=="learning":
                    if reviewed: advance()
                    else: verify()
            submit=button(controls,"Vérifier  ↵",verify,True); submit.pack(side="left")
            skip_button=button(controls,"Je ne sais pas",lambda:verify(True)); skip_button.pack(side="left",padx=7)
            cue_button=None
            if target=="fr_ja" and recall_cue(v):
                def show_cue():
                    if reviewed: return
                    feedback.configure(text=recall_cue(v),fg=MUTED)
                    feedback_panel.pack(fill="x",pady=(8,0))
                    cue_button.pack_forget()
                    inp.focus_set()
                    layout_done()
                cue_button=button(controls,"Indice",show_cue)
                cue_button.pack(side="left")
            mastery_row=frame(card,WHITE);mastery_row.pack(fill="x",pady=5)
            button(mastery_row,"Je maîtrise ce sens" if target in VOCAB else "Je maîtrise cette forme",lambda:declare_review([target])).pack(side="left")
            def know_word():
                if target in VOCAB:declare_review(VOCAB)
                else:
                    trainer.declare([v],VOCAB);word_master.configure(state="disabled",text="Vocabulaire maîtrisé");root.after(100,start_cloud)
            word_master=button(mastery_row,"Je connais ce verbe",know_word);word_master.pack(side="left",padx=5)
            if program.known(trainer.learning,v):word_master.configure(state="disabled")
            bind_enter(inp,keyboard); bind_enter(submit,keyboard)
            layout_done()

        def resume_review():
            nonlocal daily
            daily=False
            queue=trainer.daily_questions()
            if not queue: return open_discovery()
            show_review(queue,{"target":None,"total":len(queue),"correct":0,"resume":True})
        def review_previous():
            nonlocal daily
            daily=False
            _,verbs=trainer.previous_discovery()
            queue=[(v,t) for t in ("ja_fr","fr_ja") for v in verbs]
            show_review(queue)
        def start_daily():
            with_fresh_quota(resume_review)
        def discovery_only():
            with_fresh_quota(open_discovery)
        def review_only():
            nonlocal daily
            daily=False; show_review()
        def review_today():
            nonlocal daily
            daily=False
            verbs=trainer.discovered_today()
            if not verbs:
                card=study_card("Verbes du jour","DÉCOUVERTE")
                label(card,"Aucun verbe découvert aujourd’hui.",size=18,bg=WHITE,wraplength=450).pack(pady=15)
                primary_action(card,"Commencer la découverte",discovery_only)
                layout_done()
                return
            show_review([(v,target) for target in ("ja_fr","fr_ja","te") for v in verbs if allowed(v,target)])
        def review_vocabulary(target):
            nonlocal daily
            daily=False
            duration=vocab_durations.get(series_length.get())
            if duration:
                selected_scope=scopes[scope.get()]
                pairs=trainer.vocabulary_session(target,selected_scope,None)
                plan=vocabulary_session_options(pairs,trainer.stats,trainer.learning,allow_early=selected_scope!="due")
                show_review([],{"target":target,"total":plan[duration],"correct":0,"scope":selected_scope,
                                "replay":ErrorReplay(plan[duration],allow_early=selected_scope!="due"),"recent":[],"gap":study_gap(trainer.learning)})
                return
            count=None if series_length.get()=="Tous" else int(series_length.get())
            queue=trainer.vocabulary_session(target,scopes[scope.get()],count)
            if not queue:
                card=study_card("Vocabulaire","AUCUN VERBE DISPONIBLE")
                label(card,"Aucun verbe dans cette sélection.",size=18,bold=True,bg=WHITE,wraplength=450).pack(pady=15)
                label(card,"Choisis une autre sélection ou découvre de nouveaux verbes.",bg=WHITE,wraplength=450).pack(pady=5)
                primary_action(card,"Retour aux choix",show_home)
                layout_done()
                return
            show_review(queue,{"target":target,"total":len(queue),"correct":0})
        refresh_learning=on_cloud_learning
        show_home()

    def train_page():
        nonlocal current,answered,total,hits
        total=hits=0; trainer.retries=[]; trainer.recent=[]
        reverse_vocab=False; previous_streak=0; can_accept=False; finished=False; last_correct=False
        optimized_goal=0; replay=None; duration_keys={"Courte":"short","Moyenne":"medium","Optimale":"optimal"}
        title=frame(content); title.pack(fill="x",pady=(0,12))
        label(title,"Conjugaison",size=22,bold=True).pack(side="left")
        counter=label(title,"",size=11,bold=True,color=ACCENT); counter.pack(side="right")
        mainrow=frame(content); mainrow.pack(fill="both",expand=True)
        side=frame(mainrow,WHITE,highlightbackground=LINE,highlightthickness=1)
        side.pack(side="left",fill="y",padx=(0,16))
        controls=frame(side,WHITE); controls.pack(fill="both",expand=True,padx=15,pady=10)
        mode_buttons={}
        for key,name in (("optimized","Mode optimisé"),("targeted","Révision ciblée"),("manual","Mode manuel")):
            control=button(controls,name,lambda value=key: select_mode(value))
            control.pack(fill="x",pady=(0,3)); mode_buttons[key]=control
        globals_panel=frame(controls,WHITE); globals_panel.pack(fill="x",pady=(7,3))
        manual_length_label=label(globals_panel,"Questions",bold=True,size=10,bg=WHITE)
        manual_length_label.grid(row=0,column=0,sticky="w",padx=(0,5),pady=2)
        manual_length=combo(globals_panel,length,["5","10","20","Libre"],17)
        manual_length.grid(row=0,column=1,sticky="ew",pady=2)
        duration_label=label(globals_panel,"Session",bold=True,size=10,bg=WHITE)
        duration_control=combo(globals_panel,optimized_duration,list(duration_keys),17)
        duration_label.grid(row=0,column=0,sticky="w",padx=(0,5),pady=2)
        duration_control.grid(row=0,column=1,sticky="ew",pady=2)
        for row,(title,var,values) in enumerate((("Affichage",question_script,SCRIPTS),("Réponse",answer_script,ANSWER_SCRIPTS)),1):
            label(globals_panel,title,bold=True,size=10,bg=WHITE).grid(row=row,column=0,sticky="w",padx=(0,5),pady=2)
            control=combo(globals_panel,var,values,17)
            control.grid(row=row,column=1,sticky="ew",pady=2)
        globals_panel.columnconfigure(1,weight=1)
        button(controls,"Nouvelle série",lambda: new_session()).pack(fill="x",pady=(5,8))
        options=frame(controls,WHITE); options.pack(fill="both",expand=True)
        canvas=tk.Canvas(options,bg=WHITE,highlightthickness=0,width=250,height=180)
        scrollbar=ttk.Scrollbar(options,command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right",fill="y"); canvas.pack(side="left",fill="both",expand=True)
        options_body=frame(canvas,WHITE)
        window=canvas.create_window((0,0),window=options_body,anchor="nw")
        options_body.bind("<Configure>",lambda event:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda event:canvas.itemconfigure(window,width=event.width))
        def wheel(event):
            direction=-1 if getattr(event,"num",None)==4 or getattr(event,"delta",0)>0 else 1
            canvas.yview_scroll(direction,"units")
            return "break"
        def bind_wheel(widget):
            for event in ("<MouseWheel>","<Button-4>","<Button-5>"):
                widget.bind(event,wheel)
            for child in widget.winfo_children(): bind_wheel(child)
        for event in ("<MouseWheel>","<Button-4>","<Button-5>"):
            canvas.bind(event,wheel)
        short={"dict":"Dictionnaire","te":"TE","masu":"MASU","nai":"NAI","masen":"MASEN","ta":"TA",
               "mashita":"MASHITA","nakatta":"NAKATTA","masendeshita":"MASEN DESH.",
               "vol":"Volitif","caus":"Causatif","imp":"Impératif","tara":"TARA","tari":"TARI","pot":"Potentiel","pass":"Passif","causpass":"Causatif-passif","ba":"BA"}
        def render_options():
            optimized=mode.get()=="optimized"
            for widget in (manual_length_label,manual_length): widget.grid_remove() if optimized else widget.grid()
            for widget in (duration_label,duration_control): widget.grid() if optimized else widget.grid_remove()
            for key,control in mode_buttons.items():
                control.configure(style="Primary.TButton" if key==mode.get() else "Action.TButton")
            for child in options_body.winfo_children(): child.destroy()
            if mode.get()=="optimized":
                plan=trainer.optimized_plan()
                label(options_body,f"{plan['due']} rappels à échéance",size=11,bold=True,bg=WHITE).pack(anchor="w",pady=(4,2))
                for title,key in duration_keys.items():
                    label(options_body,f"{title} · {plan[key]} questions",size=10,bg=WHITE,color=ACCENT if title==optimized_duration.get() else MUTED).pack(anchor="w",pady=2)
                label(options_body,"Les erreurs ajoutent un rappel à la série, sans remplacer les questions prévues.",size=10,color=MUTED,bg=WHITE,wraplength=240,justify="left").pack(anchor="w",pady=5)
                if trainer.discovery():
                    button(options_body,"Découvrir les verbes du jour",lambda:switch("learning")).pack(fill="x",pady=4)
            elif mode.get()=="targeted":
                label(options_body,"Famille à réviser",bold=True,bg=WHITE).pack(anchor="w",pady=(4,2))
                selector=combo(options_body,topic,TARGETED,23)
                selector.pack(fill="x")
                selector.bind("<<ComboboxSelected>>",lambda event: change_selection())
            else:
                for title,var,values in (("Verbes",selection,FILTERS),("Question de départ",source_mode,list(SOURCES)),
                                        ("Vocabulaire",vocab_rate,VOCAB_RATES)):
                    label(options_body,title,size=10,bold=True,bg=WHITE).pack(anchor="w",pady=(4,1))
                    selector=combo(options_body,var,values,23)
                    selector.pack(fill="x")
                    selector.bind("<<ComboboxSelected>>",lambda event: change_selection())
                label(options_body,"Groupes",bold=True,bg=WHITE).pack(anchor="w",pady=(5,1))
                for k,name in GROUPS.items():
                    check(options_body,name,group_vars[k],WHITE,change_selection).pack(anchor="w")
                label(options_body,"Formes à produire",bold=True,bg=WHITE).pack(anchor="w",pady=(5,1))
                grid=frame(options_body,WHITE); grid.pack(fill="x")
                manual_forms=[k for k in FORMS if k!="group"]
                for ix,k in enumerate(manual_forms):
                    check(grid,short[k],form_vars[k],WHITE,change_selection).grid(row=ix//2,column=ix%2,sticky="w")
                check(options_body,"Retravailler mes erreurs",only_errors,WHITE,change_selection).pack(anchor="w",pady=4)
            bind_wheel(options_body)
            canvas.yview_moveto(0)

        right=frame(mainrow); right.pack(side="left",fill="both",expand=True)
        card=frame(right,WHITE,highlightbackground=LINE,highlightthickness=1)
        card.pack(fill="both",expand=True)
        inner=frame(card,WHITE); inner.pack(fill="both",expand=True,padx=25,pady=20)
        prompt=label(inner,"",size=11,bold=True,color=ACCENT,bg=WHITE); prompt.pack(anchor="w")
        word_reading=label(inner,"",size=12,color=MUTED,bg=WHITE,justify="left",anchor="w")
        word=label(inner,"",size=32,bold=True,bg=WHITE,justify="left",anchor="w"); word.pack(fill="x",pady=(9,1))
        can_hover=lambda:active=="train" and current is not None and answered
        hover_kanji(word,enabled=can_hover)
        gloss=label(inner,"",size=12,color=MUTED,bg=WHITE,wraplength=510,justify="left"); gloss.pack(anchor="w")
        hover_kanji(gloss,enabled=can_hover)
        label(inner,"",bg=WHITE,size=4).pack()
        target_l=label(inner,"",size=15,bold=True,bg=WHITE); target_l.pack(anchor="w",pady=(6,6))
        ans=tk.StringVar(); inp=entry(inner,ans); inp.pack(fill="x",ipady=8)
        action=frame(inner,WHITE); action.pack(fill="x",pady=12)
        submit=button(action,"Vérifier  ↵",lambda: verify(),True); submit.pack(side="left")
        skip=button(action,"Je ne sais pas",lambda: verify(True)); skip.pack(side="left",padx=7)
        hint=button(action,"Indice",lambda: give_hint()); hint.pack(side="right")
        feedback_reading=label(inner,"",size=10,color=MUTED,bg=WHITE,justify="left")
        feedback=label(inner,"",size=15,bold=True,bg=WHITE,wraplength=510,justify="left",anchor="w",padx=10,pady=6); feedback.pack(fill="x",pady=(8,2))
        hover_kanji(feedback,enabled=can_hover)
        explanation=hover_kanji(label(inner,"",size=11,color=MUTED,bg=WHITE,wraplength=510,justify="left",anchor="w",padx=10,pady=5),enabled=lambda:answered); explanation.pack(fill="x")
        hover_kanji(explanation,enabled=can_hover)
        rules_button=button(inner,"Afficher le rappel détaillé",lambda: toggle_rules())
        rules_panel=frame(inner,PALE_BLUE,highlightbackground=LINE,highlightthickness=1)
        label(rules_panel,"Règle de conjugaison",size=12,bold=True,bg=PALE_BLUE,color=ACCENT).pack(anchor="w",padx=12,pady=(8,4))
        rule_body=frame(rules_panel,PALE_BLUE); rule_body.pack(fill="both",expand=True,padx=6,pady=(0,6))
        rules_text=tk.Text(rule_body,height=7,wrap="word",font=(FONT,11),bg=PALE_BLUE,fg=INK,
                           relief="flat",bd=0,padx=8,pady=5,spacing1=3,spacing3=3,
                           selectbackground=ACCENT,selectforeground=WHITE)
        rules_text.tag_configure("heading",font=(FONT,11,"bold"),foreground=ACCENT,spacing3=6)
        rules_text.tag_configure("example",font=(FONT,11,"bold"),foreground=INK,background=WHITE,spacing1=4)
        rules_text.tag_configure("exception",foreground="#864D12",font=(FONT,10,"bold"))
        rules_scroll=ttk.Scrollbar(rule_body,command=rules_text.yview)
        rules_text.configure(yscrollcommand=rules_scroll.set,state="disabled")
        def rules_character(event):
            index=rules_text.index(f"@{event.x},{event.y}")
            bounds=rules_text.bbox(index)
            if bounds and bounds[0]<=event.x<bounds[0]+bounds[2] and bounds[1]<=event.y<bounds[1]+bounds[3]:
                return rules_text.get(index)
            return None
        hover_kanji(rules_text,rules_character,enabled=can_hover)
        def hide_question_tooltips():
            for widget in (word,gloss,feedback,explanation,rules_text):
                widget.hide_kanji_tooltip()
        rules_scroll.pack(side="right",fill="y"); rules_text.pack(side="left",fill="both",expand=True)
        def toggle_rules():
            if rules_panel.winfo_manager():
                rules_panel.pack_forget(); rules_button.configure(text="Afficher le rappel détaillé")
            else:
                rules_panel.pack(fill="both",expand=True,pady=4); rules_button.configure(text="Masquer le rappel")
        def clear_rules():
            rules_panel.pack_forget(); rules_button.pack_forget()
            rules_button.configure(text="Afficher le rappel détaillé")
        def show_rules(v,t,open_now):
            rules_text.configure(state="normal"); rules_text.delete("1.0","end")
            for i,line in enumerate(ui_rule(family_rule(v,t),v).splitlines()):
                tag="heading" if i==0 else "example" if line.startswith("Ici :") else "exception" if line.startswith(("Exception","Attention")) else ""
                rules_text.insert("end",line+"\n",tag)
            rules_text.configure(state="disabled")
            rules_text.yview_moveto(0)
            rules_button.pack(anchor="w",pady=4)
            if open_now: toggle_rules()
        accept=button(inner,"Valider quand même",lambda: accept_synonym())
        accept.pack(anchor="w",pady=(8,0)); accept.pack_forget()
        mastery_row=frame(inner,WHITE)
        def declare_current(targets):
            if not current or answered:return
            v,s,t=current;trainer.declare([v],targets);root.after(100,start_cloud);next_question()
        def know_current():
            if not current or answered:return
            v,s,t=current
            if t in VOCAB:declare_current(VOCAB)
            else:
                trainer.declare([v],VOCAB);word_master.configure(state="disabled",text="Vocabulaire maîtrisé");root.after(100,start_cloud)
        form_master=button(mastery_row,"Je maîtrise cette forme",lambda:declare_current([current[2]]));form_master.pack(side="left")
        word_master=button(mastery_row,"Je connais ce verbe",know_current);word_master.pack(side="left",padx=6)
        label(right,"Entrée : vérifier, puis continuer. Saisie japonaise ou romaji selon tes réglages.",size=10,color=MUTED,wraplength=640,justify="left").pack(anchor="w",pady=(8,0))

        def update_counter():
            goal=str(optimized_goal) if mode.get()=="optimized" else length.get()
            extra=f" (+{replay.extra} rappel{'s' if replay.extra>1 else ''})" if mode.get()=="optimized" and replay and replay.extra else ""
            counter.configure(text=f"{total} / {goal if goal!='Libre' else '∞'}{extra}  ·  {hits} bonnes réponses")
        def goal_reached():
            if mode.get()=="optimized":return total>=optimized_goal
            return length.get()!="Libre" and total>=int(length.get())
        def set_text(w,text):
            w.configure(text=text)
            if w in (feedback,explanation) and not text:
                w.configure(bg=WHITE,fg=MUTED)
        def fit_word(text,reading=""):
            """Keep every conjugation on one line, shrinking it when the card narrows."""
            if reading:
                word_reading.configure(text=reading)
                if not word_reading.winfo_manager(): word_reading.pack(fill="x",before=word,pady=(8,0))
                word.pack_configure(pady=(0,1))
            else:
                word_reading.configure(text=""); word_reading.pack_forget(); word.pack_configure(pady=(9,1))
            word.configure(text=text,font=(FONT,32,"bold"),wraplength=0)
            word.update_idletasks()
            available=max(200,word.winfo_width()-8)
            for widget in (gloss,feedback,explanation):
                widget.configure(wraplength=max(180,available-22))
            measured=tkfont.Font(root=root,family=FONT,size=32,weight="bold").measure(text)
            if measured>available:
                word.configure(font=(FONT,max(14,int(32*available/measured)),"bold"))
        resize_job=None
        def refit_word(_event=None):
            nonlocal resize_job
            if resize_job:
                try: root.after_cancel(resize_job)
                except tk.TclError: pass
            resize_job=root.after(80,lambda:fit_word(str(word.cget("text")),str(word_reading.cget("text"))))
        inner.bind("<Configure>",refit_word)
        def end_panel(text):
            nonlocal current,answered
            current=None; answered=False
            mastery_row.pack_forget()
            hide_question_tooltips()
            accept.pack_forget()
            clear_rules()
            set_text(prompt,"SÉRIE"); fit_word(text); set_text(gloss,"")
            set_text(target_l,"Choisis tes réglages et lance une nouvelle série.")
            inp.configure(state="disabled"); submit.configure(state="disabled"); skip.configure(state="disabled"); hint.configure(state="disabled")
            feedback_reading.pack_forget(); set_text(feedback,""); set_text(explanation,"")
        def finish_session():
            nonlocal finished
            finished=True
            end_panel("Série terminée !")
            set_text(feedback,f"{hits} / {total} correctes")
            if mode.get()=="optimized":
                plan=trainer.optimized_plan()
                set_text(explanation,f"{plan['due']} rappels restent à échéance. " + ("Une autre courte série peut aider." if plan["due"] else "À jour pour les rappels ! Reviens demain ou découvre de nouveaux verbes."))
                render_options()
            else: set_text(explanation,"Augmente le nombre de questions pour continuer, ou lance une nouvelle série.")
        def new_session():
            nonlocal total,hits,answered,current,reverse_vocab,finished,optimized_goal,replay
            reverse_vocab=bool(sum(s["ok"]+s["bad"] for k,s in trainer.state["stats"].items()
                                   if k.rsplit("|",1)[-1] in VOCAB)%2)
            save_settings(); total=hits=0; finished=False; trainer.step=0; trainer.retries=[]; trainer.recent=[]
            current=None; answered=False
            if mode.get()=="optimized":
                optimized_goal=trainer.optimized_plan()[duration_keys[optimized_duration.get()]]
                replay=ErrorReplay(optimized_goal)
                render_options()
                if not optimized_goal:
                    update_counter();end_panel("À jour pour l’instant")
                    set_text(explanation,"Pas de rappel à échéance ni de compétence nouvelle. Découvre des verbes dans Vocabulaire ou révise manuellement.")
                    return
            update_counter(); next_question()
        def select_mode(value):
            if mode.get()==value: return
            mode.set(value)
            render_options()
            new_session()
        duration_control.bind("<<ComboboxSelected>>",lambda event:new_session())
        def change_selection():
            save_settings()
            if not finished and not answered:
                next_question(focus=False)
        def change_global(key):
            nonlocal current
            save_settings()
            if key==0:
                update_counter()
                if goal_reached():
                    if answered: submit.configure(text="Terminer  ↵")
                    else: finish_session()
                elif finished:
                    next_question()
                elif answered:
                    submit.configure(text="Suivant  ↵")
            elif current:
                if key==1 and mode.get()=="optimized" and not answered:
                    current=optimized_prompt(current,question_script.get())
                render_question()
                if answered: render_feedback()
                elif explanation.cget("text"): give_hint()
        def next_question(focus=True):
            nonlocal current,answered,can_accept,finished,optimized_goal
            can_accept=False; accept.pack_forget()
            hide_question_tooltips()
            clear_rules()
            if goal_reached(): finish_session(); return
            finished=False
            optimized=mode.get()=="optimized"; targeted=mode.get()=="targeted"
            forms=[k for k,v in form_vars.items() if v.get() and k!="group"]
            rate=int(vocab_rate.get().split()[0])
            groups=[k for k,v in group_vars.items() if v.get()]
            if not optimized and not targeted and (not groups or not forms and not rate): end_panel("Choisis un groupe et une forme"); return
            targets=scheduled_targets(total,rate,forms,reverse_vocab)
            if optimized:
                current=optimized_prompt(trainer.choose_optimized("Mes essentiels",replay=replay),question_script.get())
                optimized_goal=replay.goal
                update_counter()
            elif targeted:
                current=trainer.choose("Tous les verbes",targeted_forms(topic.get()),"dict",bank=targeted_verbs(trainer.personal_verbs(),topic.get()))
            else: current=trainer.choose(selection.get(),targets,SOURCES[source_mode.get()],only_errors.get(),groups)
            # In an error-only series, look for available mistakes in the other enabled categories.
            if not current and not optimized and not targeted:
                alternatives=list(dict.fromkeys((forms if rate<100 else [])+(list(VOCAB) if rate>0 else [])))
                current=trainer.choose(selection.get(),alternatives,SOURCES[source_mode.get()],only_errors.get(),groups)
            if not current:
                if optimized and total:
                    optimized_goal=total;update_counter();finish_session();return
                end_panel("Aucune question : découvre d’abord des verbes dans Vocabulaire." if not trainer.personal_verbs() else "Aucune question disponible pour cette sélection")
                set_text(explanation,"Vérifie les verbes, les formes et le filtre d’erreurs sélectionnés.")
                return
            answered=False
            v,s,t=current
            form_master.configure(text="Je maîtrise ce sens" if t in VOCAB else "Je maîtrise cette forme")
            word_master.configure(state="disabled" if program.known(trainer.learning,v) else "normal",text="Vocabulaire maîtrisé" if program.known(trainer.learning,v) else "Je connais ce verbe")
            mastery_row.pack(anchor="w",pady=5)
            render_question()
            inp.configure(state="normal"); ans.set("")
            if focus: inp.focus_set()
            submit.configure(text="Vérifier  ↵",state="normal")
            skip.configure(state="normal"); hint.configure(state="normal")
            feedback_reading.pack_forget(); set_text(feedback,""); set_text(explanation,"")
        def render_question():
            v,s,t=current
            if t=="fr_ja":
                prompt.configure(text="VOCABULAIRE · FRANÇAIS → JAPONAIS")
                fit_word(french_prompt(v))
                gloss.configure(text="Correction en "+question_script.get().lower())
                target_l.configure(text="Le verbe en japonais (dictionnaire)")
            elif t=="ja_fr":
                prompt.configure(text="VOCABULAIRE · JAPONAIS → FRANÇAIS")
                main,reading=ui_parts(v,"dict",question_script.get()); fit_word(main,reading)
                gloss.configure(text=recall_context(v,question_script.get()))
                target_l.configure(text="Que signifie ce verbe en français ?")
            else:
                prompt.configure(text="FRANÇAIS" if s=="fr" else FORMS[s].upper())
                if s=="fr": fit_word(french_prompt(v))
                else:
                    main,reading=ui_parts(v,s,question_script.get()); fit_word(main,reading)
                # No dictionary kanji displayed in a non-dictionary question: it can give away the answer.
                gloss.configure(text=french_title(v.francais) if s!="fr" and question_script.get()=="Kanji + furigana + français" else "")
                target_l.configure(text="Donne : "+FORMS[t])
            if t not in ("group","ja_fr") and answer_script.get()!=ANSWER_SCRIPTS[0]:
                target_l.configure(text=target_l.cget("text")+" · "+answer_script.get())
        def render_feedback():
            v,s,t=current
            if t=="ja_fr": expected,reading=french_title(v.francais),""
            else: expected,reading=ui_parts(v,"dict" if t=="fr_ja" else t,question_script.get())
            if reading:
                feedback_reading.configure(text=reading)
                if not feedback_reading.winfo_manager(): feedback_reading.pack(anchor="w",before=feedback,pady=(7,0))
                feedback.pack_configure(pady=(0,2))
            else:
                feedback_reading.pack_forget(); feedback.pack_configure(pady=(8,2))
            feedback.configure(text=("Correct !  " if last_correct else "Réponse :  ")+expected,
                               fg=GREEN if last_correct else RED,bg=PALE_GREEN if last_correct else PALE_RED)
            if t in VOCAB:
                mem=error_memory_tip(v,t,last_correct,trainer.discovery_metadata.get(v.id))
                explanation.configure(text=ui_form(v,"dict",question_script.get())+" · "+french_title(v.francais)+("\n\n"+mem[0]+" : "+mem[1] if mem else ""),bg=PALE_BLUE,fg=INK)
        def give_hint():
            if current and not answered:
                v,s,t=current
                if t=="fr_ja":
                    text=display_form(v,"dict",question_script.get())
                    set_text(explanation,recall_cue(v) or f"Commence par « {text[:2]}… » · {GROUPS[v.groupe]}")
                elif t=="ja_fr":
                    set_text(explanation,"Commence par « "+french_title(v.francais)[:2]+"… »")
                else:
                    set_text(explanation,f"Groupe {v.groupe}"+(" · Attention aux exceptions en -iru/-eru." if v.groupe==1 and v.romaji.endswith(("iru","eru")) else ""))
        def verify(skipped=False):
            nonlocal answered,total,hits,previous_streak,can_accept,last_correct,optimized_goal
            if not current: return
            if answered: next_question(); return
            if not ans.get().strip() and not skipped: inp.focus_set(); return
            v,s,t=current
            correct=not skipped and answer_matches(ans.get(),v,t,answer_script.get())
            previous_streak=trainer.stats(v,t)["streak"]
            try: trainer.record(v,t,correct)
            except OSError as e: messagebox.showerror("Erreur de sauvegarde", str(e),parent=root)
            total+=1; hits+=int(correct); answered=True; last_correct=correct
            if mode.get()=="optimized" and replay:
                replay.answer(v,t,correct);optimized_goal=replay.goal
            mastery_row.pack_forget()
            render_feedback()
            can_accept=not correct and not skipped
            if can_accept:
                accept.pack(anchor="w",pady=(8,0))
            if t not in VOCAB:
                explanation.configure(text=ui_rule(rule(v,t),v)+"\n"+GROUPS[v.groupe],bg=PALE_BLUE,fg=INK)
                show_rules(v,t,not correct)
            inp.configure(state="readonly"); submit.configure(text="Terminer  ↵" if goal_reached() else "Suivant  ↵")
            skip.configure(state="disabled"); hint.configure(state="disabled")
            update_counter(); submit.focus_set(); root.after(1200,start_cloud)
        def accept_synonym():
            nonlocal can_accept,hits,last_correct,optimized_goal
            if not current or not answered or not can_accept: return
            v,s,t=current
            try:
                if not trainer.accept_last_synonym(v,t,previous_streak): return
            except OSError as e:
                messagebox.showerror("Erreur de sauvegarde",str(e),parent=root);return
            can_accept=False; hits+=1; last_correct=True; accept.pack_forget()
            if mode.get()=="optimized" and replay:
                replay.accept(v,t);optimized_goal=replay.goal
                submit.configure(text="Terminer  ↵" if goal_reached() else "Suivant  ↵")
            render_feedback()
            if t not in VOCAB: show_rules(v,t,False)
            update_counter(); submit.focus_set(); root.after(1200,start_cloud)
        def keyboard():
            if active=="train": verify()
        for widget in (inp,submit,card):
            bind_enter(widget,keyboard)
        render_options()
        new_session()
        traces=[(var,var.trace_add("write",lambda *_args,key=key:change_global(key)))
                for key,var in enumerate((length,question_script,answer_script))]
        def remove_traces(event):
            if event.widget==mainrow:
                for var,trace in traces: var.trace_remove("write",trace)
                if resize_job:
                    try: root.after_cancel(resize_job)
                    except tk.TclError: pass
        mainrow.bind("<Destroy>",remove_traces)

    def table_scrollbars(body,tree):
        vertical=ttk.Scrollbar(body,orient="vertical",command=tree.yview)
        horizontal=ttk.Scrollbar(body,orient="horizontal",command=tree.xview)
        tree.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
        body.rowconfigure(0,weight=1);body.columnconfigure(0,weight=1)
        tree.grid(row=0,column=0,sticky="nsew")
        vertical.grid(row=0,column=1,sticky="ns")
        horizontal.grid(row=1,column=0,sticky="ew")
        tree.bind("<Shift-MouseWheel>",lambda e:(tree.xview_scroll(-1 if e.delta>0 else 1,"units"),"break")[1])
        tree.bind("<Shift-Button-4>",lambda e:(tree.xview_scroll(-1,"units"),"break")[1])
        tree.bind("<Shift-Button-5>",lambda e:(tree.xview_scroll(1,"units"),"break")[1])

    def fit_table_columns(tree,columns,headings,values):
        cell_font=tkfont.Font(root=root,family=FONT,size=11)
        header_font=tkfont.Font(root=root,family=FONT,size=10,weight="bold")
        from functools import lru_cache
        widths=measured_column_widths(headings,values,lru_cache(maxsize=None)(header_font.measure),lru_cache(maxsize=None)(cell_font.measure))
        for column,width in zip(columns,widths):
            # Never shrink below the content. If the window is narrower, use horizontal scrolling.
            tree.column(column,minwidth=width,width=width)

    def lexical_dialog():
        import lexicon
        dialog=popup("Lexique intégral · JMdict",BG)
        dialog.geometry("920x650")
        body=frame(dialog);body.pack(fill="both",expand=True,padx=18,pady=14)
        label(body,"Lexique de référence",size=21,bold=True).pack(anchor="w")
        label(body,"Les entrées non préparées restent hors des exercices et de la progression.",color=MUTED,size=10,wraplength=790).pack(anchor="w",pady=(4,10))
        tools=frame(body);tools.pack(fill="x")
        q=tk.StringVar();scope=tk.StringVar(value="Priorité JMdict")
        scopes={"Priorité JMdict":"common","Toutes les entrées":"all","Fiches associées":"ready"}
        entry(tools,q).pack(side="left",fill="x",expand=True,ipady=4)
        combo(tools,scope,list(scopes),20).pack(side="right",padx=5)
        status=label(body,"Chargement…",color=MUTED,size=10);status.pack(anchor="w",pady=5)
        cols=("word","reading","sense")
        area=frame(body);area.pack(fill="both",expand=True)
        tree=ttk.Treeview(area,columns=cols,show="headings",height=9)
        for key,title,width in zip(cols,("Japonais","Lecture","Sens (anglais)"),(190,170,370)):
            tree.heading(key,text=title);tree.column(key,width=width,minwidth=80)
        table_scrollbars(area,tree)
        detail=tk.Text(body,height=10,wrap="word",bg=WHITE,fg=INK,font=(FONT,11),relief="flat")
        detail.pack(fill="both",expand=True,pady=8);detail.configure(state="disabled")
        source=frame(body);source.pack(fill="x")
        label(source,"Données : JMdict © EDRDG et James William Breen · CC BY-SA 4.0",size=9,color=MUTED).pack(side="left")
        button(source,"Sources et licence",lambda:webbrowser.open("https://www.edrdg.org/edrdg/licence.html")).pack(side="right")
        visible={};french={v.id:v.francais for v in trainer.verbs.values()}
        french_detail={i:fr+(" · "+trainer.discovery_metadata[i]["difficulte"] if i in trainer.discovery_metadata else "") for i,fr in french.items()}
        try: manifest,rows=lexicon.load()
        except (OSError,ValueError) as e:
            status.configure(text="Lexique indisponible : "+str(e));return
        limit=100
        def refresh(*_):
            visible.clear();tree.delete(*tree.get_children())
            matches=list(lexicon.matching(rows,q.get(),scopes[scope.get()],french))
            for row in matches[:limit]:
                visible[row[0]]=row
                text=" / ".join(row[3][0][4])
                tree.insert("","end",iid=row[0],values=(lexicon.label(row)," / ".join(r[0] for r in row[2]),text))
            status.configure(text=f"{len(matches):,} résultats · {manifest['entries']:,} entrées · {min(len(matches),limit)} affichés")
            detail.configure(state="normal");detail.delete("1.0","end");detail.configure(state="disabled")
        def more():
            nonlocal limit
            limit+=100;refresh()
        button(source,"Afficher 100 de plus",more).pack(side="right",padx=5)
        def select(_):
            chosen=tree.selection()
            if chosen and chosen[0] in visible:
                detail.configure(state="normal");detail.delete("1.0","end")
                detail.insert("1.0",lexicon.detail(visible[chosen[0]],french_detail));detail.configure(state="disabled")
        def reset(*_):
            nonlocal limit
            limit=100;refresh()
        q.trace_add("write",reset);scope.trace_add("write",reset)
        tree.bind("<<TreeviewSelect>>",select)
        refresh()

    def bank_page():
        nonlocal refresh_bank,bank_filter_var
        title=frame(content); title.pack(fill="x",pady=(0,12))
        label(title,"Mes verbes",size=22,bold=True).pack(side="left")
        button(title,"Lexique intégral",lambda: lexical_dialog()).pack(side="right",padx=8)
        count_label=label(title,f"{len(trainer.verbs)} verbes",color=MUTED); count_label.pack(side="right")
        summary=frame(content); summary.pack(fill="x",pady=(0,12))
        summary_labels={}; summary_details={}
        for ix,(name,color) in enumerate((("Verbes à découvrir","#F4EFFB"),("Formes maîtrisées","#E7F7F6"),("À retravailler","#EEEFFF"))):
            box=frame(summary,color,highlightbackground=LINE,highlightthickness=1)
            box.pack(side="left",fill="x",expand=True,padx=(0,7 if ix<2 else 0))
            label(box,name,bg=color,color=MUTED,size=9).pack(anchor="w",padx=12,pady=(8,0))
            summary_labels[name]=label(box,"0",bg=color,bold=True,size=18,color=INK)
            summary_labels[name].pack(anchor="w",padx=12)
            summary_details[name]=label(box,"",size=10,color=MUTED,bg=color,wraplength=250,justify="left");summary_details[name].pack(anchor="w",padx=12,pady=(0,8))
        tools=frame(content); tools.pack(fill="x",pady=(0,10))
        search=tk.StringVar(); filter_v=tk.StringVar(value="Mes verbes");level_filter=tk.StringVar(value="Tous niveaux");checked=set();visible=[]
        bank_filter_var=filter_v
        label(tools,"Rechercher (forme ou sens)",size=10,bold=True).pack(side="left",padx=(0,6))
        entry(tools,search).pack(side="left",fill="x",expand=True,ipady=5)
        selector=combo(tools,filter_v,["Mes verbes","Catalogue complet",*[x for x in FILTERS if x!="Tous les verbes"]],23); selector.pack(side="left",padx=8)
        button(tools,"+ Ajouter",lambda: edit(),True).pack(side="right")
        selection_bar=frame(content);selection_bar.pack(fill="x",pady=(0,8))
        combo(selection_bar,level_filter,["Tous niveaux",*program.LEVELS],13).pack(side="left",padx=(0,6))
        select_all=button(selection_bar,"Cocher résultats",lambda: check_all());select_all.pack(side="left")
        clear_checks=button(selection_bar,"Décocher",lambda: clear_selection());clear_checks.pack(side="left",padx=5)
        add_selected=button(selection_bar,"Ajouter (0)",lambda: add_catalogue_selected());add_selected.pack(side="right")
        mastery_selected=button(selection_bar,"Maîtrise (0)",lambda: batch_dialog(),True);mastery_selected.pack(side="right",padx=5)
        added_label=label(content,"",size=10,color=MUTED);added_label.pack(anchor="w")
        body=frame(content); body.pack(fill="both",expand=True)
        cols=("pick","romaji","japonais","hiragana","fr","groupe","lecon","vocab","conj")
        tree=ttk.Treeview(body,columns=cols,show="headings",selectmode="browse")
        widths=[45,125,115,100,195,100,140,135,145]
        headings=("Choix","Romaji","Japonais","Hiragana","Français","Groupe","Leçon","Traductions","Conjugaisons")
        for c,w in zip(cols,widths):
            tree.column(c,width=w,minwidth=65,anchor="center" if c in ("pick","groupe","lecon","vocab","conj") else "w",stretch=c in ("fr","romaji","japonais","lecon","vocab","conj"))
        tree.tag_configure("alternate",background="#F3F8F6")
        tree.tag_configure("mastered",background=PALE_GREEN)
        table_scrollbars(body,tree)
        # Calculate column widths from actual text and font metrics, including Japanese.
        text_font=tkfont.Font(root=root,family=FONT,size=11)
        def bank_character(event):
            if tree.identify_region(event.x,event.y)!="cell" or tree.identify_column(event.x)!="#3": return None
            row=tree.identify_row(event.y)
            bounds=tree.bbox(row,"japonais")
            if not bounds: return None
            text=tree.set(row,"japonais")
            x=event.x-bounds[0]-4
            return next((character for index,character in enumerate(text)
                         if text_font.measure(text[:index])<=x<text_font.measure(text[:index+1])),None)
        hover_kanji(tree,bank_character)
        displayed=None
        label(content,"Les barres incluent les compétences déclarées ou consolidées.",size=10,color=MUTED,anchor="w").pack(fill="x",pady=(5,0))
        label(content,"1/2 = 1 sens de traduction sur 2. Consolidé = 3 bonnes réponses d’affilée.",size=10,color=MUTED,anchor="w").pack(fill="x")
        actions=frame(content); actions.pack(fill="x",pady=(10,0))
        button(actions,"Fiche du verbe",lambda: card()).pack(side="left")
        button(actions,"Modifier",lambda: modify()).pack(side="left",padx=7)
        button(actions,"Importer TSV / CSV",lambda: import_bank()).pack(side="right")
        button(actions,"Exporter les verbes",lambda: export_bank()).pack(side="right",padx=7)
        def refresh(*_):
            nonlocal displayed
            query=search.get().strip()
            entries=[]
            targets=tuple(t for t in FORMS if t!="group")
            full=filter_v.get()=="Catalogue complet"
            own={v.id for v in trainer.personal_verbs()}
            eligible=set(trainer.verbs)- (own & {v.id for v in trainer.program_verbs()})
            checked.intersection_update(trainer.verbs)
            source=trainer.verbs.values() if full else trainer.pool("Tous les verbes" if filter_v.get()=="Mes verbes" else filter_v.get())
            for v in source:
                reading=hiragana(v.romaji)
                if level_filter.get()!="Tous niveaux" and trainer.discovery_metadata.get(v.id,{}).get("difficulte")!=level_filter.get():continue
                if not verb_search_matches(v,query): continue
                vocab=trainer.completion(v,VOCAB,True); conj=trainer.completion(v,targets,True)
                values=("☑" if v.id in checked else "☐",roman_title(v.romaji),v.japonais,reading,french_title(v.francais),f"{v.groupe} · "+GROUPS[v.groupe].split(" · ",1)[1].split(" (")[0],
                        LESSONS[v.lecon],completion_bar(*vocab),completion_bar(*conj))
                keys=(v.id in checked,v.romaji.casefold(),v.japonais,reading,v.francais.casefold(),v.groupe,v.lecon,
                      vocab[0]/max(1,vocab[1]),conj[0]/max(1,conj[1]))
                entries.append((v.id,values,keys,conj[0]==conj[1]))
            column=cols.index(sort_state[0])
            entries.sort(key=lambda row:(row[2][column],row[2][1]),reverse=sort_state[1])
            if query:entries.sort(key=lambda row:verb_search_rank(trainer.verbs[row[0]],query))
            count_label.configure(text=f"{len(entries)} / {len(trainer.verbs)} verbes du catalogue" if full else f"{len(entries)} / {len(own)} verbes personnels")
            visible[:]=[row[0] for row in entries]
            n_add=len(checked&eligible)
            add_selected.configure(text=f"Ajouter ({n_add})",state="normal" if n_add else "disabled")
            update_mastery_button()
            select_all.configure(state="normal" if any(i not in checked for i in visible) else "disabled")
            clear_checks.configure(state="normal" if checked else "disabled")
            forms=[t for t in (trainer.learning.get("program") or {}).get("forms",FORMS) if t in FORMS and t!="group"]
            r=insights.bank_insights(trainer.program_verbs(),trainer.personal_verbs(),forms,trainer.state["stats"],trainer.learning,allowed)
            w=r["weak"]
            totals=(r["remaining"],"—" if r["percent"] is None else f"{r['percent']} %",f"{FORMS[w[0]].split(' (')[0]} · G{w[1]}" if w else "—")
            hints=("Dans ton programme",f"{r['done']} / {r['total']} formes · verbes connus",
                   f"{w[2]} erreur(s) / {w[3]} essais"+(" · peu de recul" if w[3]<3 else "") if w else "Pas d’erreur à cibler")
            for widget,total in zip(summary_labels.values(),totals): widget.configure(text=str(total))
            for widget,hint in zip(summary_details.values(),hints):widget.configure(text=hint)
            if entries==displayed:return
            previous=tree.selection(); x=tree.xview()[0]; y=tree.yview()[0]
            tree.delete(*tree.get_children())
            fit_table_columns(tree,cols,headings,(row[1] for row in entries))
            for i,(ident,values,_,mastered) in enumerate(entries):
                tag="mastered" if mastered else "alternate" if i%2 else ""
                tree.insert("","end",iid=ident,values=values,tags=(tag,) if tag else ())
            displayed=entries
            if previous and tree.exists(previous[0]):tree.selection_set(previous[0])
            update_mastery_button()
            tree.xview_moveto(x);tree.yview_moveto(y)
        sort_state=sortable_headers(tree,cols,headings,"romaji",refresh)
        def check_row(event):
            if tree.identify_region(event.x,event.y)!="cell" or tree.identify_column(event.x)!="#1":return
            ident=tree.identify_row(event.y)
            if ident not in visible:return "break"
            if ident in checked:checked.remove(ident)
            else:checked.add(ident)
            refresh();return "break"
        tree.bind("<Button-1>",check_row,add="+")
        def check_all():
            checked.update(visible);refresh()
        def clear_selection():
            checked.clear();refresh()
        def add_catalogue_selected():
            n=trainer.add_catalogue(checked);checked.clear();refresh()
            added_label.configure(text=f"{n} verbe(s) ajouté(s)")
            if n:root.after(100,start_cloud)

        def chosen_ids():
            return set(checked) or set(tree.selection())
        def update_mastery_button(_event=None):
            n=len(chosen_ids())
            mastery_selected.configure(text=f"Maîtrise ({n})",state="normal" if n else "disabled")
        tree.bind("<<TreeviewSelect>>",update_mastery_button,add="+")

        def batch_dialog(ids=None):
            ids=set(ids) if ids is not None else chosen_ids()
            if not ids:return
            words=[v for v in trainer.verbs.values() if v.id in ids]
            initial=trainer.mastery_states(ids)
            pop=popup("Modifier la maîtrise",BG)
            pop.grab_set()
            panel=frame(pop);panel.pack(fill="both",expand=True,padx=18,pady=12)
            label(panel,f"{len(words)} "+("verbe sélectionné" if len(words)==1 else "verbes sélectionnés"),size=17,bold=True).pack(anchor="w")
            names=", ".join(roman_title(v.romaji) for v in words[:7])+("…" if len(words)>7 else "")
            label(panel,names,size=10,color=MUTED,wraplength=500,justify="left").pack(anchor="w",pady=(0,8))
            label(panel,"Cochée = ne plus réviser",bold=True).pack(anchor="w")
            keys=[*VOCAB,*[t for t in FORMS if t!="group"]]
            names={**FORMS,"fr_ja":"Français → japonais","ja_fr":"Japonais → français"}
            choices={t:tk.BooleanVar(value=initial.get(t) is True) for t in keys}
            controls={};changes={}
            def set_skill(t,value):
                if t not in initial:return
                if value is initial[t]:changes.pop(t,None)
                else:changes[t]=value
                choices[t].set(value)
                controls[t].state(["!alternate"])
                controls[t].configure(text=names[t])
            def on_toggle(t):
                # A mixed box first becomes checked, then behaves as an ordinary checkbox.
                value=True if initial.get(t) is None and t not in changes else bool(choices[t].get())
                set_skill(t,value);update()
            def choose_keys(targets,value):
                for t in targets:set_skill(t,value)
                update()
            row=frame(panel);row.pack(fill="x",pady=5)
            for name,targets,value in (("Vocabulaire",VOCAB,True),("Bases",(*CORE,*VOCAB),True),("Tout maîtriser",keys,True),("Tout réviser",keys,False)):
                button(row,name,lambda ts=targets,v=value:choose_keys(ts,v)).pack(side="left",padx=(0,4))
            grid=frame(panel);grid.pack(fill="x")
            for i,t in enumerate(keys):
                w=check(grid,names[t]+(" · Mixte" if t in initial and initial[t] is None else ""),choices[t],command=lambda t=t:on_toggle(t))
                controls[t]=w;w.grid(row=i//2,column=i%2,sticky="w",padx=(0,10))
                if t not in initial:w.state(["disabled"])
                elif initial[t] is None:w.state(["alternate"])
            info=label(panel,"",size=10,color=MUTED);info.pack(anchor="w",pady=5)
            def update():
                n=sum(allowed(v,t) and bool(trainer.learning.get("mastery",{}).get(v.id+"|"+t))!=value for v in words for t,value in changes.items())
                info.configure(text=f"{n} compétence(s) à modifier")
                apply_master.configure(state="normal" if changes else "disabled")
            def apply():
                n,changed=trainer.edit_mastery(ids,changes)
                checked.clear();pop.destroy();refresh()
                added_label.configure(text=f"{n} verbes · {changed} compétences modifiées")
                root.after(100,start_cloud)
            label(panel,"Mixte : certains verbes seulement. Les cases non modifiées restent intactes.",size=10,color=MUTED,wraplength=500,justify="left").pack(anchor="w")
            label(panel,"Seules les exclusions déclarées sont affichées ; les réussites restent conservées.",size=10,color=MUTED,wraplength=500,justify="left").pack(anchor="w")
            row=frame(panel);row.pack(fill="x",pady=6)
            button(row,"Annuler",pop.destroy).pack(side="left")
            apply_master=button(row,"Enregistrer",apply,True);apply_master.pack(side="right")
            update();pop.bind("<Escape>",lambda e:pop.destroy())

        def selected():
            items=tree.selection()
            if not items: messagebox.showinfo("Sélection", "Sélectionne un verbe dans la liste.",parent=root); return None
            return trainer.verbs[items[0]]
        def modify():
            v=selected()
            if v: edit(v)
        def card():
            v=selected()
            if not v: return
            pop=popup("Fiche · "+roman_title(v.romaji))
            width=min(650,root.winfo_screenwidth()-100)
            wrap=max(200,width-65)
            holder=frame(pop,WHITE); holder.pack(fill="both",expand=True)
            canvas=tk.Canvas(holder,bg=WHITE,highlightthickness=0,width=width,height=min(620,root.winfo_screenheight()-170))
            scrollbar=ttk.Scrollbar(holder,orient="vertical",command=canvas.yview)
            canvas.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right",fill="y"); canvas.pack(side="left",fill="both",expand=True)
            sheet=frame(canvas,WHITE)
            window=canvas.create_window((0,0),window=sheet,anchor="nw")
            sheet.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.bind("<Configure>",lambda e:canvas.itemconfigure(window,width=e.width))
            hover_kanji(label(sheet,roman_title(v.romaji)+"  "+v.japonais,size=20,bold=True,bg=WHITE)).pack(anchor="w",padx=20,pady=(15,2))
            label(sheet,hiragana(v.romaji)+" · "+french_title(v.francais)+" · "+GROUPS[v.groupe],color=MUTED,bg=WHITE,wraplength=wrap,justify="left").pack(anchor="w",padx=20,pady=(0,10))
            mastery=frame(sheet,WHITE);mastery.pack(fill="x",padx=20,pady=(0,8))
            status=label(sheet,"",size=10,color=MUTED,bg=WHITE,wraplength=wrap,justify="left")
            status.pack(anchor="w",padx=20,pady=(0,8))
            targets=[k for k in QUESTION_LABELS if k!="group"]
            def mastery_status():
                active=[QUESTION_LABELS[t] for t in targets if trainer.learning.get("mastery",{}).get(v.id+"|"+t)]
                status.configure(text="Déclarées maîtrisées : "+" · ".join(active) if active else "Aucune compétence déclarée maîtrisée.")
            def edit_skills():
                pop.destroy();batch_dialog([v.id])
            button(mastery,"Modifier la maîtrise",edit_skills).pack(side="left")
            mastery_status()
            extra=extra_senses(v)
            if extra:
                senses=frame(sheet,LIGHT); senses.pack(fill="x",padx=20,pady=(0,12))
                label(senses,"Autres sens et usages",bold=True,bg=LIGHT).pack(anchor="w",padx=12,pady=(10,4))
                label(senses," · ".join(french_title(x) for x in extra["sens"].split(" / ")),bg=LIGHT,wraplength=wrap-24,justify="left").pack(anchor="w",padx=12)
                label(senses,extra["note"],color=MUTED,bg=LIGHT,wraplength=wrap-24,justify="left").pack(anchor="w",padx=12,pady=(6,10))
            metadata=trainer.discovery_metadata.get(v.id)
            if metadata:
                label(sheet,metadata["exemple"],size=14,bold=True,bg=WHITE,wraplength=wrap,justify="left").pack(anchor="w",padx=20,pady=(0,2))
                label(sheet,metadata["traduction"],color=MUTED,bg=WHITE,wraplength=wrap,justify="left").pack(anchor="w",padx=20,pady=(0,8))
            mem=memory_tip(v,curated_only=True)
            if mem: label(sheet,mem[0]+" : "+mem[1],bg=LIGHT,wraplength=wrap,justify="left").pack(fill="x",padx=20,pady=(0,10))
            g=frame(sheet,WHITE); g.pack(padx=20,pady=(0,14),anchor="w")
            for k,val in conjugate(v).items():
                if not allowed(v,k) or k=="group": continue
                row=g.grid_size()[1]
                label(g,FORMS[k],color=MUTED,bg=WHITE).grid(row=row,column=0,sticky="w",padx=(0,18),pady=2)
                hover_kanji(label(g,ui_form(v,k,"Kanji + furigana"),bold=True,bg=WHITE)).grid(row=row,column=1,sticky="w",pady=2)
                label(g,roman_title(val),bg=WHITE,color=MUTED).grid(row=row,column=2,sticky="w",padx=(14,0),pady=2)
            def wheel(event):
                delta=1 if getattr(event,"num",None)==5 else -1 if getattr(event,"num",None)==4 else -1 if event.delta>0 else 1
                canvas.yview_scroll(delta,"units")
                return "break"
            for event in ("<MouseWheel>","<Button-4>","<Button-5>"): pop.bind(event,wheel)
            button(pop,"Fermer",pop.destroy,True).pack(pady=(4,12))
        def edit(v=None):
            pop=popup("Modifier un verbe" if v else "Ajouter un verbe",BG)
            vars={k:tk.StringVar(value=str(getattr(v,k)) if v else "") for k in FIELDS}
            if not v: vars["groupe"].set("1"); vars["lecon"].set("8"); vars["essentiel"].set("1")
            form=frame(pop); form.pack(fill="both",expand=True,padx=20,pady=16)
            for ix,(k,name) in enumerate([("romaji","Dictionnaire (romaji)"),("japonais","Kanji / kana (facultatif)"),("francais","Sens en français"),("groupe","Groupe"),("lecon","Leçon")]):
                label(form,name,bold=True,size=10).grid(row=ix,column=0,sticky="w",pady=7,padx=(0,12))
                w=entry(form,vars[k]) if k not in ("groupe","lecon") else combo(form,vars[k],list(map(str,range(1,4 if k=="groupe" else 9))),10)
                w.grid(row=ix,column=1,sticky="ew",ipady=4)
            form.columnconfigure(1,weight=1)
            es=tk.BooleanVar(value=vars["essentiel"].get()=="1")
            check(form,"Inclure dans Mes essentiels",es).grid(row=5,columnspan=2,sticky="w",pady=8)
            label(form,"Groupe 1 : godan · 2 : ichidan · 3 : suru / kuru\nLeçon 7 : pratique personnelle · 8 : nouveaux verbes",size=10,color=MUTED,justify="left").grid(row=6,columnspan=2,sticky="w")
            def commit():
                row={k:val.get() for k,val in vars.items()}; row["essentiel"]=int(es.get())
                if not v:
                    base=re.sub(r"[^a-z0-9_-]","_",row["romaji"].lower().translate(LONG_VOWELS).strip()) or "verbe"
                    i=base; num=2
                    while i in trainer.verbs: i=f"{base}_{num}"; num+=1
                    row["id"]=i
                try:
                    new=Verb.parse(row)
                    if v and (v.romaji,v.groupe)!=(new.romaji,new.groupe):
                        if not messagebox.askyesno("Modifier les conjugaisons","Cela remettra à zéro les statistiques de ce verbe. Continuer ?",parent=pop): return
                    trainer.upsert([new])
                except (ValueError,OSError) as e: messagebox.showerror("Verbe non enregistré",str(e),parent=pop); return
                filter_v.set("Mes verbes"); search.set(""); refresh(); tree.selection_set(new.id); tree.see(new.id); pop.destroy()
            button(form,"Enregistrer",commit,True).grid(row=7,columnspan=2,sticky="ew",pady=(15,0))
            pop.grab_set()
        def import_bank():
            p=filedialog.askopenfilename(parent=root,filetypes=[("Liste de verbes","*.tsv *.csv"),("Tous les fichiers","*")])
            if not p: return
            try:
                new=read_bank(p); conflicts=set(new)&set(trainer.verbs)
                differing=[k for k in conflicts if new[k]!=trainer.verbs[k]]
                if differing and not messagebox.askyesno("Mettre à jour",f"{len(differing)} verbes existants seront modifiés. Les statistiques des verbes dont le romaji ou le groupe change seront réinitialisées. Continuer ?",parent=root): return
                trainer.upsert(new.values())
            except (OSError,ValueError) as e: messagebox.showerror("Import impossible",str(e),parent=root); return
            refresh(); messagebox.showinfo("Import terminé",f"{len(new)} verbes importés ou mis à jour.",parent=root)
        def export_bank():
            p=filedialog.asksaveasfilename(parent=root,defaultextension=".tsv",initialfile="mes-verbes.tsv",filetypes=[("TSV","*.tsv")])
            if not p: return
            try: write_bank(p,trainer.personal_verbs())
            except OSError as e: messagebox.showerror("Export impossible",str(e),parent=root); return
            messagebox.showinfo("Export terminé","Tu peux conserver ce fichier ou l’utiliser pour ajouter de nouveaux verbes.",parent=root)
        search.trace_add("write",refresh); level_filter.trace_add("write",refresh); selector.bind("<<ComboboxSelected>>",refresh)
        tree.bind("<Double-1>",lambda e:card()); refresh_bank=refresh
        # Paint the page first, then fill the potentially long table.
        root.after_idle(refresh)

    def stats_page():
        nonlocal refresh_stats
        heading=frame(content); heading.pack(fill="x",pady=(0,12))
        label(heading,"Progression",size=22,bold=True).pack(side="left")
        dashboard_outer=frame(content); dashboard_outer.pack(fill="both",expand=True)
        dashboard_scroll=tk.Canvas(dashboard_outer,bg=BG,highlightthickness=0)
        scroll=ttk.Scrollbar(dashboard_outer,orient="vertical",command=dashboard_scroll.yview)
        dashboard_scroll.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y"); dashboard_scroll.pack(side="left",fill="both",expand=True)
        dashboard_panel=frame(dashboard_scroll)
        dashboard_window=dashboard_scroll.create_window((0,0),window=dashboard_panel,anchor="nw")
        dashboard_panel.bind("<Configure>",lambda e:dashboard_scroll.configure(scrollregion=dashboard_scroll.bbox("all")))
        dashboard_scroll.bind("<Configure>",lambda e:dashboard_scroll.itemconfigure(dashboard_window,width=e.width))
        detail_panel=frame(content)
        showing=[False]
        def toggle_global():
            showing[0]=not showing[0]
            if showing[0]:
                dashboard_outer.pack_forget(); detail_panel.pack(fill="both",expand=True)
                global_button.configure(text="Activité récente"); refresh_detail()
            else:
                detail_panel.pack_forget(); dashboard_outer.pack(fill="both",expand=True)
                global_button.configure(text="Maîtrise globale"); refresh_dashboard()
        global_button=button(heading,"Maîtrise globale",toggle_global)
        global_button.pack(side="right")
        retention_panel=frame(dashboard_panel); retention_panel.pack(fill="x",pady=(0,12))
        label(retention_panel,"Ton apprentissage du vocabulaire",size=15,bold=True).pack(anchor="w",pady=(0,8))
        metrics=frame(retention_panel); metrics.pack(fill="x",pady=(0,10))
        ret_values={};ret_details={}
        memory_level=tk.StringVar(value=trainer.state.get("progress_level") or next((l for l in program.LEVELS if l in (trainer.learning.get("program") or {}).get("levels",[])),"N5"))
        if memory_level.get() not in program.LEVELS:memory_level.set("N5")
        for i,(key,title,color) in enumerate((("consolidated","Mémorisés durablement",PALE_GREEN),("forecast","Dans 30 jours",PALE_BLUE),("level","Vocabulaire connu","#F4EFFB"))):
            metrics.columnconfigure(i,weight=1,uniform="memory")
            tile=frame(metrics,color,highlightbackground=LINE,highlightthickness=1)
            tile.grid(row=0,column=i,sticky="nsew",padx=(0,6 if i<2 else 0))
            top=frame(tile,color);top.pack(fill="x",padx=10,pady=(7,0))
            label(top,title,size=10,bg=color,color=MUTED).pack(side="left")
            if key=="level":
                level_select=combo(top,memory_level,list(program.LEVELS),4);level_select.pack(side="right")
            ret_values[key]=label(tile,"—",size=23,bold=True,bg=color)
            ret_values[key].pack(anchor="w",padx=10)
            ret_details[key]=label(tile,"",size=10,bg=color,color=MUTED,wraplength=220,justify="left")
            ret_details[key].pack(anchor="w",padx=10,pady=(0,7))
        def refresh_level(_event=None):
            level=memory_level.get();trainer.state["progress_level"]=level
            r=insights.level_coverage(trainer.verbs.values(),trainer.discovery_metadata,level,trainer.state["stats"],trainer.learning.get("mastery",{}))
            ret_values["level"].configure(text="—" if r["percent"] is None else f"{r['percent']} %")
            ret_details["level"].configure(text=f"{r['known']} / {r['total']} verbes · 2 sens ou déclarés" if r["total"] else "Niveau non renseigné")
            if _event is not None:trainer.save()
        level_select.bind("<<ComboboxSelected>>",refresh_level)
        graph_panel=frame(retention_panel,WHITE,highlightbackground=LINE,highlightthickness=1)
        graph_panel.pack(fill="x",pady=(0,10))
        graph_head=frame(graph_panel,WHITE); graph_head.pack(fill="x",padx=12,pady=(8,0))
        label(graph_head,"Vocabulaire mémorisé dans le temps",size=13,bold=True,bg=WHITE).pack(side="left")
        memory_period=tk.StringVar(value="30 jours")
        memory_select=combo(graph_head,memory_period,["7 jours","30 jours","6 mois","1 an"],10); memory_select.pack(side="right")
        memory_plot=tk.Canvas(graph_panel,bg=WHITE,height=155,highlightthickness=0); memory_plot.pack(fill="x",padx=12,pady=4)
        memory_hint=label(graph_panel,"Mémorisé = deux jours de réussite dans chaque sens, depuis la dernière erreur.",bg=WHITE,color=MUTED,size=10,wraplength=550,justify="left")
        memory_hint.pack(anchor="w",padx=12,pady=(0,8))
        next_panel=frame(retention_panel,PALE_GREEN,highlightbackground=LINE,highlightthickness=1); next_panel.pack(fill="x")
        label(next_panel,"Ta prochaine séance",bg=PALE_GREEN,size=13,bold=True).pack(anchor="w",padx=12,pady=(8,2))
        next_hint=label(next_panel,"",bg=PALE_GREEN,color=MUTED,wraplength=520,justify="left"); next_hint.pack(anchor="w",padx=12)
        button(next_panel,"Ouvrir le vocabulaire",lambda:switch("learning"),True).pack(anchor="w",padx=12,pady=8)
        memory_result=[None]
        def refresh_retention(_event=None):
            days={"7 jours":7,"30 jours":30,"6 mois":183,"1 an":365}[memory_period.get()]
            result=trainer.retention_summary(days)
            ret_values["consolidated"].configure(text=str(result["counts"]["consolidated"]))
            ret_details["consolidated"].configure(text="2 jours réussis dans chaque sens")
            month=result if days==30 else trainer.retention_summary(30)
            now=datetime.now().timestamp()*1000
            history=dashboard.merge_history(trainer.history,trainer.cloud["pending"])
            vocab_history=[e for e in history if e["form"] in VOCAB and e["at"]<=now]
            has_history=any(e["at"]<=now-7*86400000 for e in vocab_history) and any(e["at"]>=now-30*86400000 for e in vocab_history)
            projection=insights.forecast(month["points"],len(trainer.verbs),has_history)
            ret_values["forecast"].configure(text="—" if projection is None else str(projection))
            ret_details["forecast"].configure(text="Pas assez de recul" if projection is None else "Mémorisés, à rythme constant")
            refresh_level()
            n=len(trainer.resume_verbs())
            next_hint.configure(text=(f"{n} verbes à revoir dans les deux sens. Puis, si tu veux, de nouvelles découvertes." if n else "Découvre quelques verbes, à ton rythme."))
            memory_result[0]=result
            draw_retention()
        def draw_retention(_event=None):
            if memory_result[0] is None:return
            memory_plot.delete("all")
            points=memory_result[0]["points"]; w=max(230,memory_plot.winfo_width()); h=155
            ymax=max(1,max(y for _,y in points))
            left,right,top,bottom=36,w-16,18,h-30
            for y in (0,ymax):
                py=bottom-(bottom-top)*y/ymax
                memory_plot.create_line(left,py,right,py,fill=LINE)
                memory_plot.create_text(left-7,py,text=str(y),anchor="e",fill=MUTED,font=(FONT,9))
            xy=[(left+(right-left)*i/(len(points)-1),bottom-(bottom-top)*y/ymax) for i,(_,y) in enumerate(points)]
            memory_plot.create_line(*[c for pair in xy for c in pair],fill=GREEN,width=3)
            for x,y in xy: memory_plot.create_oval(x-3,y-3,x+3,y+3,fill=GREEN,outline="")
            for i in (0,len(points)-1):
                memory_plot.create_text(xy[i][0],h-12,text=datetime.fromtimestamp(points[i][0]/1000).strftime("%d/%m"),fill=MUTED,anchor="w" if i==0 else "e",font=(FONT,9))
        memory_select.bind("<<ComboboxSelected>>",refresh_retention)
        memory_plot.bind("<Configure>",draw_retention)
        activity_detail=frame(dashboard_panel)
        def toggle_activity():
            if activity_detail.winfo_manager(): activity_detail.pack_forget(); activity_toggle.configure(text="Voir les statistiques détaillées")
            else: activity_detail.pack(fill="x"); activity_toggle.configure(text="Masquer les statistiques détaillées"); refresh_dashboard()
        activity_toggle=button(dashboard_panel,"Voir les statistiques détaillées",toggle_activity)
        activity_toggle.pack(anchor="w",pady=(0,8))
        period=tk.StringVar(value="24h")
        period_row=frame(activity_detail); period_row.pack(fill="x",pady=(0,10))
        period_buttons={}
        for key,title in (("24h","24 h"),("7j","7 jours"),("30j","30 jours"),("6m","6 mois"),("1a","1 an")):
            def select(k=key):
                period.set(k); refresh_dashboard()
            btn=button(period_row,title,select)
            btn.pack(side="left",fill="x",expand=True,padx=(0,4)); period_buttons[key]=btn
        dash_metrics=frame(activity_detail); dash_metrics.pack(fill="x",pady=(0,10))
        cards={}
        for i,(key,title,color) in enumerate((("total","Réponses",WHITE),("rate","Réussite",PALE_GREEN),("discovered","Découvertes",PALE_ORANGE),("vocab","Vocabulaire",PALE_BLUE))):
            card=frame(dash_metrics,color,highlightbackground=LINE,highlightthickness=1)
            card.grid(row=0,column=i,sticky="nsew",padx=(0,6 if i<3 else 0))
            dash_metrics.columnconfigure(i,weight=1,uniform="dash")
            label(card,title,bg=color,color=MUTED,size=10,bold=True).pack(anchor="w",padx=12,pady=(9,0))
            value=label(card,"—",bg=color,size=24,bold=True); value.pack(anchor="w",padx=12)
            hint=label(card,"",bg=color,color=MUTED,size=9); hint.pack(anchor="w",padx=12,pady=(1,9))
            cards[key]=(value,hint)
        plot=frame(activity_detail,WHITE,highlightbackground=LINE,highlightthickness=1)
        plot.pack(fill="x",pady=(0,10))
        plot_head=frame(plot,WHITE); plot_head.pack(fill="x",padx=12,pady=(9,0))
        label(plot_head,"Les trois essentiels",size=15,bold=True,bg=WHITE).pack(side="left")
        range_label=label(plot_head,"",bg=WHITE,color=MUTED,size=9); range_label.pack(side="right")
        category_grid=frame(plot,WHITE); category_grid.pack(fill="x",padx=12,pady=(9,8))
        for i in range(3): category_grid.columnconfigure(i,weight=1,uniform="essential")
        label(plot,"Survole une barre pour les détails",bg=WHITE,color=MUTED,size=10).pack(pady=(0,8))
        category_tooltip=[None]
        category_names={"te_family":"Famille TE","fr_ja":"Français → japonais","ja_fr":"Japonais → français"}
        def hide_category_tip(_event=None):
            if category_tooltip[0] is not None:
                category_tooltip[0].destroy(); category_tooltip[0]=None
        def show_category_tip(event,c):
            hide_category_tip()
            tip=tk.Toplevel(root); tip.overrideredirect(True); light_window(tip); category_tooltip[0]=tip
            panel=frame(tip,WHITE,highlightbackground=LINE,highlightthickness=1); panel.pack()
            caption=category_names.get(c["form"],FORMS.get(c["form"],c["form"]).split(" (")[0])
            rate="—" if c["rate"] is None else f"{c['rate']} %"
            label(panel,f"{caption} · {rate}",bg=WHITE,size=12,bold=True).pack(anchor="w",padx=12,pady=(8,3))
            label(panel,f"{c['ok']} correctes",bg=WHITE,color=GREEN,size=11).pack(anchor="w",padx=12)
            label(panel,f"{c['bad']} erreurs · {c['ok']+c['bad']} réponses",bg=WHITE,color=RED,size=11).pack(anchor="w",padx=12,pady=(0,8))
            tip.update_idletasks()
            x=max(0,min(event.x_root+15,root.winfo_screenwidth()-tip.winfo_reqwidth()))
            y=event.y_root+16
            if y+tip.winfo_reqheight()>root.winfo_screenheight(): y=event.y_root-tip.winfo_reqheight()-12
            tip.geometry(f"+{x}+{max(0,y)}")
        category_grid.bind("<Unmap>",hide_category_tip)
        def draw_categories(d):
            hide_category_tip()
            for child in category_grid.winfo_children(): child.destroy()
            for i,c in enumerate(d["categories"]):
                column=frame(category_grid,WHITE); column.grid(row=0,column=i,sticky="nsew",padx=5)
                value="—" if c["rate"] is None else f"{c['rate']} %"
                label(column,value,bg=WHITE,size=23,bold=True).pack(pady=(1,5))
                bar=tk.Canvas(column,bg=WHITE,highlightthickness=0,width=60,height=106,cursor="hand2")
                bar.pack()
                def paint(event,entry=c,canvas=bar):
                    canvas.delete("all"); w=event.width; h=event.height
                    n=entry["ok"]+entry["bad"]
                    if not n:
                        canvas.create_rectangle(0,0,w,h,fill=LINE,outline="")
                        return
                    split=h*(1-entry["ok"]/n)
                    if split>0: canvas.create_rectangle(0,0,w,split,fill="#EAC5C1",outline="")
                    if split<h: canvas.create_rectangle(0,split,w,h,fill=GREEN,outline="")
                bar.bind("<Configure>",paint)
                bar.bind("<Enter>",lambda e,entry=c:show_category_tip(e,entry))
                bar.bind("<Leave>",hide_category_tip); bar.bind("<Unmap>",hide_category_tip)
                label(column,category_names[c["form"]],bg=WHITE,size=12,bold=True).pack(pady=(8,0))
                subtitle={"te_family":"TE · TA · TARI · TARA","fr_ja":"Rappel actif","ja_fr":"Compréhension"}[c["form"]]
                label(column,subtitle,bg=WHITE,color=MUTED,size=10).pack()
        error_panel=frame(activity_detail,WHITE,highlightbackground=LINE,highlightthickness=1)
        error_panel.pack(fill="both",expand=True,pady=(0,6))
        error_detail=frame(error_panel,WHITE)
        def toggle_errors():
            if error_detail.winfo_manager():
                error_detail.pack_forget(); error_toggle.configure(text="Détail des erreurs")
            else:
                error_detail.pack(fill="x",padx=12,pady=(0,8)); error_toggle.configure(text="Masquer les erreurs")
        error_toggle=button(error_panel,"Détail des erreurs",toggle_errors); error_toggle.pack(anchor="w",padx=10,pady=6)
        error_rows=frame(error_detail,WHITE); error_rows.pack(fill="x")
        form_label=label(error_detail,"",bg=WHITE,color=MUTED,size=9,anchor="w"); form_label.pack(fill="x",pady=(2,5))
        note=label(activity_detail,"Les réponses sans date restent dans la maîtrise globale. Découvertes comptées par date locale.",color=MUTED,size=9,anchor="w"); note.pack(fill="x")
        def refresh_dashboard():
            if not dashboard_panel.winfo_exists(): return
            refresh_retention()
            if not activity_detail.winfo_manager():return
            d=dashboard.summarize(dashboard.merge_history(trainer.history,trainer.cloud["pending"]),trainer.learning["introduced"],period.get())
            for k,b in period_buttons.items(): b.configure(style=("Primary.TButton" if k==period.get() else "Action.TButton"))
            values={"total":(d["total"],f'{d["distinct"]} verbes distincts'),"rate":("—" if d["rate"] is None else f'{d["rate"]} %',f'{d["ok"]} correctes · {d["bad"]} erreurs'),"discovered":(d["discovered"],"Nouveaux verbes"),"vocab":(d["vocab"],f'{d["conj"]} conj. / groupe')}
            for k,(value,hint) in values.items(): cards[k][0].configure(text=str(value)); cards[k][1].configure(text=hint)
            fmt="%d/%m %H:%M" if period.get()=="24h" else "%d/%m/%Y"
            range_label.configure(text=" – ".join(datetime.fromtimestamp(d[k]/1000).strftime(fmt) for k in ("start","now")))
            for widget in error_rows.winfo_children(): widget.destroy()
            if not d["errors"]:
                label(error_rows,"Aucune erreur sur cette période." if d["total"] else "Les erreurs apparaîtront après tes révisions.",bg=WHITE,color=MUTED,size=10).pack(anchor="w",pady=6)
            for ident,kind,n in d["errors"][:4]:
                line=frame(error_rows,WHITE); line.pack(fill="x",pady=2)
                v=trainer.verbs.get(ident); name=f"{roman_title(v.romaji)} · {v.japonais}" if v else ident
                label(line,name,bg=WHITE,size=10,bold=True,anchor="w").pack(side="left")
                label(line,f'{n} erreur'+("s" if n!=1 else ""),bg=WHITE,size=10,color=RED,bold=True).pack(side="right")
                label(line,QUESTION_LABELS.get(kind,kind),bg=WHITE,size=9,color=MUTED,anchor="e").pack(side="right",padx=14)
            short={"fr_ja":"FR → JP","ja_fr":"JP → FR"}
            form_label.configure(text="Formes à revoir : "+" · ".join(f"{short.get(k,FORMS.get(k,k).split(' (')[0])} ({n})" for k,n in d["forms"][:3]) if d["forms"] else "")
            draw_categories(d)
        row=frame(detail_panel); row.pack(fill="x",pady=(0,14))
        metric_labels={}
        for ix,(title,color) in enumerate((("Rappel actif / 400",PALE_BLUE),("Compréhension",PALE_GREEN),("Formes consolidées",PALE_ORANGE))):
            c=frame(row,color,highlightbackground=LINE,highlightthickness=1); c.pack(side="left",expand=True,fill="x",padx=(0,7 if ix<2 else 0))
            label(c,title,color=MUTED,bg=color,size=10).pack(anchor="w",padx=16,pady=(10,0))
            metric_labels[title]=label(c,"—",bg=color,size=22,bold=True,color=INK)
            metric_labels[title].pack(anchor="w",padx=16,pady=(0,7))
            if ix==0:
                goal_track=frame(c,WHITE,height=6); goal_track.pack(fill="x",padx=16,pady=(0,8))
                goal_track.pack_propagate(False)
                goal_fill=frame(goal_track,ACCENT); goal_fill.place(relx=0,rely=0,relwidth=0,relheight=1)
        chart_title=frame(detail_panel); chart_title.pack(fill="x",pady=(0,6))
        label(chart_title,"Taux de réussite par forme",size=14,bold=True).pack(side="left")
        def toggle_chart():
            if chart.winfo_manager():
                chart.pack_forget(); chart_button.configure(text="Afficher")
            else:
                chart.pack(fill="x",pady=(0,12),before=table_title); chart_button.configure(text="Masquer")
        chart_button=button(chart_title,"Masquer",toggle_chart); chart_button.pack(side="right")
        learning_summary=label(detail_panel,"",size=11,color=MUTED)
        learning_summary.pack(anchor="w",pady=(0,6))
        chart=frame(detail_panel,WHITE,highlightbackground=LINE,highlightthickness=1); chart.pack(fill="x",pady=(0,12))
        chart_forms=tuple(t for t in FORMS if t!="group")
        short_labels={"dict":"Dictionnaire","nai":"NAI","masen":"MASEN","ta":"TA","mashita":"MASHITA",
                      "masendeshita":"MASEN DESHITA","nakatta":"NAKATTA","vol":"Volitif","caus":"Causatif","imp":"Impératif","tara":"TARA","tari":"TARI","pot":"Potentiel","pass":"Passif","causpass":"Causatif-passif","ba":"BA"}
        chart_widgets={}
        for ix,kind in enumerate(chart_forms):
            line=frame(chart,WHITE); line.grid(row=ix//5,column=ix%5,sticky="ew",padx=8,pady=5)
            chart.columnconfigure(ix%5,weight=1,uniform="form")
            label(line,short_labels.get(kind,FORMS[kind]),bg=WHITE,size=9,bold=True,anchor="w",justify="left").pack(fill="x")
            track=frame(line,"#E5E7EB",height=7); track.pack(fill="x",pady=(3,2)); track.pack_propagate(False)
            fill=frame(track,GREEN); fill.place(relx=0,rely=0,relwidth=0,relheight=1)
            detail=label(line,"Non essayé",bg=WHITE,color=MUTED,size=8,anchor="w"); detail.pack(fill="x")
            chart_widgets[kind]=(fill,detail)
        table_title=label(detail_panel,"À retravailler en priorité",size=14,bold=True)
        table_title.pack(anchor="w",pady=(3,7))
        body=frame(detail_panel); body.pack(fill="both",expand=True)
        columns=("v","jp","f","ok","bad","streak","rate")
        headings=("Romaji","Japonais","Forme","Correct","Erreurs","Bonnes d’affilée","Réussite")
        tree=ttk.Treeview(body,columns=columns,show="headings")
        for c,w in zip(columns,(125,115,220,75,75,75,130)):
            tree.column(c,width=w,minwidth=55,stretch=c in ("v","jp","f","rate"),anchor="w" if c in ("v","jp","f") else "center")
        table_scrollbars(body,tree)
        tree.tag_configure("weak",background=PALE_RED)
        tree.tag_configure("learning",background="#F3F8F6")
        tree.tag_configure("mastered",background=PALE_GREEN)
        empty=label(detail_panel,"Tes résultats apparaîtront après les premières questions.",color=MUTED)
        footer=frame(detail_panel); footer.pack(fill="x",pady=(10,0))
        def review():
            mode.set("manual"); only_errors.set(True); selection.set("Tous les verbes")
            if vocab_rate.get() in ("0 %","100 %"): vocab_rate.set("20 %")
            for k,v in form_vars.items(): v.set(k!="group")
            switch("train")
        button(footer,"Réviser mes erreurs",review,True).pack(side="left")
        def backup():
            p=filedialog.asksaveasfilename(parent=root,defaultextension=".json",initialfile="sauvegarde-nihongo.json",filetypes=[("JSON","*.json")])
            if p:
                try: save_json(Path(p),trainer.state); messagebox.showinfo("Sauvegarde","Sauvegarde créée.",parent=root)
                except OSError as e: messagebox.showerror("Sauvegarde impossible",str(e),parent=root)
        button(footer,"Sauvegarder ma progression",backup).pack(side="right")
        label(detail_panel,"Une forme ou traduction est consolidée après 3 bonnes réponses consécutives.",color=MUTED,size=10).pack(anchor="w",pady=(8,0))
        generation=[0]
        def refresh_detail():
            stats=trainer.state["stats"]; ok=sum(s["ok"] for s in stats.values()); bad=sum(s["bad"] for s in stats.values())
            active_count=sum(trainer.stats(v,"fr_ja")["ok"]>0 for v in trainer.verbs.values())
            passive_count=sum(trainer.stats(v,"ja_fr")["ok"]>0 for v in trainer.verbs.values())
            consolidated=sum(trainer.completion(v,chart_forms)[0] for v in trainer.verbs.values())
            metric_labels["Rappel actif / 400"].configure(text=f"{active_count} / 400")
            goal_fill.place_configure(relwidth=min(1,active_count/400))
            metric_labels["Compréhension"].configure(text=f"{passive_count} verbes")
            metric_labels["Formes consolidées"].configure(text=f"{consolidated} formes")
            rate=f"{round(100*ok/(ok+bad))} %" if ok+bad else "—"
            learning_summary.configure(text=f"{ok+bad} réponses · {rate} de réussite globale · Vocabulaire confirmé : ≥ 1 traduction réussie")
            for kind,(fill,detail) in chart_widgets.items():
                values=[s for key,s in stats.items() if key.endswith("|"+kind)]
                good=sum(s.get("ok",0) for s in values); total=good+sum(s.get("bad",0) for s in values)
                percent=round(100*good/total) if total else 0
                color=GREEN if percent>=75 else ("#D58A18" if percent>=45 else RED)
                fill.configure(bg=color); fill.place_configure(relwidth=max(.015,percent/100) if total else 0)
                detail.configure(text=(f"{percent} % · {total} essai"+("s" if total!=1 else "")) if total else "Non essayé")
            rows=[]
            for key,s in stats.items():
                ident,kind=key.rsplit("|",1)
                if ident in trainer.verbs and kind in QUESTION_LABELS and kind!="group":
                    v=trainer.verbs[ident]
                    tag="mastered" if s.get("streak",0)>=3 else ("weak" if s["bad"]>s["ok"] else "learning")
                    total=s["ok"]+s["bad"]
                    rate=s["ok"]/total if total else 0
                    bar=completion_bar(s["ok"],total).split("  ")[0]+f"  {round(rate*100)} %" if total else "—"
                    form=QUESTION_LABELS[kind]
                    values=(roman_title(v.romaji),v.japonais,form,s["ok"],s["bad"],s.get("streak",0),bar)
                    keys=(v.romaji.casefold(),v.japonais,form.casefold(),s["ok"],s["bad"],s.get("streak",0),rate)
                    rows.append((key,values,keys,tag))
            column=columns.index(sort_state[0])
            rows.sort(key=lambda row:(row[2][column],row[2][0]),reverse=sort_state[1])
            generation[0]+=1; current_generation=generation[0]
            previous=tree.selection(); y=tree.yview()[0]; x=tree.xview()[0]
            fit_table_columns(tree,columns,headings,(row[1] for row in rows))
            tree.delete(*tree.get_children())
            if rows: empty.pack_forget()
            else: empty.pack(anchor="w",pady=4,before=footer)
            def add(start=0):
                if not tree.winfo_exists() or current_generation!=generation[0]: return
                for key,values,_,tag in rows[start:start+60]: tree.insert("","end",iid=key,values=values,tags=(tag,))
                if start+60<len(rows): root.after(1,lambda:add(start+60))
                else:
                    if previous and tree.exists(previous[0]): tree.selection_set(previous[0])
                    tree.yview_moveto(y); tree.xview_moveto(x)
            root.after_idle(add)
        def refresh():
            if showing[0]:refresh_detail()
            else:refresh_dashboard()
        sort_state=sortable_headers(tree,columns,headings,"bad",refresh_detail,True)
        refresh_stats=refresh
        root.after_idle(refresh)
    def close():
        save_settings(); root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    switch("train")
    if aqua:
        root.deiconify()
    root.after(100,start_sync)
    root.after(1000,periodic_cloud)
    if trainer.warning: messagebox.showwarning("Progression",trainer.warning,parent=root)
    root.mainloop()

if __name__=="__main__":
    try:
        main()
    except ImportError as e:
        print("Tkinter est nécessaire. Sur Ubuntu : sudo apt install python3-tk", file=sys.stderr)
        sys.exit(1)


