# The app layer: reading each entry (step 7)

The layer adds what the app needs and the book doesn't mark: a title for every entry, the exact words to say with their count, sections and virtue, links between entries, and the parts of a text whose type doesn't show them. It is written by reading each entry, one chapter at a time, into `content/layer/<chapter>.json`. `tools/build.py` merges it into `content/app/entries.json`.

These rules follow the owner's answers on the decisions desk (2026-11-17 and 11-18: titles, counts, supporting hadith, splitting, the order of a session, the same dhikr in several entries), on the pilot's review page (2026-12-12: the Quran text for a named surah, sections, virtue, one card for entries 150 and 151), on the whole-book review page (2026-12-12: the four added sections, nearest-section placements, instruction cards, one salawat card), in comments on the Arabic explainer (2026-12-12: sub-categories, what to say on instruction cards, cards for the duas for named persons; answered on 2026-12-23), on the call of 2026-12-23, and the step 7 notes in the README. Change them only with the owner's approval.

## The rule above all

**Every word to recite comes from the book.** Titles, words to say, virtues, parts and wordings are all word spans into the book's text, and `tools/layer.py fill` writes their text from the data. The `note` fields and a wording quoted from a scholar (see «Words to say») are the only Arabic typed by hand. Don't compose a wording the book doesn't print (a morning form of an evening dhikr, a variant word put into the main wording): say it in a `note` instead.

One exception, below: where the Sheikh's abridgement words a card differently, the card says the abridgement's words.

## The Qabas comes first

The cards follow «قبس مختار من صحيح الأذكار», the Sheikh's own abridgement (6th printing, 2012), and the big book adds to it (owner, 2026-12-26). Two files hold it:

