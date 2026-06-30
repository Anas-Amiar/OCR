"""
Routes parsed documents to either "auto-accept" or "needs human review"
based on field-level confidence. A document with even one low-confidence
or missing field doesn't get silently shipped -- it gets queued, with the
specific field(s) responsible called out.
"""

import json
import os
from pydantic import BaseModel
from ocr.parser import ParsedInvoice, ExtractedField

REVIEW_THRESHOLD = 75.0  # fields below this confidence are flagged

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
REVIEW_QUEUE_PATH = os.path.join(REPORTS_DIR, "review_queue.json")


class ReviewItem(BaseModel):
    doc_id: str
    field_name: str
    value: str | None
    confidence: float
    reason: str


class ReviewDecision(BaseModel):
    doc_id: str
    status: str  # "auto_accepted" or "needs_review"
    flagged_fields: list[ReviewItem]


def evaluate_document(parsed: ParsedInvoice) -> ReviewDecision:
    flagged: list[ReviewItem] = []

    for field in parsed.fields:
        if field.value is None:
            flagged.append(ReviewItem(
                doc_id=parsed.doc_id, field_name=field.field_name, value=None,
                confidence=field.confidence,
                reason="Field could not be extracted at all (likely OCR corruption broke the pattern)",
            ))
        elif field.confidence < REVIEW_THRESHOLD:
            flagged.append(ReviewItem(
                doc_id=parsed.doc_id, field_name=field.field_name, value=field.value,
                confidence=field.confidence,
                reason=f"OCR confidence {field.confidence} is below the {REVIEW_THRESHOLD} review threshold",
            ))

    status = "needs_review" if flagged else "auto_accepted"
    return ReviewDecision(doc_id=parsed.doc_id, status=status, flagged_fields=flagged)


def append_to_queue(decision: ReviewDecision) -> None:
    if decision.status != "needs_review":
        return
    os.makedirs(REPORTS_DIR, exist_ok=True)
    queue = []
    if os.path.exists(REVIEW_QUEUE_PATH):
        with open(REVIEW_QUEUE_PATH) as f:
            queue = json.load(f)
    queue.append(decision.model_dump())
    with open(REVIEW_QUEUE_PATH, "w") as f:
        json.dump(queue, f, indent=2)


if __name__ == "__main__":
    from ocr.engine import run_ocr
    from ocr.parser import parse_invoice

    samples = {
        "doc_clean": "Invoice 7821 Total Due 940.00 Bill To Wayne Enterprises Date 03/02/2024",
        "doc_blurry": "Invoice 4471 Total Due 1250.00 Bill To Acme Corp Order Date 01/15/2024",
    }

    # reset for a clean demo
    if os.path.exists(REVIEW_QUEUE_PATH):
        os.remove(REVIEW_QUEUE_PATH)

    for doc_id, text in samples.items():
        ocr_result = run_ocr(doc_id, text, use_mock=True, corruption_rate=0.2)
        parsed = parse_invoice(ocr_result)
        decision = evaluate_document(parsed)
        append_to_queue(decision)

        print(f"--- {doc_id} ({decision.status}) ---")
        for item in decision.flagged_fields:
            print(f"  FLAGGED: {item.field_name} = {item.value!r}  ({item.reason})")
        print()
