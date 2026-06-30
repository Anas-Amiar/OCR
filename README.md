# OCR Document Intelligence Pipeline

A confidence-aware OCR pipeline for processing scanned invoices. It runs OCR, parses
the text into structured fields, and — the part that matters in production — routes
low-confidence or missing fields to a human review queue instead of silently shipping
wrong data. Every human correction feeds back into a real accuracy benchmark.

In a demo batch of 10 invoices with mixed scan quality, the system auto-accepted all
4 clean scans and correctly flagged 5/6 lower-quality scans for review — with
**"vendor" as the most commonly flagged field**, a concrete signal for where to invest
engineering effort next.

## Why this exists

Most OCR demos stop at "I called Tesseract and printed the text." Production OCR
systems live or die on the failure cases: blur, skew, low contrast, characters that
look right but are wrong (a "0" that's really an "O" in an account number). This
project treats OCR output as inherently uncertain and builds the infrastructure to
handle that honestly, instead of trusting every extracted character.

## How it works

```
ocr/
  models.py        Typed shapes: OcrWord (text + confidence), OcrResult, ExtractedField
  engine.py         OCR wrapper. Mock mode garbles characters using real OCR confusion
                     pairs (0/O, 1/l/I, 5/S, 8/B) and reports lower confidence on exactly
                     the words it corrupted. Real mode calls pytesseract on an image.
  parser.py         Parses raw OCR text into structured invoice fields (vendor, invoice
                     number, date, total), each field carrying the OCR confidence of the
                     specific word(s) it came from.
  review_queue.py    Routes documents to auto-accept or needs-review based on per-field
                     confidence. Missing fields are flagged too, not just low-confidence ones.
  feedback.py        Logs human corrections to flagged fields, building an accuracy
                     benchmark: how often was OCR actually wrong vs. just under-confident?
  dashboard.py       Runs a full batch end to end and reports review volume, review rate
                     by scan quality, and the most commonly flagged field.
data/
  documents.py      10 sample invoices with varying scan_quality (clean/blurry/skewed/
                     low_contrast), mapped to different OCR corruption rates
reports/            Generated output (review queue, corrections) -- gitignored
```

### The flow for one document

```
run_ocr(doc_id, text)        -> OcrResult: per-word text + confidence
parse_invoice(ocr_result)    -> ParsedInvoice: structured fields, each with its own confidence
evaluate_document(parsed)    -> ReviewDecision: auto_accepted or needs_review, with reasons
submit_correction(...)       -> logs a human correction, used to compute the true error rate
```

## Setup

```bash
git clone https://github.com/Anas-Amiar/OCR.git
cd "Project 4 - OCR-document-intelligence"
pip install -r requirements.txt

python3 -m ocr.engine       # see the mock OCR engine corrupt + score individual words
python3 -m ocr.parser       # see structured fields extracted, with per-field confidence
python3 -m ocr.review_queue # see documents routed to auto-accept vs. needs-review
python3 -m ocr.feedback     # see the correction feedback loop + accuracy benchmark
python3 -m ocr.dashboard    # full batch run across 10 documents + aggregate dashboard
```

Everything runs in **mock mode** by default — no OCR engine install, no API key, no
image files needed. The mock engine deliberately corrupts characters using the same
confusion pairs real OCR engines struggle with, so the review queue and accuracy
benchmark have genuine, realistic signal to work with.

To use real OCR on actual scanned images:

1. `brew install tesseract` (macOS) or your platform's Tesseract package
2. `pip install pytesseract Pillow`
3. Call `run_ocr(doc_id, image_path, use_mock=False)` instead

## Architecture decisions

**Why corrupt characters instead of just randomly lowering confidence scores?**
Random confidence numbers wouldn't be trustworthy to build against. Using real OCR
confusion pairs (0/O, 1/l/I, 5/S, 8/B) means the mock failures are the *same shape* as
real OCR failures — which is what makes the downstream review queue and accuracy
benchmark meaningful rather than arbitrary.

**Why per-field confidence instead of one document-level score?**
A document-level score forces an all-or-nothing decision: accept everything or review
everything. Per-field confidence means a document with 3 solid fields and 1 shaky one
only sends that one field for review, not the whole document.

**Why track "OCR correct but flagged" separately from "OCR actually wrong"?**
This is what lets you tell if your review threshold is well-calibrated. If most
flagged fields turn out to be correct on review, the threshold is too strict and
wasting reviewer time. If most flagged fields are genuinely wrong, the threshold is
doing its job.

## What's deliberately out of scope for v1

- Real Tesseract integration is wired but unused by default (mock-first, same as every
  other project in this portfolio)
- Image preprocessing (deskew, contrast correction) — currently scan quality only
  affects the mock corruption rate, not an actual image transform
- A live review UI — corrections are currently submitted programmatically, not via a
  clickable interface
- Automatic threshold tuning based on the accuracy benchmark (currently a manual read)
