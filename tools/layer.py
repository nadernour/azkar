"""The app layer (step 7): per entry, the title, the words to say with their
count, sections and virtue and, where the book's type doesn't show them,
the parts of the text. The rules for reading an entry are in docs/layer.md.

Usage:
    python tools/layer.py show [--all] ENTRY|FIRST-LAST …   the entries' words, numbered, for marking spans;
                                                 a chain before the bold type is cut to its last words
                                                 unless --all is given
    python tools/layer.py fill [CHAPTER …]       write each span's "text" from its word numbers
    python tools/layer.py check [CHAPTER …]      check the layer files (all of them by default)

The layer lives in content/layer/<chapter>.json, one record per entry of the
chapter. Every piece of text in it is given by word numbers into the entry's
word list in content/vocalized/ (0-based, the numbers of content/vowels/):
"words" is a list of spans [first, last], both ends included, read in order.
Next to it, "text" holds the words the spans cover, without tashkeel, spans
joined by « | ». `fill` writes it; `check` and the build stop when it no longer
matches, so a later change to the book's text can't move a span unnoticed.
The words an instruction card suggests saying ("wording") are spans too, given
as [entry, first, last], so they can come from any accepted entry. Where the
owner took a scholar's words instead, the wording has "quote" (the words with
their tashkeel) and "source", and `check` wants those words in that source's
quotation in content/card-sources.tsv. Quotes and notes are the only text written
by hand: `check` looks up every «quotation» in the notes.
content/card-sources.tsv says which trusted source gives each card's occasion
and each wording: `check` wants a row for every one of them.
"""

import csv
import functools
import json
import pathlib
import re
import sys

from book import corrected
from build import TASHKEEL, search_copy, status

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOK = ROOT / "content" / "book"
VOCALIZED = ROOT / "content" / "vocalized"
LAYER = ROOT / "content" / "layer"
QABAS = ROOT / "content" / "qabas-book.json"
SOURCES = ROOT / "content" / "card-sources.tsv"

CATEGORIES = json.loads((ROOT / "content" / "sections.json").read_text(encoding="utf-8"))
SECTIONS = [s["key"] for c in CATEGORIES for s in c["sections"]]
PART_KINDS = ["chain", "hadith", "remark"]
SOURCE_VALUES = {"about": {"occasion", "wording"}, "agrees": {"yes", "partly", "no"},
                 "source": {"book", "hadith", "adawi", "huwayni", "hisn", "ibn-baz", "ibn-uthaymeen", "islamqa"}}
ENTRY_KEYS = {"entry", "title", "parts", "say", "supports", "note"}
SAY_KEYS = {"words", "text", "count", "sections", "instruction", "guidance", "wording", "quran", "same_as", "virtue", "note", "section_notes", "no_card"}


def plain_word(w: str) -> str:
    return TASHKEEL.sub("", w.replace("**", ""))


def span_text(words: list[dict], spans: list[list[int]]) -> str:
    return " | ".join(" ".join(plain_word(w["text"]) for w in words[a:b + 1]) for a, b in spans)


def cut_first(text: str, letters: str) -> str:
    """The text without its first letters and their vowels («لأستغفر» → «أستغفر»)."""
    return re.sub("^" + "".join(c + TASHKEEL.pattern + "*" for c in letters), "", text) if letters else text


def wording_text(w: dict, join) -> str:
    """The words a wording's spans [entry, first, last] cover; `join` is
    span_text, or the build's span_display for the vocalized text. A quoted
    wording has its words in "quote"."""
    if "quote" in w:
        return plain_word(w["quote"]) if join is span_text else w["quote"]
    text = cut_first(" ".join(join(words_of(n), [[a, b]]) for n, a, b in w["words"]), w.get("cut", ""))
    return " ".join([text] * w.get("repeat", 1))


@functools.lru_cache(maxsize=None)
def units() -> list[dict]:
    rows = list(csv.DictReader((BOOK / "chapters.tsv").open(encoding="utf-8"), delimiter="\t"))
    return sorted(rows, key=lambda u: int(u["from_page"]))


