# Granthakosha OCR + broken-file validation pilot

Pilot for Dhruv's requirement: *"there can be broken files, there can be half cutted ones, you have to handle all in a better way"* and *"no information gets left behind or hidden"*.

Everything here is free, local, offline-capable, and resumable. No API keys, no paid credits, no admin rights.

## 1. OCR survey on this laptop (Windows 11, Ryzen 7 5825U 8C/16T, 16 GB RAM, no admin, Python 3.14.3, node 25)

| Option | Feasible here? | Why / why not |
|---|---|---|
| **Tesseract 5.4.0 (UB Mannheim) + tessdata_best** | **Chosen** | Portable: installer extracted with 7-Zip (no admin) to `~/.capy/work/ocr-tools/tess`; `eng`, `hin`, `san` (Devanagari), `osd` models. Fast on CPU, deterministic, offline. Good on printed English/Devanagari; poor on handwriting. |
| PyMuPDF embedded text layer | **Chosen (first pass)** | 7 of 20 pilot PDFs already had a text layer; extracting it is ~14,700 pages/min vs ~15–27 pages/min for OCR. Always check before OCR. |
| tesseract.js 7.0.0 (npm) | Fallback only | WASM Tesseract; no install needed but 3–10× slower and needs traineddata downloads. Not used. |
| RapidOCR 3.10.1 (pip, onnxruntime already installed) | Possible future | Light deps (`pyclipper`, `opencv-python-headless`, `shapely`, `pyyaml`); default models are Chinese+English. Devanagari needs a custom PaddleOCR `devanagari_PP-OCRv3_rec` ONNX conversion — not shipped by default, unverified here. |
| EasyOCR 1.7.2 | No | Requires PyTorch (~2.5 GB download; Python 3.14 wheel availability not verified); heavy against the 3 GB budget. |
| PaddleOCR 3.8.0 | No | Pulls `paddlex` + `paddlepaddle` (~1 GB+); Python 3.14 wheel availability not verified; heavy. |
| Windows built-in OCR (`Windows.Media.Ocr`) | No | Needs a Hindi language pack + WinRT interop; English only by default. |
| Free vision APIs (Google Vision, Gemini, OCR.space, HF Inference) | No | All need API keys/accounts; paid credits excluded. No credentials available. |

**Decision:** Tesseract 5.4.0 + `tessdata_best` (`eng`, `hin`, `san`, `osd`) for OCR, PyMuPDF for rendering and embedded-text extraction, PyMuPDF + pypdf for validation.

Install (reproducible, no admin):

```bash
python pipeline/ocr/setup_tesseract.py          # downloads installer + tessdata_best into ~/.capy/work/ocr-tools/tess
python pipeline/ocr/setup_tesseract.py --check
```

## 2. Scripts

| File | What it does |
|---|---|
| `setup_tesseract.py` | Portable Tesseract 5.4.0 + tessdata_best (`eng`, `hin`, `san`, `osd`) via 7-Zip extraction; no admin. |
| `ocr_common.py` | Paths, HTTP helpers (bounded Range reads, streaming download), Devanagari-aware text metrics, gzip/jsonl helpers. |
| `build_queue.py` | Builds `catalog/ocr/queue.jsonl` from Internet Archive: image-only (PDF, no `_djvu.txt`), low-OCR (`_djvu.txt` tiny/garbled, sampled via HTTP Range), and real broken candidates (tiny items). Saves raw metadata to `catalog/ocr/meta/<id>.json.gz`. |
| `validate_pdf.py` | Broken-file validator: `%PDF-` header, `%%EOF`, size vs metadata, PyMuPDF open/page count/xref repair/encryption, pypdf strict parse, page render check, text-layer detection, page count vs `imagecount`, tiny-PDF rule. `--selftest <valid.pdf>` creates 11 synthetic broken variants and verifies detection. |
| `ocr_pdf.py` | Pilot runner: downloads one PDF at a time, validates, extracts text layer or OCRs a page sample (full book if ≤ 24 pages), writes page-aligned `catalog/ocr/text/<id>.txt.gz`, appends `catalog/ocr/results.jsonl`, deletes the PDF. Resumable (`results.jsonl`), `--reclassify` recomputes quality/status. |

