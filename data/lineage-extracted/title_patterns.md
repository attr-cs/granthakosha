# Title pattern rules — Granthakosha lineage extraction

Every edge is mined from an item's `title` (plus structured `commentator` / `translator` /
`editor` / `author` metadata fields when a source provides them). Matching runs on a
**length-preserving folded copy** of the title (`pipeline/lineage/patterns.py: fold`):
NFC-normalized, diacritics → ASCII (accented Latin letters decompose to their base letter),
lowercased, punctuation → space (apostrophe, comma, semicolon, colon and `&` are kept).
Regex spans therefore map 1:1 back to the original title, so every edge carries the exact
`evidence` quote from the source metadata.

## Direction conventions

| relation | from | to | meaning |
|---|---|---|---|
| `commentary_on` | work (commentary edition / commentary work) | work (base work) | this item is a commentary on the base work |
| `commented_by` | work (base work) | person | the base work has a commentary by this person |
| `translation_of` | work (translation edition) | work (base work) | this item is a translation of the base work |
| `translated_by` | work (base work) | person | the base work was translated by this person |
| `revised_by` | work (base work) | person | editor / reviser / compiler of this edition |
| `authored_by` | work | person | author of the work |
| `part_of` | work (part / section / volume) | work (whole) | this item is a part of the whole work |

`from_id` / `to_id` are canonical ids from `data/canon/works.yaml` / `persons.yaml` when the
name resolves; otherwise they are `null` and `from_title` / `to_title` keep the raw extracted
string, with `from_key` / `to_key` as normalized slugs for later resolution.

## Commentary rules

| rule | pattern (folded text) | relations | confidence | example |
|---|---|---|---|---|
| `with_commentary_of` | `with [the] [<lang>] (commentary\|bhashya\|tika\|teeka\|tippani\|vyakhya\|vartika\|vritti\|panjika\|dipika\|prakasha\|kaumudi\|manjari\|…) (of\|by) <persons>` | `commentary_on`, `commented_by` | high | "The Bhagavad Gita **with the commentary of Sri Sankaracharya**" |
| `with_commentary` | `with [the] [<lang>] (commentary\|bhashya\|tika\|…)` (no person) | `commentary_on` | high | "Srimad Bhagavad Gita **with Hindi commentary**" |
| `commentary_of` | `(commentary\|bhashya\|tika\|…) (of\|by) <persons>` | `commentary_on`, `commented_by` | high | "The **Commentary Of Father Monserrare**" |
| `commentary_on` | `(commentary\|bhashya\|tika\|…) (on\|upon) <work>` | `commentary_on` | high | "Sankaracharya's **Commentary on the Bhagavad Gita**" |
| `person_suffix` | `<person> (bhashya\|bhasya\|tika\|teeka\|tippani\|vyakhya\|vartika\|vritti\|panjika\|…)` | `commentary_on`, `commented_by` | high (work) / medium (person) | "**Sankaracharya Bhashya**", "Srimad Bhagavata **Sridhara Swami Tika**" |
| `person_suffix` (no person) | `<work> (bhashya\|tika\|…)` where the prefix is a work, not a person | `commentary_on` | high | "**Brahma Sutra Bhashya**" → Brahma Sutras |
| `person_suffix_weak` | `<known commentator> (dipika\|prakasha\|prabha\|kaumudi\|chandrika\|manjari\|viveka\|ratnavali\|…)` | `commentary_on`, `commented_by` | medium | "**Siddhanta Dipika**" is *not* matched (no known commentator) |
| `special_sri_bhashya` | `sri bhashya` / `sribhashya` | `commentary_on` (Brahma Sutras), `commented_by` (Ramanuja) | medium | "**Sri Bhashya**" |
| `special_mahabhashya` | `mahabhashya` / `maha bhashya` | `commentary_on` (Ashtadhyayi), `commented_by` (Patanjali) | medium | "**Mahabhashya**" |
| `special_yoga_bhashya` | `yoga bhashya` / `yogabhashya` | `commentary_on` (Yoga Sutras), `commented_by` (Vyasa) | medium | "**Yoga Bhashya**" |
| `special_shariraka_bhashya` | `shariraka bhashya` / `sariraka bhashya` | `commentary_on` (Brahma Sutras), `commented_by` (Shankara) | medium | "**Shariraka Bhashya**" |
| `savyakhya` | `savyakhya\|savyakhyana\|satika\|sateeka\|satippani\|sabhashya\|satik\|savyakhy` | `commentary_on` | medium | "Ishadi Nau Upanishad (**savyakhya**)" |
| `sahit` | `sahit\|sahita\|sametani\|sameta` when the prefix looks like a work | `commentary_on` | medium | "Bhagavadgita.......**sahit**" |
| `dev_commentary` | Devanagari `<person> भाष्य\|टीका\|व्याख्या\|वार्तिक\|टिप्पणी\|दीपिका` | `commentary_on`, `commented_by` | high / medium | "ऋग्वेद मंडल ७ संस्कृत **सायणाचार्य भाष्य**" |
| `dev_compound` | Devanagari `<known person>भाष्य\|टीका\|…` (compound) | `commentary_on`, `commented_by` | high / medium | "श्रीमद्भगवद्गीता **शांकरभाष्य**" |
| `dev_sahit` | `भाष्य सहित\|व्याख्यासहित\|भाष्यसहित\|टीकासहित\|सटीक\|सव्याख्या\|सटिप्पण` | `commentary_on` | medium | "गीता **सटीक**" |

