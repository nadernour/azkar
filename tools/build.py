"""Build the app's content from the checked chapter files (step 7, first part).

Usage: python tools/build.py

Writes two files, made fresh on every run:

    content/app/entries.json      one record per numbered entry (693), in the book's page order
    content/app/author_text.json  the Sheikh's own text (preface, verses, notes, essays …), in book order

Everything comes from content/book (the source of truth, with its approved
corrections applied), content/vocalized (the tashkeel, with the vowel readings
applied) and content/matches (the matched hadith). Nothing in content/book changes.

An entry's text is split by the book's type: the regular type before the bold
is the chain of narrators, the bold is the hadith, and regular type after it
(further chains, a narrator's remark) is "after". Entries whose type mixes
more than that (a second narration, the Sheikh's remarks between bold parts,
a chain printed in bold) keep their regular and bold parts in order and are
marked "needs_split": they are separated by reading them, in the layer.

The layer (content/layer/<chapter>.json, tools/layer.py, docs/layer.md) adds
what reading each entry gives: its title, the words to say with their count,
sections and virtue, other entries it repeats or supports, and its parts where
the type doesn't show them (which then replace the split by type). Its spans
are word numbers into the vocalized text, so their display text has the
tashkeel. Chapters without a layer file yet have no titles or words to say.
"sections" holds the keys of content/sections.json, the app's categories and
sub-categories with their Arabic names.

Spelling: the book's letter forms are kept as printed in content/book and
content/vocalized; everything written here is in the app's modern spelling
(«فى» → «في»), by tools/spelling.py and content/spelling.tsv.

Vowels: the databases write the same vowels in two ways, and everything written
here uses one (owner, 2026-12-23): a vowel or tanween stands on its own letter,
not on the alif after it («لاَ» → «لَا», «رَجُلاً» → «رَجُلًا», «الاِسْتِغْفَارِ» →
«الِاسْتِغْفَارِ»), the article's lam carries its sukun before a hamza too («الأَرْضِ»
→ «الْأَرْضِ»), and a shadda is stored before its vowel, which looks the same. No
letter and no sound changes, and content/vocalized keeps the databases' way.

Status: "accepted" for every grading the Sheikh gives as sahih or hasan (with
«لغيره», «لشواهده» …), "weak" for «ضعيف», "none" when no grading is printed.
The grading itself is kept as printed.

Reference: the matched collection and standard hadith number, only for a firm
match ("matched") in hadith-api with a standard number (match.py links only
those), of the entry or of the first of its narrations. Open-Hadith-Data's numbers (Musnad Ahmad, al-Darimi and the gaps of
hadith-api) follow its own numbering, and weak matches are uncertain, so those
entries show the book's citation alone.

The build stops, writing nothing, when:
- an approved correction's printed words don't occur exactly once in its field,
  or it corrects a field the build doesn't output
- a vocalized text no longer matches the corrected book text without its
  tashkeel (rerun tools/vocalize.py), or an entry has no vocalized text or match
- a word still waits for its vowels to be read (tools/vowel_list.py)
- an entry number is missing or repeated, or a grading is unknown
- a layer file fails tools/layer.py check (a span whose words changed, …)
- a final «ى» or «ي» is in doubt, or a row of content/spelling.tsv is no longer used
"""

import csv
import json
import pathlib
import re
import sys
from collections import Counter

from book import corrected
from spelling import modern, unused
from vowel_list import bold_flags, to_read

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOK = ROOT / "content" / "book"
VOCALIZED = ROOT / "content" / "vocalized"
MATCHES = ROOT / "content" / "matches"
LAYER = ROOT / "content" / "layer"
OUT = ROOT / "content" / "app"

TASHKEEL = re.compile("[ؐ-ًؚ-ٰٟـ]")
LETTERS = re.compile("[ء-ي]")
MARK = "[\u064b-\u0652\u0670]"  # tanween, vowels, shadda, sukun and the small upright alif
FATHA, FATHATAN, SHADDA, SUKUN = "\u064e", "\u064b", "\u0651", "\u0652"
ENTRY_FIELDS = {"text", "heading", "grading", "takhrij", "footnotes"}
AUTHOR_FIELDS = {"text", "heading", "footnotes"}


class BuildError(Exception):
    pass


