# PawPals Stock & Booking Assistant

A self-hosted **n8n** assistant for **PawPals Pet Clinic** that validates product stock and grooming slot availability against the clinic's own catalog before replying, routes unknown or incomplete requests to a **Google Sheets** manual review queue with a written reason, caches repeated lookups to avoid redundant reads, logs every run with token & cost estimates, and never guesses an answer.

> **Synthetic Data Notice:** All product SKUs, stock counts, prices, and grooming slots in this repository are synthetic sample data generated for development and testing purposes.

---

## Project Plan & Progress

| # | Task | Status |
|---|------|--------|
| 1 | Clinic catalog and booking sample data with a validation contract | Completed |
| 2 | Availability check node that routes unknown items to review | Completed |
| 3 | Cached inventory lookup with run log and cost estimate | Completed |
| 4 | Agent answers with a review step before anything is sent | Planned |
| 5 | Evaluation set, measured results and a written trade-off | Planned |
| 6 | Publish the assistant, harden the keys and hand it over | Planned |

---

## Task 3: Cached Inventory Lookup, Run Log & Cost Estimate

Task 3 adds a shared lookup cache, per-request run logging, and token/cost estimation on top of the Task 2 availability-check workflow.

**Why We Cache:** Unlike per-user conversation memory, this cache is **shared across all users** for identical catalog or slot lookups. If one customer checks `PP-1001`, subsequent customers asking for `PP-1001` within the TTL window are served straight from cache (`HIT`), skipping disk reads and cutting repeated-lookup cost to `$0`.

### Workflow & Screenshots

**1. n8n Workflow Canvas — Cache `MISS` Branch (reads catalog, writes cache, logs cost)**

![Task 3 Cache MISS](assets/task3_cache_miss.png)

**2. n8n Workflow Canvas — Cache `HIT` Branch (skips disk reads, cost = `$0`)**

![Task 3 Cache HIT](assets/task3_cache_hit.png)

**3. Google Sheets Cache Table (`lookup_cache` tab)**

![Google Sheets lookup_cache](assets/lookup_cache.png)

**4. Google Sheets Run Log (`run_log` tab)**

![Google Sheets run_log](assets/run_log.png)

**5. Google Sheets Review Queue (`review_queue` tab)**

![Google Sheets review_queue](assets/task3_review_queue.png)

### Cache Rule, Expiry (TTL) & Refresh

- **Cache Key Normalization:**
  `{item_type}:{lowercase_trimmed_query_with_underscores}[_{date_or_slot}]`
  *(e.g., `stock:pp-1001`, `stock:pp-1003`, `booking:bath_and_brush_2026-12-15`)*
- **What is Cached:** The serialized JSON result of the availability lookup (`cached_result_json`), along with `created_at` and `expires_at` ISO timestamps.
- **Expiry Rule (TTL):**
  - **Product stock (`item_type = "stock"`):** **15 minutes** (inventory changes relatively slowly).
  - **Grooming slots (`item_type = "booking"`):** **5 minutes** (appointment slots book faster and require fresher data).
- **Hit / Miss Logic:** A lookup is a **`HIT`** only if a row with the matching `cache_key` exists **and** `expires_at > now`. Otherwise it is a **`MISS`**, reads the source JSON files from disk, and upserts the fresh result into `lookup_cache`.
- **How to Clear / Refresh the Cache:**
  - **Manual reset:** Open the `PawPals_Review_Queue` Google Sheet → switch to the **`lookup_cache`** tab → delete rows `2` onward (keep Row 1 headers).
  - **Single-item refresh:** Delete only the specific `cache_key` row you want to force re-read, or wait for its `expires_at` timestamp to pass.

### Run Log Columns (`run_log` tab)

Every incoming request appends exactly one row to the `run_log` tab in `PawPals_Review_Queue`:

| Column | Type | Description |
| --- | --- | --- |
| `timestamp` | ISO-8601 string | UTC time when the request was logged |
| `request_id` | string | Unique request identifier (e.g., `REQ-1797980183685`) |
| `query` | string | Normalized item/SKU/service name from the request |
| `cache_key` | string | Lookup key used to check `lookup_cache` |
| `cache_status` | enum | `HIT` (served from cache) or `MISS` (read from disk and cached) |
| `outcome` | enum | Final route: `CONFIRMED`, `OUT_OF_STOCK`, or `REVIEW` |
| `input_tokens` | integer | Estimated input token count (`ceil(query.length / 4)`) |
| `output_tokens` | integer | Estimated output token count (`0` on `HIT`, `ceil(response_json.length / 4)` on `MISS`) |
| `estimated_cost_usd` | float | Estimated per-run cost in USD (`0` on `HIT`) |