### Run

```bash
# 1. install tesseract (once)
python pipeline/ocr/setup_tesseract.py

# 2. build the queue (resumable; metadata cached in catalog/ocr/meta/)
python pipeline/ocr/build_queue.py

# 3. validate a PDF / run the validator selftest
python pipeline/ocr/validate_pdf.py <file.pdf> [--expected-size N] [--expected-pages N]
python pipeline/ocr/validate_pdf.py --selftest <valid.pdf>

# 4. run the pilot (resumable; skips ids already in results.jsonl)
python pipeline/ocr/ocr_pdf.py --limit 20 --mix "1:12,2:4,3:2,4:2" --max-pages 12 --dpi 300 --workers 4 --omp-threads 4 --max-pdf-mb 60
python pipeline/ocr/ocr_pdf.py --status
python pipeline/ocr/ocr_pdf.py --reclassify
```

## 3. Queue (`catalog/ocr/queue.jsonl`)

Built 2026-12-25 from Internet Archive (advancedsearch + metadata API; 80 ids also sampled from `catalog/raw/ia/items.jsonl`). 520 candidates checked, 0 metadata errors, **324 queued**:

| Priority | Reason | Count | Notes |
|---|---|---|---|
| 1 | `low_ocr` (san/hin, Hindu/Vedic) | 39 | `_djvu.txt` tiny or garbled (letter ratio / garbage ratio / word length) |
| 2 | `image_only` (san/hin, Hindu/Vedic) | 11 | PDF, no `_djvu.txt` at all |
| 3 | `broken_candidate` | 40 | 1–2 KB PDFs, 0-byte `_djvu.txt` (real broken IA items) |
| 4 | `image_only` (eng) | 83 | PDF, no `_djvu.txt` |
| 5 | `low_ocr` (eng) | 4 | e.g. Gita Press Chalisa with 5–10 KB `_djvu.txt` |
| 6 | `image_only` (other languages) | 147 | mar, tam, pan, … |

Raw IA metadata for every queued item: `catalog/ocr/meta/<id>.json.gz` (324 files, 663 KB).

## 4. Pilot results (20 PDFs, one at a time, PDFs deleted after processing)

Mix: 12 `low_ocr` + 4 `image_only` san/hin + 2 `broken_candidate` + 2 `image_only` eng.

| Metric | Value |
|---|---|
| Items processed | 20 (status: **ok 17**, **low_quality 1**, **broken 2**) |
| Quality | **good 14**, **fair 3**, **low 1**, **empty 2** |
| Method | Tesseract 13 items (117 pages); embedded text layer 7 items (1,181 pages) |
| Pages in processed books | 3,192; pages with text 1,298 |
| Tesseract throughput | 117 pages / 459 s = **15.3 pages/min** (300 DPI, 4 workers × 4 OMP threads, laptop under load) |
| Text-layer throughput | 1,181 pages / 4.8 s = **~14,700 pages/min** |
| Download | 226.7 MB in 318 s (~0.71 MB/s); largest PDF 52 MB; deleted after each item |
| Total wall time | 845 s (~14 min) for 20 items |
| Output | 20 `text/<id>.txt.gz` (1.06 MB gz, 2.87 M chars), page-aligned with `\f` |

### Quality by script / method

