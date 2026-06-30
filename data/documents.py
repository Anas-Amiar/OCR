"""
Sample invoice documents. Each has a "scan_quality" -- standing in for how
clean the original scan/photo was (a clean flatbed scan vs. a blurry phone
photo vs. a skewed/low-contrast scan). Worse scan quality maps to a higher
OCR corruption rate, the same way real scan quality affects real OCR
accuracy.
"""

SAMPLE_INVOICES = [
    {"doc_id": "inv_001", "scan_quality": "clean",  "corruption_rate": 0.03,
     "text": "Invoice 7821 Total Due 940.00 Bill To Wayne Enterprises Date 03/02/2024"},
    {"doc_id": "inv_002", "scan_quality": "clean",  "corruption_rate": 0.03,
     "text": "Invoice 3390 Total Due 215.50 Bill To Stark Industries Date 03/05/2024"},
    {"doc_id": "inv_003", "scan_quality": "blurry", "corruption_rate": 0.25,
     "text": "Invoice 4471 Total Due 1250.00 Bill To Acme Corp Date 01/15/2024"},
    {"doc_id": "inv_004", "scan_quality": "blurry", "corruption_rate": 0.30,
     "text": "Invoice 5562 Total Due 3899.99 Bill To Globex Corporation Date 02/11/2024"},
    {"doc_id": "inv_005", "scan_quality": "skewed", "corruption_rate": 0.20,
     "text": "Invoice 8814 Total Due 560.00 Bill To Initech LLC Date 04/01/2024"},
    {"doc_id": "inv_006", "scan_quality": "low_contrast", "corruption_rate": 0.35,
     "text": "Invoice 1029 Total Due 78.25 Bill To Umbrella Corp Date 02/28/2024"},
    {"doc_id": "inv_007", "scan_quality": "clean",  "corruption_rate": 0.03,
     "text": "Invoice 6630 Total Due 422.00 Bill To Oscorp Industries Date 03/19/2024"},
    {"doc_id": "inv_008", "scan_quality": "blurry", "corruption_rate": 0.28,
     "text": "Invoice 9981 Total Due 1875.40 Bill To Massive Dynamic Date 01/30/2024"},
    {"doc_id": "inv_009", "scan_quality": "skewed", "corruption_rate": 0.22,
     "text": "Invoice 2245 Total Due 690.10 Bill To Hooli Inc Date 03/27/2024"},
    {"doc_id": "inv_010", "scan_quality": "low_contrast", "corruption_rate": 0.32,
     "text": "Invoice 7733 Total Due 145.00 Bill To Soylent Corp Date 04/05/2024"},
]