### Token Counting & Cost Formula

Because lookups are currently deterministic (no live LLM call yet), token usage is estimated with a transparent character-to-token heuristic:

- **`input_tokens`** $= \lceil \text{len}(\text{query}) / 4 \rceil$
- **`output_tokens`** $= 0$ on cache **`HIT`**, or $\lceil \text{len}(\text{JSON.stringify}(\text{response})) / 4 \rceil$ on cache **`MISS`**
- **Pricing Rate:** `$0.15` per 1M input tokens and `$0.60` per 1M output tokens
- **Cost Formula:**
  - On **`MISS`**:
    $$\text{estimated\_cost\_usd} = \left(\frac{\text{input\_tokens}}{1,000,000} \times 0.15\right) + \left(\frac{\text{output\_tokens}}{1,000,000} \times 0.60\right)$$
  - On **`HIT`**:
    $$\text{estimated\_cost\_usd} = 0$$

### Task 3 Test Results (12-Request Batch)

| # | `request_id` | Query | `cache_key` | `cache_status` | `outcome` | Input Tokens | Output Tokens | Est. Cost (USD) |
|---|---|---|---|---|---|---|---|---|
| 1 | `REQ-1797980183685` | `PP-1001` | `stock:pp-1001` | `MISS` | `CONFIRMED` | 2 | 138 | `$0.0000831` |
| 2 | `REQ-1797980293145` | `PP-1001` | `stock:pp-1001` | `HIT` | `CONFIRMED` | 2 | 0 | `$0` |
| 3 | `REQ-1797980372684` | `PP-1003` | `stock:pp-1003` | `MISS` | `OUT_OF_STOCK` | 2 | 149 | `$0.0000897` |
| 4 | `REQ-1797980399040` | `PP-1003` | `stock:pp-1003` | `HIT` | `OUT_OF_STOCK` | 2 | 0 | `$0` |
| 5 | `REQ-1797980427433` | `Drontal Allwormer...` | `stock:drontal_all...` | `MISS` | `CONFIRMED` | 9 | 154 | `$0.00009375` |
| 6 | `REQ-1797980462453` | `PP-9999` | `stock:pp-9999` | `MISS` | `REVIEW` | 2 | 139 | `$0.0000837` |
| 7 | `REQ-1797980490963` | `bath_and_brush` | `booking:bath_an...` | `MISS` | `REVIEW` | 4 | 159 | `$0.000096` |
| 8 | `REQ-1797980511139` | `bath_and_brush` | `booking:bath_an...` | `HIT` | `REVIEW` | 4 | 0 | `$0` |
| 9 | `REQ-1797980525535` | `full_groom` | `booking:full_gro...` | `MISS` | `REVIEW` | 3 | 155 | `$0.00009345` |
| 10 | `REQ-1797980541658` | `dental_cleaning` | `booking:dental_...` | `MISS` | `REVIEW` | 4 | 157 | `$0.0000948` |
| 11 | `REQ-1797980568337` | `PP-1001` | `stock:pp-1001` | `HIT` | `CONFIRMED` | 2 | 0 | `$0` |
| 12 | `REQ-1797980591064` | `bath_and_brush` | `booking:bath_an...` | `MISS` | `REVIEW` | 4 | 139 | `$0.000084` |

- **Total Requests:** 12
- **Cache MISSes:** 8 (total estimated cost: `$0.0007185`)
- **Cache HITs:** 4 (skipped disk reads, `$0` cost — **33.3% hit rate**)

### Known Notes / Edge Cases Observed