## Translation rules

| rule | pattern (folded text) | relations | confidence | example |
|---|---|---|---|---|
| `translated_by` | `translat(ed\|ion) … by <persons>` (up to 100 chars between, no `.` `;` `:`) | `translation_of`, `translated_by` | high | "The Vishnu Purana, **translated by H.H. Wilson**" |
| `with_translation` | `with … translation [by <persons>]` | `translation_of`, `translated_by` | high | "The Bhagavad Gita **with Sanskrit text, free translation into English**" |
| `translation_of` | `translation of [the] <work>` | `translation_of` | high | "English **translation of the Bhagavad Gita**" |
| `translated_from` | `translated from [the] [original] <language>` | `translation_of` | medium | "**translated from the Arabic**" |
| `translated_into` | `translated into [the] <language>` | `translation_of` | medium | "**translated into English**" |
| `anuvad` / `bhashantar` | `anuvad\|anuwad\|bhashantar` | `translation_of` | medium | "Nitishatak Samshloko **Bhashantar** Sahit" |
| `dev_translation` | `[हिन्दी\|हिंदी\|अंग्रेजी\|संस्कृत] अनुवाद\|भाषान्तर\|भाषांतर` | `translation_of` | medium | "गीता **हिन्दी अनुवाद**" |
| `dev_translation_by` | `<person> [द्वारा] अनुवादित\|अनुवादक\|अनुवाद` | `translation_of`, `translated_by` | medium | "**स्वामी रामसुखदास** द्वारा अनुवादित" |

## Editor / reviser rules

| rule | pattern (folded text) | relation | confidence | example |
|---|---|---|---|---|
| `edited_by` | `[critically\|carefully\|newly\|thoroughly\|revised and] edited (by\|with) <persons>` | `revised_by` | high | "**Edited By Shri Krishna Sharma**" |
| `edited_translated_by` | `(edited and translated\|translated and edited\|edited and revised\|revised and edited\|compiled and edited\|edited and compiled) by <persons>` | `revised_by` (+ `translated_by` when "translated") | high | "**edited and translated by Swami Gambhirananda**" |
| `editor` | `[chief\|general\|associate\|assistant\|joint\|managing\|honorary] editor(s) [:\|-] <persons>` | `revised_by` | high | "**Chief Editor Prof. Usha Rani Kapoor**" |
| `revised_by` | `revised [and enlarged\|corrected\|improved\|updated\|expanded] by <persons>` | `revised_by` | high | "**revised by S.K. Belvalkar**" |
| `compiled_by` | `(compiled\|collected\|arranged\|selected\|prepared) [and edited\|translated\|revised] by <persons>` | `revised_by` (+ `translated_by` when "translated") | medium | "**compiled by** …" |
| `dev_editor` | `सम्पादक\|संपादक\|संशोधक\|सम्पादित\|संपादित [:\|-] <person>` | `revised_by` | high | "**सम्पादक** …" |
| `dev_edited_by` | `<person> द्वारा सम्पादित\|संपादित\|संशोधित` | `revised_by` | high | "… **द्वारा सम्पादित**" |

