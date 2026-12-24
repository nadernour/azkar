"""Add tashkeel to the book's text from each entry's matched hadith.

Usage: python tools/vocalize.py adhan

Reads content/book/<name>.json and content/matches/<name>.json, writes
content/vocalized/<name>.json. Run tools/match.py first.

Rules (see "Content pipeline" in the README):
- The book's wording and letters are kept; only marks are added.
- A word takes the database's marks only when it lines up with the same word
  in the matched hadith and has the same letters.
- The book's own printed marks always stay. If the database disagrees with
  one of them, the word keeps only the book's marks and is flagged.
- Words without such a match get no tashkeel.
- Words next to a difference are flagged, because their endings can depend on it.
  So are the neighbours of a word whose printed mark disagrees with the database.
- The book's small upright alif («السمٰوات») is a letter form, not a vowel: it
  stays, and the database's marks are added around it.
- The hamza's seat is the book's. Where the book prints «إ» and the database «أ»
  (or the other way round) and the book's reading is kept, the hamza's vowel
  follows the book's seat and the word is flagged.
- A final «ى» that takes a vowel, shadda or sukun from the database is a ya
  («إِلَيَّ»), so it is written «ي»; a bare «ى» stays as printed.
- A database word ending in sukun right before a joining hamza takes the helping
  vowel of joined speech («مِنْ اللَّهِ» → «مِنَ اللَّهِ», «عَنْ ابْنِ» → «عَنِ ابْنِ»,
  «أَدْرَكْتُمْ الْ» → «أَدْرَكْتُمُ الْ»); such words carry "helping_vowel".

Narrations. An entry can quote further narrations, and its match fits only one
of them. A narration with a firm match of its own (tools/match.py, "narrations")
is lined up with that hadith alone, where this gives tashkeel to at least
MIN_GAIN more of its words. The entry's "narrations" names the hadith each of these took its marks
from.

Other sources. Every word that took the database's marks is compared with
three vocalized texts (tools/vowel_sources.py):
- Open-Hadith-Data: where the matched hadith comes from hadith-api, the same
  hadith there, found by its word pairs.
- Hisn al-Muslim: the azkar items that share at least three word triples with
  the entry.
- dorar.net: the narrations found for a few phrases of the entry's text.
The other text is lined up with the entry. For Hisn al-Muslim and dorar.net,
which hold other narrations, a word counts only inside a run of at least
MIN_RUN agreeing words, and not at a run's end where the texts go on
differently. Only vowels both write count: a sukun, a mark one leaves out (the
lam before a hamza on alif, a last letter's pause form «عَنْ» for the helping
vowel «عَنِ») and a vowel written on the alif after its letter («لاَ» / «لَا»)
are spelling habits, not readings. The shadda counts too, except on dorar.net,
whose editors often leave it out. A word on which any source writes a
different vowel gets "readings": for each source that compared it, how many of
its texts write the same vowels ("same") and each different spelling
(«كَلِّ»: open-hadith-data {"كُلِّ": 1}). Each entry's "compared" says how
many of its words each source compared. The sources share some errors'
origins, so agreement is no proof; these words are the ones a reader must
look at first.

Vowel readings. The words read by Claude (those with "readings", "near_difference"
or "conflict" first) are recorded in content/vowels/<name>.json:
{"readings": [{"entry", "word" (index in "words"), "vocalized" (the word as
this tool writes it), "reading" (the word as it should be), "reason"}]}. A
reading equal to the word confirms it ("read": "kept"); another one replaces it
("read": "fixed", the word as this tool wrote it kept in "vocalized"). A word the
database left without marks can take them from a reading too, whose reason names
the vocalized text they come from ("tashkeel": "reading"). The book's letters
never change: a reading only adds or moves marks. A reading whose word has
changed since is reported as stale and left out.
"""

import argparse
import collections
import difflib
import json
import pathlib

from arabic import normalize_word, words as normalized_words
from book import corrected, load_chapter
from match import load_open_hadith, narration_words, pairs
from vowel_sources import Dorar, HisnAlMuslim

ROOT = pathlib.Path(__file__).resolve().parent.parent
MATCHES_DIR = ROOT / "content" / "matches"
OUT_DIR = ROOT / "content" / "vocalized"
VOWELS_DIR = ROOT / "content" / "vowels"

