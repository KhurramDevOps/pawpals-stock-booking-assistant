# PawPals Stock & Booking Assistant

A self-hosted **n8n** assistant for **PawPals Pet Clinic** that validates product stock and grooming slot availability against the clinic's own catalog before replying, routes unknown or incomplete requests to a **Google Sheets** manual review queue with a written reason, and never guesses an answer.

> **Synthetic Data Notice:** All product SKUs, stock counts, prices, and grooming slots in this repository are synthetic sample data generated for development and testing purposes.

---

## Project Plan & Progress

| # | Task | Status |
|---|------|--------|
| 1 | Clinic catalog and booking sample data with a validation contract | Completed |
| 2 | Availability check node that routes unknown items to review | Completed |
| 3 | Cached inventory lookup with run log and cost estimate | Planned |
| 4 | Agent answers with a review step before anything is sent | Planned |
| 5 | Evaluation set, measured results and a written trade-off | Planned |
| 6 | Publish the assistant, harden the keys and hand it over | Planned |

---

## Repository Structure
```
pawpals-stock-booking-assistant/
├── assets/
│   ├── n8n canvas.png                       # n8n workflow canvas screenshot
│   └── review_queue.png                     # Google Sheets review queue screenshot
├── data/
│   ├── catalog.json                         # Synthetic clinic product catalog (PP-1001..PP-1035)
│   ├── grooming_slots.json                  # Synthetic grooming & appointment slot schedule
│   └── test_requests.json                   # Sample test request payloads
├── docs/
│   └── validation_contract.md               # Input/output validation contract
├── scripts/
│   └── generate_data.py                     # Script that generates synthetic sample data
├── workflows/
│   └── pawpals_availability_check.json      # Exported n8n workflow for Task 2
├── .gitignore
└── README.md
```

---

## Task 1: Sample Data & Validation Contract

The clinic catalog and grooming slot data are stored as version-controlled JSON files under `data/`.

- **Catalog (`data/catalog.json`):** Contains 35 items (`PP-1001` to `PP-1035`) with fields `sku`, `name`, `category`, `price_usd`, `stock_qty`, `status`, and `updated_at`. Includes intentional edge cases:
  - In-stock items (e.g., `PP-1001`, `stock_qty: 14`, `price_usd: 24.5`)
  - Out-of-stock items (e.g., `PP-1003`, `stock_qty: 0`)
  - Low-stock items (e.g., `PP-1006`, `stock_qty: 3`)
  - Corrupted/invalid test records (`PP-1033` negative stock, `PP-1034` negative price, `PP-1035` invalid category)

- **Grooming Slots (`data/grooming_slots.json`):** Contains synthetic grooming and clinic appointment slots for slot-availability lookups.

---

## Task 2: Availability Check & Review-Queue Workflow

### Architecture

```
[Webhook: POST /pawpals-check]
              ↓
  [Read & Extract catalog.json]
              ↓
  [Read & Extract grooming_slots.json]
              ↓
  [Code: Validate & Check Availability]
              ↓
  [Switch: {{ $json.route.trim() }}]
      ├── CONFIRMED     → [Respond to Webhook (200 OK)]
      ├── OUT_OF_STOCK  → [Respond to Webhook (200 OK)]
      └── REVIEW        → [Google Sheets: Append Row] → [Respond to Webhook (202 Accepted)]
```

### Screenshots

**n8n Workflow Canvas**

![n8n Workflow Canvas](assets/n8n%20canvas.png)

**Google Sheets Review Queue (`PawPals_Review_Queue`)**

![Google Sheets Review Queue](assets/review_queue.png)

### Routing Rules

Every incoming request is validated strictly before any lookup occurs. Unknown, incomplete, or out-of-stock requests never receive a guessed answer.

| Route | Trigger Condition | HTTP Status | Action |
| --- | --- | --- | --- |
| `CONFIRMED` | Valid request; SKU exists with `stock_qty >= requested_qty` (or grooming slot is open) | `200 OK` | Returns exact stock count and `price_usd` (or confirmed slot); not queued |
| `OUT_OF_STOCK` | Valid request; SKU exists with `stock_qty < requested_qty` or `0` (or slot is already booked) | `200 OK` | Returns unavailable message with current stock count (`0`); no restock guess |
| `REVIEW` | Missing/invalid required fields, negative/non-numeric quantity, unknown SKU, or unknown grooming slot | `202 Accepted` | Appends full request + written `reason` to `PawPals_Review_Queue` (`review_queue` tab) with `status = PENDING_REVIEW` |

---

## How to Import & Run

