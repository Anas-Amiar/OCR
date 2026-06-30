# OCR Document Intelligence Pipeline — the pitch

*A 2-minute walkthrough for presenting this project in an interview.*

## The 30-second version

"Most OCR demos stop at 'I called an OCR engine and printed the text.' But OCR is
never perfectly accurate — a blurry '0' can look like an 'O', a faded '1' can look
like an 'l'. I built a pipeline that treats OCR output as inherently uncertain: every
extracted field carries a confidence score, and anything below threshold — or missing
entirely — gets routed to a human review queue instead of silently shipping wrong
data into a financial record. Every human correction then feeds back into a real
accuracy benchmark, so you can tell whether your review threshold is actually
well-calibrated or just creating busywork."

## The problem, in plain terms

Imagine an accounts-payable team scanning vendor invoices. If OCR misreads "$1,250.00"
as "$1,25O.OO" and that number silently flows into a payment system, that's a real
financial error — not a cosmetic bug. The naive approach (trust whatever OCR returns)
is exactly how that happens. The fix isn't "use a better OCR engine" — even the best
engines make mistakes on real-world scans. The fix is building a system that knows
when to doubt itself.

## The idea

Don't ship a single document-level "this scan is X% accurate" score. Score *every
extracted field individually*, based on the OCR confidence of the specific words it
came from. A document with 3 solid fields and 1 shaky one should only flag that one
field for review — not get rejected wholesale, and not get silently auto-accepted
either.

## How I built it (in order, and why that order)

1. **The OCR engine wrapper** (`ocr/engine.py`) — mock mode that takes ground-truth
   text and deliberately corrupts characters using the *same confusion pairs real OCR
   engines actually struggle with* (0/O, 1/l/I, 5/S, 8/B), then reports lower
   confidence on exactly the words it corrupted. This had to be realistic first —
   random fake confidence scores wouldn't give the rest of the system anything
   meaningful to react to.

2. **The field parser** (`ocr/parser.py`) — turns raw OCR text into structured invoice
   fields (vendor, invoice number, date, total), where each field's confidence is
   derived from the specific OCR word(s) it was built from, not a blanket score.

3. **The confidence-based review queue** (`ocr/review_queue.py`) — the core
   production-maturity decision. Missing fields and low-confidence fields both get
   flagged, with the specific reason attached, instead of either rejecting the whole
   document or accepting it blindly.

4. **The correction feedback loop** (`ocr/feedback.py`) — logs what a human reviewer
   actually corrected a flagged field to, and computes the real error rate: of
   everything ever flagged, how much was genuinely wrong vs. just OCR being overly
   cautious? That ratio is what tells you if your threshold is tuned correctly.

5. **The dashboard** (`ocr/dashboard.py`) — runs a full batch and reports review
   volume broken down by scan quality (clean/blurry/skewed/low-contrast) and which
   specific field gets flagged most often — the answer a product team actually needs
   ("where do we invest engineering effort next?").

## The result

Running 10 sample invoices with mixed scan quality:

- All 4 "clean" scans were auto-accepted — zero false alarms on good input
- 5 of 6 lower-quality scans (blurry/skewed/low-contrast) were correctly flagged
- **"vendor" was the most commonly flagged field** — a concrete, specific signal:
  vendor names are multi-word and harder for both OCR and the parser's regex to get
  right than a clean numeric field like an invoice number

That correlation — review volume tracking scan quality, not random noise — is the
proof that the confidence signal is actually meaningful, not just decorative.

## What I'd highlight if asked "what was the hardest design decision?"

Deciding to score fields individually instead of documents wholesale. The simpler
design — one confidence number per document — is much easier to build, but it forces
a bad tradeoff: either you review far more documents than necessary (most fields on a
"flagged" document are usually fine), or you set the threshold loose and risk shipping
real errors. Per-field scoring took more design work but is the difference between a
review queue a team would actually tolerate using and one they'd route around.

## What I'd build next

- Wire in real Tesseract OCR and test against actual scanned/photographed invoices,
  not just simulated corruption
- Image preprocessing (deskew, contrast normalization) before OCR, to reduce review
  volume at the source rather than just catching it after
- Automatic threshold tuning: use the accuracy benchmark to suggest a better
  confidence cutoff instead of requiring a manual read of the stats

## Companion projects

This project shares its core idea — don't trust output blindly, build a path for
low-confidence results to get caught — with [Failure Forensics Tool for AI
Pipelines](https://github.com/Anas-Amiar/Project-3-failure-forensics-tool), applied to
a different domain (image-to-structured-data instead of multi-step LLM pipelines).
Together with [Model Regression Detection System](
https://github.com/Anas-Amiar/Project-1-model-regression-detector) and [LLM Cost
Autopilot](https://github.com/Anas-Amiar/Project-2-llm-cost-autopilot), these four
projects cover correctness, cost, observability, and uncertainty-aware automation —
the practical concerns of running AI systems in production, not just building demos.