- `content/qabas-book.json`: its whole text as printed, slips included (headings, 177 hadiths with grading, source and footnotes, the Sheikh's own lines). It wasn't typed or read by OCR: the PDF's letters were decoded from their glyph numbers, vowels included, and compared with the page images (scripts in `.cache/qabas-decode/`). `entry` is the hadith's number in the big book; entry 65 comes in two parts. Honorifics whose font is missing in the PDF are written out («عز وجل», «تبارك وتعالى», «رضي الله عنه»), except one sign on pp. 5 and 8 whose words are unknown, left out. The build writes it to `content/app/qabas.json`, the app's second book.
- `content/qabas.json`: its wording of the 18 cards it words differently, with the pages; the build stops if a wording isn't in the Qabas's text. The vowels of a card that has the same words stay ours: the Qabas's vowels have printing slips. Entry 320 keeps «ربنا آتنا», the words of the Quran (owner). `big_book_only` lists a card of a Qabas hadith whose own words the Qabas leaves out (65.4).
- `card_grading` in `content/app/entries.json` is the grading a card shows; `grading` stays the big book's.
- A card is `main` if its hadith, or one with `same_as` to it, is in the Qabas. Main cards come first in every section, the others after them; `content/app/sections.json` (generated) has the order. Two older rules stand before this one: guidance comes first, and 558 is said last at bedtime, so 555 stays before it.

- **What the Qabas has is done as the Qabas has it, without asking** (owner, 2026-12-26): a dhikr it prints with a grading has a card even if the big book prints none (553), it goes in the section of the Qabas's chapter (161, the last of its one chapter for morning and evening; in the morning alone, since it is said once a day and protects «يومه ذلك حتى يمسي»), and of several narrations the card is the one it prints (558, with 556 and 557 as `same_as`). What the owner had ruled out before stays out (138). `card_status` follows `card_grading`; `grading` and `status` are the big book's.
- **The Qabas never changes the big book** (owner, 2026-12-26): it is for the cards only. The text of «أذكار اليوم والليلة» shown in the app changes only by a newer edition of it or for a very clear mistake.

## Morning and evening are one section

As in the Qabas, morning and evening are one section in the app, with a switch at its top between the two times (owner, 2026-12-26). A dhikr whose words change with the time (145 «أصبحنا» / «أمسينا», 146) is one card, which shows the form of the time chosen; one with the same words for both shows in both; one with a single time shows only in it (148, 152 and 161 in the morning, 153 and 163 in the evening). In the layer the items still carry `morning` and `evening`; the build joins them in `content/app/sections.json` (`switch`, `times`, `evening_card`).

## How to read a chapter

1. `.venv/bin/python tools/layer.py show FIRST-LAST` prints each entry's words with their numbers (⟦ opens and ⟧ closes the bold type). It cuts the chain before the bold to its last words; `--all` prints it whole.
2. Write the chapter's records in `content/layer/<chapter>.json` with word numbers only, every entry of the chapter in book order (format below).
3. `.venv/bin/python tools/layer.py fill <chapter>` writes each span's `text`. Read every `text` against what you meant, and fix the numbers where a span starts or ends one word off.
4. `.venv/bin/python tools/layer.py check <chapter>`, then `.venv/bin/python tools/build.py`.

## The format

```json
{"chapter": "morning-evening", "entries": [
  {"entry": 142,
   "title": {"words": [[32, 33]], "text": "سيد الاستغفار"},
   "say": [{"words": [[37, 79]], "text": "…", "count": 1,
            "sections": ["morning", "evening", "istighfar"],
            "virtue": {"words": [[85, 116]], "text": "…"},
            "quran": ["112"], "same_as": 150, "note": "…"}],
   "parts": [{"kind": "chain", "narration": 1, "words": [[0, 23]], "text": "…"}, …],
   "supports": [143], "note": "…"}
]}
```

An instruction item may also have `"wording": [{"words": [[444, 66, 67], [24, 40, 41]], "count": 33, "text": "…"}]` (see «Words to say»).

Only `entry` and `title` are always there, and a `say` item always has `words` and `count`. `words` is always a list of spans `[first, last]` (word numbers from `show`, both ends included, in order). `text` is written by `fill`, spans joined by « | », in the book's letters; the build turns them into the app's spelling («فى» → «في», `tools/spelling.py`). If it stops on a word of a note that isn't in `content/spelling.tsv`, read the word and add a row.

## Title (every entry)

- A dhikr: its opening words, up to a natural break (about two to seven words): «اللهم عالم الغيب والشهادة», «بسم الله الذي لا يضر مع اسمه شيء». Where the hadith names the dhikr, its name: «سيد الاستغفار».
- Any other entry: a short phrase of the hadith that states its point: «من علق تميمة فقد أشرك».
- Where several dhikr open with the same words («اللهم إني أعوذ بك من …»), take the phrase that tells this one apart (entries 122, 123, 207).
- The book's heading stays the sub-heading in Browse by chapter. Titles go on a review page before they ship.

## Words to say (`say`)

- One item per dhikr the hadith teaches. Mark exactly the words to say, without the quotation marks and without the narrative around them («كان يقول إذا أصبح : …», «قل : …»).
- Take the main narration's wording, the one the entry prints first. Where a narrator's remark interrupts it («وقال عثمان : …», «قال الحسن : فحدثني …») and the dhikr goes on after it, join the spans across the remark (entries 146, 149). A variant wording stays in the book, never in the spans or the `note`.
- Two dhikr in one entry (a morning and an evening form, a second hadith) are two items, each with its own count and sections (entries 145, 153).
- A recitation the hadith names without its words («قل هو الله أحد والمعوذتين») marks the naming words and lists the passages in `quran`: `"112"`, `"2:255"`, `"2:285-286"`. Its text comes from the Quran (entry 141).
- A dhikr said inside the prayer is a `say` item like any other; its place (opening, ruku, sujud …) goes in the `note`. Surahs recited inside the prayer are not words to say.
- Entries that teach no words to say (a ruling, a virtue, a story) have no `say`.
- Where the hadith names a dhikr without printing its words («يتعوذ من …», «وكبر», «فليحمد الله»), the card shows the hadith's own instruction, and the item carries `"instruction": true` so the app can tell it from words to recite (entries 24, 202, 550, 564; owner, 2026-12-12). Mark the instruction with its occasion where they stand together («إذا سمعتم صياح الديكة فاسألوا الله من فضله»). Where the instruction holds several numbers (33, 33 and 34), they stay in the words and the count is 1.
- Under the instruction, `wording` gives what to say («أعوذ بالله من الشيطان الرجيم»). Its words come from the book if it prints them, a footnote included (164), then from Ibn Baz, Ibn Uthaymeen, al-Adawi or al-Huwayni, then from Hisn al-Muslim; only if none has them are they joined by us (owner, 2026-12-24). The hadith above it never changes. All 36 were gone through in that order on 2026-12-24. Words the book doesn't print are quoted: `{"quote": "اللَّهُمَّ ثَبِّتْهُ", "source": "ibn-uthaymeen"}`, with the tashkeel taken from a vocalized text, and the source's quotation in `content/card-sources.tsv` must hold them (204, 526, 604, and the morning form of 146, whose opening alone the book prints; owner, 2026-12-26). Every other wording is joined from spans `[entry, first, last]` of accepted entries, one item per phrase in the order said: a phrase another entry prints if there is one, else the hadith's own words after an opening the book prints («اللهم إني أعوذ بك» + «من جهد البلاء …»). `count` only where a phrase has its own number; otherwise the item's count holds. `cut` drops letters from the first word («لأستغفر» → «أستغفر»), and `repeat` writes the phrase out that many times (124: «أستغفر الله» three times on one line, with the dua the hadith joins to it under it, on one card with count 1; owner, 2026-12-26). Take a word from a place where its vowel fits the new neighbour: the «من» of «منَ العجز» is wrong before «جهد». The app shows it apart from the hadith, never as its text. No `wording` where the hadith leaves the words open (134, 595).
- `guidance: true` marks an instruction that gives advice and no dhikr to say (93: «فأكثروا الدعاء» in sujud). The app tags it «توجيه», in the list and on the card, in its own colour, with a next button and no counter (owner, 2026-12-26).
- No card for salat al-tasabih (138): the scholars differ over whether its hadith is established, so it stays in Browse by chapter with the book's grading (owner, 2026-12-24).
- No card for a general exhortation to remember Allah or make dua (except 93, to make much dua in sujud: the owner wanted it, 2026-12-26), for a time when dua is answered, or for the takbirs that are part of a prayer's form (the Eid and funeral prayers): these stay in Browse by chapter. Where the hadith only says to mention Allah's name at an occasion another card already covers, the entry is in that card's `supports` (583 and 588 for slaughter and hunting, 587 for food).
- The Prophet's ﷺ duas for one named person or event have cards too, with the words exactly as printed, name included (owner, 2026-12-12, in place of the earlier «keep as notes»). They go in `prophet-duas` and in the section of their occasion (472 in `bereavement`, 435 in `illness`); the `note` says for whom he made it. The note adds nothing of ours: no advice on putting another name in its place, which is left to the reader (owner, 2026-12-23). Without a card (owner, 2026-12-23): the dua against named men of Quraysh (318), «اللهم اجعله منهم» (446) and his words as he died (468).

## Notes

**A note says only when, how or for whom the dhikr is said** (owner, 2026-12-26). What another narration has, a narrator's doubt, a pointer to another hadith and the grading don't go on a card: the hadith is there in full in the book.

**No note repeats the section's name** (owner, 2026-12-26): the card already shows «بعد الصلاة», so «دبر كل صلاة» under the dhikr says nothing new, and neither does a list of the other hadiths with another form of it (119). No note at all is the normal case. A dhikr said in two places can name the other one, with `section_notes` (a note per section, in place of `note`): 79 and 80 say «ويقال أيضًا في السجود.» in the ruku section and «ويقال أيضًا في الركوع.» in the sujud section (owner, 2026-12-26).

**Nothing from a footnote goes on a card** (owner, 2026-12-26): the card holds only the dhikr of the hadith the Sheikh graded. A footnote is for the reader who opens the hadith in the book (the card's button leads to it there), where it is shown under the text. So no note tells what a footnote says or points to one (68, 331), except at the owner's word: 163 says «بعد غروب الشمس», the footnote's meaning of «جنح الليل», since the time is clearer so (2026-12-26).

The `note` is shown on the card, so it is written in Arabic for the app's reader: when, how and for whom the dhikr is said. Short, no chain terms. Anything between « » is a quotation and must be in this entry, in the one it repeats, or in one whose number the note gives: `check` looks each one up, so copy it from `show`, not from memory.

## Count

The number the hadith states for this dhikr («ثلاث مرات» → 3, «عشر مرات» → 10, «مائة مرة» → 100). A dhikr the hadith prints repeated takes the number of times it is printed (entry 35 three times, entry 96 twice). Where it states none, 1. Where the narrations in the entry differ, the main narration's count. A dhikr with count 1 has no counter in the app, only a next button (owner, 2026-12-26).

## Sections

The app's categories and their sub-categories, with their Arabic names and order, are in `content/sections.json` (12 and 55; the owner asked for the two levels on 2026-12-12). Each `say` item lists the keys of the sub-categories it belongs in; every dhikr of an accepted entry has at least one.

- Only what the hadith itself ties to the time or occasion: «حين يصبح» → morning, «إذا أمسى» → evening, «إذا أخذت مضجعك» → bedtime. A dhikr with no stated time or occasion goes in `general` if it is a dhikr to repeat (tasbih, tahlil), in `salawat`, in `refuge` if it seeks refuge, and in `duas` if it is any other dua.
- A dua asking forgiveness with no stated time goes in `istighfar`, and a dhikr with a stated virtue and no time in `general`. The nearest section where none fits exactly (the owner agreed to this on 2026-12-12; the categories themselves are reviewed together with the cards before they are adopted, owner, 2026-12-23): «in a night» in `evening`, the call to the eclipse prayer in `weather`, the first fruits in `joy`.
- In the prayer: `prayer-opening`, `ruku`, `rising` (from ruku), `sujud`, `between-sujud`; what is said in both ruku and sujud is in both (split by the owner, 2026-12-26), `tashahhud` (up to the taslim), and `in-prayer` («أدعية الصلاة») for the rest, also where the hadith names no place: then the card names none either, even if the scholars do (103; owner, 2026-12-24). `night-prayer` is added where the hadith ties the dhikr to the night prayer or the witr.
- A `same_as` item's sections must all be on the card it points to. `check` enforces this too.
- Only entries the Sheikh grades sahih or hasan (`accepted`). Weak entries are never azkar to recite; entries with no grading stay out unless the owner places them (owner, 2026-12-09), even from Sahih Muslim: the tashahhud of Ibn Abbas (98) is read in the book only (owner, 2026-12-26). Words to say of an accepted entry that has no card carry `"no_card": true` in place of sections (194, Umar's words to the Prophet ﷺ). Of the forms of the tasbih after the prayer only one has a card, 33, 33, 33 and the hundredth (119); the others (117, 120, 121) are read in the book and support it (owner, 2026-12-26). `check` enforces both.
- A section with one card opens straight on the card, with no list before it (owner, 2026-12-26).
- Guidance always comes first in its section (owner, 2026-12-26); `check` enforces it in every `order`. After it, a session lists its dhikr in the book's order, unless the section has an `order` in `content/sections.json` (`<entry>.<item>`, every card of the section): `bedtime` starts with shaking out the bed and ends with 558 («فاجعلهن آخر ما تقول»), and `tashahhud` goes as the prayer does: the tashahhud, the salawat on the Prophet ﷺ, the duas, the taslim (owner, 2026-12-26). `check` enforces that the list is complete.

## Virtue

The words of the hadith that state the reward or benefit of this dhikr, as one whole sentence: «تكفيك من كل شيء», «ومن قالها من النهار موقنا بها … فهو من أهل الجنة». When the reward is built around the dhikr («ما من عبد يقول … ثلاث مرات فيضره شيء»), mark the whole statement, dhikr included. No virtue when the hadith states none. The virtue stays in the data, but the card doesn't show it: it is read in the book (owner, 2026-12-26).

## The same dhikr, supporting hadith

- `same_as`, on a `say` item: this dhikr is the same as another entry's, word for word apart from a word or phrase, and for the same occasion. The session shows one card, the other entry's, and lists this one on it as another narration. The other entry must be accepted and have a card of its own; it is usually the earlier one, but may be a later one that gives the dhikr in full (entry 547 points to 548). Clearly different forms keep their own cards (entries 286 and 287).
- `supports`: this entry has no words to say of its own, and gives the virtue or a ruling of the dhikr in the entries listed. It shows under their cards, and in Browse by chapter.

## Parts

The build splits an entry's text by its type: regular type before the bold is the chain, the bold is the hadith, regular type after it is `after`. Where that doesn't describe the entry (the 42 entries marked `needs_split`, or any other where it is wrong), list `parts` covering every word in order:

- `chain` and `hadith` carry a `narration` number: 1 is the main narration, 2, 3 … the further narrations the entry quotes, in order.
- `remark`: a narrator's or the Sheikh's remark («قلت : وقد تابع جرير …», «وقال عثمان :», a closing reference «مسلم ج١٧ ص٤٥»).
- A remark that interrupts a narration splits its hadith into two parts with the same number (entry 146). A text in regular type that is part of the hadith (entry 4: the Bedouin's question) is `hadith`.

The card shows narration 1's hadith; the rest is behind "More". Once parts are marked, each narration is matched and vocalized on its own (owner, 2026-12-09): after changing them, run `tools/match.py` and `tools/vocalize.py` for the chapter again.

## Sources of the cards

`content/card-sources.tsv` records where each card was checked (README, step 9). `check` wants a row on the occasion of every card (a `same_as` item has none) and a row on every `wording`.

- `entry`, `item`: the card, items counted from 0. `about`: `occasion` (when it is said, and so its section) or `wording`.
- The book comes first: before any other source, look for the answer in the entry's heading and footnotes, the neighbouring hadiths and the rest of the book, and show the owner that first (owner, 2026-12-24).
- `source`: `adawi`, `huwayni`, `hisn` (Hisn al-Muslim), `ibn-baz`, `ibn-uthaymeen`, `islamqa`, `book` for a heading, footnote or neighbouring hadith of the book, or `hadith` where only the hadith's own words settle it. Al-Durar al-Saniyya isn't an authority here.
- `title`, `url`, `quote`: the page, and its words copied exactly. Open the page and read it; a search engine's summary is not a source.
- `agrees`: `yes`, `partly` or `no`, with the difference in `note`.
- A card that a source contradicts, or that none settles, goes to the owner as a point on the review page. Don't change it before the answer.

Where the texts are: binbaz.org.sa; binothaimeen.net, and alathar.net and shamela.ws book 9260 for Ibn Uthaymeen's lessons; islamqa.info; hisnmuslim.com; shamela.ws books 7694 and 7695 and audio.islamweb.net for al-Adawi, the book's author; shamela.ws book 7693 for al-Huwayni. For a disputed card, look up al-Adawi first.