| Book | Lang | Method | Pages (OCR'd) | Mean conf | Chars/page | Devanagari | Quality |
|---|---|---|---|---|---|---|---|
| Abhidhammaathasangaho (`in.ernet.dli.2015.479438`) | hin | tesseract | 131 (11) | 79.9 | 1,240 | 0.97 | good |
| Prasna-upanishad (`in.ernet.dli.2015.344467`) | san | tesseract | 80 (10) | 76.6 | 1,086 | 0.26 | good |
| Kali Tantra Shastra | san | tesseract | 198 (11) | 73.3 | 1,081 | 0.97 | fair |
| Gandhi Charitamrat (`in.ernet.dli.2015.481401`) | hin | tesseract | 289 (11) | 73.5 | 552 | 0.91 | fair |
| Satanaa Jile… (`dli.ernet.447671`) | hin | tesseract | 285 (6) | 70.4 | 807 | 0.84 | fair |
| Daankatha (`in.ernet.dli.2015.340812`) | hin | tesseract | 100 (8) | 32.8 | 430 | 0.17 | low (likely handwritten/poor scan) |
| Abhinavagupta's Philosophy of Revelation | san | tesseract | 305 (12) | 91.3 | 1,825 | 0.06 | good (English text) |
| Banaras Hindu University reports (`dli.ministry.19880/19877`) | eng | tesseract | 89/46 (12/12) | 89.2/94.9 | 1,457/3,011 | 0.00 | good |
| 7 English books mislabeled `san` (e.g. India and West, Introducing Hinduism) | san | text_layer | 50–280 (all) | — | 528–3,721 | 0.00 | good |
| 2 tiny broken PDFs (`in.ernet.dli.2015.379812/379139`) | hin | — | 1 (0) | — | 0 | — | broken (1.6–2.0 KB, 1 page, no text) |

### Findings

1. **Always check the embedded text layer first.** 7 of 12 `low_ocr` items had a usable text layer inside the PDF; extracting it took 4.8 s for 1,181 pages vs ~15–27 pages/min for OCR.
2. **DLI language metadata is unreliable.** 7 of 12 `low_ocr` items labeled `san` are actually English books; their `_djvu.txt` was Devanagari garbage (letter ratio 0.008–0.251). Text layer/OCR gives letter ratio 0.93–0.96. Results now carry a note and the detected script ratio.
3. **DLI `_djvu.txt` is not page-aligned.** 0 form feeds in a 652 KB / 198-page `_djvu.txt`. Our OCR output uses `\f` between every page (page-aligned to the PDF), so downstream indexing can deep-link `archive.org/details/<id>/page/n<page>`.
4. **Tesseract handles printed Devanagari well** (mean conf 70–80, 550–1,240 chars/page, 84–97 % Devanagari) and printed English very well (conf 89–95). Handwritten/poor scans score conf 33–38 and are flagged `low_quality` instead of being silently accepted.
5. **Real broken files exist in the wild.** 40 tiny IA items (1–2 KB PDFs, 0-byte `_djvu.txt`) were queued; the 2 tested were flagged `broken` with notes, not dropped.
6. **Speed tuning:** 200 DPI gives identical confidence and chars to 300 DPI (81.9 vs 81.8 conf; 7,560 vs 7,568 chars on 8 pages) at ~1.6× speed; 8 workers × 2 OMP threads is ~1.4× faster than 4 × 4. Recommended: **200 DPI, 8 workers × 2 OMP threads → ~27 pages/min** on this laptop.

### Validator selftest (`catalog/ocr/validator_selftest.json`)

11 cases on a real 5-page DLI PDF, `all_detected: true`:

| Case | Status |
|---|---|
| truncated_50pct / truncated_90pct | truncated (missing `%%EOF`, xref repaired) |
| missing_eof | truncated |
| corrupt_xref_tail | ok + `is_repaired` + pypdf failure note |
| html_404_page / header_only / random_garbage | corrupt |
| empty_file | empty |
| size_short_vs_metadata | truncated |
| pages_short_vs_metadata | partial |
| corrupt_middle_4kb | **known limitation**: silent mid-stream corruption that doesn't break xref or page rendering is not caught unless `full_render=True` and the corrupted stream is rendered |

## 4b. Batch run — 40 more items (200 DPI, 4 workers × 2 OMP threads, max 80 pages/item)

Run 2026-12-25 04:42–06:57 UTC (resumable, one PDF at a time, deleted after each item). Mix: 10 `low_ocr` san/hin + 3 `image_only` san/hin + 10 `broken_candidate` + 15 `image_only` eng + 2 `low_ocr` eng.

| Metric | Batch (40 new items) | All 60 items (pilot + batch) |
|---|---|---|
| Status | **ok 25, low_quality 5, broken 10** | **ok 42, low_quality 6, broken 12** |
| Quality | **good 22, fair 3, low 5, empty 10** | **good 36, fair 6, low 6, empty 12** |
| Method | Tesseract 36 (26 OCR'd + 10 broken), text layer 4 | Tesseract 49 (37 OCR'd + 12 broken), text layer 11 |
| Pages in books / pages with text | 7,796 / 3,197 | 10,988 / 4,495 |
| Tesseract throughput | 1,723 pages / 5,659 s = **18.3 pages/min** | 1,840 pages / 6,118 s = **18.0 pages/min** |
| Text-layer throughput | 1,474 pages / 8.1 s = **10,959 pages/min** | 2,655 pages / 12.9 s = **12,358 pages/min** |
| Download | 383.4 MB in 1,179 s | 599.6 MB in 1,497 s |
| Wall time | 6,916 s (~1 h 55 m) | 7,761 s (~2 h 9 m) |
| Output | 40 new `text/<id>.txt.gz` | 60 files, 3.49 MB gz, 8.83 M chars, page-aligned 60/60 |

Batch findings:
- **Owner-password-only PDFs:** 4 of 40 items were encrypted with an empty user password (pypdf `is_encrypted=True`, PyMuPDF opens fine). The first pass misflagged them `encrypted`; fixed `validate_pdf.py` to try `decrypt("")` and treat them as readable with a note. Re-run: Indian Archaeology 1973-74 (173 pp, text layer, good), Indian Archaeology 1979-80 (242 pp, text layer, good), Egg Tempera Painting (90 pp, OCR conf 94.5, good), The Matsya Purana (156 pp, OCR conf 91.9, good).
- **Low quality (5):** Qaroon-i-wasti (conf 36.0), Shri Mokshamargaprakash Granth (36.5), Mulachar Pradeep (42.6), `in.ernet.dli.2015.481312` (23.1), Hanuman Chalisa (30.2) — likely handwritten/poor scans; flagged `low_quality`, not silently accepted.
- **Broken (10):** all 1-page 1.5–2 KB PDFs with 0-byte `_djvu.txt` → validation `partial` (tiny PDF), result `broken`, quality `empty`.
- **Good:** 10 English reports (conf 81.8–94.2, 1,614–4,685 chars/page); Devanagari books Loi Ka Tana (conf 82.8, 95 % Devanagari), Sacred Books of the Jainas Vol-5 (82.5), Shravakachar (69.6, fair), Dravya-samgraha (69.8, fair), MASI 77 Indus Script (67.3, fair); 2 more text-layer English books mislabeled `san` (Indian Buddhism 623 pp, Luzac's Oriental List 436 pp).

## 5. Recommended next step

1. **Full-book OCR of the queue at 200 DPI, 8×2 workers** (~27 pages/min): 324 queued items; a 200-page book ≈ 7.5 min. Run in overnight batches, one PDF at a time, delete after processing.
2. **Wire `validate_pdf.py` into the ingest path** for every IA PDF (metadata-only validation is cheap; full render for high-value items) and store `quality` + `quality_notes` on editions.
3. **Detect script from text** (Devanagari vs Latin) and store `script_detected`; do not trust DLI `language`.
4. **Handwritten manuscripts** (conf < 45, low Devanagari ratio): flag `handwritten_low_confidence`; Tesseract is not the right tool — needs a vision model or human transcription later.
5. **Scale-out**: download bandwidth (~0.7 MB/s) and single-machine OCR (~27 pages/min) are the limits; parallelize across machines for the full 578k-item corpus, prioritizing the 324-item queue and core works.

## 6. Disk

- `catalog/ocr/`: **4.6 MB** after 60 items (text 3.49 MB gz, meta 663 KB, queue 254 KB, results ~130 KB, logs).
- Peak during runs: one PDF at a time (max 52 MB) + page images, deleted after each item — well under the 3 GB OCR budget.
- Tesseract tools live outside the project in `~/.capy/work/ocr-tools` (327 MB incl. installer + tessdata_best).