@functools.lru_cache(maxsize=None)
def vocalized(slug: str) -> dict[int, dict]:
    path = VOCALIZED / f"{slug}.json"
    if not path.exists():
        return {}
    return {e["number"]: e for e in json.loads(path.read_text(encoding="utf-8"))["entries"]}


@functools.lru_cache(maxsize=None)
def book_entries(slug: str) -> dict[int, dict]:
    return {e["number"]: e for e in json.loads((BOOK / f"{slug}.json").read_text(encoding="utf-8"))["entries"]}


@functools.lru_cache(maxsize=None)
def chapter_of(number: int) -> str:
    for u in units():
        if number in book_entries(u["slug"]):
            return u["slug"]
    sys.exit(f"no entry {number}")


def words_of(number: int) -> list[dict]:
    return vocalized(chapter_of(number))[number]["words"]


def texts(item: dict):
    """Every piece of text of a layer entry given by word spans, as (where, dict)."""
    if isinstance(item.get("title"), dict):
        yield "title", item["title"]
    for key in ("parts", "say"):
        for i, x in enumerate(item.get(key) or []):
            if "words" in x:
                yield f"{key}[{i}]", x
            if isinstance(x.get("virtue"), dict):
                yield f"{key}[{i}].virtue", x["virtue"]


CHAIN_TAIL = 8


def show(numbers: list[int], whole: bool = False) -> None:
    for n in numbers:
        slug = chapter_of(n)
        e, v = book_entries(slug)[n], vocalized(slug)[n]
        print(f"== entry {n} ({slug}, p. {e['book_page']}) heading: {e.get('heading')}")
        print(f"   grading: {e.get('grading')}  citation: {e.get('citation')}")
        out = []
        bold = next((i for i, w in enumerate(v["words"]) if w["text"].startswith("**")), 0)
        start = 0 if whole else max(0, bold - CHAIN_TAIL)
        if start:
            out.append(f"[0-{start - 1} chain]")
        for i, w in enumerate(v["words"]):
            if i < start:
                continue
            t = w["text"]
            # ⟦ opens and ⟧ closes the bold type (the «**» marks)
            word = ("⟦" if t.startswith("**") else "") + plain_word(t) + ("⟧" if t.endswith("**") and len(t) > 2 else "")
            out.append(f"{i}:{word}")
        print("   " + " ".join(out))
        print()


def write(path: pathlib.Path, data: dict) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2)
    # lists of numbers on one line: "words": [[12, 40], [44, 50]], "supports": [112, 113]
    for pattern in (r"\[\s+((?:\d+,\s+)+\d+)\s+\]", r"\[\s+((?:\[[\d, ]+\],\s+)*\[[\d, ]+\])\s+\]"):
        text = re.sub(pattern, lambda m: "[" + re.sub(r",\s+", ", ", m.group(1)) + "]", text)
    path.write_text(text + "\n", encoding="utf-8")


def fill(slugs: list[str]) -> None:
    for slug in slugs:
        path = LAYER / f"{slug}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        voc = vocalized(slug)
        for item in data["entries"]:
            words = voc[item["entry"]]["words"]
            for _, x in texts(item):
                if valid_spans(x["words"], len(words)):
                    x["text"] = span_text(words, x["words"])
            for s in item.get("say") or []:
                for w in s.get("wording") or []:
                    w["text"] = wording_text(w, span_text)
        write(path, data)
        print(f"filled {path.relative_to(ROOT)}")


def valid_spans(spans, n: int) -> bool:
    if not (isinstance(spans, list) and spans):
        return False
    last = -1
    for s in spans:
        if not (isinstance(s, list) and len(s) == 2 and last < s[0] <= s[1] < n):
            return False
        last = s[1]
    return True


