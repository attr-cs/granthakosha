# catalog/ocr — OCR pilot output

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

Pilot: 20 items processed — status ok 17 / low_quality 1 / broken 2; quality good 14 / fair 3 / low 1 / empty 2.
