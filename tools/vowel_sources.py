"""Vocalized texts to compare the database's vowels with, besides Open-Hadith-Data.

    from vowel_sources import Dorar, HisnAlMuslim
    for text in HisnAlMuslim().find(normalized_words): ...
    for text, ref in Dorar().texts(tokens, usable): ...

- Hisn al-Muslim (hisnmuslim.com): the azkar collection, fully vocalized, 267 items in 132
  chapters. Downloaded once into .cache/vowel-sources/hisnmuslim/. An item is used for an entry
  when they share at least MIN_SHARED word triples.
- dorar.net: the hadith encyclopedia, vocalized by its own editors on many words. Up to
  MAX_QUERIES phrases of PHRASE words from an entry's hadith text are searched (tools/dorar.py,
  cached in .cache/dorar/); each answer is a list of narrations from across the literature.
  The narrations are lined up with the entry in tools/vocalize.py, and only words inside a run
  of agreeing words are compared, so unrelated narrations in the answer don't count.
"""

import json
import pathlib
import time
import urllib.request

from arabic import TASHKEEL, normalize_word
from dorar import HEADERS, search

ROOT = pathlib.Path(__file__).resolve().parent.parent
HISN_DIR = ROOT / ".cache" / "vowel-sources" / "hisnmuslim"
HISN_INDEX = "https://www.hisnmuslim.com/api/ar/husn_ar.json"
HISN_CHAPTER = "https://www.hisnmuslim.com/api/ar/{}.json"
MIN_SHARED = 3
PHRASE = 5
MAX_QUERIES = 3
QUERY_SPACING = 25  # words between two phrases searched on dorar.net
# Words of a chain of transmission: a phrase with one of them would find the chain, not the hadith.
CHAIN = {normalize_word(w) for w in
         "حدثنا حدثني أخبرنا أخبرني أنبأنا ثنا عن بن ابن سمعت قال قالت يقول رضي".split()}


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers=dict(HEADERS, Accept="application/json"))
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def _load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def triples(keys: list[str]) -> set[tuple[str, str, str]]:
    return set(zip(keys, keys[1:], keys[2:]))


class HisnAlMuslim:
    def __init__(self) -> None:
        chapters = HISN_DIR / "chapters"
        index_path = HISN_DIR / "husn_ar.json"
        if not index_path.exists():
            HISN_DIR.mkdir(parents=True, exist_ok=True)
            index_path.write_bytes(_get(HISN_INDEX))
        chapters.mkdir(parents=True, exist_ok=True)
        self.items: list[str] = []
        for listing in _load_json(index_path).values():
            for chapter in listing:
                path = chapters / f"{chapter['ID']}.json"
                if not path.exists():
                    path.write_bytes(_get(HISN_CHAPTER.format(chapter["ID"])))
                    time.sleep(0.4)
                for items in _load_json(path).values():
                    self.items.extend(item["ARABIC_TEXT"] for item in items)
        self.triples = [triples([normalize_word(t) for t in text.split() if normalize_word(t)])
                        for text in self.items]

    def find(self, keys: list[str]) -> list[str]:
        """The items that share at least MIN_SHARED word triples with these normalized words."""
        own = triples(keys)
        return [self.items[k] for k, t in enumerate(self.triples) if len(own & t) >= MIN_SHARED]


def queries(tokens: list[str], usable: list[bool]) -> list[str]:
    """Phrases to search on dorar.net: PHRASE usable words in a row, outside chains, taken from the
    end of the text backwards (the chain comes first), QUERY_SPACING words apart."""
    out, k = [], len(tokens) - PHRASE
    while k >= 0 and len(out) < MAX_QUERIES:
        window = tokens[k:k + PHRASE]
        keys = [normalize_word(t) for t in window]
        if all(usable[k:k + PHRASE]) and all(keys) and not CHAIN & set(keys):
            out.append(" ".join(TASHKEEL.sub("", t).strip("«»():،.,؛!؟") for t in window))
            k -= QUERY_SPACING
        else:
            k -= 1
    return out


class Dorar:
    """The narrations dorar.net finds for an entry. After a search fails twice, the rest of the run
    goes on without dorar.net (answers already cached are still used)."""

    RETRY = 10  # seconds before trying a failed search again

    def __init__(self, offline: bool = False) -> None:
        self.offline = offline
        self.skipped = 0

    def _search(self, query: str) -> list[dict] | None:
        for attempt in (1, 2):
            try:
                return search(query, cached_only=self.offline)
            except Exception as error:  # network trouble shouldn't stop the run
                if attempt == 2 or self.offline:
                    print(f"  dorar.net unavailable ({error}); continuing without it")
                    self.offline = True
                    return None
                time.sleep(self.RETRY)

    def texts(self, tokens: list[str], usable: list[bool]) -> list[tuple[str, str]]:
        """(text, "source reference") of each distinct narration found for the entry's phrases."""
        seen, out = set(), []
        for q in queries(tokens, usable):
            results = self._search(q)
            if results is None:
                self.skipped += 1
                continue
            for r in results:
                if r["text"] not in seen:
                    seen.add(r["text"])
                    out.append((r["text"], f"{r.get('source', '')} {r.get('reference', '')}".strip()))
        return out
