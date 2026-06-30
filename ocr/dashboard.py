"""
Runs the full pipeline (OCR -> parse -> review queue) over a batch of
documents and reports the numbers a team would actually want to see:
review-queue volume, which scan quality drives the most review work, and
which specific field fails most often.
"""

import os
from collections import Counter

from ocr.engine import run_ocr
from ocr.parser import parse_invoice
from ocr.review_queue import evaluate_document, append_to_queue, REVIEW_QUEUE_PATH


def run_batch(documents: list[dict]) -> dict:
    if os.path.exists(REVIEW_QUEUE_PATH):
        os.remove(REVIEW_QUEUE_PATH)

    results = []
    for d in documents:
        ocr_result = run_ocr(d["doc_id"], d["text"], use_mock=True, corruption_rate=d["corruption_rate"])
        parsed = parse_invoice(ocr_result)
        decision = evaluate_document(parsed)
        append_to_queue(decision)
        results.append({
            "doc_id": d["doc_id"],
            "scan_quality": d["scan_quality"],
            "avg_ocr_confidence": ocr_result.avg_confidence,
            "status": decision.status,
            "flagged_fields": [f.field_name for f in decision.flagged_fields],
        })

    total = len(results)
    needs_review = sum(1 for r in results if r["status"] == "needs_review")
    auto_accepted = total - needs_review

    by_scan_quality = Counter()
    for r in results:
        if r["status"] == "needs_review":
            by_scan_quality[r["scan_quality"]] += 1

    by_field = Counter()
    for r in results:
        for field_name in r["flagged_fields"]:
            by_field[field_name] += 1

    return {
        "total_documents": total,
        "auto_accepted": auto_accepted,
        "needs_review": needs_review,
        "review_rate_pct": round((needs_review / total) * 100, 1) if total else 0.0,
        "review_volume_by_scan_quality": dict(by_scan_quality.most_common()),
        "most_flagged_field": by_field.most_common(1)[0] if by_field else None,
        "results": results,
    }


if __name__ == "__main__":
    from data.documents import SAMPLE_INVOICES

    stats = run_batch(SAMPLE_INVOICES)

    print("=== OCR Document Intelligence: batch run ===\n")
    for r in stats["results"]:
        marker = "REVIEW" if r["status"] == "needs_review" else "OK    "
        flagged = f"  (flagged: {', '.join(r['flagged_fields'])})" if r["flagged_fields"] else ""
        print(f"[{marker}] {r['doc_id']:10s} quality={r['scan_quality']:13s} "
              f"avg_conf={r['avg_ocr_confidence']:5.1f}{flagged}")

    print("\n=== Dashboard ===")
    print(f"Total documents:        {stats['total_documents']}")
    print(f"Auto-accepted:          {stats['auto_accepted']}")
    print(f"Needs review:           {stats['needs_review']}")
    print(f"Review rate:            {stats['review_rate_pct']}%")
    print(f"Review volume by scan quality: {stats['review_volume_by_scan_quality']}")
    print(f"Most-flagged field:     {stats['most_flagged_field']}")
