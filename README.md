# Azkar

A free, offline Android app (iPhone later) with the authentic azkar (remembrances) of the day and night, in Arabic and English.

All content comes from the book **الصحيح المسند من أذكار اليوم والليلة** (*Al-Sahih al-Musnad min Adhkar al-Yawm wal-Laylah*) by Sheikh Mustafa al-Adawi. The Sheikh has allowed his work to be used freely for the benefit of people.

## Status

The whole book is transcribed: 693 numbered entries in 41 chapters (pp. 5–439) plus the Sheikh's own text, each matched, cross-checked with OCR, vocalized and reviewed. The review of 2026-10-23 settled every open question (`.cache/reports/review-2026-10-23.html`), and a second review, finished on 2026-11-15, read every page again against the scans and judged every earlier decision (`.cache/reports/review-2026-11-15.html`). On 2026-11-17 the owner reviewed every decision on one page and confirmed them (one heading correction undone, six vowel readings fixed). A third review (2026-12-04) found one misread Quran word and three Quran misprints in the book, fixed with the owner's answers of 2026-12-09, and showed that the vowel marks taken from the databases have never been read. On 2026-12-10 the owner settled the last loose ends (five of the twelve changes to recited words undone, entry 194 kept with its restored ending, and entry 132's ending restored to match) and chose the sources for the vowel reading, which was finished the same day (2,045 words read, 71 database vowels fixed). Step 7, preparing the content for the app, started on 2026-12-10 with the build script (`tools/build.py`). On 2026-12-11 the layer began: each entry is read for its title, words to say, count, sections, virtue and parts; the morning and evening chapter was the pilot. After the owner's answers of 2026-12-12 the other 37 chapters were read the same way, so all 693 entries have their layer, and the owner's answers to its six questions were applied the same day (a card for every dhikr the hadith names without its words, among others). Later that day, after the owner's comments, the sections became 11 categories with 45 sub-categories, the instruction cards got words to say, the Prophet's ﷺ duas for named people got cards, and the card notes were written in Arabic. The cards are on a review page for the owner, in Arabic, with four questions open on these changes. A fourth review (2026-12-23) checked every word, number and printed mark of the transcription against the scans again: 69 places fixed, 39 misprints of the book corrected, ten of them in the words of nine dhikr (`docs/transcription.md`). No app code yet.

## Features

### Version 1

1. **Categories and sub-categories** (`content/sections.json`, with their Arabic names): Morning & Evening, Prayer (wudu, adhan, mosque, opening, ruku, rising from it, sujud, between the two sujuds, tashahhud, after prayer, night prayer …), Sleep, Home & Food, Travel, Hajj & Umrah, Illness & Hardship, Funerals, With People, Occasions, Duas (istighfar, seeking refuge, istikhara …), Dhikr at Any Time. A sub-category with one dhikr opens straight on its card, with no list (owner, 2026-12-26)
2. **Browse by the book's chapters**, in the Sheikh's original order: one hadith a screen, by its number, with next and previous; the printed page numbers are never shown (owner, 2026-12-26)
3. **Dhikr card:** Arabic text with tashkeel (the book's marks and the matched hadith's; words with neither stay bare), repeat count, source and the Sheikh's grading (صحيح / حسن), with a tap that opens the hadith in the book (feature 2), with its chain of narrators and footnotes; there is no separate full-hadith screen, and the virtue (فضل) is not on the card but read there (owner, 2026-12-26)
4. **Tap counter** on each dhikr that moves to the next one when a set is done, with progress through a session (e.g. the morning azkar). Cards said inside the prayer (opening, ruku and sujud, tashahhud, duas of the prayer) have no counter, only a next button, since nobody counts on a phone while praying, and what is said once has none anywhere (owner, 2026-12-26); a number the hadith states is still written beside the phrase (owner, 2026-12-26)
5. **Vibration when a set is complete** (not on every tap). On a card with several phrases, each phrase is a set: after the tasbih of the prayer (119) the phone vibrates at the end of each 33, so the reader knows to move to the next phrase without looking. What is said once doesn't vibrate, like the tahlil that completes the hundred (owner, 2026-12-26)
6. **Free tasbih counter**
7. **Arabic interface** (right-to-left)
8. **Search** in Arabic (ignores tashkeel and hamza forms)
9. **Favorites**
10. **Reading settings:** font size, light / dark mode
11. **Share** a dhikr as text with its source, or as an image card
12. **Fully offline**, with no account, ads or tracking
13. **About screen** crediting the Sheikh and the book

### Later

- English translation and transliteration, and an English interface: left out of v1 (owner, 2026-11-17), since a translation of religious text needs a qualified translator and reviewer
- Source references (not shown in v1)

- More languages (Urdu, Indonesian, French, Turkish, …)

## Content pipeline

The Sheikh's book is the source of truth for the wording of every hadith. The hadith databases are only used to find each hadith's standard reference number, to catch transcription mistakes and to supply tashkeel. Their wording never replaces the book's.

Each chapter goes through these steps:

1. **Transcribe exactly as printed:** the hadith with its chain of narrators (bold and regular type marked), the book's own tashkeel marks, the Sheikh's grading, the source references, footnotes about the hadith, and the Sheikh's own text in the main body. Every footnote is transcribed, general commentary too (since 2026-12-23).
2. **Cross-check with OCR.** Tesseract reads the same pages. Every word where it disagrees, especially where my reading matches the database but the page shows otherwise, is checked on a zoomed crop. On the pilot this caught all 7 words written from memory. Where no database stands behind the text (the Sheikh's own words, headings, unmatched entries), a different real word read at low confidence is checked too. Every quoted Quran passage is compared with the Quran text.
3. **Match** each entry to the collection it cites. hadith-api is searched first; Open-Hadith-Data fills its gaps and adds Musnad Ahmad and Sunan al-Darimi.
4. **Find the book's misprints.** Every difference between an entry and its matched hadith is checked against all the hadith collections and dorar.net:
   - the printed wording is attested elsewhere, or is a usual narration variant → kept as printed
   - a likely misprint with confidence of 90% or more → corrected automatically (shown on the review page with an Undo box)
   - below 90% → the owner is asked, unless it is a clear grammar mistake the transcriber can judge
   The printed text is always kept next to a correction.
5. **Add tashkeel** to the book's text. The book's own marks always win. Words identical to the matched hadith take its tashkeel. Words without a match are left without tashkeel rather than risk a wrong one. Words next to a difference are flagged, because their endings can depend on it. Each word's vowels are compared with three other vocalized texts (Open-Hadith-Data, dorar.net and Hisn al-Muslim); where one writes a different vowel, the word is flagged for reading. The readings decided are kept in `content/vowels/<chapter>.json` and applied on every run.
6. **Review** the chapter page: questions, automatic corrections, kept differences, with dorar.net links for cross-checking.

`tools/pipeline.py <chapter>` runs steps 2–6 after the transcription. The long run (`tools/long_run.sh`) works through the chapters in the order of `content/book/PROGRESS.md`, up to 5 pages per fresh Claude Code session. Transcription rounds run Opus at low effort and review rounds at xhigh: a test on the Adhan chapter found low effort as accurate as xhigh at about a third of the cost. Before each round it reads how much of the 5-hour and weekly usage limits is used, and it waits for a reset rather than start a round the 5-hour window may not leave room to finish. The log shows how much of each limit every round used.

After all chapters are done:

7. **Prepare for the app.** Pull out the exact words to say, repeat counts and virtues. Assign sections and tags. Mark entries that are supporting hadith (virtues, rulings) rather than azkar to recite. Points the build must handle, found in the reviews of 2026-10-23 and 2026-11-15:
   - **The build script** (`tools/build.py`, 2026-12-10) gathers what the book and the checked data already say into `content/app/entries.json` (one record per entry, in page order) and `content/app/author_text.json` (the Sheikh's own text), with every approved correction applied. It changes nothing in `content/book/`, and stops if a correction no longer fits, a vocalized text is stale or a word still waits for its vowels. Rerun it after any change to the content. Its rules (the status, the hadith numbers and the chapter key agreed with the owner on 2026-12-10):
     - The text is split by the book's type: the regular type before the bold is the chain, the bold is the hadith, regular type after it is `after` (further chains, a narrator's remark). The 42 entries whose type mixes more than that are marked `needs_split` and are separated in the layer.
     - `status` is `accepted` for every sahih or hasan grading (with «لغيره», «لشواهده» …; entry 516's «لغيره» alone too), `weak` for «ضعيف», `none` when no grading is printed. The grading itself stays as printed.
     - A standard hadith number is given only for a firm match in hadith-api, of the entry or of the first of its narrations (592 entries). Open-Hadith-Data numbers its hadith its own way (Musnad Ahmad, al-Darimi, hadith-api's gaps), weak matches are uncertain, and 344 narrations of Muslim in hadith-api have only its running number (entries 6, 153, 344, 346, 523), so those entries show the book's citation alone.
     - The chapter key (e.g. `morning-evening`) is internal and never shown; the app shows the printed chapter title.
     - The search copy covers the hadith (the bold type), with no tashkeel or punctuation and the letters made plain (أ/إ/آ → ا, ة → ه, ى → ي).
     - Footnotes and the source references are carried under `later`. The footnotes are shown in v1 (owner, 2026-12-23), the source references aren't.
   - **The layer** (`content/layer/<chapter>.json`, `tools/layer.py`, rules in `docs/layer.md`) holds what reading each entry gives: a title for every entry, the words to say with their count, sections and virtue, the entries that repeat or support another, and the parts of a text its type doesn't show (the `needs_split` entries). Every piece of text in it is a span of word numbers into the entry's text, so no words to recite are typed by hand (except the four quoted wordings below); the build merges it. Its rules follow the owner's answers on the decisions desk (2026-11-17/18): a title per entry, counts from the hadith's own words (1 where it states none), supporting hadith only under the dhikr they support, one card per dhikr in a session, the book's order. All 693 entries are read (2026-12-12; four dhikr added on 2026-12-23 and one taken out on 2026-12-24, five (135, 279, 562, 633 and the morning form of 146) added on 2026-12-26, on the owner's word): 300 teach a dhikr, 330 dhikr on 276 cards once repeats are joined, and no entry is left marked `needs_split`. 54 of the 330 carry `instruction`: the hadith names the dhikr without printing its words, so the card shows the hadith's own instruction and must not look like words to recite. Under it, 39 of them have `wording`, what to say: words the book prints in accepted entries, or for four of them (146, 204, 526, 604) words quoted from Ibn Baz or Ibn Uthaymeen, as the owner chose on 2026-12-24; the app must show it apart from the hadith's text. The `note` fields are written by hand in Arabic for the app's reader, and `layer.py check` looks up every quotation in them. The source of each card's occasion and wording is in `content/card-sources.tsv` (step 9). The review page is `.cache/reports/layer/`, kept as a private artifact for the owner: all the cards with their sources.
   - Apply every approved correction, to all fields (`text`, `heading`, `grading`, `takhrij`, `footnotes.N`) and to the Sheikh's own text, with `corrected()` in `tools/book.py`.
   - `text` also holds further narrations and the Sheikh's remarks («قلت : …», «وقال الطبراني …»); separate them from the hadith. Done in the layer's `parts`.
   - About 7% of hadith-text words have no tashkeel, mostly in the 41 entries whose source isn't in the databases or whose match is weak (`content/vocalized/`, `tashkeel: none`). They stay bare in v1 (owner, 2026-11-17), except the words to say: since 2026-12-23 these take their vowels from a named vocalized text with the same wording, after the owner has approved each word. The owner approved 221 words in 52 dhikr on 2026-12-24, and no word to say is bare now.
   - The book's letter forms are kept as printed in the data («فى», final «ى» for «ي», «على» for «علي»). The app shows modern spelling: a final «ي» where the word ends in ya, only the letter's shape changed, never a word (owner, 2026-11-17, decisions desk). Built on 2026-12-12 (`tools/spelling.py`): everything in `content/app/` is in modern spelling, 211 words in all, 165 of them in verses (counted again on 2026-12-23, each place once). The vowels decide where a word has them; every other word is listed in `content/spelling.tsv`, read in its context, and the build stops on one that isn't. Two related cases were added and approved by the owner (2026-12-23): a final alif printed with dots («حتي» → «حتى», 13 words) and the old «ىء» («هانىء» → «هانئ», 20 words, and 5 more printed with a dotted ya, «هانيء»). Four words that can be read either way keep the printed letter (entries 434 and 452, and the footnotes of 259 and 432).
   - Some quotations open without closing as printed (e.g. entries 152, 248, 312, 605), so « » can't be relied on to find the words to say.
   - An entry without a heading of its own inherits the one before it, which may not describe it (entry 143, «سبحان الله وبحمده», sits under «سيد الاستغفار»); give app titles per entry.
   - A work unit is not always one subject: entries 567–569 (fasting and Laylat al-Qadr, pp. 353–354) sit in the `dreams` unit because the book prints no chapter title before them, and entry 568 stands under entry 567's heading. Assign sections per entry.
   - Every word flagged `near_difference` (1,226) or `conflict` (15) in `content/vocalized/`, and every word another source vowels differently, has been read (2026-12-10): each carries `read: kept` or `read: fixed`, and the readings are in `content/vowels/`. A word flagged after a later change to the text shows up in `tools/vowel_list.py`; read it before the display text is rebuilt.
   - Footnotes are shown in v1 (owner, 2026-12-23). They and the source references were read against three OCR readings and the scans in the review of 2026-12-23. Five of the 68 Quran quotations they held then are misprinted in the book and were corrected on the owner's word the same day: p. 12 (99:7), p. 126 (23:97–98), p. 134 (7:150), p. 274 (21:83) and p. 304 (7:64). The ten passages of general commentary once left out were transcribed the same day (pp. 26, 39–40, 165–166 (two), 250–251, 254–255, 259, 260, 318–319, 390), with six corrections. They are shown like every other footnote: the app carries the book as it is (owner, 2026-12-24). Footnotes appear only in the book view, never on a card (owner, 2026-12-26). `tools/quran_check.py` now covers the footnotes too, and found the opening letters of Surat al-Sajda misprinted in the footnote of 268 and in the text of 570 (corrected).
   - Weak entries (the Sheikh grades 348, 530 and 531 «ضعيف») never appear as azkar to recite; in chapter browsing they carry a «ضعيف» label. Entries with no grading say «لم يذكر الشيخ حكمًا» and stay out of the main sections unless the owner places them (owner, 2026-12-09).
   - An entry that quotes several narrations is matched narration by narration, once the layer marks its parts (2026-12-12): `tools/match.py` keeps each firm match in `narrations`, and `tools/vocalize.py` gives a narration the vowels of its own hadith where that covers at least four more words. 18 entries gained 674 vocalized words and 16 a standard number. The narrations of entries 114, 132 (the three of al-Tabarani), 297, 330 and 342 stay bare: their sources aren't in the databases. After changing an entry's `parts`, run `match.py`, `vocalize.py` and `vowel_list.py` for its chapter again.
   - Entry 277 is shown as printed, without the sentence the typesetter dropped on p. 179; entry 535 has the same hadith whole (owner, 2026-12-09).
   - The vowels were read before step 9, as the owner asked (2026-12-09; sources chosen 2026-12-10): 2,045 words compared with Open-Hadith-Data, dorar.net and Hisn al-Muslim, 71 database vowels fixed, and helping vowels added before a joining hamza (70 words). The results are in `docs/transcription.md`. Bare words of the narrative stay bare.
   - `tools/build.py` gives the app one style of tashkeel (owner, 2026-12-23): the order and place of the marks and the sukun of the article, never a letter or a sound. The files in `content/book/` and `content/vocalized/` keep their own.
8. **Translate** (after v1). The English translation of the meaning and the transliteration, by a qualified translator, then reviewed.
9. **Final check against trusted sources.** Every card's occasion, section and added wording is compared with the book's own chapters, Hisn al-Muslim, and the sites of Ibn Baz, Ibn Uthaymeen, Mustafa al-Adawi, Abu Ishaq al-Huwayni and Islam Q&A; the source is recorded with the card. Cards that none of them settles go to the owner as a list. This replaces the review by a person with Arabic and sharia knowledge (owner, 2026-12-23). First pass done on 2026-12-23: 393 rows in `content/card-sources.tsv`, at least one for every card. 14 cards and 3 wordings rest on the hadith's own words alone, and the lessons of al-Adawi and al-Huwayni were searched only for the cards in question. The owner answered the 14 points that came out of it on 2026-12-24, and the cards follow the answers.

### Content tools

The detailed transcription rules are in [docs/transcription.md](docs/transcription.md).

```
content/book/index.tsv     the book's index (فهرس, pp. 447–470): every heading and its page
content/book/chapters.tsv  the 41 work units (chapters) with their pages and file names
content/book/PROGRESS.md   the long run's order and status
content/book/              transcribed book entries and corrections, one file per chapter (source of truth)
content/matches/           matched hadith for each entry (generated)
content/vocalized/         the book's text with tashkeel added, word by word (generated)
content/sections.json      the app's categories and sub-categories, with their Arabic names
content/qabas-book.json    the abridgement («قبس مختار من صحيح الأذكار»), the app's second book, which the cards follow (docs/layer.md)
content/qabas.json         its wording of the cards that differ from the big book
content/card-sources.tsv   where each card's occasion and wording was checked (step 9)
content/spelling.tsv       final «ى» and «ي» as printed and as the app shows them
content/app/               the content prepared for the app: entries and the Sheikh's own text (generated by build.py)
tools/                     Python scripts for the content pipeline
.cache/                    downloads, page images and review pages (not in git)
```

```sh
python3 -m venv .venv && .venv/bin/pip install -r tools/requirements.txt
tools/fetch_ocr.sh                                         # Tesseract OCR into .cache/ocr (nothing installed system-wide)
.venv/bin/python tools/fetch_hadith.py                     # hadith databases (~215 MB, once)
.venv/bin/python tools/render_pages.py 35 47 --dpi 220 --strips 2   # zoomed page images to transcribe from
.venv/bin/python tools/zoom.py 41 0.30 0.35                # a closer look at part of a page
.venv/bin/python tools/pipeline.py adhan                   # check, match, OCR cross-check, misprints, tashkeel, review page
tools/long_run.sh                                          # the long run: up to 5 pages per session until all are done
.venv/bin/python tools/build.py                            # content/app/ from the checked chapters (step 7)
.venv/bin/python tools/layer.py show 141 142               # an entry's words, numbered, to mark the layer's spans
.venv/bin/python tools/layer.py fill morning-evening       # write the spans' text, then: layer.py check
.venv/bin/python tools/layer_report.py                     # the layer's review page, whole book (or name chapters)
```

The pipeline's steps can also be run one by one: `check.py`, `match.py`, `ocr.py FIRST LAST`, `ocr_check.py --crops`, `misprints.py`, `vocalize.py`, `report.py`. Review pages are in `.cache/reports/` (`index.html` lists every chapter).

### Notes on the source book

- PDF: <http://mostafaaladwy.com/upload/books/azkar.pdf>
- 470 scanned pages with no text layer, so the book can only be read with OCR.
- The index (فهرس) starts on page 447.
- Each entry gives its source, the full chain of narrators, the text in bold and the Sheikh's grading, followed by footnotes with more references.
- Most citations give the volume and page of a specific printed edition (e.g. أبو داود ج١ ص٣٣٧; Bukhari via *Fath al-Bari*; Muslim via al-Nawawi's commentary). Ibn Majah is cited by hadith number.
- Letters such as (أ)، (ب) number the items under a heading and restart at each heading.
- Example match: entry (٤٥) is Sunan Abi Dawud #499.

## Data

- **Source of truth:** JSON files in this repo, one record per entry, so changes are easy to review and correct.
- **In the app:** a build script turns the JSON into a SQLite database that ships with the app, with full-text search.
- **Search:** each text also gets a simplified copy for searching (tashkeel removed, أ/إ/آ → ا, ة → ه, ى → ي).
- **User data** (favorites, counters, settings) is stored separately so content updates never erase it.

Each entry record holds:

- the book's entry number and sub-heading letter
- chapter, sections and tags
- the words to say, the repeat count and the virtue
- the full narration
- the source collection and hadith number, plus the book's citation
- the grading
- the English translation and transliteration
- notes

## Tech stack

- **Kotlin + Jetpack Compose**, native Android first (decided 2026-11-17, replacing the React Native + Expo plan). iOS comes later.
- Android 7.0 and newer (minSdk 24, as in the Riyad app). One Activity, Navigation Compose, Material 3; no dependency-injection framework and no network permission; R8 and a Baseline Profile.
- **A bundled SQLite database** built from the content JSON by a Python script, opened with Room (`createFromAsset`), with an FTS table for search. Favorites, counters and settings live in a separate database and DataStore, so content updates never touch them.
- A plain Android app with no extra structure for iOS (the owner's answer of 2026-11-18). iOS is decided when its turn comes; the content database and JSON can be reused by any iOS app.

## Release

- Apple Developer account ($99/year) and Google Play developer account ($25 one-time)
- Privacy policy (required by both stores, even though the app collects no data)
- Store listings and screenshots in Arabic (the app is Arabic-only in v1)
- Google Play first; Apple when the iOS app exists

## Sources and credits

- Book, selection and gradings: Sheikh Mustafa al-Adawi, <https://mostafaaladwy.com>
- Vocalized hadith text: [fawazahmed0/hadith-api](https://github.com/fawazahmed0/hadith-api) (public domain, Unlicense) and [mhashim6/Open-Hadith-Data](https://github.com/mhashim6/Open-Hadith-Data) (ODbL; a database we publish that is built from it must also be shared under ODbL)
- Cross-checking wordings, misprints and vowel marks: [Dorar al-Saniyya hadith encyclopedia](https://dorar.net/hadith) (dorar.net, through its public search API)
- Checking vowel marks: [Hisn al-Muslim](https://www.hisnmuslim.com) (Sa'id al-Qahtani's azkar collection, through the site's public API); its text is only compared with the book's, not shown
- Quran verses: [Tanzil](https://tanzil.net) (used unmodified, with attribution); also the reference text the Quran check compares the book's quotations with
