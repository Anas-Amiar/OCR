"""
Parses raw OCR output into structured invoice fields: invoice number,
vendor, date, total. Each field's confidence is derived from the OCR
confidence of the specific words it was extracted from -- not a single
blanket document-level score. That's what lets the review queue (Phase 3)
flag individual fields instead of rejecting a whole document over one bad word.
"""

import re
from pydantic import BaseModel
from ocr.models import OcrResult, OcrWord

DATE_PATTERN = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}")
AMOUNT_PATTERN = re.compile(r"\d[\d,]*\.\d{2}")
INVOICE_NUM_PATTERN = re.compile(r"\b\d{3,6}\b")


class ExtractedField(BaseModel):
    field_name: str
    value: str | None
    confidence: float  # 0-100, derived from the OCR confidence of the source word(s)


class ParsedInvoice(BaseModel):
    doc_id: str
    fields: list[ExtractedField]


def _confidence_for_match(words: list[OcrWord], matched_text: str) -> float:
    """Finds which OCR word(s) a regex match came from and returns their
    (averaged) OCR confidence."""
    matched_words = [w for w in words if w.text in matched_text or matched_text in w.text]
    if not matched_words:
        return 50.0  # couldn't trace it back to a specific word -- treat as uncertain
    return round(sum(w.confidence for w in matched_words) / len(matched_words), 1)


def parse_invoice(ocr_result: OcrResult) -> ParsedInvoice:
    text = ocr_result.full_text
    words = ocr_result.words
    fields: list[ExtractedField] = []

    # vendor: the word(s) right after "To" or "Corp"/"Ltd"/"Inc" style company names
    # kept simple: look for "To <Capitalized words>"
    vendor_match = re.search(r"To\s+([A-Za-z0-9]+(?:\s+[A-Za-z0-9]+){0,2})", text)
    if vendor_match:
        value = vendor_match.group(1)
        fields.append(ExtractedField(field_name="vendor", value=value,
                                      confidence=_confidence_for_match(words, value)))
    else:
        fields.append(ExtractedField(field_name="vendor", value=None, confidence=0.0))

    # invoice number: first 3-6 digit number in the text
    num_match = INVOICE_NUM_PATTERN.search(text)
    if num_match:
        value = num_match.group(0)
        fields.append(ExtractedField(field_name="invoice_number", value=value,
                                      confidence=_confidence_for_match(words, value)))
    else:
        fields.append(ExtractedField(field_name="invoice_number", value=None, confidence=0.0))

    # date
    date_match = DATE_PATTERN.search(text)
    if date_match:
        value = date_match.group(0)
        fields.append(ExtractedField(field_name="date", value=value,
                                      confidence=_confidence_for_match(words, value)))
    else:
        fields.append(ExtractedField(field_name="date", value=None, confidence=0.0))

    # total: last decimal-amount in the text (often the grand total in an invoice)
    amount_matches = AMOUNT_PATTERN.findall(text)
    if amount_matches:
        value = amount_matches[-1]
        fields.append(ExtractedField(field_name="total", value=value,
                                      confidence=_confidence_for_match(words, value)))
    else:
        fields.append(ExtractedField(field_name="total", value=None, confidence=0.0))

    return ParsedInvoice(doc_id=ocr_result.doc_id, fields=fields)


if __name__ == "__main__":
    from ocr.engine import run_ocr

    sample = "Invoice 4471 Total Due 1250.00 Bill To Acme Corp Order Date 01/15/2024"
    ocr_result = run_ocr("demo_doc", sample, use_mock=True)
    parsed = parse_invoice(ocr_result)

    print(f"OCR text: {ocr_result.full_text}\n")
    for f in parsed.fields:
        print(f"  {f.field_name:15s} = {f.value!r:15s} confidence={f.confidence}")
