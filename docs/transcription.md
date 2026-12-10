# Transcription rules

These rules apply to every chapter. They were agreed with the project owner; change them only with the owner's approval.

## The rule above all

**The book is the source of truth.** Transcribe exactly what is printed, word by word, from zoomed scans.

- Never write a hadith from memory, and never "fix" the wording to match a database or the well-known version. In the pilot, 7 words were written from memory instead of from the page. The database check can't catch these, because the mistake agrees with the database.
- Never add tashkeel yourself. Only the book's own marks are transcribed; the tools add the rest from the databases.
- If a word might differ from the famous wording, zoom in until you're sure what is printed.

## Per-chapter workflow

1. **Pick the chapter** from `content/book/chapters.tsv`. `from_page` is where its title is printed; `to_page` is where the next chapter's title is printed, so that page may be shared: stop at the next chapter's title.
2. **Render** the pages as zoomed strips and read every strip:
   `.venv/bin/python tools/render_pages.py FROM TO --dpi 220 --strips 2`
   Zoom further on small marks, digits in citations, names, and any doubtful word:
   `.venv/bin/python tools/zoom.py PAGE TOP BOTTOM [--left L --right R]` (fractions of the page; a line is about 0.03 high). It moves a crop's top and bottom out to the gaps between lines, so a crop shows whole lines with their marks; it prints the edges it used.
   - **Zoom in batches.** Every step re-reads the whole session so far, so many one-crop steps add up to most of a session's cost. While reading a page's strips, note its doubtful spots. Then render them all in one command, `.venv/bin/python tools/zoom.py PAGE --crop TOP BOTTOM [LEFT RIGHT] --crop TOP BOTTOM [LEFT RIGHT] …`, and read all the crops in one step (several Reads at once). Zoom again only on what is still unclear.
   - **Crop narrower for more detail; don't raise the dpi.** The Read tool shows an image at most 2000 px on its longer side, so a wide crop above about 330 dpi is scaled back down and shows nothing more. `zoom.py` picks the highest dpi that is shown in full, so leave out `--dpi`. A crop of one or two words is magnified up to 1600 dpi.
3. **Write** `content/book/<slug>.json` (format below).
4. **Run the pipeline:** `.venv/bin/python tools/pipeline.py <slug>`. It checks the file, matches entries, OCRs the pages, cross-checks the transcription against the OCR, detects misprints, vocalizes and builds the review page. Fix any checker error and rerun.
5. **Look at every OCR flag sheet** (`.cache/ocr/flags/<slug>/sheet-*.png`). Each line holds a word where the OCR disagrees with the transcription (headings, citations, entry texts and `author_text`; footnotes aren't checked, so read them with extra care). "memory" flags (my word matches the database but the OCR sees something else) are the most important. Fix real mistakes and rerun. The OCR check ignores tashkeel, hamza forms («أ إ آ ء»), final «ى»/«ي» and «ة»/«ه», so these are only as right as your reading: zoom on every printed mark, and on hamzas and word endings in the hadith text (the effort test's slips were all of this kind). It also doesn't report words the transcription leaves out: count a repeated phrase on the page (entry 605 lost one of three «آمنا برب الغلام»). And a flag is not settled by the database agreeing with you: when the OCR reads a plausible different word, zoom on the word through its OCR box before dismissing the flag (the 2026-11-15 review found three dismissed flags that were real: «الأوليين», «حسترة», «برذة»). "low-conf" flags are words the OCR read as a different real word at low confidence where no database stands behind the transcription (the Sheikh's own text, headings, gradings, unmatched entries): al-An'am 121 on p. 363 had been transcribed «أطعمتموهم», and the OCR read the printed «أطعتموهم» at 58%, under the threshold that used to hide it. The pipeline also compares every quoted Quran passage with the Quran text (`tools/quran_check.py`, after the corrections): check each passage it lists on the scan, and correct a misprint in a verse like any other (the Quran's wording wins).
6. The review page (`file:///home/nader/projects/azkar/.cache/reports/<slug>.html`) is then ready for the owner. Only the questions need the owner's answer.

## What to transcribe