def check_wording(say: dict, statuses: dict[int, str], rows: list[dict]) -> list[str]:
    """The suggested words of an instruction card: spans of accepted entries, or
    words quoted from a source; `rows` are the card's rows in card-sources.tsv."""
    errors = []
    if say.get("wording") and not (say.get("instruction") and "same_as" not in say):
        errors.append("only an instruction with a card of its own has a wording")
    for w in say.get("wording") or []:
        if set(w) - ({"quote", "source", "text", "count"} if "quote" in w else {"words", "text", "count", "cut", "repeat"}):
            errors.append(f"unknown wording keys {sorted(w)}")
        if "count" in w and (not isinstance(w["count"], int) or w["count"] < 1):
            errors.append(f"wording count {w['count']!r}")
        if "repeat" in w and (not isinstance(w["repeat"], int) or w["repeat"] < 2):
            errors.append(f"wording repeat {w['repeat']!r}")
        if "quote" in w:
            quotes = [search_copy(r["quote"]) for r in rows if r["about"] == "wording" and r["source"] == w.get("source")]
            if not any(f" {search_copy(w['quote'])} " in f" {q} " for q in quotes):
                errors.append(f"wording «{w['quote']}» isn't in a quotation from {w.get('source')} ({SOURCES.name})")
            if w.get("text") != wording_text(w, span_text):
                errors.append(f"the wording's text doesn't match its quote «{w['quote']}» (run fill)")
            continue
        bad = [x for x in w["words"] if len(x) != 3 or statuses.get(x[0]) != "accepted"
               or not valid_spans([x[1:]], len(words_of(x[0])))]
        if bad:
            errors.append(f"wording {bad}: not [entry, first, last] of an accepted entry")
        elif w.get("text") != wording_text(w, span_text):
            errors.append(f"the wording's text doesn't match words {w['words']} (run fill, then read it again)")
        elif w.get("cut") and not span_text(words_of(w["words"][0][0]), [w["words"][0][1:]]).startswith(w["cut"]):
            errors.append(f"wording {w['text']!r}: nothing to cut")
    return errors


def check_note(note: str, entry: int, others: list[int]) -> list[str]:
    """A note is Arabic, and each «quotation» in it is in the text of its entry,
    of the entry it repeats or of one whose number it gives."""
    errors = []
    if re.search("[A-Za-z]", note):
        errors.append(f"note not in Arabic: {note!r}")
    numbers = [int(x) for x in re.findall(r"\d+", note)]
    near = [entry, *others, *(x for x in numbers if 1 <= x <= sum(len(book_entries(u["slug"])) for u in units()))]
    texts_ = [" " + search_copy(" ".join(w["text"].replace("**", "") for w in words_of(n))) + " " for n in near]
    for q in re.findall("«([^»]+)»", note):
        if not any(f" {search_copy(q)} " in t for t in texts_):
            errors.append(f"note quotes «{q}», which isn't in entry {', '.join(map(str, near))}")
    return errors


