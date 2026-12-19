# PawPals Stock & Booking Assistant — Validation Contract

This document defines the exact request and answer schemas, allowed values, error codes, and routing rules for PawPals Pet Clinic's assistant.

## 1. Supported Clinic Questions
* **Product Stock (`stock_check`)**: Is a specific item currently in stock, low stock, or out of stock?
* **Product Price (`price_check`)**: What is the current unit price of a specific item?
* **Grooming Slot (`slot_check`)**: Is a grooming appointment available for a given date, service type, or pet size?

## 2. Lookup Request Contract

### Required Fields
| Field | Type | Allowed Values / Format |
| :--- | :--- | :--- |
| `request_id` | string | Non-empty unique ID (e.g., `REQ-001`) |
| `channel` | string | `phone`, `chat`, `web` |
| `intent` | string | `stock_check`, `price_check`, `slot_check` |
| `query` | string | Non-empty customer question |
| `timestamp` | string | ISO 8601 UTC timestamp |

### Optional Fields
| Field | Type | Allowed Values / Format |
| :--- | :--- | :--- |
| `sku` | string | Format `PP-XXXX` (e.g., `PP-1001`) |
| `preferred_date` | string | `YYYY-MM-DD` |
| `pet_size` | string | `small`, `medium`, `large` |

### Request Error Cases
| Error Code | Trigger Condition | Expected Handling |
| :--- | :--- | :--- |
| `MISSING_REQUIRED_FIELD` | Any required field is absent or `null` | Reject with `status: "error"` |
| `EMPTY_QUERY` | `query` is blank or whitespace only | Reject with `status: "error"` |
| `INVALID_INTENT` | `intent` not in allowed enum | Route to `needs_review` |
| `INVALID_DATE_FORMAT` | `preferred_date` is not `YYYY-MM-DD` | Reject with `status: "error"` |

## 3. Assistant Answer Contract

### Required Fields
| Field | Type | Allowed Values / Format |
| :--- | :--- | :--- |
| `request_id` | string | Echoes the incoming `request_id` |
| `status` | string | `answered`, `out_of_stock`, `needs_review`, `error` |
| `confidence` | number | Float between `0.0` and `1.0` |
| `message` | string | Clear, grounded response for staff/customer |
| `requires_human_review` | boolean | `true` or `false` |
| `source_record_id` | string \| null | Matching `sku` or `slot_id`, or `null` if not found |
| `error_code` | string \| null | Error code from tables above, or `null` |
| `timestamp` | string | ISO 8601 UTC timestamp |

### Mandatory Human-Review Routing Rule
Any of the following **must** set `status: "needs_review"` and `requires_human_review: true`:
1. Item SKU or grooming slot is **not found** (`UNKNOWN_ITEM`).
2. Matched catalog or slot record fails validation (e.g., negative `stock_qty`, negative `price_usd`, invalid `category`, bad date format, missing `service_type`).
3. Assistant `confidence` is below `0.80`.

### Deliberately Bad Sample Records (for Testing)
* `catalog.json`:
  * `PP-1033` — negative `stock_qty` (`-3`)
  * `PP-1034` — negative `price_usd` (`-5.00`)
  * `PP-1035` — invalid `category` (`"electronics"`)
* `grooming_slots.json`:
  * `SLOT-2024` — invalid `date` format (`"15-12-2026"`)
  * `SLOT-2025` — missing required `service_type` field

## 4. Concrete JSON Examples

### Valid Stock Answer
```json
{
  "request_id": "REQ-001",
  "status": "answered",
  "confidence": 0.98,
  "message": "Royal Canin Adult Dog Food 2kg (PP-1001) is in stock with 14 units available at \$24.50.",
  "requires_human_review": false,
  "source_record_id": "PP-1001",
  "error_code": null,
  "timestamp": "2026-12-15T09:00:05+00:00"
}