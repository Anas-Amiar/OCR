"""
Logs human corrections to flagged fields, building a permanent accuracy
benchmark: of everything we ever flagged for review, how much was actually
wrong vs. just under-confident-but-correct? That ratio tells you whether
your review threshold is well-calibrated.
"""

import json
import os
from pydantic import BaseModel

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "reports")
CORRECTIONS_PATH = os.path.join(REPORTS_DIR, "corrections.json")


class Correction(BaseModel):
    doc_id: str
    field_name: str
    ocr_value: str | None
    corrected_value: str
    was_ocr_wrong: bool  # false means OCR was actually right, just flagged as low-confidence


def submit_correction(doc_id: str, field_name: str, ocr_value: str | None, corrected_value: str) -> Correction:
    """Simulates a human reviewer confirming or correcting a flagged field."""
    was_wrong = (ocr_value or "").strip() != corrected_value.strip()
    correction = Correction(
        doc_id=doc_id, field_name=field_name, ocr_value=ocr_value,
        corrected_value=corrected_value, was_ocr_wrong=was_wrong,
    )

    os.makedirs(REPORTS_DIR, exist_ok=True)
    corrections = []
    if os.path.exists(CORRECTIONS_PATH):
        with open(CORRECTIONS_PATH) as f:
            corrections = json.load(f)
    corrections.append(correction.model_dump())
    with open(CORRECTIONS_PATH, "w") as f:
        json.dump(corrections, f, indent=2)

    return correction


def accuracy_benchmark() -> dict:
    """Of everything ever flagged and reviewed, what fraction did OCR
    actually get wrong vs. correct-but-under-confident?"""
    if not os.path.exists(CORRECTIONS_PATH):
        return {"total_reviewed": 0}

    with open(CORRECTIONS_PATH) as f:
        corrections = json.load(f)

    if not corrections:
        return {"total_reviewed": 0}

    total = len(corrections)
    wrong_count = sum(1 for c in corrections if c["was_ocr_wrong"])
    correct_but_flagged = total - wrong_count

    return {
        "total_reviewed": total,
        "ocr_actually_wrong": wrong_count,
        "ocr_correct_but_underconfident": correct_but_flagged,
        "true_error_rate_pct": round((wrong_count / total) * 100, 1),
    }


if __name__ == "__main__":
    if os.path.exists(CORRECTIONS_PATH):
        os.remove(CORRECTIONS_PATH)

    # simulate a reviewer working through the flagged queue
    submit_correction("doc_blurry", "invoice_number", "4471", "4471")           # OCR was actually right
    submit_correction("doc_clean", "vendor", "Wayne Enterprises Date", "Wayne Enterprises")  # OCR was wrong
    submit_correction("doc_clean", "date", None, "03/02/2024")                  # OCR missed it entirely

    print("=== Accuracy benchmark ===")
    stats = accuracy_benchmark()
    for k, v in stats.items():
        print(f"  {k}: {v}")
