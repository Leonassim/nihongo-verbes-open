"""Build the separate JMdict reference catalogue; never modifies the study bank."""
import argparse
import base64
import gzip
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
COMMON = {"news1", "ichi1", "spec1", "spec2", "gai1"}

def texts(node, tag):
    return [x.text for x in node.findall(tag) if x.text]

def verb_pos(pos):
    return any(re.search(r"^(?:Ichidan|Godan|Nidan|Yodan|suru|su|Kuru|auxiliary|irregular) .*verb|^(?:suru|su|Kuru) verb|^verb unspecified|^irregular .*verb|^noun or participle which takes the aux\. verb suru", x, re.I)
               for x in pos)

def extract(path):
    from nihongo import kana_romaji, hiragana, read_bank
    # Only exact written form AND reading links to a study ID. A link is not
    # an assertion that every dictionary sense is covered by the study card.
    study = {}
    for v in read_bank(ROOT / "verbes.tsv").values():
        for form in re.split(r"\s*/\s*", v.japonais):
            study.setdefault((form, hiragana(v.romaji)), []).append(v.id)
    with gzip.open(path, "rb") as stream:
        parser = ET.iterparse(stream, events=("start", "end"))
        _, root = next(parser)
        for event, entry in parser:
            if event != "end" or entry.tag != "entry":
                continue
            forms = texts(entry, "k_ele/keb")
            readings = [[r.findtext("reb"), texts(r, "re_restr"), r.find("re_nokanji") is not None] for r in entry.findall("r_ele")]
            priority = sorted(set(texts(entry, "k_ele/ke_pri") + texts(entry, "r_ele/re_pri")))
            senses = []
            pos = []
            for s in entry.findall("sense"):
                pos = texts(s, "pos") or pos
                if not verb_pos(pos):
                    continue
                gloss = [g.text for g in s.findall("gloss") if g.get(LANG, "eng") == "eng" and g.text]
                senses.append([pos, texts(s,"misc")+texts(s,"field")+texts(s,"dial"), texts(s,"stagk"), texts(s,"stagr"), gloss])
            if senses:
                suru = any("noun or participle which takes the aux. verb suru" in p for s in senses for p in s[0])
                matches = set()
                for reading, restrictions, no_kanji in readings:
                    for form in ([reading] if no_kanji else [*(restrictions or forms), reading]):
                        matches.update(study.get((form, reading), []))
                        if suru:
                            matches.update(study.get((form+"する", reading+"する"), []))
                yield [entry.findtext("ent_seq"), forms, readings, senses, priority, sorted(matches), [kana_romaji(r[0]) for r in readings]]
            root.clear()

def build(path, output):
    rows = list(extract(path))
    rows.sort(key=lambda r: (not bool(COMMON.intersection(r[4])), r[2][0][0], int(r[0])))
    output.mkdir(parents=True, exist_ok=True)
    shards = []
    # Each independent compressed shard is small, with a deterministic name.
    for i in range(0, len(rows), 800):
        raw = json.dumps(rows[i:i+800], ensure_ascii=False, separators=(",", ":")).encode()
        encoded = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
        filename = f"part-{i//800:03}.txt"
        (output / filename).write_text(encoded, encoding="ascii")
        shards.append(filename)
    manifest = {"schema": 1, "source": "https://www.edrdg.org/pub/Nihongo/JMdict.gz",
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "entries": len(rows), "common": sum(bool(COMMON.intersection(r[4])) for r in rows),
                "linked_entries": sum(bool(r[5]) for r in rows), "parts": shards}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    for old in output.glob("part-*.txt"):
        if old.name not in shards:
            old.unlink()
    return manifest

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Official JMdict.gz (download separately)")
    parser.add_argument("--output", type=Path, default=ROOT/"docs"/"lexicon-data")
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.output), indent=2))