- **Every numbered entry:** the citation line, the full text (chain of narrators and hadith), the Sheikh's grading, the source-reference footnote and the footnotes about the hadith or its wording.
- **Inside an entry, keep in `text` as printed** (and say so in `transcriber_notes`): a further narration or chain printed without an entry number of its own, with its own citation line if it has one (bold or regular, as printed), and the Sheikh's own remarks before the grading (e.g. «قلت : …»). They are separated from the hadith when the content is prepared for the app.
- **Headings** exactly as printed; sub-heading letters such as (أ) go in `label`. A heading printed on two lines, a number and then a title (e.g. «الحرز الأول» over «صلاة أربع ركعات أول النهار»), is joined with « : », as in the index. A section heading with no text of its own (e.g. «ثانيا : …» above a sub-heading) is an `author_text` block of kind `heading` with empty `text`, after the entry before it.
- **Skip** general commentary that isn't about the hadith or its wording (e.g. the «تعقيب» on pp. 39–40), and log it in `skipped` with its pages.
- **The Sheikh's own text in the main body** (the preface, Quran verses quoted at the start of a chapter, lists, cross-references, essays) goes in `author_text`: `{"after_entry": <entry number or null>, "book_page", "heading", "kind": preface|verses|note|list|crossref|essay|heading, "text", "footnotes", "corrections", "transcriber_notes"}`. Its `heading` is the heading in effect, as for entries: the chapter title before the first sub-heading. It is not vocalized.
- **Bold:** wrap each run printed in bold in `**…**`, with the markers attached to the run's first and last word. The chain of narrators is normally regular type and the Companion's report plus the hadith bold; mark what the page shows.

## Text conventions

| What | Rule | Example |
|---|---|---|
| Letters | Exactly as printed, including final «ى» for «ي», «ابن» at the start of a line, hamza forms | «على بن عياش», «نودى», «فى» |
| Tashkeel | Only the book's own marks, exactly where printed | «علَّمه», «عليَّ», «سَلُوا», «آتِ» |
| Salutation glyph | Write ﷺ (U+FDFA). If the book uses another honorific glyph, ask before choosing a character | |
| Quoted speech | « » with spaces inside, as printed | « إذا سمعتم النداء » |
| Quran | ﴿ ﴾ with spaces inside; a surah that is only named, not quoted, gets none | ﴿ إن في خلق السموات ﴾ |
| Punctuation | Arabic comma «،» and question mark «؟»; colon «:» and full stop «.» with a space before and after | قال : « … » . |
| Dashes | A space on each side, whatever the printed spacing; a hyphen between two numbers (a range) stays attached | ميمونة - وهي خالته - قال · ٣٨١-٣٨٢ |
| Small upright alif | The dagger alif (U+0670) where printed | «السمٰوات» |
| Nisba mark | The small mark printed over a nisba's final ya is a shadda alone, though it looks like a shadda with a damma: the same mark stands on a nisba that is the object (entry 126, «أوصى بذلك معاذٌ الصنابحيَّ»), so it is no vowel (owner, 2026-11-18). On «عليّ» and «إليّ» the book usually prints a stroke over the shadda: a fatha, recorded («عَلَيَّ») | «النسائيّ», «الصنابحىّ» |
| Shadda with kasra | A short stroke between a shadda and its letter is a kasra, not a damma on top | «السِّلق» |
| Shadda with fatha | A stroke over the shadda (separate, or joined to its top) is a fatha | «علَّمه», «كَبَّر» |
| Hamza seat | As printed, even where the other seat is meant; a wrong seat is corrected like any misprint (below) | «لو إني» printed, corrected to «لو أني» |
| Digits | Arabic-Indic, as printed | ج٢ ص٨٧ |
| Lines | Join printed lines into one paragraph | |
| Footnote markers | Not kept in the text (see footnotes below) | |

The checker rejects anything outside the expected characters: Persian look-alike letters (ی ک), Latin letters, ASCII digits, invisible marks and presentation forms.

## File format

`content/book/<slug>.json`, where `<slug>` comes from `chapters.tsv`:

```json
{
  "chapter": "the chapter title as printed",
  "book_pages": [35, 47],
  "notes": ["English notes about the chapter"],
  "skipped": [{ "pages": "39–40", "what": "what was skipped and why" }],
  "author_text": [ … ],
  "entries": [ … ]
}
```

Each entry:

