"""The layer's review page: each entry as the app's card would show it, with the
full text marked (parts, words to say, virtue), and a place for the owner's
answer on each entry, on a whole chapter and on the open questions.

Usage: python tools/layer_report.py [CHAPTER ...] [--questions FILE]

Without a chapter, the page covers every chapter in content/layer/. Writes
.cache/reports/layer/index.html and entries.json (one entry per line), which
the page fetches: publish both as one artifact that declares the db
capability, or look at them through `python -m http.server`. Answers are saved
in the artifact's database, collection "verdicts": "e-<entry>", "c-<chapter>"
or the question's id.
FILE is a JSON list of {"id", "head", "text": [paragraphs], "options", "rec",
"entries", "list"}; "list" adds a list the page draws itself: "tree" (the
categories), "wording" (what each instruction card suggests saying), "named"
(the Prophet's duas for particular people) or "spelling" (the words the app
spells otherwise than the book, tools/spelling.py). The page is in Arabic, with English
for technical terms, as the owner asked on 2026-12-12.
"""

import csv
import json
import pathlib
import sys
from collections import Counter

from layer import BOOK, CATEGORIES, LAYER, ROOT, book_entries, vocalized
from build import shown_words, status, wording
from book import corrected
from spelling import ALIF, YA, WORD, letters, modern
from vowel_list import bold_flags

OUT = ROOT / ".cache" / "reports" / "layer"
QURAN = ROOT / ".cache" / "quran" / "quran-simple.txt"


def quran_text(ref: str) -> dict:
    surah, _, verses = ref.partition(":")
    first, _, last = verses.partition("-")
    lines = [l.split("|") for l in QURAN.read_text(encoding="utf-8").splitlines() if l and l[0].isdigit()]
    ayat = [t for s, a, t in lines if s == surah and (not first or int(first) <= int(a) <= int(last or first))]
    digits = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
    return {"ref": ref, "text": " ".join(f"{t} ﴿{str(i).translate(digits)}﴾" for i, t in enumerate(ayat, int(first or 1)))}


def entry_data(slug: str, e: dict, item: dict, words: list[dict]) -> dict:
    """One entry for the page. `parts` is [first, last, kind, narration] over
    the words; `marks` lists each dhikr's spans and `virtues` the virtues'."""
    if item.get("parts"):
        parts = sorted([a, b, p["kind"], p.get("narration", 0)] for p in item["parts"] for a, b in p["words"])
    else:
        parts, seen = [], False
        for i, bold in enumerate(bold_flags(words)):
            seen = seen or bold
            kind = "hadith" if bold else "after" if seen else "chain"
            if parts and parts[-1][2] == kind:
                parts[-1][1] = i
            else:
                parts.append([i, i, kind, 0 if kind == "after" else 1])
    text = [w.replace("**", "") for w in shown_words(words)]
    display = lambda spans: " ".join(" ".join(text[a:b + 1]) for a, b in spans)
    grading = corrected(e, "grading") if e.get("grading") else None
    say = item.get("say") or []
    return {
        "n": e["number"],
        "chapter": slug,
        "page": e["book_page"],
        "heading": modern(corrected(e, "heading")) if e.get("heading") else None,
        "grading": grading,
        "status": status(grading),
        "title": display(item["title"]["words"]),
        "own_parts": bool(item.get("parts")),
        "say": [{
            "text": display(s["words"]) if s.get("words") else "",
            "count": s["count"],
            "sections": s.get("sections") or [],
            "instruction": bool(s.get("instruction")),
            "wording": [wording(w) for w in s.get("wording") or []],
            "quran": [quran_text(q) for q in s.get("quran") or []],
            "virtue": display(s["virtue"]["words"]) if s.get("virtue") else None,
            "same_as": s.get("same_as"),
            "note": s.get("note"),
        } for s in say],
        "supports": item.get("supports") or [],
        "note": item.get("note"),
        "text": text,
        "parts": parts,
        "marks": [s.get("words") or [] for s in say],
        "virtues": [span for s in say for span in (s.get("virtue") or {}).get("words") or []],
    }


