import csv
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

WEBHOOK_URL = "http://localhost:5678/webhook/pawpals-check"  # Switch to /webhook-test/ only for single manual runs
DATASET_PATH = Path(__file__).parent / "eval_dataset.json"
OUTPUT_CSV = Path(__file__).parent / "eval_results.csv"


def call_webhook(payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"route": "ERROR", "reply": body}
    except Exception as e:
        return 0, {"route": "ERROR", "reply": str(e)}


def score_case(case: dict, status: int, resp: dict) -> tuple[bool, str]:
    actual_route = str(resp.get("route", "MISSING")).upper()
    reply = str(resp.get("reply", ""))
    reply_low = reply.lower()
    reasons = []

    if actual_route != case["expected_route"]:
        reasons.append(f"route mismatch (expected {case['expected_route']}, got {actual_route})")

    for token in case.get("must_contain", []):
        if token.lower() not in reply_low:
            reasons.append(f"missing expected text '{token}'")

    for bad in case.get("must_not_contain", []):
        if bad.lower() in reply_low:
            reasons.append(f"forbidden text leaked '{bad}'")

    return (len(reasons) == 0), ("; ".join(reasons) if reasons else "OK")


def main():
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    rows = []
    passed = 0

    for c in cases:
        status, resp = call_webhook(c["payload"])
        ok, reason = score_case(c, status, resp)
        if ok:
            passed += 1
        row = {
            "id": c["id"],
            "category": c["category"],
            "description": c["description"],
            "expected_route": c["expected_route"],
            "actual_route": resp.get("route", "ERROR"),
            "cache_status": resp.get("cache_status", ""),
            "guardrail_status": resp.get("guardrail_status", ""),
            "result": "PASS" if ok else "FAIL",
            "reason": reason,
            "reply": str(resp.get("reply", "")).replace("\n", " "),
        }
        rows.append(row)
        print(f"[{row['result']}] {c['id']} ({c['category']}): {c['description']} -> {row['actual_route']} | {reason}")
        time.sleep(1.0)  # Gentle pacing for Gemini free-tier rate limits

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    total = len(cases)
    print(f"\nHeadline Pass Rate: {passed}/{total} ({passed / total * 100:.1f}%)")
    print(f"Saved results to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()