"""Compare every quoted Quran passage (﴿ … ﴾) with the Quran text.

Usage: python tools/quran_check.py [chapter …]   (all chapters when none is given)

The Quran text is Tanzil's "simple-clean" edition, downloaded once into
.cache/quran/ (https://tanzil.net, used unmodified). Each passage in a chapter's
hadith text, headings and the Sheikh's own text (author_text) is compared after
the approved corrections are applied, so a misprint that is already corrected
is not reported again. Footnotes and source references are left out, like the
OCR check, since the app doesn't show them in v1.

Spelling is ignored: tashkeel, hamza forms and seats («يسئمون» / «يسأمون»),
«ى»/«ي», «ة»/«ه», the alif written or left out inside a word («السموات» /
«السماوات»), a doubled waw («داود» / «داوود»), words written joined
(«ياأيها», «أن لا» / «ألا») and the Quran's open taa («لعنت» / «لعنة»). So
are the ways a hadith quotes a verse: a passage cut with «...» is compared
piece by piece, and a «و» or «ف» added or dropped on a piece's first word is
accepted («فنزلت : ﴿ أقم الصلاة ﴾» for «وأقم الصلاة»). What is reported:

  wrong     a word of the passage that the Quran has differently, or a word the
            Quran doesn't have there: a misreading or a misprint. Check the scan.
  skipped   Quran words missing inside the passage. Often the Sheikh's own
            abridgment (marked with «...»), but it can be a line the
            typesetter dropped.
  unfound   a passage with no clear match in the Quran: check it by hand.

Results go to .cache/reports/<chapter>-quran.json.
"""

import argparse
import difflib
import json
import pathlib
import re
import urllib.request

from arabic import normalize_word
from book import BOOK_DIR, corrected, load_chapter

ROOT = pathlib.Path(__file__).resolve().parent.parent
QURAN = ROOT / ".cache" / "quran" / "quran-simple-clean.txt"
URL = "https://tanzil.net/pub/download/index.php?quranType=simple-clean&outType=txt-2&agree=true"
BASMALA = "بسم الله الرحمن الرحيم"
PASSAGE = re.compile(r"﴿([^﴾]*)﴾")
ELLIPSIS = re.compile(r"\.{2,}|…")
HAMZA = str.maketrans({c: "ا" for c in "أإآٱءئؤ"})
MIN_MATCH = 0.6  # share of a passage's words that must match its place in the Quran


def skeleton(word: str) -> str:
    """A word with the spelling differences between printed books and the Quran text removed."""
    w = normalize_word(word.translate(HAMZA))
    w = w[:1] + w[1:].replace("ا", "")  # an alif inside the word is written or left out
    return w.replace("وو", "و")


def tokens(text: str) -> list[str]:
    """The passage's words, with the vocative «يا» written apart as the Quran text writes it."""
    out = []
    for t in text.split():
        if not skeleton(t):
            continue
        n = normalize_word(t)
        if n.startswith("يا") and len(n) > 4 and t[2] in "أإآا":  # «ياأيها» → «يا أيها»
            out += [t[:2], t[2:]]
        else:
            out.append(t)
    return out


def joined(words: list[str]) -> str:
    """Words run together, for spellings that join or split them («أن لا» / «ألا»)."""
    return "".join(words).replace("انل", "ال")


def same_spelling(mine: str, quran: str) -> bool:
    """The Quran text keeps the open taa in a few words («رحمت», «لعنت», «نعمت»)."""
    return quran.endswith("ت") and mine.endswith("ه") and mine[:-1] == quran[:-1]


def verses() -> list[tuple[int, int, str]]:
    """(surah, verse, text) for every verse, downloading the Quran text the first time."""
    if not QURAN.exists():
        QURAN.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, QURAN)
    out = []
    for line in QURAN.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        s, v, text = line.split("|", 2)
        s, v = int(s), int(v)
        if v == 1 and s != 1 and text.startswith(BASMALA):  # Tanzil prints the basmala in each surah's first verse
            text = text[len(BASMALA):]
        out.append((s, v, text))
    return out


def load_quran() -> list[tuple[str, int, int]]:
    """(skeleton, surah, verse) for every word of the Quran in order."""
    return [(skeleton(w), s, v) for s, v, text in verses() for w in tokens(text)]


def passages(book: dict) -> list[dict]:
    """Every ﴿ … ﴾ passage of the main text, with its approved corrections applied."""
    out = []
    for e in book["entries"]:
        for field in ("heading", "text"):
            for m in PASSAGE.finditer(corrected(e, field) or ""):
                out.append({"entry": e["number"], "field": field, "page": e["book_page"], "text": m.group(1).strip()})
    for k, b in enumerate(book.get("author_text", [])):
        for field in ("heading", "text"):
            for m in PASSAGE.finditer(corrected(b, field) or ""):
                out.append({"entry": None, "author_text": k, "field": field, "page": b["book_page"],
                            "text": m.group(1).strip()})
    return out