def spelling_changes() -> dict:
    """The words the app spells otherwise than the book prints them: each pair with
    its count, and the final «ي» shown as «ى» one by one, in their context."""
    counts, to_alif, quran = Counter(), [], 0
    for path in sorted(BOOK.glob("*.json")):
        book = json.loads(path.read_text(encoding="utf-8"))
        voc = vocalized(path.stem)
        items = [(e["number"], e, voc) for e in book["entries"]]
        items += [(None, {**a, "number": path.stem}, {}) for a in book.get("author_text") or []]
        for number, e, voc_ in items:
            fields = ["text", "heading", "takhrij"] + [f"footnotes.{i}" for i in range(len(e.get("footnotes") or []))]
            for field in fields:
                if not field.startswith("footnotes") and not e.get(field):
                    continue
                printed = corrected(e, field).replace("**", "")
                shown = " ".join(shown_words(voc_[number]["words"])) if field == "text" and voc_ else modern(printed)
                old = [(letters(m[0]), printed.rfind("﴿", 0, m.start()) > printed.rfind("﴾", 0, m.start()))
                       for m in WORD.finditer(printed)]
                new = [letters(m[0]) for m in WORD.finditer(shown.replace("**", ""))]
                assert len(old) == len(new), (path.stem, number, field)
                for i, ((a, verse), b) in enumerate(zip(old, new)):
                    if a == b:
                        continue
                    counts[a, b] += 1
                    quran += verse
                    if a.endswith(YA) and b.endswith(ALIF):
                        to_alif.append({"n": number, "before": " ".join(new[max(0, i - 3):i]), "printed": a,
                                        "shown": b, "after": " ".join(new[i + 1:i + 4])})
    return {"total": sum(counts.values()), "quran": quran, "to_alif": sorted(to_alif, key=lambda x: x["n"] or 0),
            "counts": [[a, b, c] for (a, b), c in counts.most_common()]}


def main() -> None:
    args = sys.argv[1:]
    questions = []
    if "--questions" in args:
        at = args.index("--questions")
        questions = json.loads(pathlib.Path(args[at + 1]).read_text(encoding="utf-8"))
        del args[at:at + 2]
    units = [u for u in csv.DictReader((BOOK / "chapters.tsv").open(encoding="utf-8"), delimiter="\t")
             if (LAYER / f"{u['slug']}.json").exists() and (not args or u["slug"] in args)]
    missing = set(args) - {u["slug"] for u in units}
    if missing or not units:
        sys.exit(f"no layer for {', '.join(sorted(missing)) or 'any chapter'}")
    entries, chapters = [], []
    for u in units:
        slug = u["slug"]
        layer = json.loads((LAYER / f"{slug}.json").read_text(encoding="utf-8"))
        book, voc = book_entries(slug), vocalized(slug)
        rows = [entry_data(slug, book[x["entry"]], x, voc[x["entry"]]["words"]) for x in layer["entries"]]
        entries += rows
        chapters.append({"slug": slug, "title": u["title"], "first": rows[0]["n"], "last": rows[-1]["n"]})
    entries.sort(key=lambda e: e["n"])
    chapters.sort(key=lambda c: c["first"])
    cards = Counter(x for e in entries for s in e["say"] if not s["same_as"] for x in s["sections"])
    categories = [{**c, "sections": [{**s, "cards": cards[s["key"]]} for s in c["sections"]]} for c in CATEGORIES]
    data = {"questions": questions, "chapters": chapters, "categories": categories,
            "dhikr": sum(len(e["say"]) for e in entries),
            "cards": sum(1 for e in entries for s in e["say"] if not s["same_as"])}
    if any(q.get("list") == "spelling" for q in questions):
        data["spelling"] = spelling_changes()
        print(f"spelling: {data['spelling']['total']} words, {data['spelling']['quran']} of them in verses")
    template = (ROOT / "tools" / "layer_report.html").read_text(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(
        template.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
    (OUT / "entries.json").write_text(
        "[\n" + ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in entries) + "\n]\n",
        encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}/ ({len(entries)} entries in {len(chapters)} chapter(s))")


if __name__ == "__main__":
    main()