- **Booking key fix:** Tests #7–#10 above were captured before updating `Code in JavaScript` to check `b.service_type` first (matching `data/grooming_slots.json`). The fix is now in place and ready for re-verification in Task 4.
- **Cache-before-validation order:** Because `Cache Check` currently runs before input validation, a bad-input request referencing an already-cached SKU (Test #11 for `PP-1001` with missing `contact`) returned the cached `CONFIRMED` result as a `HIT`. This will be tightened in Task 4 by validating required fields before checking the cache.

---

## Repository Structure

```text
pawpals-stock-booking-assistant/
├── assets/
│   ├── n8n canvas.png                       # Task 2 n8n workflow canvas screenshot
│   ├── review_queue.png                     # Task 2 Google Sheets review queue screenshot
│   ├── task3_cache_miss.png                 # Task 3 n8n canvas (MISS branch through disk reads)
│   ├── task3_cache_hit.png                  # Task 3 n8n canvas (HIT branch skipping disk reads)
│   ├── lookup_cache.png                     # Task 3 Google Sheets lookup_cache tab
│   ├── run_log.png                          # Task 3 Google Sheets run_log tab
│   └── task3_review_queue.png               # Task 3 Google Sheets review_queue tab
├── data/
│   ├── catalog.json                         # Synthetic clinic product catalog (PP-1001..PP-1035)
│   ├── grooming_slots.json                  # Synthetic grooming & appointment slot schedule
│   └── test_requests.json                   # Sample test request payloads
├── docs/
│   └── validation_contract.md               # Input/output validation contract
├── scripts/
│   └── generate_data.py                     # Script that generates synthetic sample data
├── workflows/
│   ├── pawpals_availability_check.json      # Exported n8n workflow for Task 2
│   └── pawpals_cached_lookup.json           # Exported n8n workflow for Task 3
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

- **Grooming Slots (`data/grooming_slots.json`):** Contains 25 synthetic grooming and clinic appointment slots (`SLOT-2001` to `SLOT-2025`) with `slot_id`, `date`, `time`, `service_type`, `pet_size`, `groomer`, `status`, and `price_usd`.

---

## Task 2: Routing Rules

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
- A Google Sheet named **`PawPals_Review_Queue`** with three tabs:
  - **`review_queue`:** `timestamp | request_id | request_type | query_item | customer_name | contact | raw_payload | reason | status`
  - **`lookup_cache`:** `cache_key | item_type | cached_result_json | created_at | expires_at`
  - **`run_log`:** `timestamp | request_id | query | cache_key | cache_status | outcome | input_tokens | output_tokens | estimated_cost_usd`
- Google Sheets API & Google Drive API enabled for your n8n Google OAuth credential.

### 2. Start Self-Hosted n8n with Local File Access

```bash
N8N_RESTRICT_FILE_ACCESS_TO="/absolute/path/to/pawpals-stock-booking-assistant/data" npx n8n
```

### 3. Import the Workflow

1. Open `http://localhost:5678` in your browser.
2. Create a new workflow, click the `•••` menu → **Import from File**, and select `workflows/pawpals_cached_lookup.json`.
3. Update the file paths in the two **Read/Write Files from Disk** nodes to match your local `data/catalog.json` and `data/grooming_slots.json`.
4. Connect your Google Sheets credential in **`Get row(s) in sheet`** (`lookup_cache`), **`Write cache`** (`lookup_cache`), **`Append to run_log`** (`run_log`), and **`REVIEW`** (`review_queue`).
5. Click **Save**.

### 4. Sample `curl` Commands

```bash
# 1. Stock CONFIRMED (MISS)
curl -X POST http://localhost:5678/webhook-test/pawpals-check \
  -H "Content-Type: application/json" \
  -d '{"type":"stock","item_id":"PP-1001","quantity":2,"customer_name":"Ali Raza","contact":"+923001234567"}'

# 2. Stock CONFIRMED (HIT - repeat lookup, cost = 0)
curl -X POST http://localhost:5678/webhook-test/pawpals-check \
  -H "Content-Type: application/json" \
  -d '{"type":"stock","item_id":"PP-1001","quantity":2,"customer_name":"Sara Khan","contact":"sara@example.com"}'

# 3. Stock OUT_OF_STOCK (MISS)
curl -X POST http://localhost:5678/webhook-test/pawpals-check \
  -H "Content-Type: application/json" \
  -d '{"type":"stock","item_id":"PP-1003","quantity":1,"customer_name":"Bilal Ahmed","contact":"+923219876543"}'

# 4. Stock Unknown Item (REVIEW)
curl -X POST http://localhost:5678/webhook-test/pawpals-check \
  -H "Content-Type: application/json" \
  -d '{"type":"stock","item_id":"PP-9999","quantity":1,"customer_name":"Nadia Shah","contact":"+923126667777"}'

# 5. Booking Lookup (grooming_slots.json)
curl -X POST http://localhost:5678/webhook-test/pawpals-check \
  -H "Content-Type: application/json" \
  -d '{"type":"booking","service_name":"bath_and_brush","date":"2026-12-15","customer_name":"Omar Farooq","contact":"omar@example.com"}'

# 6. Bad Input: Missing Date on Booking (REVIEW)
curl -X POST http://localhost:5678/webhook-test/pawpals-check \
  -H "Content-Type: application/json" \
  -d '{"type":"booking","service_name":"bath_and_brush","customer_name":"Hamza","contact":"+923081114444"}'
```

---

## Author

**Muhammad Khurram Shahzad**