MARKS = ({chr(c) for c in range(0x064B, 0x0660)} | {"ٰ"}
         | {chr(c) for c in range(0x0610, 0x061B)} | {chr(c) for c in range(0x06D6, 0x06EE)})
# Letter forms that count as the same letter when lining up a word.
FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
DAGGER_ALIF = "ٰ"
FATHA, DAMMA, KASRA, FATHATAN = "َ", "ُ", "ِ", "ً"
# The short vowel a hamza seat carries when the database has the other seat.
SEAT_VOWEL = {"إ": KASRA, "أ": FATHA}
SALUTATION = "ﷺ"
SALUTATION_WORDS = [normalize_word(w) for w in "صلى الله عليه وسلم".split()]
SUKUN = "ْ"
SAME_HADITH = 0.6  # share of the matched hadith's word pairs the other database's hadith must have
MIN_GAIN = 4  # words more that a narration's own match must vocalize to be used instead of the entry's
MIN_RUN = 3  # agreeing words in a row before a word of another narration is compared


def is_letter(ch: str) -> bool:
    return ("ء" <= ch <= "ي" and ch != "ـ") or ch == "ٱ"


def letters(token: str) -> list[list[str]]:
    """[letter, marks] pairs for each Arabic letter of a token."""
    out = []
    for ch in token:
        if ch in MARKS:
            if out:
                out[-1][1] += ch
        elif is_letter(ch):
            out.append([ch, ""])
    return out


def transfer(book_token: str, db_token: str) -> tuple[str, str | None]:
    """Put db_token's marks on book_token's letters. Returns (token, problem)."""
    b, d = letters(book_token), letters(db_token)
    # A name that wraps to the start of a printed line is written «ابن» for «بن».
    if len(b) == len(d) + 1 and b[0][0] == "ا" and d and d[0][0] == "ب":
        d = [["ا", ""]] + d
    if len(b) != len(d) or any(x.translate(FOLD) != y.translate(FOLD) for (x, _), (y, _) in zip(b, d)):
        return book_token, "letters_differ"
    marks = []
    for (book_letter, book_marks), (db_letter, db_marks) in zip(b, d):
        printed = book_marks.replace(DAGGER_ALIF, "")
        if printed and db_marks and not set(printed) <= set(db_marks):
            return book_token, "conflict"
        new = db_marks or book_marks
        if DAGGER_ALIF in book_marks and DAGGER_ALIF not in new:
            new += DAGGER_ALIF
        if seats_differ(book_letter, db_letter) and not printed:
            new = "".join(SEAT_VOWEL[book_letter] if m in (FATHA, DAMMA, KASRA) else m for m in new)
        marks.append(new)
    out, k = [], 0
    for ch in book_token:
        if ch in MARKS:
            continue
        if is_letter(ch):
            if ch == "ى" and set(marks[k]) - {FATHATAN, DAGGER_ALIF}:
                ch = "ي"
            out.append(ch)
            out.append(marks[k])
            k += 1
        else:
            out.append(ch)
    return "".join(out), None


def seats_differ(book_letter: str, db_letter: str) -> bool:
    return book_letter != db_letter and book_letter in SEAT_VOWEL and db_letter in SEAT_VOWEL


def hamza_seat_differs(book_token: str, db_token: str) -> bool:
    """The book prints «إ» where the database has «أ», or the other way round."""
    return any(seats_differ(x, y) for (x, _), (y, _) in zip(letters(book_token), letters(db_token)))


def token_words(tokens: list[str]) -> tuple[list[str], list[int]]:
    """Normalized words of the tokens, and the token each word came from."""
    ws, owners = [], []
    for i, t in enumerate(tokens):
        parts = SALUTATION_WORDS if t == SALUTATION else [normalize_word(t)]
        for w in parts:
            if w:
                ws.append(w)
                owners.append(i)
    return ws, owners


