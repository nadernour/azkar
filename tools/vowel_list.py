"""List the vocalized words still to be read, and how many each chapter has left.

Usage: python tools/vowel_list.py                     # counts for every chapter
       python tools/vowel_list.py morning-evening     # the words of a chapter, with context
       python tools/vowel_list.py sleep --entry 557
       python tools/vowel_list.py sleep --record decisions.txt

A word needs reading when another source writes a different vowel ("readings"), when it is
next to a wording difference ("near_difference") or when the book's printed mark disagrees with
the database ("conflict"), and it has no reading in content/vowels/<chapter>.json yet (see
tools/vocalize.py). One line per word:

    entry.word  text|chain  flag  … before [WORD] after …  | book «…» ≠ database «…» | sources

"text" is the hadith text in bold, "chain" the rest. For a word next to a difference, the
differing words of the book and of the matched hadith are shown; for a word with readings,
what each source writes ("same" counts the texts that agree).

--record adds readings to content/vowels/<chapter>.json, one per line of the file:

    142.14 بُشَيْرُ | The book has «حدثني» where the database has «عن»: the narrator is the subject.
    141.34 = | dorar.net's one different narration is a typo; the others agree.

"=" keeps the word as vocalized. A later line for the same word replaces the earlier reading.
Run tools/vocalize.py <chapter> afterwards to apply them.
"""

import argparse
import difflib
import json
import pathlib

from match import narration_words
from vocalize import token_words

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOCALIZED = ROOT / "content" / "vocalized"
MATCHES = ROOT / "content" / "matches"
VOWELS = ROOT / "content" / "vowels"
CONTEXT = 4


def to_read(w: dict, recorded: bool = False) -> bool:
    return not recorded and "read" not in w and ("readings" in w or w["flag"] in ("near_difference", "conflict"))


def recorded_words(name: str) -> set[tuple[int, int]]:
    """(entry, word) of the readings recorded for the chapter, applied or not yet."""
    path = VOWELS / f"{name}.json"
    if not path.exists():
        return set()
    return {(r["entry"], r["word"]) for r in json.loads(path.read_text(encoding="utf-8"))["readings"]}


def bold_flags(words: list[dict]) -> list[bool]:
    """Whether each word is in bold (between «**» marks), the hadith text."""
    out, bold = [], False
    for w in words:
        out.append(bold or "**" in w["text"])
        if w["text"].count("**") % 2:
            bold = not bold
    return out


def differences(tokens: list[str], db_text: str) -> list[tuple[int, int, str, str]]:
    """(first book token, last book token, book words, database words) of each difference."""
    db_tokens = db_text.split()
    bw, b_owner = token_words(tokens)
    dw, d_owner = token_words(db_tokens)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, bw, dw, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        lo = b_owner[i1] if i1 < len(bw) else len(tokens)
        hi = b_owner[i2 - 1] if i2 > i1 else lo - 1
        book = " ".join(tokens[b_owner[i1]:b_owner[i2 - 1] + 1]) if i2 > i1 else "∅"
        db = " ".join(db_tokens[d_owner[j1]:d_owner[j2 - 1] + 1]) if j2 > j1 else "∅"
        out.append((lo, hi, book, db))
    return out


def sources(readings: dict) -> str:
    return " ; ".join(f"{s}: " + ", ".join(f"{t}×{n}" for t, n in sorted(c.items(), key=lambda x: -x[1]))
                      for s, c in readings.items())


def listing(name: str, entry: int | None) -> None:
    doc = json.loads((VOCALIZED / f"{name}.json").read_text(encoding="utf-8"))
    results = {r["number"]: r for r in
               json.loads((MATCHES / f"{name}.json").read_text(encoding="utf-8"))["results"]}
    narrations = narration_words(name)
    done = recorded_words(name)
    for e in doc["entries"]:
        if entry is not None and e["number"] != entry:
            continue
        words = e["words"]
        tokens = [w["text"] for w in words]
        bold = bold_flags(words)
        match = results[e["number"]]["match"]
        diffs = differences(tokens, match["text"]) if match else []
        # A narration vocalized from its own match is compared with that hadith.
        for n in e.get("narrations") or {}:
            at = narrations[e["number"]][int(n)]
            own = next(x["match"] for x in results[e["number"]]["narrations"] if x["narration"] == int(n))
            diffs = [d for d in diffs if not any(d[0] - 1 <= i <= d[1] + 1 for i in at)]
            for lo, hi, b, d in differences([tokens[i] for i in at], own["text"]):
                diffs.append((at[lo] if lo < len(at) else at[-1] + 1, at[hi] if hi >= 0 else at[0] - 1, b, d))
        for i, w in enumerate(words):
            if not to_read(w, (e["number"], i) in done):
                continue
            before = " ".join(tokens[max(0, i - CONTEXT):i])
            after = " ".join(tokens[i + 1:i + 1 + CONTEXT])
            parts = [f"{e['number']}.{i}", "text" if bold[i] else "chain", w["flag"] or "-",
                     f"{before} [{w['text']}] {after}"]
            near = [d for d in diffs if d[0] - 1 <= i <= d[1] + 1]
            for _, _, b, d in near:
                parts.append(f"book «{b}» ≠ database «{d}»")
            if "readings" in w:
                parts.append(sources(w["readings"]))
            print("  |  ".join(parts))


def counts() -> None:
    total_left = total_read = 0
    for path in sorted(VOCALIZED.glob("*.json")):
        left = read = text_left = 0
        done = recorded_words(path.stem)
        for e in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            bold = bold_flags(e["words"])
            for i, w in enumerate(e["words"]):
                read += "read" in w or (e["number"], i) in done
                if to_read(w, (e["number"], i) in done):
                    left += 1
                    text_left += bold[i]
        if left or read:
            print(f"{path.stem:<20} to read {left:>4} (hadith text {text_left:>4})   read {read:>4}")
        total_left, total_read = total_left + left, total_read + read
    print(f"{'all':<20} to read {total_left:>4}   read {total_read:>4}")


def record(name: str, path: str) -> None:
    doc = json.loads((VOCALIZED / f"{name}.json").read_text(encoding="utf-8"))
    entries = {e["number"]: e["words"] for e in doc["entries"]}
    out_path = VOWELS / f"{name}.json"
    readings = json.loads(out_path.read_text(encoding="utf-8"))["readings"] if out_path.exists() else []
    by_word = {(r["entry"], r["word"]): r for r in readings}
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        head, _, reason = line.partition("|")
        ref, reading = head.split(maxsplit=1)
        number, index = (int(x) for x in ref.split("."))
        w = entries[number][index]
        # A word already read is recorded against the word as this tool wrote it.
        vocalized = w.get("vocalized", w["text"])
        reading = reading.strip()
        by_word[(number, index)] = {"entry": number, "word": index, "vocalized": vocalized,
                                    "reading": vocalized if reading == "=" else reading,
                                    "reason": reason.strip()}
    VOWELS.mkdir(parents=True, exist_ok=True)
    out = sorted(by_word.values(), key=lambda r: (r["entry"], r["word"]))
    out_path.write_text(json.dumps({"chapter": name, "readings": out}, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f"{len(out)} readings in {out_path.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?")
    parser.add_argument("--entry", type=int)
    parser.add_argument("--record", metavar="FILE", help="add the readings in FILE")
    args = parser.parse_args()
    if args.record:
        record(args.name, args.record)
    elif args.name:
        listing(args.name, args.entry)
    else:
        counts()


if __name__ == "__main__":
    main()