`published by`, `printed by`, `foreword by`, `preface by`, `introduction by`, `notes by`,
`illustrated by` etc. are explicitly **not** mapped to `revised_by` or `authored_by`.

## Author rules

| rule | pattern (folded text) | relation | confidence | example |
|---|---|---|---|---|
| `written_by` | `(written\|authored\|composed\|penned) by <persons>` | `authored_by` | high | "**composed by Sri Bhatti**" |
| `by_author` | `by <persons>` when not preceded by translation / editing / commentary / publishing / printing / foreword / introduction / notes / illustration / compilation / revision words | `authored_by` | medium | "Gita Rahasya **by Bal Gangadhar Tilak**" |
| `of_author` | `of <person>` only when the person is a known author (Valmiki, Vyasa, Patanjali, Tulsidas, Manu, …) and the preceding context is not commentary / translation / edition / text / book / hymn / law etc. | `authored_by` | medium | "The Ramayana **of Valmiki**", "The Yoga Sutras **of Patanjali**" |
| `krta` | `<person> krta\|krita\|virachita\|rachita\|composed\|authored` | `authored_by` | medium | "… **virachita**" |
| `dev_krta` / `dev_krta_by` | `<person> कृत\|विरचित\|रचित` / `<person> द्वारा रचित\|लिखित\|विरचित` | `authored_by` | medium | "… **विरचित**" |

## Part-of rules

| rule | pattern (folded text) | relation | confidence | example |
|---|---|---|---|---|
| `part_of` | `[being] [a] part (of\|in) [the] <work>` | `part_of` | high | "Bhagavad Gita, **part of the Mahabharata**" |
| `part_n` | `<work>[,;:\-] (part\|pt\|vol\|volume\|book\|kanda\|khand\|skandha\|parva\|sarga\|adhyaya\|amsha\|prapathaka\|chapter\|canto) <number>` — kept only when `<work>` resolves to a **canon work** | `part_of` | medium | "**Ramayana, Part 1**", "**Srimad Bhagavatam Skandha 1**" |
| `sarga_of` | `sarga <number> of [the] <work>` | `part_of` | medium | "**Sarga 1 of Ramayana**" |
| `canto_of` | `(canto\|book\|volume\|part\|chapter\|adhyaya\|sarga\|kanda\|skandha\|parva) <number> of [the] <work>` — kept only when `<work>` resolves to a **canon work** | `part_of` | medium | "**Canto 1 of Ramayana**" |
| `ramayana_kanda` | Bala / Ayodhya / Aranya / Kishkindha / Sundara / Lanka / Yuddha / Uttara Kanda | `part_of` (Ramayana, or Ramcharitmanas when Tulsidas is named) | medium | "**Sundara Kanda**" |
| `mahabharata_parva` | Adi / Sabha / Vana / Virata / Udyoga / Bhishma / Drona / Karna / Shalya / Sauptika / Stri / Shanti / Anushasana / Ashvamedhika / Ashramavasika / Mausala / Mahaprasthanika / Svargarohana Parva | `part_of` (Mahabharata) | medium | "**Bhishma Parva**" |

## Structured metadata fields

For non-IA sources (GRETIL, SARIT, Sanskrit Documents, Gita Supersite, Valmiki Ramayana,
Vedic Scriptures, …) the Source raw contract fields are used directly:

| field | relation | confidence | notes |
|---|---|---|---|
| `commentator` | `commented_by` (+ `commentary_on` when base work is known) | high | `;`-separated lists supported (Gita Supersite lists 27 commentators) |
| `translator` | `translated_by` (+ `translation_of`) | high | `;`-separated lists supported |
| `editor` | `revised_by` | high | `;`-separated lists supported |
| `author` | `authored_by` | high | **skipped for Internet Archive**: IA/DLI `creator` is usually the scanning centre / uploader, not the author |