def check_chapter(slug: str, statuses: dict[int, str]) -> list[str]:
    data = json.loads((LAYER / f"{slug}.json").read_text(encoding="utf-8"))
    voc, book = vocalized(slug), book_entries(slug)
    errors = []
    if data.get("chapter") != slug:
        errors.append(f"{slug}: \"chapter\" is {data.get('chapter')!r}")
    seen = [x["entry"] for x in data["entries"]]
    if sorted(seen) != sorted(book):
        errors.append(f"{slug}: entries missing {sorted(set(book) - set(seen))}, "
                      f"not in the chapter {sorted(set(seen) - set(book))}, or repeated")
    for item in data["entries"]:
        n = item["entry"]
        where = f"{slug} entry {n}"
        if n not in voc:
            continue
        words = voc[n]["words"]
        if set(item) - ENTRY_KEYS:
            errors.append(f"{where}: unknown keys {sorted(set(item) - ENTRY_KEYS)}")
        if not item.get("title"):
            errors.append(f"{where}: no title")
        for name, x in texts(item):
            if not valid_spans(x["words"], len(words)):
                errors.append(f"{where} {name}: words {x['words']} are not spans in order "
                              f"within its {len(words)} words")
            elif x.get("text") != span_text(words, x["words"]):
                errors.append(f"{where} {name}: the text doesn't match words {x['words']} "
                              f"(run fill, then read the span again)")
        parts = item.get("parts")
        if parts:
            pos = 0
            for i, p in enumerate(parts):
                if p.get("kind") not in PART_KINDS:
                    errors.append(f"{where} parts[{i}]: kind {p.get('kind')!r}")
                if p["kind"] != "remark" and not isinstance(p.get("narration"), int):
                    errors.append(f"{where} parts[{i}]: a {p['kind']} needs its narration number")
                if len(p["words"]) != 1 or p["words"][0][0] != pos:
                    errors.append(f"{where} parts[{i}]: one span starting at word {pos} expected")
                pos = p["words"][-1][1] + 1
            if pos != len(words):
                errors.append(f"{where}: the parts end at word {pos - 1} of {len(words) - 1}")
            if not any(p["kind"] == "hadith" and p.get("narration") == 1 for p in parts):
                errors.append(f"{where}: the parts have no hadith of narration 1")
        for i, s in enumerate(item.get("say") or []):
            w = f"{where} say[{i}]"
            if set(s) - SAY_KEYS:
                errors.append(f"{w}: unknown keys {sorted(set(s) - SAY_KEYS)}")
            if not isinstance(s.get("count"), int) or s["count"] < 1:
                errors.append(f"{w}: count {s.get('count')!r}")
            bad = [x for x in s.get("sections") or [] if x not in SECTIONS]
            if bad:
                errors.append(f"{w}: unknown sections {bad}")
            if s.get("sections") and statuses[n] != "accepted":
                errors.append(f"{w}: a {statuses[n]} entry goes in no section unless the owner places it")
            if "no_card" in s and (s["no_card"] is not True or s.get("sections")):
                errors.append(f"{w}: no_card is true, and in place of sections")
            if not s.get("sections") and not s.get("no_card") and statuses[n] == "accepted":
                errors.append(f"{w}: no section")
            if s.get("instruction") not in (None, True):
                errors.append(f"{w}: instruction {s['instruction']!r}")
            by = s.get("section_notes", {})
            if by and (not isinstance(by, dict) or s.get("note") or not set(by) <= set(s.get("sections") or []) or not all(isinstance(x, str) and x for x in by.values())):
                errors.append(f"{w}: section_notes gives a note for each of the item's own sections, in place of note")
            if "guidance" in s and (s["guidance"] is not True or not s.get("instruction") or s.get("wording")):
                errors.append(f"{w}: guidance is an instruction with no wording")
            errors += [f"{w}: {x}" for x in check_wording(s, statuses, card_sources().get((n, i), []))]
            if s.get("note"):
                errors += [f"{w}: {x}" for x in check_note(s["note"], n, [s["same_as"]] if "same_as" in s else [])]
            for q in s.get("quran") or []:
                m = re.fullmatch(r"(\d{1,3})(?::(\d{1,3})(?:-(\d{1,3}))?)?", str(q))
                if not (isinstance(q, str) and m and 1 <= int(m[1]) <= 114
                        and (not m[3] or int(m[2]) < int(m[3]))):
                    errors.append(f"{w}: quran {q!r} is not «surah», «surah:verse» or «surah:first-last»")
        if item.get("note"):
            errors += [f"{where}: {x}" for x in check_note(item["note"], n, [])]
        refs = list(item.get("supports") or [])
        for s in item.get("say") or []:
            if "same_as" in s:
                refs.append(s["same_as"])
                if statuses.get(s["same_as"]) != "accepted" and statuses[n] == "accepted":
                    errors.append(f"{where}: same_as {s['same_as']}, whose card isn't an accepted hadith's")
        for ref in refs:
            if ref not in statuses or ref == n:
                errors.append(f"{where}: refers to entry {ref}")
    return errors


def statuses() -> dict[int, str]:
    """Each entry's status for the cards: by the Qabas's grading if it prints one, else the big book's."""
    qabas = {d["entry"]: d["grading"] for d in json.loads(QABAS.read_text(encoding="utf-8"))["items"] if d["kind"] == "hadith"}
    out = {}
    for u in units():
        for n, e in book_entries(u["slug"]).items():
            out[n] = status(qabas.get(n) or corrected(e, "grading") or None)
    return out


