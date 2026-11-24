import csv
from pathlib import Path
import random

# Set a fixed random seed (42) so everyone gets reproducible data across runs
SEED = 42
random.seed(SEED)

# Create output directory for raw CSV files if it does not exist yet
OUTPUT_DIR = Path("data/raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Create categories dataset 
categories_data = [
    {"category_id": "CAT01", "category_name": "Concerts"},
    {"category_id": "CAT02", "category_name": "Comedy"},
    {"category_id": "CAT03", "category_name": "Sports"},
    {"category_id": "CAT04", "category_name": "Theater"},
    {"category_id": "CAT05", "category_name": "Exhibitions"},
    {"category_id": "CAT06", "category_name": "Workshops"},
    {"category_id": "CAT07", "category_name": "Festivals"},
    {"category_id": "CAT08", "category_name": "Family"},
]

categories_path = OUTPUT_DIR / "categories.csv"
with categories_path.open(mode="w", newline="", encoding="utf-8") as categories_file:
    categories_writer = csv.DictWriter(
        categories_file, fieldnames=["category_id", "category_name"]
    )
    categories_writer.writeheader()
    categories_writer.writerows(categories_data)

# Prepare helper lists to generate 80 events (E001-E080) and organizers (O01-O15)
organizer_ids = [f"O{i:02d}" for i in range(1, 16)]
cities = ["Jeddah", "Riyadh", "Dammam", "Al Khobar", "Abha"]
event_titles = [
    "Pulse Night",
    "Laughs Live",
    "City Cup",
    "Stage Story",
    "Modern Art Expo",
    "Data & Tech Lab",
    "Winter Fest",
    "Family Fun Day",
]

events_rows = []

for idx in range(1, 81):
    event_id = f"E{idx:03d}"  # Generate IDs from E001 to E080
    category = random.choice(categories_data)
    organizer_id = random.choice(organizer_ids)

    # Inject planned mistake: lowercase "jeddah" on selected rows vs "Jeddah"
    city = random.choice(cities)
    if city == "Jeddah" and idx % 5 == 0:
        city = "jeddah"

    # Inject planned mistake: format some prices as strings like "150 SAR"
    base_price = random.choice([75, 120, 150, 200, 300, 450])
    if idx % 6 == 0:
        price = f"{base_price} SAR"
    else:
        price = base_price

    # event dates
    month = ((idx - 1) % 6) + 1
    day = ((idx - 1) % 28) + 1
    event_date = f"2026-{month:02d}-{day:02d}"

    events_rows.append(
        {
            "event_id": event_id,
            "event_name": f"{random.choice(event_titles)} #{idx}",
            "category_id": category["category_id"],
            "category_name": category["category_name"],
            "organizer_id": organizer_id,
            "city": city,
            "event_date": event_date,
            "price": price,
        }
    )

events_path = OUTPUT_DIR / "events.csv"
event_fieldnames = [
    "event_id",
    "event_name",
    "category_id",
    "category_name",
    "organizer_id",
    "city",
    "event_date",
    "price",
]
with events_path.open(mode="w", newline="", encoding="utf-8") as events_file:
    events_writer = csv.DictWriter(events_file, fieldnames=event_fieldnames)
    events_writer.writeheader()
    events_writer.writerows(events_rows)

print(f"Saved {len(categories_data)} categories to {categories_path}")
print(f"Saved {len(events_rows)} events to {events_path}")