def plain(text: str) -> str:
    """The text without tashkeel, its spacing made single (the vocalized text
    joins entry 6's one paragraph break)."""
    return " ".join(TASHKEEL.sub("", text).split())


def shown(text: str) -> str:
    """The text as the app shows it: modern spelling, and each vowel in its one place."""
    t = modern(text)
    t = re.sub(f"ل(ا)({MARK}+)", r"ل\2\1", t)  # «لاَ» → «لَا», «إِلاَّ» → «إِلَّا», «الاِسْمِ» → «الِاسْمِ»
    t = re.sub(f"([ء-ي])({MARK}*)ا{FATHATAN}",  # «حَقّاً» → «حَقًّا»
               lambda m: m[1] + m[2].replace(FATHA, "") + FATHATAN + "ا", t)
    return re.sub(f"((?!{SHADDA}){MARK}){SHADDA}", SHADDA + r"\1", t)


ARTICLE = re.compile(f"(?<![ء-ي\u064b-\u0652])((?:[وفبكأ]{MARK}*)*ا|(?:[وف]{MARK}*)*ل{MARK}*)ل(?=[أإآ])")


def article_sukun(word: str) -> str:
    """«الأَرْضِ» → «الْأَرْضِ», «لِلأَعْرَابِيِّ» → «لِلْأَعْرَابِيِّ»: before every other letter that doesn't
    take the lam in, the databases write its sukun."""
    return ARTICLE.sub(r"\1ل" + SUKUN, word)