### 1. Prerequisites

- Node.js (for `npx n8n`) or Docker
- A Google Sheet named **`PawPals_Review_Queue`** with a tab named **`review_queue`** and these column headers:

timestamp | request_id | request_type | query_item | customer_name | contact | raw_payload | reason | status

### 2. Start Self-Hosted n8n with Local File Access

Newer versions of n8n restrict local disk reads by default. Start n8n while allowing access to your project's `data/` folder:

    N8N_RESTRICT_FILE_ACCESS_TO="/absolute/path/to/pawpals-stock-booking-assistant/data" npx n8n

### 3. Import the Workflow

1. Open `http://localhost:5678` in your browser.
2. Create a new workflow, click the `•••` menu → **Import from File**, and select `workflows/pawpals_availability_check.json`.
3. Update the file path in the two **Read/Write Files from Disk** nodes to match your local `data/catalog.json` and `data/grooming_slots.json`.
4. Open the **Google Sheets (`REVIEW`)** node, connect your Google account credential, and select `PawPals_Review_Queue` → `review_queue`.
5. Click **Save**.

### 4. Test the Webhook

- **Test URL (while editing):** `POST http://localhost:5678/webhook-test/pawpals-check` (click **Execute** in n8n before sending each request)
- **Live URL (after clicking Publish):** `POST http://localhost:5678/webhook/pawpals-check`

---

## 4-Case Test Checklist

All four required rubric cases were verified via Postman against `POST http://localhost:5678/webhook-test/pawpals-check`:

| # | Test Case | Payload Summary | Expected Outcome | Actual Result & Review Queue Check | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | **Confirmed** | `type: "stock"`, `item_id: "PP-1001"`, `quantity: 2`, valid contact | `200 OK`, `route: "CONFIRMED"`, returns stock (`14`) & price (`$24.50`), not queued | `200 OK`, `CONFIRMED`: *"Royal Canin Adult Dog Food 2kg is in stock (14 available, price: $24.50)."* — Not added to review queue. | Pass |
| 2 | **Out of Stock** | `type: "stock"`, `item_id: "PP-1003"`, `quantity: 1`, valid contact | `200 OK`, `route: "OUT_OF_STOCK"`, no guessed restock date, not queued | `200 OK`, `OUT_OF_STOCK`: *"Purina Pro Plan Salmon Cat Food 1.5kg is currently out of stock (available: 0)."* — Not added to review queue. | Pass |
| 3 | **Unknown Item** | `type: "stock"`, `item_id: "PP-9999"`, `quantity: 1`, valid contact | `202 Accepted`, `route: "REVIEW"`, row added to Google Sheet with written reason | `202 Accepted`, `REVIEW`, `queued: true` — Added to `PawPals_Review_Queue` (`review_queue` tab) with `status = PENDING_REVIEW` and reason: `Unknown product: "PP-9999" not found in catalog`. | Pass |
| 4 | **Bad Input** | `type: "stock"`, `item_id: "PP-1001"`, `quantity: -2`, missing `contact` | `202 Accepted`, `route: "REVIEW"`, row added to Google Sheet with written reason | `202 Accepted`, `REVIEW`, `queued: true` — Added to `PawPals_Review_Queue` (`review_queue` tab) with `status = PENDING_REVIEW` and reason: `Bad input: missing required contact field (phone or email)`. | Pass |

### Sample `curl` Commands

    # 1. Confirmed
    curl -X POST http://localhost:5678/webhook-test/pawpals-check \
      -H "Content-Type: application/json" \
      -d '{"type":"stock","item_id":"PP-1001","quantity":2,"customer_name":"Ali Raza","contact":"+923001234567"}'

    # 2. Out of Stock
    curl -X POST http://localhost:5678/webhook-test/pawpals-check \
      -H "Content-Type: application/json" \
      -d '{"type":"stock","item_id":"PP-1003","quantity":1,"customer_name":"Sara Khan","contact":"sara@example.com"}'

    # 3. Unknown Item
    curl -X POST http://localhost:5678/webhook-test/pawpals-check \
      -H "Content-Type: application/json" \
      -d '{"type":"stock","item_id":"PP-9999","quantity":1,"customer_name":"Bilal Ahmed","contact":"+923219876543"}'

    # 4. Bad Input
    curl -X POST http://localhost:5678/webhook-test/pawpals-check \
      -H "Content-Type: application/json" \
      -d '{"type":"stock","item_id":"PP-1001","quantity":-2,"customer_name":"Usman"}'

---

## Author

**Muhammad Khurram Shahzad**