Field values are cleaned: parentheticals cut, emails/URLs stripped, `Lastname, Firstname[, Ed.]`
reordered to `Firstname Lastname`, role lead phrases (`Input by`, `as edited by`, `edited by`,
`translated by`, …) stripped, role suffixes (`Ed.`, `Tr.`, `Comp.`) dropped, honorifics
stripped, and publisher/place/language words (`Gita Press, Gorakhpur`, `Pahlavi`, `Cologne`,
`BORI`, …) cut from the person span.

## Base work extraction

For each title the extractor collects base-work candidates:

1. **Explicit base** from `commentary on <work>` / `translation of <work>` (highest priority).
2. **Prefix before the relation marker** (e.g. "The Bhagavad Gita" in "The Bhagavad Gita with
   the commentary of Sri Sankaracharya"), cleaned of leading articles (`the`, `sri`, `srimad`,
   `on the`), leading numeric accession ids (`109622842 …`), trailing conjunctions / edition
   words (`with`, `sahit`, `sanskrit`, `part`, `vol`, …) and trailing parentheticals.
3. **Known-work match** anywhere in the title (built-in gazetteer + `data/canon/works.yaml`
   aliases), e.g. "The White Yajurveda, in Three Parts, Part I- …" → Yajurveda.

Generic bases (`The Hymns`, `The Laws`, `Letters Included`, `Every Mans Library`, …) and
commentary titles (`Shankar Bhashya`, `… with the commentary`) are rejected as base works.

## Person name cleaning and validation

- Leading honorifics stripped: `Sri`, `Shri`, `Srimad`, `Swami`, `Adi`, `Jagadguru`,
  `Mahamahopadhyaya`, `Pandit`, `Pt`, `Dr`, `Prof`, `Mr`, `Mrs`, `Ms`, `Father`, `Rev`,
  `Acharya`, `Maharshi`, `Mahatma`, `Lokmanya`, `Paramahamsa`, `Bhagavan`, … (with optional dot).
- Trailing `ji`, `swamiji`, `maharaj`, `mahodaya` and possessive `'s` stripped; trailing
  `Swami` is kept (`Purohit Swami`, `Chinna Swami Shastri`).
- Emails / URLs removed (`bbalu@satyam.net.in`, `https://archive.org/details/...`), text cut
  at `(` / `[` (`Pankaj Oudhia (Related Videos…)` → `Pankaj Oudhia`), underscores → spaces.
- Names are cut at stop/cut words (`on`, `by`, `of`, `and`, `vol`, `part`, `edited`,
  `translated`, `commentary`, `sanskrit`, `university`, `press`, `gorakhpur`, `pahlavi`,
  `cologne`, `bori`, `ed`, `tr`, `trans`, `chiefly`, `taught`, `composed`, …).
- Rejected: names containing work words (`veda`, `gita`, `upanishad`, `purana`, `sutra`,
  `bhashya`, `tika`, `stotra`, `shatakam`, `vichar`, `sagar`, …), generic words (`various`,
  `scholars`, `author`, `editor`, `not available`, `traditional`, `anonymous`, `bishops`,
  `clergy`, `sons`, `wife`, `posted`, `input`, `members`, `project`, `n.n.`, …), digits, or
  all-initials strings (`M.A.`). Honorific tokens (`muni`, `swami`, …) are allowed inside
  multi-token names (`Vatsayana Muni`).
- Single-token names are accepted only for explicit patterns (`by X`, `translated by X`,
  `commentary of X`, `X krta`, `X virachita`) or when known in the gazetteer; suffix patterns
  (`X bhashya`) require a known commentator or a name with a recognized surname/acharya suffix.
- Known names are normalized to one display name via `pipeline/lineage/gazetteers.py`
  (e.g. `Sankaracharya`, `Sankara`, `Adi Shankara`, `शंकराचार्य` → **Shankara**;
  `Ramanujacharya`, `Bhagavath Ramanuja` → **Ramanuja**; `Madhvacharya`, `Madhavacharya`,
  `Anandatirtha` → **Madhva**; `Sayana`, `Sayanacharya` → **Sayana**; `Sridhara Swami` →
  **Sridhara Swami**; `Abhinav Gupta` → **Abhinavagupta**; `Anandgiri` → **Anandagiri**;
  `Jayatritha` → **Jayatirtha**; `Neelkanth` → **Nilakantha**; `Purohit Swami` →
  **Purohit Swami**).

