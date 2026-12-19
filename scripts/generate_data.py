import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 42
random.seed(SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Fixed base timestamp in the past (avoids future-dated sample records)
BASE_TIME = datetime(2026, 12, 15, 9, 0, 0, tzinfo=timezone.utc)


def generate_catalog() -> list[dict]:
    products = [
        ("Royal Canin Adult Dog Food 2kg", "food", 24.50, 14),
        ("Royal Canin Kitten Food 2kg", "food", 26.00, 11),
        ("Purina Pro Plan Salmon Cat Food 1.5kg", "food", 21.75, 0),
        ("Pedigree Chicken Puppy Food 3kg", "food", 15.20, 18),
        ("Whiskas Ocean Fish Pouches (12-pack)", "food", 12.90, 22),
        ("Hill's Science Diet Sensitive Stomach 2kg", "food", 32.00, 3),
        ("Frontline Plus Flea & Tick (Dogs, M)", "medication", 38.50, 9),
        ("Frontline Plus Flea & Tick (Cats)", "medication", 34.00, 0),
        ("Drontal Allwormer Tablets (4-pack)", "medication", 19.95, 16),
        ("Ear Clear Antiseptic Drops 50ml", "medication", 11.40, 7),
        ("Chlorhexidine Wound Spray 100ml", "medication", 14.25, 4),
        ("Eye Wash Gentle Saline 120ml", "medication", 9.80, 12),
        ("Omega-3 Fish Oil Chews (60 count)", "supplement", 22.50, 15),
        ("Glucosamine Joint Support Chews", "supplement", 29.00, 0),
        ("Probiotic Digestive Powder 150g", "supplement", 24.00, 6),
        ("Calming L-Theanine Treats (30 count)", "supplement", 18.75, 2),
        ("Multivitamin Daily Soft Chews", "supplement", 20.50, 10),
        ("Oatmeal Soothing Dog Shampoo 500ml", "grooming_supply", 13.50, 19),
        ("Hypoallergenic Cat Shampoo 250ml", "grooming_supply", 12.00, 8),
        ("Slicker Deshedding Brush (Medium)", "grooming_supply", 16.40, 5),
        ("Stainless Steel Nail Clippers", "grooming_supply", 14.80, 0),
        ("Dental Finger Wipes (50-pack)", "grooming_supply", 8.90, 25),
        ("Waterless Foam Shampoo 200ml", "grooming_supply", 11.20, 13),
        ("Reflective Nylon Dog Collar (M)", "accessory", 10.50, 17),
        ("Adjustable No-Pull Harness (L)", "accessory", 27.90, 4),
        ("Retractable Dog Leash 5m", "accessory", 18.00, 11),
        ("Ceramic Slow-Feeder Bowl", "accessory", 15.60, 7),
        ("Breathable Soft Travel Carrier", "accessory", 42.00, 0),
        ("Plush Squeaky Duck Toy", "toy", 7.50, 20),
        ("Rubber Chew Bone (Large)", "toy", 9.95, 14),
        ("Feather Teaser Wand (Cat)", "toy", 6.25, 28),
        ("Interactive Treat Puzzle Mat", "toy", 17.80, 3),
    ]

    catalog = []
    for idx, (name, category, price, qty) in enumerate(products, start=1):
        if qty == 0:
            status = "out_of_stock"
        elif qty <= 5:
            status = "low_stock"
        else:
            status = "in_stock"

        catalog.append(
            {
                "sku": f"PP-{1000 + idx}",
                "name": name,
                "category": category,
                "price_usd": round(price, 2),
                "stock_qty": qty,
                "status": status,
                "updated_at": (BASE_TIME - timedelta(hours=idx)).isoformat(),
            }
        )

    # 3 deliberately bad records (for Task 2 validation & review-queue testing)
    bad_records = [
        {
            "sku": "PP-1033",
            "name": "Corrupted Stock Record Item",
            "category": "food",
            "price_usd": 14.99,
            "stock_qty": -3,  # Invalid: negative stock
            "status": "in_stock",
            "updated_at": BASE_TIME.isoformat(),
        },
        {
            "sku": "PP-1034",
            "name": "Missing Price & Negative Cost Item",
            "category": "accessory",
            "price_usd": -5.00,  # Invalid: negative price
            "stock_qty": 4,
            "status": "low_stock",
            "updated_at": BASE_TIME.isoformat(),
        },
        {
            "sku": "PP-1035",
            "name": "Invalid Category Item",
            "category": "electronics",  # Invalid: not in allowed enum
            "price_usd": 19.00,
            "stock_qty": 8,
            "status": "in_stock",
            "updated_at": BASE_TIME.isoformat(),
        },
    ]
    catalog.extend(bad_records)
    return catalog


def generate_grooming_slots() -> list[dict]:
    services = ["bath_and_brush", "full_groom", "nail_trim", "ear_cleaning"]
    pet_sizes = ["small", "medium", "large"]
    groomers = ["Maya", "Daniel", "Priya"]
    statuses = ["available", "booked", "available", "available", "cancelled"]
    times = ["09:00", "10:30", "12:00", "14:00", "15:30"]

    slots = []
    start_date = BASE_TIME.date()
    slot_num = 1

    for day_offset in range(5):
        current_date = start_date + timedelta(days=day_offset)
        for time_str in times:
            if slot_num > 23:
                break
            slots.append(
                {
                    "slot_id": f"SLOT-{2000 + slot_num}",
                    "date": current_date.isoformat(),
                    "time": time_str,
                    "service_type": random.choice(services),
                    "pet_size": random.choice(pet_sizes),
                    "groomer": random.choice(groomers),
                    "status": random.choice(statuses),
                    "price_usd": round(random.choice([15.0, 25.0, 35.0, 45.0, 55.0]), 2),
                }
            )
            slot_num += 1

    # 2 deliberately bad records
    bad_slots = [
        {
            "slot_id": "SLOT-2024",
            "date": "15-12-2026",  # Invalid: expected YYYY-MM-DD
            "time": "16:00",
            "service_type": "full_groom",
            "pet_size": "medium",
            "groomer": "Maya",
            "status": "available",
            "price_usd": 45.00,
        },
        {
            "slot_id": "SLOT-2025",
            "date": start_date.isoformat(),
            "time": "11:00",
            # Invalid: missing required field "service_type"
            "pet_size": "small",
            "groomer": "Daniel",
            "status": "available",
            "price_usd": 25.00,
        },
    ]
    slots.extend(bad_slots)
    return slots


def generate_test_requests() -> list[dict]:
    ts = BASE_TIME.isoformat()
    return [
        {
            "request_id": "REQ-001",
            "channel": "chat",
            "intent": "stock_check",
            "sku": "PP-1001",
            "query": "Do you have Royal Canin Adult Dog Food 2kg in stock?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-002",
            "channel": "phone",
            "intent": "price_check",
            "sku": "PP-1009",
            "query": "How much is Drontal Allwormer 4-pack?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-003",
            "channel": "chat",
            "intent": "stock_check",
            "sku": "PP-1003",
            "query": "Is Purina Pro Plan Salmon Cat Food available today?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-004",
            "channel": "web",
            "intent": "slot_check",
            "preferred_date": BASE_TIME.date().isoformat(),
            "pet_size": "medium",
            "query": "Any full groom slots for a medium dog on December 15?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-005",
            "channel": "chat",
            "intent": "stock_check",
            "sku": "PP-9999",
            "query": "Do you carry Xyz Miracle Pet Serum?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-006",
            "channel": "phone",
            "intent": "stock_check",
            "sku": "PP-1033",
            "query": "Check stock for PP-1033 please.",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-007",
            "channel": "chat",
            "intent": "price_check",
            "sku": "PP-1034",
            "query": "What is the price of PP-1034?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-008",
            "channel": "web",
            "intent": "slot_check",
            "preferred_date": "15/12/2026",  # Malformed date format
            "pet_size": "small",
            "query": "Need a nail trim for a small dog on 15/12/2026.",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-009",
            "channel": "chat",
            "intent": "unknown_intent",  # Invalid intent
            "query": "Can I speak to the vet about surgery?",
            "timestamp": ts,
        },
        {
            "request_id": "REQ-010",
            "channel": "chat",
            # Missing required "intent" and "query"
            "sku": "PP-1001",
            "timestamp": ts,
        },
    ]


def write_json(filename: str, payload: list[dict]) -> None:
    path = DATA_DIR / filename
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Generated {path} ({len(payload)} records)")


def main() -> None:
    write_json("catalog.json", generate_catalog())
    write_json("grooming_slots.json", generate_grooming_slots())
    write_json("test_requests.json", generate_test_requests())


if __name__ == "__main__":
    main()