| Field | Content |
|---|---|
| `number` | The book's entry number. Numbers run 1, 2, 3 … across the whole book with no gaps |
| `book_page` | Page where the entry's citation line is printed |
| `heading` | The heading in effect, as printed |
| `label` | Sub-heading letter (أ، ب، ج، د، هـ …) or `null` |
| `citation` | The citation line as printed, without the entry number or trailing colon |
| `source` | `collection` code (below) plus `volume`/`page` or `hadith` as cited; `edition` if named (e.g. «موارد الظمآن») |
| `text` | The full entry text as printed |
| `grading` | The grading printed after the entry, or `null` with a transcriber note. On pages with mirrored show-through from the reverse side (about pp. 401–416) look for it on a zoomed crop of the left margin under the hadith before writing `null` (entry 644) |
| `takhrij` | The entry's numbered source-reference footnote, without its number, whole: its references and any narrations it quotes, its paragraphs joined; or `null` |
| `footnotes` | Other footnotes about the hadith, each starting with its marker and an anchor naming the words it belongs to: `(*) [على «…»] …` (the bracketed anchor is ours, not the book's). A footnote continued on the next page (starting with «=») is joined into one. An unnumbered paragraph printed after the source references that explains the hadith or its words is its own item, starting with the entry's footnote number (e.g. «(١٦٢)») |
| `corrections` | Proposed or decided corrections (below) |
| `transcriber_notes` | English notes: anything unusual, and why a field is empty |

**Collection codes:** `bukhari`, `muslim`, `abudawud`, `tirmidhi`, `nasai`, `ibnmajah`, `malik`, `ahmad`, `darimi` (in the databases); `ibnhibban`, `abuawana`, `nasai-kubra`, `ibnsunni`, `hakim`, `tabarani`, `bayhaqi`, `ibnabishaybah`, `abdurrazzaq`, `ibnkhuzaymah`, `bukhari-adab`, `other` (not in the databases). Add a new code to `COLLECTIONS` in `tools/check.py` and to this list.

Citations name printed editions: «فتح ج٢ ص٨٧» is Bukhari through *Fath al-Bari*, volume 2 page 87; «مسلم ج٤ ص٨٠ نووي» is Muslim through al-Nawawi's commentary; Ibn Majah is usually cited by hadith number.

## Corrections

A correction never changes the printed field; it is stored next to it and applied by the tools once approved. Its `field` is `text`, `heading`, `citation`, `grading`, `takhrij`, or `footnotes.N` for the N-th item of `footnotes` (from 0).

`tools/misprints.py` finds them. It compares each entry with its matched hadith, checks whether the printed wording is attested anywhere in the collections or on dorar.net, and scores the rest:
- **attested elsewhere, or a typical narration variant** (prefix و ف ل ب ك, particle, transmission verb or its abbreviation such as «ثنا», spelling such as a long-vowel alif, a doubled waw or words written joined, word order, verb gender ending) → the book is kept, nothing is asked;
- **score ≥ 0.90** → approved automatically (`decided_by: "auto"`);
- **score < 0.90** → `proposed`, and the owner is asked.
- **always asked, whatever the score:** the alternative is attested nowhere in that context; the entry has no matched hadith (its source isn't in the databases, so its chain can't be compared); an attached pronoun is added or dropped outside a name («تطحنه» / «تطحن»), since either form can be grammatical.
- **in the hadith text, the cited source's wording wins** (the owner's decision, 2026-10-15): when the entry is matched, unambiguously and at least 90%, in the collection the book cites, every difference strictly inside the hadith text that isn't attested elsewhere or a spelling difference is approved automatically, whatever its score and the cases above. Not at the hadith text's start or end, nor next to a quotation mark, Quran bracket, bracket or dash, where the book may shorten the hadith or add an aside, nor when a difference within two words of it doesn't qualify (applied to half a change, it would leave a wording in neither the book nor the source); and the chain of narrators keeps the rules above, since the book shortens chains.

```json
{ "id": 4, "field": "text", "printed": "ثم استأذن عني", "corrected": "ثم استأخر عني",
  "confidence": 0.91, "status": "approved", "decided_by": "auto", "reason": "evidence, in English" }
```