def vocalize(text: str, db_text: str | None) -> list[dict]:
    tokens = text.split()
    has_letters = [bool(letters(t)) and t != SALUTATION for t in tokens]
    paired, near = {}, set()
    if db_text:
        db_tokens = db_text.split()
        bw, b_owner = token_words(tokens)
        dw, d_owner = token_words(db_tokens)
        matcher = difflib.SequenceMatcher(None, bw, dw, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for k in range(i2 - i1):
                    paired.setdefault(b_owner[i1 + k], db_tokens[d_owner[j1 + k]])
                continue
            if i1 > 0:
                near.add(b_owner[i1 - 1])
            if i2 < len(bw):
                near.add(b_owner[i2])

    words = []
    for i, t in enumerate(tokens):
        if not has_letters[i]:
            words.append({"text": t, "tashkeel": None, "flag": None})
            continue
        own_marks = any(ch in MARKS for ch in t)
        if i in paired:
            new, problem = transfer(t, paired[i])
            if problem is None:
                flagged = i in near or hamza_seat_differs(t, paired[i])
                words.append({"text": new, "tashkeel": "database",
                              "flag": "near_difference" if flagged else None})
                continue
            words.append({"text": t, "tashkeel": "book" if own_marks else "none", "flag": problem})
            continue
        words.append({"text": t, "tashkeel": "book" if own_marks else "none",
                      "flag": "no_match" if db_text else None})
    # A printed mark that disagrees with the database can change the reading of the words around it
    # (a verb for a noun), so their database endings are flagged too.
    with_letters = [i for i in range(len(tokens)) if has_letters[i]]
    for k, i in enumerate(with_letters):
        if words[i]["flag"] == "conflict":
            for j in with_letters[max(0, k - 1):k] + with_letters[k + 1:k + 2]:
                if words[j]["tashkeel"] == "database" and words[j]["flag"] is None:
                    words[j]["flag"] = "near_difference"
    return words


def bare(words: list[dict]) -> int:
    return sum(w["tashkeel"] in ("none", "book") for w in words)


def vocalize_narrations(tokens: list[str], words: list[dict], result: dict,
                        narrations: dict[int, list[int]]) -> dict[int, dict]:
    """Give each narration the marks of its own match where that fits better than the entry's.
    Changes words; returns {narration: match} of those that took theirs."""
    used = {}
    for x in result.get("narrations") or []:
        indexes = narrations[x["narration"]]
        own = vocalize(" ".join(tokens[i] for i in indexes), x["match"]["text"])
        if bare(own) + MIN_GAIN <= bare([words[i] for i in indexes]):
            used[x["narration"]] = x["match"]
            for i, w in zip(indexes, own):
                words[i] = w
    return used


PLURAL_MIM = ("هُمْ", "هِمْ", "كُمْ", "تُمْ")


def helping_vowels(words: list[dict]) -> None:
    """A word ending in sukun meets the joining hamza of the next word («مِنْ» «الله»): in joined
    speech it takes a helping vowel, which the database often leaves out, writing the pause form.
    Only database marks change, and only where nothing comes between the two words (a quotation
    mark or comma means a pause). The vowel is a fatha for «مِن» before the article, a damma for
    the plural «هم كم تم», a kasra otherwise («عَنِ ابنِ»)."""
    for w, nxt in zip(words, words[1:]):
        t = w["text"].rstrip("*")
        if w["tashkeel"] != "database" or not t.endswith(SUKUN):
            continue
        start = nxt["text"].lstrip("*")
        if not start or start[0] not in "اٱ" or len(letters(start)) < 2:
            continue
        bare = "".join(ch for ch, _ in letters(start))
        if t == "مِنْ" and bare.startswith("ال"):
            vowel = FATHA
        elif t.endswith(PLURAL_MIM):
            vowel = DAMMA
        else:
            vowel = KASRA
        i = w["text"].rindex(SUKUN)
        w["text"] = w["text"][:i] + vowel + w["text"][i + 1:]
        w["helping_vowel"] = True


def vowels(token: str) -> list[list[str]]:
    """[letter, vowels] of a token, without sukun or dagger alif. A vowel written on a bare alif or «ى»
    belongs to the letter before it («لاَ» is «لَا», «رَبَّاً» is «رَبًّا»)."""
    out = [[ch, "".join(m for m in marks if m not in (SUKUN, DAGGER_ALIF))] for ch, marks in letters(token)]
    for i in range(1, len(out)):
        if out[i][0] in "اى" and out[i][1] and not out[i - 1][1]:
            out[i - 1][1], out[i][1] = out[i][1], ""
        elif out[i][0] == "ا" and out[i][1] == FATHATAN and out[i - 1][1].replace(SHADDA, "") == FATHA:
            # «مَقَامَاً» is «مَقَامًا» with the tanween written on the alif.
            out[i - 1][1], out[i][1] = out[i - 1][1].replace(FATHA, FATHATAN), ""
    return out


SHADDA = "ّ"


def relation(mine: str, other: str, shadda: bool = True) -> str | None:
    """"same" if the two write the same vowels on every letter where both write one, "different" if
    not, None if they can't be compared (different letters, or nothing written on the same letter).
    A shadda counts where both write marks on the letter, unless shadda=False (a source that often
    leaves the shadda out)."""
    a, b = vowels(mine), vowels(other)
    if len(a) != len(b):
        return None
    compared = different = False
    for (letter, x), (_, y) in zip(a, b):
        if letter in "اى" or not x or not y:
            continue
        vx, vy = sorted(x.replace(SHADDA, "")), sorted(y.replace(SHADDA, ""))
        if vx and vy:
            compared = True
            different |= vx != vy
        if shadda and (SHADDA in x) != (SHADDA in y):
            compared = True
            different = True
    return ("different" if different else "same") if compared else None


class SecondDatabase:
    """The matched hadith as Open-Hadith-Data has it, found by its word pairs."""

    def __init__(self) -> None:
        self.rows: dict[str, list[dict]] = collections.defaultdict(list)
        self.index: dict[str, dict] = collections.defaultdict(lambda: collections.defaultdict(list))
        for row in load_open_hadith():
            k = len(self.rows[row["collection"]])
            self.rows[row["collection"]].append(row)
            for p in row["pairs"]:
                self.index[row["collection"]][p].append(k)

    def find(self, match: dict) -> str | None:
        if match.get("source") != "hadith-api" or match["collection"] not in self.rows:
            return None
        own = pairs(normalized_words(match["text"]))
        votes = collections.Counter(k for p in own for k in self.index[match["collection"]].get(p, ()))
        if not votes:
            return None
        k, n = votes.most_common(1)[0]
        return self.rows[match["collection"]][k]["text"] if n >= SAME_HADITH * len(own) else None


def key(token: str) -> str:
    return "".join(ch.translate(FOLD) for ch, _ in letters(token))


SALUTATION_KEYS = [key(w) for w in "صلى الله عليه وسلم".split()]


def compare(words: list[dict], other_text: str, name: str, min_run: int, seen: dict) -> set[int]:
    """Line the other text up with the entry and compare the vowels of each word that took the
    database's marks. In seen[word index][name], counts "same" and each differing spelling. With
    min_run > 1, only words inside a run of at least min_run agreeing words count, and a run's end
    word only where the other text ends too (its ending can depend on the next word). Returns the
    indexes of the words compared."""
    mine = [i for i, w in enumerate(words) if letters(w["text"])]
    other = [t for t in other_text.split() if letters(t)]
    keys = [key(t) for t in other]
    for k in range(len(keys) - 3, -1, -1):
        if keys[k:k + 4] == SALUTATION_KEYS:
            del other[k:k + 4], keys[k:k + 4]
    matcher = difflib.SequenceMatcher(None, [key(words[i]["text"]) for i in mine], keys, autojunk=False)
    compared = set()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal" or i2 - i1 < min_run:
            continue
        for k in range(i2 - i1):
            edge = (k == 0 and i1 > 0 and j1 > 0) or (k == i2 - i1 - 1 and i2 < len(mine) and j2 < len(other))
            w, t = words[mine[i1 + k]], other[j1 + k]
            if w["tashkeel"] != "database" or (min_run > 1 and edge):
                continue
            r = relation(w["text"], t, shadda=name != "dorar")
            if r:
                compared.add(mine[i1 + k])
                counts = seen.setdefault(mine[i1 + k], {}).setdefault(name, collections.Counter())
                counts["same" if r == "same" else t] += 1
    return compared


def quran_spans(tokens: list[str]) -> list[bool]:
    """Whether each token is inside ﴿…﴾."""
    out, inside = [], False
    for t in tokens:
        if "﴿" in t:
            inside = True
        out.append(inside)
        if "﴾" in t:
            inside = False
    return out


def apply_readings(name: str, entry_number: int, words: list[dict], readings: list[dict]) -> None:
    """Apply the vowel readings decided for this entry (content/vowels/<name>.json). A reading whose
    word no longer has the vowels it was decided on is reported and left out."""
    for r in readings:
        if r["entry"] != entry_number:
            continue
        w = words[r["word"]] if r["word"] < len(words) else None
        if w is None or w["text"] != r["vocalized"]:
            print(f"  stale vowel reading: {name} entry {entry_number} word {r['word']} "
                  f"({r['vocalized']} → {r['reading']}), the word is now {w['text'] if w else 'missing'}")
            continue
        bare = lambda t: "".join(ch for ch in t if ch not in MARKS)
        if bare(r["reading"]) != bare(r["vocalized"]):
            raise SystemExit(f"{name} entry {entry_number} word {r['word']}: the reading "
                             f"{r['reading']} changes the letters of {r['vocalized']}")
        w["read"] = "kept" if r["reading"] == r["vocalized"] else "fixed"
        if w["read"] == "fixed":
            w["vocalized"], w["text"] = w["text"], r["reading"]
            if w["tashkeel"] == "none":
                w["tashkeel"] = "reading"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--offline", action="store_true", help="use only dorar.net answers already cached")
    args = parser.parse_args()

    book = load_chapter(args.name)
    matches = json.loads((MATCHES_DIR / f"{args.name}.json").read_text(encoding="utf-8"))
    results = {r["number"]: r for r in matches["results"]}
    readings_path = VOWELS_DIR / f"{args.name}.json"
    readings = json.loads(readings_path.read_text(encoding="utf-8"))["readings"] if readings_path.exists() else []
    narrations = narration_words(args.name)
    second, hisn, dorar = SecondDatabase(), HisnAlMuslim(), Dorar(args.offline)
    entries = []
    for entry in book["entries"]:
        match = results[entry["number"]]["match"]
        text, parts = corrected(entry, "text"), narrations.get(entry["number"], {})
        words = vocalize(text, match["text"] if match else None)
        used = vocalize_narrations(text.split(), words, results[entry["number"]], parts)
        helping_vowels(words)
        seen, compared = {}, {}
        if any(w["tashkeel"] == "database" for w in words):
            tokens = [w["text"] for w in words]
            elsewhere = {i for n in used for i in parts[n]}
            groups = [([i for i in range(len(words)) if i not in elsewhere], match)] if match else []
            groups += [(parts[n], m) for n, m in used.items()]
            for indexes, m in groups:
                other_text = second.find(m)
                if not other_text:
                    continue
                part: dict = {}
                found = compare([words[i] for i in indexes], other_text, "open-hadith-data", 1, part)
                compared["open-hadith-data"] = compared.get("open-hadith-data", 0) + len(found)
                seen.update({indexes[k]: counts for k, counts in part.items()})
            keys = [k for k in (normalize_word(t) for t in tokens) if k]
            compared["hisn-al-muslim"] = len(set().union(*(compare(words, t, "hisn-al-muslim", MIN_RUN, seen)
                                                           for t in hisn.find(keys))))
            usable = [w["tashkeel"] == "database" and not q for w, q in zip(words, quran_spans(tokens))]
            compared["dorar"] = len(set().union(*(compare(words, t, "dorar", MIN_RUN, seen)
                                                  for t, _ in dorar.texts(tokens, usable))))
        for i, by_source in seen.items():
            if any(set(c) - {"same"} for c in by_source.values()):
                words[i]["readings"] = {source: dict(c) for source, c in sorted(by_source.items())}
        apply_readings(args.name, entry["number"], words, readings)
        counts = collections.Counter()
        for w in words:
            for k in (w["tashkeel"], w["flag"], "readings" if "readings" in w else None,
                      f"read_{w['read']}" if "read" in w else None):
                if k:
                    counts[k] += 1
        entries.append({
            "number": entry["number"],
            "heading": corrected(entry, "heading"),
            "match": f"{match['collection']} {match['number']}" if match else None,
            **({"narrations": {n: f"{m['collection']} {m['number']}" for n, m in used.items()}} if used else {}),
            "text": " ".join(w["text"] for w in words),
            "counts": dict(sorted(counts.items())),
            "compared": {k: v for k, v in compared.items() if v},
            "words": words,
        })
        print(f"{entry['number']:>4}  " + "  ".join(f"{k}={v}" for k, v in sorted(counts.items())))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.name}.json"
    out.write_text(json.dumps({"chapter": book["chapter"], "entries": entries},
                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if dorar.skipped:
        print(f"{dorar.skipped} dorar.net search(es) skipped: run again to compare with dorar.net")
    print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