def check_cards(slugs: list[str]) -> list[str]:
    """`order` in sections.json names exactly the section's cards, guidance first. «same_as» must lead to an entry with a card of its own, in the same sections."""
    own, errors, refs, cards_in, guidance = {}, [], [], {}, set()
    for path in sorted(LAYER.glob("*.json")):
        for item in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            say = item.get("say") or []
            own[item["entry"]] = [set(s.get("sections") or []) for s in say if "same_as" not in s]
            refs += [(path.stem, item["entry"], s) for s in say if "same_as" in s]
            guidance |= {f"{item['entry']}.{k}" for k, s in enumerate(say) if s.get("guidance")}
            for k, s in enumerate(say):
                for x in s.get("sections") or [] if "same_as" not in s else []:
                    cards_in.setdefault(x, []).append(f"{item['entry']}.{k}")
    for x in (x for c in CATEGORIES for x in c["sections"] if "order" in x):
        if sorted(x["order"]) != sorted(cards_in.get(x["key"], [])):
            errors.append(f"sections.json {x['key']}: order isn't the section's cards {cards_in.get(x['key'])}")
        if x["order"] != sorted(x["order"], key=lambda c: c not in guidance):
            errors.append(f"sections.json {x['key']}: guidance must come first")
    for slug, n, s in refs:
        ref, cards = s["same_as"], own.get(s["same_as"], [])
        if slug in slugs and not cards:
            errors.append(f"{slug} entry {n}: same_as {ref}, which has no card of its own")
        elif slug in slugs and not any(set(s.get("sections") or []) <= c for c in cards):
            errors.append(f"{slug} entry {n}: in {s['sections']}, but the card of entry {ref} isn't")
    return errors


@functools.lru_cache(maxsize=None)
@functools.lru_cache(maxsize=None)
def card_sources() -> dict[tuple[int, int], list[dict]]:
    """The rows of content/card-sources.tsv by card: (entry, place of the item in `say`, from 0)."""
    out = {}
    with SOURCES.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out.setdefault((int(r["entry"]), int(r["item"])), []).append(r)
    return out


def check_sources(slugs: list[str]) -> list[str]:
    """Every card has a source for its occasion, and one for its wording if it has one."""
    errors, left = [], dict(card_sources())
    for path in sorted(LAYER.glob("*.json")):
        for item in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            for i, s in enumerate(item.get("say") or []):
                if "same_as" in s:
                    continue
                rows = left.pop((item["entry"], i), [])
                where = f"{path.stem} entry {item['entry']} say[{i}]"
                wanted = {"occasion", "wording"} if s.get("wording") else {"occasion"}
                found = {r["about"] for r in rows}
                if path.stem not in slugs:
                    continue
                if wanted != found:
                    errors.append(f"{where}: sources for {sorted(found)}, expected {sorted(wanted)} ({SOURCES.name})")
                for r in rows:
                    bad = [k for k, values in SOURCE_VALUES.items() if r[k] not in values]
                    if bad or (r["source"] not in ("book", "hadith") and not r["url"].startswith("https://")):
                        errors.append(f"{where}: source row {r['title']!r}: {bad or 'no link'}")
    errors += [f"{SOURCES.name}: entry {n} say[{i}] has no card of its own" for n, i in left]
    return errors


def check_chapters(slugs: list[str]) -> list[str]:
    st = statuses()
    return [e for slug in slugs for e in check_chapter(slug, st)] + check_cards(slugs) + check_sources(slugs)


def check(slugs: list[str]) -> bool:
    errors = check_chapters(slugs)
    for e in errors:
        print(e)
    print(f"{len(slugs)} layer file(s): {len(errors)} problem(s)")
    return not errors


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("show", "fill", "check"):
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "show":
        whole = "--all" in args
        numbers = []
        for a in args:
            if a != "--all":
                first, _, last = a.partition("-")
                numbers += range(int(first), int(last or first) + 1)
        show(numbers, whole)
        return
    slugs = args or sorted(p.stem for p in LAYER.glob("*.json"))
    if cmd == "fill":
        fill(slugs)
    elif not check(slugs):
        sys.exit(1)


if __name__ == "__main__":
    main()
