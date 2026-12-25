# catalog/ocr — OCR pilot + batch output

Produced by `pipeline/ocr/` (see `pipeline/ocr/README.md` for the survey, design and results).

| Path | Contents |
|---|---|
| `queue.jsonl` | 324 Internet Archive candidates: `low_ocr` (43), `image_only` (241), `broken_candidate` (40). Fields: `id`, `source_url`, `download_url`, `title`, `language(s)`, `pdf_name`, `pdf_size`, `djvu_txt`, `reason`, `priority`, `hindu_score`, `djvu_sample` (for low-OCR), `broken_reasons` (for broken). |
| `meta/<id>.json.gz` | Raw Internet Archive `/metadata/<id>` JSON for every queued item (324 files). |
| `text/<id>.txt.gz` | OCR / text-layer output, UTF-8, **pages separated by form feed (`\f`) and page-aligned to the PDF** (empty string for pages not OCR'd in sampled books). |
| `results.jsonl` | One record per processed item: `id`, `pages`, `ocr_pages`, `ocr_page_list`, `method` (`tesseract` \| `text_layer`), `ocr_lang`, `quality` (`good` \| `fair` \| `low` \| `empty`), `status` (`ok` \| `low_quality` \| `broken` \| `truncated` \| `partial` \| `encrypted` \| `restricted` \| `download_failed`), `mean_conf`, `chars_per_page`, `devanagari_ratio`, `letter_ratio`, `validation`, `baseline_djvu` / `vs_baseline` (for low-OCR items), `notes`, `text_path`, `meta_path`, `seconds_*`, `sha256`. |
| `manifest.json` | Counts, bytes, disk usage (updated after every item). |
| `queue_manifest.json` | Queue build summary. |
| `validator_selftest.json` | 11 synthetic broken-PDF cases + results (`all_detected: true`; known limitation: silent mid-stream corruption). |
| `logs/` | `queue.log`, `pilot.log`, `setup.log`. |
| `tmp/` | Scratch only (single PDF + page images, deleted after each item); not committed. |

## For the data thread: ingesting OCR output

`results.jsonl` is append-only (one JSON object per line, keyed by `id` = Internet Archive identifier). `text/<id>.txt.gz` is UTF-8, pages separated by `\f` and page-aligned to the PDF (`len(text.split("\f")) == pages`; pages not OCR'd in sampled books are empty strings).

Suggested mapping onto `editions` (master-plan schema):

- **Identity / provenance:** `editions.id` = `ia:<id>`; `source` = `internet_archive`; `source_item_id` = `id`; `source_url` = `source_url`; `download_url` = `download_url`; `file_sha256` = `sha256`; `file_size` = `pdf_size`; `pages` = `pages`; `language` = `language`; `metadata_json` = `catalog/ocr/meta/<id>.json.gz`. `sha256` is the PDF hash — set `duplicate_of` when it matches another edition.
- **Text:** `text_path` / `text_url` = `catalog/ocr/text/<id>.txt.gz`. `method == "text_layer"` means the text came from the PDF's embedded text layer (no OCR); `method == "tesseract"` means OCR'd pages (`ocr_page_list` lists the 0-based page indices; `ocr_pages` is the count).
- **Quality flag mapping:**
  - `status == "ok"` and `quality in ("good", "fair")` → `quality = "ok"`; keep `quality_notes` = `notes` + `mean_conf` + `chars_per_page` (use `low_ocr` instead if `quality == "fair"` and `mean_conf < 60`).
  - `status == "low_quality"` → `quality = "low_ocr"`; `quality_notes` = `notes` + `mean_conf` + `devanagari_ratio`.
  - `status == "broken"` → `quality = "broken"`; `quality_notes` = `notes` + validation notes (tiny PDF / no extractable text).
  - `status == "truncated"` → `quality = "truncated"`; `status == "partial"` → `quality = "partial"`; `status == "encrypted"` → `quality = "unknown"` + note; `status in ("restricted", "download_failed", "ocr_failed")` → `quality = "unverified"` + note.
  - `reason == "broken_candidate"` with `quality == "empty"` → `quality = "broken"`.
- **Passages:** split `text/<id>.txt.gz` on `\f` → page index `n` (0-based) → `location = "p. <n+1>"`, deep link `https://archive.org/details/<id>/page/n<n>`; skip empty pages. `lang` = `language`, but **do not trust DLI language metadata**: `devanagari_ratio > 0.5` → Devanagari (sa/hi), else Latin (en); results carry a note when `san/hin` metadata yields Latin text.
- **Page alignment:** our text is page-aligned with `\f`; DLI `_djvu.txt` has **no form feeds** (`baseline_djvu.page_aligned == false`), so use our text for page-level passages. `baseline_djvu` / `vs_baseline` compare against IA's existing `_djvu.txt` for low-OCR items.
- **Sampled books:** when `ocr_pages < pages`, only `ocr_page_list` pages have text; the rest are empty strings between `\f`s. Do not treat empty pages as missing content — re-run `ocr_pdf.py` with `--max-pages 0` for full-book OCR if needed.

`catalog/ocr/` is listed in the root `.gitignore` (data thread); the pilot output was force-added to git. For large-scale OCR, keep the directory ignored or track only `results.jsonl`, `queue.jsonl`, `manifest.json` and `text/`.

## Processed so far (60 items: 20 pilot + 40 batch)

- Status: **ok 42, low_quality 6, broken 12**; quality: **good 36, fair 6, low 6, empty 12**.
- Method: Tesseract 49 (37 OCR'd + 12 broken with 0 pages), embedded text layer 11.
- Pages in processed books 10,988; pages with text 4,495; 8.83 M chars; 60 `text/<id>.txt.gz` (3.49 MB gz), page-aligned 60/60.
- Throughput: Tesseract 18.0 pages/min (200 DPI, 4 workers × 2 OMP threads); text layer ~12,400 pages/min.
- Batch 40 (200 DPI, max 80 pages/item): ok 25 / low_quality 5 / broken 10; good 22 / fair 3 / low 5 / empty 10; 3,197 pages with text; 383 MB downloaded and deleted; ~1 h 55 m wall time.
- 4 owner-password-only PDFs (empty user password) were fixed in the validator and re-run as ok/good.
