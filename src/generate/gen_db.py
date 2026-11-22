import sqlite3
import random
from pathlib import Path
from datetime import datetime, timedelta
from faker import Faker

# Reproducible data
random.seed(42)
Faker.seed(42)
fake = Faker("en_US")

# Database location
ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "raw"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "source_db.sqlite"

# Saudi cities and regions
cities = {
    "Al Baha": "Al Baha",
    "Jeddah": "Makkah",
    "Riyadh": "Riyadh",
    "Abha": "Asir",
    "Dammam": "Eastern Province",
    "Makkah": "Makkah",
    "Tabuk": "Tabuk",
    "Jazan": "Jazan"
}

# Connect to SQLite
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()
cursor.execute("PRAGMA foreign_keys = ON")

# Remove old tables if they exist
cursor.executescript("""
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS organizers;
DROP TABLE IF EXISTS customers;
""")

# Create tables
cursor.executescript("""
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    full_name TEXT,
    email TEXT,
    phone TEXT,
    city TEXT,
    region TEXT,
    signup_date TEXT
);

CREATE TABLE organizers (
    organizer_id TEXT PRIMARY KEY,
    name TEXT,
    city TEXT
);

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT,
    order_ts TEXT,
    status TEXT,
    total_amount REAL,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);

CREATE TABLE order_items (
    order_id TEXT,
    ticket_id TEXT PRIMARY KEY,
    event_id TEXT,
    seat_class TEXT,
    price REAL,
    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
);

CREATE TABLE payments (
    payment_id TEXT PRIMARY KEY,
    order_id TEXT,
    method TEXT,
    installments INTEGER,
    amount REAL,
    card_number TEXT,
    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
);
""")

# 1. Generate customers
customers = []

for i in range(1, 5001):
    customer_id = f"C{i:04d}"
    city = random.choice(list(cities.keys()))

    # Planned mistake: missing emails
    email = "" if i % 100 == 0 else fake.email()

    phone = "05" + str(random.randint(10000000, 99999999))

    signup_date = (
        datetime(2024, 1, 1) +
        timedelta(days=random.randint(0, 700))
    ).strftime("%Y-%m-%d")

    customers.append((
        customer_id,
        fake.name(),
        email,
        phone,
        city,
        cities[city],
        signup_date
    ))

cursor.executemany("""
INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)
""", customers)

# 2. Generate organizers
organizers = []

for i in range(1, 16):
    organizer_id = f"O{i:02d}"
    city = random.choice(list(cities.keys()))

    organizers.append((
        organizer_id,
        fake.company(),
        city
    ))

cursor.executemany("""
INSERT INTO organizers VALUES (?, ?, ?)
""", organizers)

# 3. Generate orders, order items and payments
orders = []
order_items = []
payments = []

prices = [75, 100, 150, 200, 250, 300, 450, 500]
seat_classes = ["Regular", "VIP", "Premium"]
methods = ["Credit Card", "Apple Pay", "Mada"]
statuses = ["paid", "pending", "cancelled"]

for i in range(1, 5001):

    order_id = f"ORD{i:05d}"

    # Planned mistake: repeated orders
    if i > 1 and i % 100 == 0:
        previous = orders[-1]

        customer_id = previous[1]
        order_ts = previous[2]
        status = previous[3]
        total_amount = previous[4]

        orders.append((
            order_id,
            customer_id,
            order_ts,
            status,
            total_amount
        ))

        previous_items = [
            item for item in order_items
            if item[0] == previous[0]
        ]

        for j, item in enumerate(previous_items, 1):
            order_items.append((
                order_id,
                f"T{i:05d}{j:02d}",
                item[2],
                item[3],
                item[4]
            ))

        payments.append((
            f"PAY{i:05d}",
            order_id,
            random.choice(methods),
            random.choice([1, 2, 3]),
            total_amount,
            f"{random.randint(1000000000000000, 9999999999999999)}"
        ))

        continue

    customer_id = f"C{random.randint(1, 5000):04d}"

    order_ts = (
        datetime(2025, 1, 1) +
        timedelta(seconds=random.randint(0, 50000000))
    ).strftime("%Y-%m-%d %H:%M:%S")

    status = random.choice(statuses)

    number_of_items = random.randint(1, 3)
    current_items = []

    for j in range(1, number_of_items + 1):

        ticket_id = f"T{i:05d}{j:02d}"
        event_id = f"E{random.randint(1, 80):03d}"
        seat_class = random.choice(seat_classes)
        price = random.choice(prices)

        # Planned mistake: negative prices
        if i % 250 == 0 and j == 1:
            price = -price

        item = (
            order_id,
            ticket_id,
            event_id,
            seat_class,
            float(price)
        )

        current_items.append(item)
        order_items.append(item)

    total_amount = sum(item[4] for item in current_items)

    orders.append((
        order_id,
        customer_id,
        order_ts,
        status,
        total_amount
    ))

    payments.append((
        f"PAY{i:05d}",
        order_id,
        random.choice(methods),
        random.choice([1, 2, 3]),
        total_amount,
        f"{random.randint(1000000000000000, 9999999999999999)}"
    ))

# Insert generated data
cursor.executemany("""
INSERT INTO orders VALUES (?, ?, ?, ?, ?)
""", orders)

cursor.executemany("""
INSERT INTO order_items VALUES (?, ?, ?, ?, ?)
""", order_items)

cursor.executemany("""
INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)
""", payments)

# Save changes
conn.commit()

# Print table counts
print("Database created successfully!")

for table in [
    "customers",
    "organizers",
    "orders",
    "order_items",
    "payments"
]:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"{table}: {count} rows")

conn.close()

print(f"\nDatabase saved at: {DB_PATH}")