class Quran:
    def __init__(self) -> None:
        self.words = load_quran()
        self.keys = [w for w, _, _ in self.words]
        self.index: dict[tuple, list[int]] = {}
        for i in range(len(self.keys) - 2):
            self.index.setdefault(tuple(self.keys[i:i + 3]), []).append(i)

    def place(self, mine: list[str]) -> tuple[int, int] | None:
        """The stretch of the Quran that the passage quotes: the start most of its word triples point to."""
        votes: dict[int, int] = {}
        for i in range(len(mine) - 2):
            for j in self.index.get(tuple(mine[i:i + 3]), []):
                votes[j - i] = votes.get(j - i, 0) + 1
        if not votes:  # a passage of one or two words, or nothing in common
            if len(mine) < 3:
                starts = [j for j in range(len(self.keys) - len(mine) + 1) if self.keys[j:j + len(mine)] == mine]
                return (starts[0], starts[0] + len(mine)) if starts else None
            return None
        start = max(votes, key=lambda j: (votes[j], -j))
        # Allow for words the book skips or adds, then trim to the words that match.
        lo, hi = max(0, start - 5), min(len(self.keys), start + len(mine) * 2 + 10)
        sm = difflib.SequenceMatcher(None, mine, self.keys[lo:hi], autojunk=False)
        blocks = [b for b in sm.get_matching_blocks() if b.size]
        return (lo + blocks[0].b, lo + blocks[-1].b + blocks[-1].size) if blocks else None

    def ref(self, i: int) -> str:
        return f"{self.words[i][1]}:{self.words[i][2]}"


def compare(quran: Quran, piece: list[str]) -> dict | None:
    """Place one piece of a passage in the Quran and list its differences, or None if it isn't found."""
    mine = [skeleton(t) for t in piece]
    span = quran.place(mine)
    if span is None:
        return None
    lo, hi = span
    sm = difflib.SequenceMatcher(None, mine, quran.keys[lo:hi], autojunk=False)
    if sum(b.size for b in sm.get_matching_blocks()) < MIN_MATCH * len(mine):
        return None
    same = lo == hi - 1 or quran.words[lo][1:] == quran.words[hi - 1][1:]
    out = {"quran": quran.ref(lo) if same else f"{quran.ref(lo)}–{quran.ref(hi - 1)}", "findings": [],
           "matched": sum(b.size for b in sm.get_matching_blocks())}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and (joined(mine[i1:i2]) == joined(quran.keys[lo + j1:lo + j2]) or i2 - i1 == j2 - j1 and all(
                same_spelling(mine[i1 + k], quran.keys[lo + j1 + k]) for k in range(i2 - i1))):
            continue
        quran_words = " ".join(f"[{quran.keys[lo + j]}]" for j in range(j1, j2))
        if tag in ("delete", "replace"):
            out["findings"].append({"kind": "wrong", "printed": " ".join(piece[i1:i2]),
                                    "quran": quran_words, "at": quran.ref(lo + min(j1, hi - lo - 1))})
        else:
            out["findings"].append({"kind": "skipped", "after": " ".join(piece[max(0, i1 - 2):i1]),
                                    "quran": quran_words, "at": quran.ref(lo + j1)})
    return out


def check(quran: Quran, p: dict) -> dict:
    result = dict(p, findings=[], quran=[])
    for text in ELLIPSIS.split(p["text"]):
        piece = tokens(text)
        if not piece:
            continue
        # A hadith may quote from inside a verse and add or drop its first «و» or «ف».
        first = piece[0]
        variants = [piece]
        if normalize_word(first)[:1] in ("و", "ف") and len(normalize_word(first)) > 2:
            variants.append([first[1:]] + piece[1:])
        variants.append(["و" + first] + piece[1:])
        tries = [r for r in (compare(quran, v) for v in variants) if r]
        if not tries:
            result["status"] = "unfound"
            continue
        best = min(tries, key=lambda r: (len(r["findings"]), -r["matched"]))
        result["quran"].append(best["quran"])
        result["findings"] += best["findings"]
    result["quran"] = ", ".join(result["quran"])
    if result.get("status") != "unfound":
        result["status"] = "wrong" if any(f["kind"] == "wrong" for f in result["findings"]) else \
            "skipped" if result["findings"] else "ok"
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    names = args.names or sorted(p.stem for p in BOOK_DIR.glob("*.json"))
    quran = Quran()
    totals: dict[str, int] = {}
    for name in names:
        results = [check(quran, p) for p in passages(load_chapter(name))]
        out = ROOT / ".cache" / "reports" / f"{name}-quran.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for r in results:
            totals[r["status"]] = totals.get(r["status"], 0) + 1
            if r["status"] == "ok":
                continue
            where = f"entry {r['entry']}" if r["entry"] is not None else f"author_text {r['author_text']}"
            print(f"{r['status']:<8} {name} {where} {r['field']} p.{r['page']} {r.get('quran', '')}")
            if r["status"] == "unfound":
                print(f"         ﴿ {r['text']} ﴾")
            for f in r["findings"]:
                if f["kind"] == "wrong":
                    print(f"         {f['at']}: printed «{f['printed']}», Quran {f['quran'] or '(nothing)'}")
                else:
                    print(f"         {f['at']}: after «{f['after']}» the Quran has {f['quran']}")
    print(f"{sum(totals.values())} Quran passages: " + ", ".join(f"{k} {v}" for k, v in sorted(totals.items())))


if __name__ == "__main__":
    main()
