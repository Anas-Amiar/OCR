"""
The OCR engine wrapper. Mock mode takes ground-truth text (standing in for
"what's actually on the page"), deliberately garbles a few characters using
realistic OCR confusion pairs (0/O, 1/l/I, 5/S, 8/B), and reports a lower
confidence score on exactly the words it corrupted -- the same shape of
signal a real OCR engine like Tesseract gives you per word.

Real mode would call pytesseract on an actual image file.
"""

import random
import re
from pydantic import BaseModel
from ocr.models import OcrWord, OcrResult

# common OCR character confusions -- visually similar characters that
# real OCR engines genuinely mix up
CONFUSION_PAIRS = {
    "0": "O", "O": "0",
    "1": "l", "l": "1", "I": "1",
    "5": "S", "S": "5",
    "8": "B", "B": "8",
    "6": "G",
    "rn": "m",
}


def _corrupt_word(word: str, rng: random.Random) -> str:
    chars = list(word)
    for i, c in enumerate(chars):
        if c in CONFUSION_PAIRS and rng.random() < 0.6:
            chars[i] = CONFUSION_PAIRS[c]
    return "".join(chars)


def _ocr_mock(doc_id: str, ground_truth_text: str, corruption_rate: float = 0.15) -> OcrResult:
    """corruption_rate: fraction of words that get garbled, simulating scan
    quality issues (blur, skew, low contrast, etc.)."""
    rng = random.Random(doc_id)  # deterministic per document, so demos are reproducible
    raw_words = ground_truth_text.split()

    words: list[OcrWord] = []
    for w in raw_words:
        should_corrupt = rng.random() < corruption_rate
        if should_corrupt:
            corrupted = _corrupt_word(w, rng)
            confidence = round(rng.uniform(35, 65), 1)
            words.append(OcrWord(text=corrupted, confidence=confidence, was_corrupted=True))
        else:
            confidence = round(rng.uniform(90, 99.5), 1)
            words.append(OcrWord(text=w, confidence=confidence, was_corrupted=False))

    full_text = " ".join(w.text for w in words)
    avg_confidence = round(sum(w.confidence for w in words) / len(words), 1) if words else 0.0

    return OcrResult(doc_id=doc_id, words=words, full_text=full_text, avg_confidence=avg_confidence)


def run_ocr(doc_id: str, ground_truth_text: str, use_mock: bool = True, corruption_rate: float = 0.15) -> OcrResult:
    """
    Main entry point. In mock mode, ground_truth_text stands in for the
    document's real content (the "answer key" for accuracy measurement
    later). In real mode this would instead take an image path and call
    pytesseract.
    """
    if use_mock:
        return _ocr_mock(doc_id, ground_truth_text, corruption_rate)

    import pytesseract
    from PIL import Image

    image = Image.open(ground_truth_text)  # in real mode, this param is actually an image path
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words = [
        OcrWord(text=t, confidence=float(c))
        for t, c in zip(data["text"], data["conf"])
        if t.strip()
    ]
    full_text = " ".join(w.text for w in words)
    avg_confidence = round(sum(w.confidence for w in words) / len(words), 1) if words else 0.0
    return OcrResult(doc_id=doc_id, words=words, full_text=full_text, avg_confidence=avg_confidence)


if __name__ == "__main__":
    sample = "Invoice 4471 Total Due 1250.00 Bill To Acme Corp 0rder Date 01/15/2024"
    result = run_ocr("demo_doc", sample, use_mock=True)

    print(f"Average confidence: {result.avg_confidence}")
    print(f"OCR text: {result.full_text}\n")
    for w in result.words:
        marker = " <- LOW CONFIDENCE" if w.was_corrupted else ""
        print(f"  {w.text:15s} conf={w.confidence}{marker}")
