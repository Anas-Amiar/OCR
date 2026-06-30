"""
Typed shapes shared across the OCR pipeline.
"""

from pydantic import BaseModel


class OcrWord(BaseModel):
    text: str
    confidence: float  # 0-100, mirrors how real OCR engines (e.g. Tesseract) report it
    was_corrupted: bool = False  # mock-mode only: true if this word was deliberately garbled


class OcrResult(BaseModel):
    doc_id: str
    words: list[OcrWord]
    full_text: str
    avg_confidence: float