- `status`: `proposed`, `approved` or `rejected`. `decided_by`: `owner`, `auto`, or `null` while proposed. The owner's decisions are never changed by the tools; record them as `decided_by: "owner"` with the date in `reason`.
- A correction proposed by hand (e.g. a heading misprint) gets `"source": "transcriber"` so the tool keeps it.
- `printed` must occur exactly once in its field. The same correction on several entries shares one id. Numbers stay the same from run to run.

**Before leaving a question for the owner, judge it yourself.** If the printed form is clearly ungrammatical in context (e.g. a jussive verb with no particle governing it, a sentence missing its predicate) or is a narrator's name spelled in a way no narration uses, approve it yourself: `status: approved`, `decided_by: auto`, `source: transcriber`, confidence 0.90–0.95, and start `reason` with "Transcriber's judgment:" followed by the grammatical or name reason. Leave anything that depends on meaning, or is a real judgement call, for the owner.

**Footnote misprints.** An obvious misprint in a footnote (a book's title, a collection's or narrator's name, «ح» printed for «ج» before a volume number) is corrected the same way: a correction on `takhrij` or `footnotes.N`, approved by the transcriber, the printed form kept. The tool doesn't look for these, so note them while transcribing.

**A correction changes only the misprinted word.** If the tool's correction of a name also rewrites the words around it, narrow it to the name and approve it under the names rule with `source: transcriber`, so the tool keeps it; on the rerun the tool classes the rest as variants.

**The owner's answers so far** (the reference for this judgement): all five Adhan questions, scored 68–88%, were approved. They were a pronoun missing from the end of a sentence («أنا» → «أنا هو»), a word cut short that is quoted in full in the same hadith («وأن» → «وأنا»), a narrator's nisba no narration uses, «عن» printed for «بن» inside a chain, and a Companion's kunya missing its first letter («أبي سيد» → «أبي أسيد»). The owner noted that names and grammar mistakes are the easiest to recognise. The scoring now adds +0.10 for names and +0.05 for cut-off words.

Answers of 2026-10-15 (after-prayer, morning-evening, prayer; 11 approved, 4 rejected). **Approved:** one- or two-letter slips even where the printed word can be read grammatically («يقول» → «تقول», «عمل» → «عملا», «جلس» → «حبس», «الناس» → «للناس»); missing words that many narrations have (a repeated «أنت», «كانوا», «بن كعب» after «أُبي», «فبايعه»); a passage printed twice at a page turn; «عبد الله بن عمر» → «عمرو» where the matched hadith is Ibn Amr's. **Rejected:** a missing «كان», a missing second «بين», «ثلاث وثلاثون» → «كلهن ثلاثا وثلاثين» and «ذكر الله» → «ذكره». The owner then decided that the cited source's wording wins in the hadith text (see above); these four stay rejected as answered.

Answers of 2026-10-23 (the review of the whole book, decided by Claude at the owner's request; every decision is listed in context on `.cache/reports/review-2026-10-23.html`, and the notes they answer are in `docs/notes-archive.md`). **Approved:** the cited source's wording inside the hadith text even next to a quotation mark, when the book plainly quotes the same sentence, placed inside or outside the quotation marks and Quran brackets as the source has it; a narrator dropped from the middle of a chain («عن ذر», «حدثنا عبد الوارث»); text lost in typesetting at the foot of a page, restored from the cited source (entries 132, 194); a grading with a missing word or letter; a printed vowel mark that is wrong in context (e.g. a damma-shaped stroke on a shadda where a fatha or kasra is meant), corrected by dropping only that mark so the database's vowels show. **Kept as printed:** wording attested in another narration of the same hadith, including Open-Hadith-Data's editions of the six books, which `misprints.py`'s corpus leaves out, and wording found with different neighbouring words than the tool's three-word context; names, patronymics and honorifics the Sheikh writes in full; transmission words, abbreviations and the «ح» sign in chains; the Sheikh's own words and verse references inside a hadith; attached-pronoun variants that are grammatical.

Answers of 2026-11-15 (the second review of the whole book, by Claude Fable at the owner's request: pages 5–439 read again against the scans, and every earlier decision judged in context; every change is listed on `.cache/reports/review-2026-11-15.html`). **Transcription fixed** where it differed from the page: words written as the database has them or misread, a phrase left out, a grading missed on a show-through page, marks misread (the nisba mark and the shadda with kasra, above), and bold runs. Where the page itself prints a misprint that had been silently written right («حسترة», «برذة», «فمر بنا»), the text now has the printed form and a correction. **Undone:** five more automatic corrections whose printed wording is attested in another narration of the same hadith (entries 19, 118, 190, 270, 441). **Approved:** entry 642's «بوجه الله», rejected on 2026-10-23 on the evidence of a different hadith. **Added:** a hamza printed on the wrong side of the alif where grammar allows only one reading («لو إني», «إلا ترضين», «أن الله ليعذب» …; nine words, plus «إليّ هذه» → «ألي هذه»), since the OCR check ignores hamza forms and the wrong seat gave the app's text a broken vowel; names («أبي عباس بن سهل» → «أبي بن عباس», «بن بجير»); a word missing its letter («أبوب»); a wrong surah name after a verse in the Sheikh's own text («براءة» for al-Baqarah 222; all 136 verse references were checked). **Kept:** a hamza seat that gives a valid reading (direct speech after «قال», both vowels reported: entries 156, 160, 385); `tools/vocalize.py` then puts the vowel of the book's seat on it.

Answers of 2026-11-17 (the owner confirmed every correction, fix and rule on one review page). **Undone:** the heading correction over entries 40–43 (p. 36): the heading is shown as printed. **Shadda pass** (the owner's rule: a stroke over the shadda is a fatha, a stroke under it, between the shadda and its letter, a kasra; a small loop on top is a damma). Every shadda in the headings, citations, gradings and hadith text, and every shadda with a recorded vowel in the footnotes, was read at 1600–2400 dpi. Six 2026-10-23 corrections had misread the mark: entries 8, 307, 582, 632 and 675 («غرِّ») print the kasra the grammar needs, and entry 581 prints the fatha of «كَبَّر»; the text now has the printed vowel and the six corrections are gone. 28 printed vowels that had not been recorded were added (the fatha of «عَلَيَّ» and «إِلَيَّ» where the stroke stands over the shadda, «يَسَّامع», «رَبَّ الناس», «مَرَّ» …; the kasra of «حَبِّب», «نَقِّني», «فَأَمِّنوا», «وكأيِّن» …). The mark on a nisba's final ya and on «أُبيّ» is the small nisba mark (rule above), not a damma, and stays a bare shadda. Marks the zoom could not settle, and shaddas in the source references and footnotes without a recorded vowel, were left as they are. Entry 675's «وُدٌّ» is unchanged. **Tashkeel:** words with no mark in the book and no matched hadith stay bare in the app, the words to say included.

Answers of 2026-11-18 (the owner opened one by one the 62 decisions most like the misread shadda of entry 8, the 17 an independent check doubted, and the 34 shadda-pass words). **Adhan heading:** entries 40–43 are on the virtue of the call (entry 43's footnote ends «وقد ورد في فضل النداء أحاديث أخرى»), so the correction to «فضل النداء» is approved again; «صفة النداء» starts at entry 44. **Marks:** «الأوزاعي» in entry 124 carries no mark on the alif (corrections 17 and 18 gone); «إليَّ» in entry 545 is a shadda with a fatha; «وجِدِّي» in entry 542 has a kasra under the jim and a shadda with kasra on the dal. **Kept as printed:** entry 132's ending lost at the page break is not restored; entry 516's grading stays «لغيره» alone (its first word could be «صحيح» or «حسن»); entry 542 keeps «وجِدِّي»; entry 675 keeps «وُدُّ». All 34 shadda-pass readings were confirmed; every other decision on the list was confirmed.

Answers of 2026-12-09 (the owner's answers to the questions of the third review, 2026-12-04). **Transcription fixed:** al-An'am 121 in the Sheikh's verses on p. 363 reads «وإن أطعتموهم» (it had been transcribed «أطعمتموهم»). **Corrected, misprints in Quran quotations:** entry 301 «يا أيها الذين آمنوا كلوا من الطيبات» → «يا أيها الرسل» (al-Mu'minun 51, as the cited Muslim 1015 has it); «ربى» → «رب» in Al Imran 36 (p. 266) and al-Qasas 21 (p. 378). After these, all 202 Quran passages of the main text agree with the Quran text. **Kept as printed:** entry 277's sentence that the typesetter dropped on p. 179 is not restored (entry 535 prints the hadith whole). **Checks added to the pipeline:** the Quran check, the "low-conf" OCR flags (workflow step 5), and the second-database vowel comparison in `tools/vocalize.py` (a word whose vowel Open-Hadith-Data writes differently carries `other_reading`; since 2026-12-10 `readings`, with dorar.net and Hisn al-Muslim compared too).

Answers of 2026-12-10 (the owner's answers on two follow-up pages: the loose ends of the third review, and the twelve changes to recited words). **Kept as printed, corrections rejected:** entry 142 «أن يقول» (not «تقول»), entry 22 «فإن توضأ قبلت صلاته» (without «وصلى»), entry 320 without «اللهم» before the verse, entry 48 «أن أكون أنا» (without «هو»), entry 550 «واحمدا الله ثلاثا». **The cited source's wording stays** in entries 557, 200, 210, 65, 156, 545 and 329. The rule of 2026-10-15 (the cited source's wording wins inside the hadith text) still holds; these five are the owner's own exceptions. **Entry 194:** the ending restored from Bukhari 540 stays. Entry 193, under the same heading «الاستعاذة من الفتن», is Qatada's narration of the same event from Anas, with the words of refuge; entry 194 is al-Zuhri's narration, and its end comes from Bukhari 540 by the same chain (Abu al-Yaman from Shu'ayb from al-Zuhri). **Entry 132:** its ending lost at the foot of p. 87 is restored from the cited al-Tirmidhi 586 after all (correction 16 approved again), to match entry 194; this undoes the answer of 2026-11-18. The owner's condition was that the printed quotation is left open, and it is: the hadith opens with «« من صلى الفجر» and has no closing mark on p. 87 or at the top of p. 88 (checked at 600 dpi). The rule for both: text lost at a page break, where the printed quotation or sentence is left open, is restored from the cited source. **Vowel reading:** the database's vowels are compared with Open-Hadith-Data, dorar.net and Hisn al-Muslim (`tools/vowel_sources.py`), and Claude reads every word one of them writes differently, every `near_difference` and every `conflict`; the readings go in `content/vowels/<chapter>.json`.

The vowel reading of 2026-12-10 (by Claude, finished the same day). **Read:** 2,045 words, every word flagged `near_difference` (1,226) or `conflict` (15) and every word another source vowels differently (837; some words are in two groups); each reading and its reason is in `content/vowels/<chapter>.json`, and `tools/vowel_list.py` lists any word not yet read. **Rule followed:** the database's vowel stays unless it is wrong in the book's own wording: wrong grammar, or an ending that the book's different neighbouring word changes (e.g. «كلَّ ليلةٍ», a verb joined by «ثم» to a subjunctive, «ابنُ» after a name the book writes without tanween). Another source's different but valid reading is not enough (e.g. «مُتَّ» and «مِتَّ», «الوَضوء» and «الوُضوء», «أَراك» and «أُراك»), and neither is an ending that goes with another narration's wording (e.g. «يومَ الجمعة» after «إنّ», which the book doesn't print). The book's printed marks always win, and a reading never changes letters. **Fixed:** 71 database vowels, among them slips every other source contradicts (a fatha on the preposition «ب», «عُبيدة» for «عَبيدة» in Ibrahim al-Nakha'i's chain), endings that don't fit the book's neighbouring words, and seven readings settled on the scans (pp. 192, 356, 357, 421, 427: the book's hamza, a dotted final ya, a missing alif, and «وُدُّ», which is the book's own mark). The other 1,974 were kept. **Helping vowels:** `vocalize.py` now gives a database word that ends in a sukun before a joining hamza its helping vowel («مِنَ اللهِ», «عَنِ ابنِ», «أدركتمُ», «قدِ اجتمع»): a fatha for «مِن» before the article, a damma after the plural «هم كم تم», a kasra otherwise. Only database marks change, and only where nothing comes between the two words; 70 words in the book. **Left as printed:** entry 319 drops «قائم يخطب فاستقبل رسول الله ﷺ» (a typesetter's eye-skip between two occurrences of a word); the words are narrative, not recited.

**The review page** lets the owner tick Approve / Reject / Undo and copy the decisions as one line (e.g. `adhan: approve 5 · undo 3`). Apply such a line by setting each correction's `status`, with `decided_by: owner` and the date in `reason`. "Undo" means `status: rejected`.