def search_copy(text: str) -> str:
    """No tashkeel or punctuation; أ إ آ ٱ → ا, ة → ه, ى → ي."""
    t = plain(text)
    t = re.sub("[أإآٱ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    t = re.sub("[^ء-ي٠-٩0-9]+", " ", t)
    return " ".join(t.split())


def runs(text: str) -> list[list]:
    """[bold, text] runs of the text, split at the «**» marks. Neighbouring runs
    of the same type are joined, and punctuation alone joins the run before it."""
    out: list[list] = []
    for i, piece in enumerate(text.split("**")):
        piece = " ".join(piece.split())
        if not piece:
            continue
        bold = i % 2 == 1
        if out and (out[-1][0] == bold or not LETTERS.search(piece)):
            out[-1][1] += " " + piece
        else:
            out.append([bold, piece])
    return out


def shown_words(words: list[dict]) -> list[str]:
    """An entry's vocalized words as the app shows them, with the «**» marks.
    All of them at once: some are spelled by the words around them."""
    out = shown(" ".join(w["text"] for w in words)).split()
    return [article_sukun(t) if w["tashkeel"] in ("database", "reading") else t for t, w in zip(out, words, strict=True)]


def span_display(words: list[dict], spans: list[list[int]]) -> str:
    """The words a layer's spans cover as the app shows them, joined, without the «**» marks."""
    shown = shown_words(words)
    return " ".join(w.replace("**", "") for a, b in spans for w in shown[a:b + 1])


def wording(w: dict) -> dict:
    """What an instruction card suggests saying, vocalized, with its own count if it has one."""
    import layer
    return {"text": layer.wording_text(w, span_display), **({"count": w["count"]} if "count" in w else {})}


def apply_layer(entry: dict, item: dict, words: list[dict]) -> None:
    """Adds the layer's reading of the entry to its record."""
    entry["title"] = span_display(words, item["title"]["words"])
    if item.get("parts"):
        entry["parts"] = [{"kind": p["kind"], **({"narration": p["narration"]} if "narration" in p else {}),
                           "text": span_display(words, p["words"])} for p in item["parts"]]
        entry["needs_split"] = False
        hadith = [p["words"] for p in item["parts"] if p["kind"] == "hadith"]
        entry["search"] = search_copy(" ".join(span_display(words, h) for h in hadith))
    entry["say"] = [{
        "text": span_display(words, s["words"]),
        "count": s["count"],
        "sections": s.get("sections") or [],
        **({"instruction": True} if s.get("instruction") else {}),
        **({"guidance": True} if s.get("guidance") else {}),
        **({"section_notes": s["section_notes"]} if s.get("section_notes") else {}),
        **({"wording": [wording(w) for w in s["wording"]]} if s.get("wording") else {}),
        **({"quran": s["quran"]} if s.get("quran") else {}),
        "same_as": s.get("same_as"),
        "virtue": span_display(words, s["virtue"]["words"]) if s.get("virtue") else None,
        "note": shown(s["note"]) if s.get("note") else None,
    } for s in item.get("say") or []]
    entry["supports"] = item.get("supports") or []
    entry["layer_note"] = shown(item["note"]) if item.get("note") else None


def parts(text: str) -> tuple[list[dict], bool]:
    """The entry's parts and whether it still needs to be split by reading."""
    r = runs(text)
    layout = "".join("B" if bold else "R" for bold, _ in r)
    if layout in ("RB", "RBR"):
        kinds = ["chain", "hadith", "after"]
        return [{"kind": kinds[i], "text": t} for i, (_, t) in enumerate(r)], False
    return [{"kind": "bold" if bold else "regular", "text": t} for bold, t in r], True


def status(grading: str | None) -> str:
    if not grading:
        return "none"
    if grading == "ضعيف":
        return "weak"
    # «لغيره» alone is printed so in entry 516 (kept as printed): sahih or hasan
    # «لغيره», accepted either way.
    if grading.startswith(("صحيح", "حسن")) or grading == "لغيره":
        return "accepted"
    raise BuildError(f"unknown grading «{grading}»")


def reference(result: dict) -> dict | None:
    def standard(m: dict | None) -> bool:
        return bool(m and m["source"] == "hadith-api" and m.get("url"))

    m = result.get("match") if result["status"] == "matched" else None
    if not standard(m):  # the first narration's own match, where the entry quotes several
        m = next((x["match"] for x in result.get("narrations") or [] if x["narration"] == 1), None)
    if not standard(m):
        return None
    return {"collection": m["collection"], "number": m["number"].split(".")[0], "url": m["url"]}


def check_corrections(item: dict, fields: set[str], where: str) -> None:
    for c in item.get("corrections") or []:
        if c["status"] == "approved" and c["field"].split(".")[0] not in fields:
            raise BuildError(f"{where}: correction {c['id']} is to «{c['field']}», which the build doesn't output")


def later(item: dict) -> dict:
    notes = item.get("footnotes") or []
    return {
        "takhrij": shown(corrected(item, "takhrij")) if item.get("takhrij") else None,
        "footnotes": [shown(corrected(item, f"footnotes.{i}")) for i in range(len(notes))],
    }


def build_entry(e: dict, v: dict, m: dict, slug: str, title: str) -> dict:
    where = f"{slug} entry {e['number']}"
    check_corrections(e, ENTRY_FIELDS, where)
    text = corrected(e, "text")
    # vocalize.py writes a final «ى» that takes a vowel as «ي» («علي», «نودي»).
    if plain(v["text"]).replace("ى", "ي") != plain(text).replace("ى", "ي"):
        raise BuildError(f"{where}: the vocalized text differs from the book's corrected text; "
                         f"run tools/vocalize.py {slug}")
    unread = [w["text"] for w in v["words"] if to_read(w)]
    if unread:
        raise BuildError(f"{where}: {len(unread)} word(s) wait for their vowels to be read "
                         f"(tools/vowel_list.py {slug} --entry {e['number']})")
    p, needs_split = parts(" ".join(shown_words(v["words"])))
    bold = [x["text"] for x in p if x["kind"] in ("hadith", "bold")]
    grading = corrected(e, "grading") if e.get("grading") else None
    return {
        "number": e["number"],
        "item": e.get("label"),
        "chapter": slug,
        "chapter_title": shown(title),
        "book_page": e["book_page"],
        "heading": shown(corrected(e, "heading")) if e.get("heading") else None,
        "parts": p,
        "needs_split": needs_split,
        "grading": shown(grading) if grading else None,
        "status": status(grading),
        "citation": shown(e["citation"]),
        "reference": reference(m),
        "search": search_copy(" ".join(bold) if bold else modern(text)),
        "title": None,
        "say": [],
        "supports": [],
        "layer_note": None,
        "later": later(e),
    }


def build_author(a: dict, slug: str, title: str) -> dict:
    where = f"{slug} author text p.{a['book_page']}"
    check_corrections(a, AUTHOR_FIELDS, where)
    a = {**a, "number": where}  # corrected() names the item in its errors
    return {
        "chapter": slug,
        "chapter_title": shown(title),
        "book_page": a["book_page"],
        "after_entry": a.get("after_entry"),
        "heading": shown(corrected(a, "heading")) if a.get("heading") else None,
        "kind": a["kind"],
        "text": shown(corrected(a, "text")) if a.get("text") else "",
        "later": {"footnotes": [shown(corrected(a, f"footnotes.{i}")) for i in range(len(a.get("footnotes") or []))]},
    }


def build() -> tuple[list[dict], list[dict], Counter]:
    units = list(csv.DictReader((BOOK / "chapters.tsv").open(encoding="utf-8"), delimiter="\t"))
    units.sort(key=lambda u: int(u["from_page"]))
    entries, authors, bare = [], [], Counter()
    import layer  # imports this module's helpers
    layers = sorted(p.stem for p in LAYER.glob("*.json"))
    errors = layer.check_chapters(layers)
    if errors:
        raise BuildError(f"the layer has {len(errors)} problem(s), the first: {errors[0]} "
                         f"(tools/layer.py check)")
    for u in units:
        slug, title = u["slug"], u["title"]
        book = json.loads((BOOK / f"{slug}.json").read_text(encoding="utf-8"))
        voc = {x["number"]: x for x in json.loads((VOCALIZED / f"{slug}.json").read_text(encoding="utf-8"))["entries"]}
        mat = {x["number"]: x for x in json.loads((MATCHES / f"{slug}.json").read_text(encoding="utf-8"))["results"]}
        lay = {}
        if slug in layers:
            lay = {x["entry"]: x for x in json.loads((LAYER / f"{slug}.json").read_text(encoding="utf-8"))["entries"]}
        for e in book["entries"]:
            if e["number"] not in voc or e["number"] not in mat:
                raise BuildError(f"{slug} entry {e['number']}: no vocalized text or match; run tools/pipeline.py {slug}")
            v = voc[e["number"]]
            entries.append(build_entry(e, v, mat[e["number"]], slug, title))
            if e["number"] in lay:
                apply_layer(entries[-1], lay[e["number"]], v["words"])
            for w, b in zip(v["words"], bold_flags(v["words"])):
                if b and w["tashkeel"]:
                    bare[w["tashkeel"] == "none"] += 1
        authors += [build_author(a, slug, title) for a in book.get("author_text") or []]
    numbers = [e["number"] for e in entries]
    if len(set(numbers)) != len(numbers) or set(numbers) != set(range(1, len(numbers) + 1)):
        raise BuildError("entry numbers are missing or repeated")
    if unused():
        raise BuildError(f"content/spelling.tsv has rows no text uses: {', '.join(unused())}")
    return entries, authors, bare, layers


def write(path: pathlib.Path, data: list) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    try:
        entries, authors, bare, layers = build()
    except (BuildError, ValueError) as err:
        sys.exit(f"build stopped: {err}")
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "entries.json", entries)
    write(OUT / "author_text.json", authors)

    statuses = Counter(e["status"] for e in entries)
    split = sum(e["needs_split"] for e in entries)
    refs = sum(e["reference"] is not None for e in entries)
    print(f"{len(entries)} entries: {statuses['accepted']} accepted, {statuses['weak']} weak, "
          f"{statuses['none']} with no grading")
    print(f"  {len(entries) - split} split into chain and hadith; {split} need splitting by reading: "
          + " ".join(str(e["number"]) for e in entries if e["needs_split"]))
    print(f"  {refs} with a standard hadith number; {len(entries) - refs} with the book's citation alone")
    print(f"  hadith words without tashkeel: {bare[True]} of {bare[True] + bare[False]}")
    titled = [e for e in entries if e["title"]]
    print(f"  layer: {len(layers)} chapter(s), {len(titled)} entries read; "
          f"{sum(1 for e in titled if e['say'])} with words to say "
          f"({sum(len(e['say']) for e in entries)} dhikr), "
          f"{sum(1 for e in entries if any(s['sections'] for s in e['say']))} in a section")
    print(f"{len(authors)} passages of the Sheikh's own text: "
          + ", ".join(f"{n} {k}" for k, n in Counter(a["kind"] for a in authors).most_common()))
    print(f"Wrote {(OUT / 'entries.json').relative_to(ROOT)} and {(OUT / 'author_text.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