## Canon resolution

When `data/canon/works.yaml` and `data/canon/persons.yaml` exist (they do as of this run):

- Works are matched by id, title fields and aliases (diacritics folded, punctuation removed,
  singular/plural and `w`↔`v` variants tried, longest-alias containment as fallback).
- Persons are matched by id, name, aliases and the built-in gazetteer aliases — **exact alias
  match only** (no substring fallback, so `Somadeva Vasudeva` does not resolve to `Somadeva`).
- `Madhavacharya` is mapped to **Madhva** via the built-in gazetteer (Gita Supersite / Vedic
  Scriptures use it for Madhvacharya); `Vidyaranya` resolves to canon `vidyaranya`. Note that
  `data/canon/persons.yaml` currently lists `Madhavacharya` as an alias of `vidyaranya`.
- **Canon commentary works**: `works.yaml` entries with `parent_work_id` + `author_id`
  (81 entries, e.g. `bhagavad-gita-bhashya-shankara`, `sri-bhashya`, `gudhartha-dipika`,
  `bhamati`, `manu-bhashya-medhatithi`) are used to turn `(base work, commentator)` into the
  canonical commentary work as the `from` of `commentary_on` edges.
- **Canon fallback**: when an item title itself resolves to a canon work that has
  `parent_work_id` / `author_id` / `part_of_work_id` (e.g. "Sri Bhashya", "Bhamati",
  "Gudhartha Dipika", "Bala Kanda", "Bhagavad Gita"), the extractor emits the canon
  `commentary_on`, `commented_by` and `part_of` edges with rule `canon_work_parent` /
  `canon_work_part_of` (confidence medium, evidence = item title).
- Edges whose `(from_id, to_id, relation)` already exists in `data/canon/lineage.yaml` are
  flagged `"canon_duplicate": true` (they are kept because they add edition-level evidence).

## Relevance filter

Internet Archive and Wikisource items are checked by `pipeline/lineage/relevance.py` against a
curated Hindu / Vedic keyword list (folded token set + Devanagari substring) over title,
description and subject. Dedicated corpora (GRETIL, SARIT, Sanskrit Documents, Gita Supersite,
Valmiki Ramayana, Vedic Scriptures, Vedabase, Bhagavad-Gita.org, Mahabharata, Sacred-texts,
Sanskrit-data) are Hindu/Vedic by construction and bypass the filter. Use `--all-items` to
disable the filter.

## Aggregation

`edges_raw.jsonl` keeps one row per item evidence. `edges.jsonl` aggregates rows by
`(from_type, from_id or from_key, to_type, to_id or to_key, relation)`:

- `count` — number of supporting items
- `source_urls`, `evidence_edition_ids`, `evidence_variants`, `rules`, `sources` — up to 5/5/3/6/5 samples
- representative `evidence`, `source_url`, `evidence_edition_id`, `confidence` = highest-confidence row

Verse/sarga/section-level sources (`gitasupersite`, `valmikiramayan`, `vedicscriptures`,
`vedabase`, `mahabharata`, `bhagavad-gita-org`) are aggregated per work: only person edges
(and canon fallback edges) are emitted, not per-verse `commentary_on` / `translation_of` /
`part_of` rows. Vedabase titles are reduced to their book name (`<Book> <chapter> — <section>`
→ `<Book>`).

`part_n` / `canto_of` edges are kept only when the target resolves to a canon work (e.g.
"Ramayana Part 1" → Ramayana); unresolved volume-level `part_of` rows stay in
`edges_raw.jsonl`.

## Known limitations

- OCR/transliteration noise in DLI titles (e.g. `Catapatha` for `Satapatha`, `Uddoghparv`
  for `Udyoga Parva`, `adiprava` for `Adi Parva`) is not fuzzy-matched.
- Surname-only or comma-separated DLI creator strings are ignored for IA authorship.
- Titles with several works or several relations in one long string may yield only the
  highest-confidence base work.
- `part_n` can fire on a volume/part of a non-canonical work (e.g. "Siddhanta Lakshana
  Tatvaloka Prakash (Part 2)") — the edge is still true (the item is part 2 of that work),
  but the work itself is provisional.
- IA `description` and `subject` are used only for relevance, not for pattern mining.
