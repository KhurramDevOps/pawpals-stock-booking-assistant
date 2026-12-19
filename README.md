# PawPals Stock & Booking Assistant

A self-hosted validation, caching, and manual review-queue assistant for **PawPals Pet Clinic**. Designed to check product stock, prices, and grooming appointment availability against the clinic's own records before replying—and to route anything unknown or invalid to a human reviewer instead of guessing.

> **Synthetic Data Notice:** All catalog products, grooming slots, and sample lookup requests in this repository are synthetically generated using a deterministic script (`SEED = 42`). No real customer or clinic records are used.

---

## Project Overview

PawPals Pet Clinic receives repetitive phone and chat questions about product stock, prices, and grooming slots. This repository delivers the clinic assistant step by step across six tasks, starting with the foundational data model and validation contract.

| Task | Scope | Status |
| :--- | :--- | :--- |
| **Task 1** | Clinic catalog & booking sample data with validation contract | Completed |
| **Task 2** | n8n availability check node routing unknown items to review | Planned |
| **Task 3** | Cached inventory lookup with run log and cost estimate | Planned |
| **Task 4** | Agent answers with a human review step before sending | Planned |
| **Task 5** | Evaluation set, measured results, and written trade-offs | Planned |
| **Task 6** | Publish assistant, harden keys, and handover | Planned |

---

## Repository Structure

```text
pawpals-stock-booking-assistant/
├── data/
│   ├── catalog.json          # 35 products (normal, low-stock, out-of-stock, 3 bad records)
│   ├── grooming_slots.json   # 25 slots (available, booked, cancelled, 2 bad records)
│   └── test_requests.json    # 10 sample lookup requests (valid, unknown, malformed)
├── docs/
│   └── validation_contract.md # Full request/answer schema, enums, error codes, and examples
├── scripts/
│   └── generate_data.py      # Reproducible Python data generator (standard library only)
├── .gitignore
└── README.md
```

---

## Quick Setup & How to Run

No external Python packages or API keys are required for Task 1. The generator uses only Python's standard library (`json`, `random`, `pathlib`, `datetime`).

### 1. Clone the repository
```bash
git clone [https://github.com/KhurramDevOps/pawpals-stock-booking-assistant.git](https://github.com/KhurramDevOps/pawpals-stock-booking-assistant.git)
cd pawpals-stock-booking-assistant
```

### 2. Generate the sample data
```bash
python3 scripts/generate_data.py
```

This deterministically creates or refreshes three JSON files inside `data/` using `SEED = 42`:
* `data/catalog.json` — **35 records**
* `data/grooming_slots.json` — **25 records**
* `data/test_requests.json` — **10 records**

### 3. Verify generated files
```bash
ls -la data/
```

---

## Generated Datasets & Edge Cases

| File | Records | Included Edge Cases |
| :--- | :--- | :--- |
| `data/catalog.json` | 35 | `in_stock`, `low_stock`, `out_of_stock` (`0` qty), and 3 deliberately bad records (`PP-1033` negative stock, `PP-1034` negative price, `PP-1035` invalid category) |
| `data/grooming_slots.json` | 25 | `available`, `booked`, `cancelled`, and 2 deliberately bad records (`SLOT-2024` invalid date format, `SLOT-2025` missing `service_type`) |
| `data/test_requests.json` | 10 | Valid stock/price/slot checks, out-of-stock query, unknown item (`PP-9999`), bad catalog lookups, malformed date, invalid intent, and missing required fields |

---

## Lookup Request & Answer Shapes

See [`docs/validation_contract.md`](docs/validation_contract.md) for the complete specification, required/optional fields, allowed enums, error codes, and human-review routing rules.

### Lookup Request Shape
```json
{
  "request_id": "REQ-001",
  "channel": "chat",
  "intent": "stock_check",
  "sku": "PP-1001",
  "query": "Do you have Royal Canin Adult Dog Food 2kg in stock?",
  "timestamp": "2026-12-15T09:00:00+00:00"
}
```

### Assistant Answer Shape (Valid Match)
```json
{
  "request_id": "REQ-001",
  "status": "answered",
  "confidence": 0.98,
  "message": "Royal Canin Adult Dog Food 2kg (PP-1001) is in stock with 14 units available at $24.50.",
  "requires_human_review": false,
  "source_record_id": "PP-1001",
  "error_code": null,
  "timestamp": "2026-12-15T09:00:05+00:00"
}
```

### Assistant Answer Shape (Unknown Item → Manual Review)
```json
{
  "request_id": "REQ-005",
  "status": "needs_review",
  "confidence": 0.25,
  "message": "Item PP-9999 was not found in the PawPals catalog. Escalated to staff for manual check.",
  "requires_human_review": true,
  "source_record_id": null,
  "error_code": "UNKNOWN_ITEM",
  "timestamp": "2026-12-15T09:00:05+00:00"
}
```

---

## Next Steps (Task 2)

Connect `data/catalog.json` and `data/grooming_slots.json` to a self-hosted n8n workflow that validates incoming requests against `docs/validation_contract.md`, checks availability, and routes unknown items, malformed inputs, or corrupted records to a manual review queue.