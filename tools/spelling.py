"""The app's spelling of the book's letter forms (step 7).

    from spelling import modern
    modern("ثم مشى فى السوق")     # the «ى» of «فى» gets its dots, «مشى» stays

The book often prints a final ya without its dots («فى», «الذى»), and now and
then puts dots on a final alif («حتي»). The data keeps every word as printed; the
app shows modern spelling (owner, decisions desk, 2026-11-17). Only the shape
of a letter changes, never a word:

- a final «ى» that is a ya is shown as «ي»;
- a final «ي» that is an alif is shown as «ى»;
- the old «ىء» is shown as «ئ» («هانىء»), or «يء» after a silent letter («شىء»);
- a dotted «يء» for «ئ» («هانيء») is shown as «ئ» where the table lists it; any other
  «يء» («شيء», «يجيء») is right as it is.

The vowels decide where the word has them: a fatha before the «ى» makes it an
alif, a kasra a ya. Every other word is looked up in content/spelling.tsv,
which lists each form as printed and as shown, read in its context. A row of
several words is for a form that is an alif in one place and a ya in another
(«أولى قربى»): the longest row that fits decides, for the word it changes.

A word the vowels and the table leave open raises SpellingError: read it in its
context, then add a row. Doubtful words keep the printed letter.
"""

import csv
import functools
import pathlib
import re

TABLE = pathlib.Path(__file__).resolve().parent.parent / "content" / "spelling.tsv"

ALIF, YA = "ى", "ي"  # «ى» and «ي»
HAMZA, HAMZA_YA = "ء", "ئ"  # «ء» and «ئ»
KASRA, FATHA, FATHATAN, DAGGER_ALIF = "ِ", "َ", "ً", "ٰ"
MARKS = "ؐ-ؚـً-ٰٟ"
MARK = re.compile(f"[{MARKS}]")
WORD = re.compile(f"[ء-غف-يٱ{MARKS}]+")
LAST_YA = re.compile(f"([{MARKS}]*)[{ALIF}{YA}]([{MARKS}]*)$")

used: set[str] = set()  # the rows that have decided a word so far


class SpellingError(ValueError):
    pass


def letters(word: str) -> str:
    return MARK.sub("", word)


@functools.lru_cache(maxsize=None)
def rows() -> dict[str, list[tuple[list[str], int, str]]]:
    """{printed word: [(the row's words, the word's place in them, as shown)]}, the longest rows first."""
    out: dict[str, list] = {}
    with TABLE.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            printed, shown = r["printed"].split(), r["shown"].split()
            changed = [i for i, (a, b) in enumerate(zip(printed, shown)) if a != b]
            if len(printed) != len(shown) or (len(printed) > 1 and len(changed) != 1):
                raise SpellingError(f"spelling.tsv: «{r['printed']}» → «{r['shown']}» must change one word")
            at = changed[0] if changed else 0
            respell(printed[at], shown[at])  # only the changes allowed above
            if any(printed == x[0] for x in out.get(printed[at], [])):
                raise SpellingError(f"spelling.tsv: «{r['printed']}» is listed twice")
            out.setdefault(printed[at], []).append((printed, at, shown[at]))
    for found in out.values():
        found.sort(key=lambda x: -len(x[0]))
    return out


def respell(word: str, shown: str) -> str:
    """The word, with its marks, in the letters of `shown`."""
    old = letters(word)
    if old == shown:
        return word
    if old[:-1] == shown[:-1] and {old[-1], shown[-1]} == {ALIF, YA}:
        return LAST_YA.sub(lambda m: m[1] + shown[-1] + m[2], word)
    if old.endswith((ALIF + HAMZA, YA + HAMZA)) and shown == old[:-2] + HAMZA_YA:
        return re.sub(f"[{ALIF}{YA}][{MARKS}]*{HAMZA}", HAMZA_YA, word)
    if old.endswith(ALIF + HAMZA) and shown == old[:-2] + YA + HAMZA:
        return word.replace(ALIF, YA)
    raise SpellingError(f"«{old}» → «{shown}» changes more than the shape of a letter")


def by_vowels(word: str) -> str | None:
    """The letter the vowels give a final «ى» or «ي», or None if they leave it open."""
    before, after = LAST_YA.search(word).groups()
    if KASRA in before or set(after) - {FATHATAN, DAGGER_ALIF, "ـ"}:
        return YA
    if FATHA in before or FATHATAN in before + after or DAGGER_ALIF in before + after:
        return ALIF
    return None


def modern(text: str) -> str:
    """The text in the app's spelling."""
    found = list(WORD.finditer(text))
    plain = [letters(m[0]) for m in found]

    def show(i: int) -> str:
        word, old = found[i][0], plain[i]
        if ALIF not in old and not old.endswith((YA, YA + HAMZA)):
            return word
        row = next((r for r in rows().get(old, []) if i >= r[1] and
                    plain[i - r[1]:i - r[1] + len(r[0])] == r[0]), None)
        vowels = by_vowels(word) if old[-1] in (ALIF, YA) else None
        context = " ".join(plain[max(0, i - 4):i + 5])
        if vowels and old.endswith(ALIF) and (row is None or len(row[0]) == 1):
            return respell(word, old[:-1] + vowels)
        if row:
            if vowels == YA and row[2][-1] == ALIF or vowels == ALIF and row[2][-1] == YA:
                raise SpellingError(f"the vowels of «{word}» contradict spelling.tsv, in «{context}»")
            used.add(" ".join(row[0]))
            return respell(word, row[2])
        if old.endswith(YA + HAMZA) or old.endswith(YA) and vowels != ALIF:
            return word
        raise SpellingError(f"«{word}» isn't in content/spelling.tsv, in «{context}»: read it there and add it")

    out, end = [], 0
    for i, m in enumerate(found):
        out += [text[end:m.start()], show(i)]
        end = m.end()
    return "".join(out) + text[end:]


def unused() -> list[str]:
    """The table's rows that have decided no word: they are left from a text that has changed."""
    return sorted({" ".join(r[0]) for found in rows().values() for r in found} - used)
