"""Short, unscored first recall, followed by independent mixed practice."""
from dataclasses import dataclass

@dataclass
class RecallCoach:
    hints: int = 0
    revealed: bool = False

    def hint(self, romaji, cue=None):
        self.hints += 1
        if self.hints==1 and cue: return cue
        length = min(max(1,len(romaji)-1), 2 if cue or self.hints==1 else 4)
        if self.hints>=3 or len(romaji)<=1:
            self.revealed=True
            return romaji
        return romaji[:length]+"…"

    def check(self, correct):
        if correct and not self.hints and not self.revealed:
            return "independent"
        self.revealed=True
        return "assisted" if correct else "retry"

    def reset(self):
        self.hints=0
        self.revealed=False

def mixed_ids(today, older, limit=2, difficult=()):
    """Every new verb appears in both directions, with a few familiar words in between."""
    new=list(dict.fromkeys(today))
    familiar=[v for v in dict.fromkeys(older) if v not in new][:limit]
    result=[]
    for i,v in enumerate(new):
        result.append(v)
        if i<len(familiar): result.append(familiar[i])
    return [(v,t) for t in ("ja_fr","fr_ja") for v in result]+[(v,"fr_ja") for v in new if v in difficult]
