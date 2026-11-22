
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "raw" / "source_db.sqlite"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()


# Check empty emails
cursor.execute("""
SELECT COUNT(*) FROM customers
WHERE email = ''
""")

print("Empty emails:", cursor.fetchone()[0])


# Check negative prices
cursor.execute("""
SELECT COUNT(*) FROM order_items
WHERE price < 0
""")

print("Negative prices:", cursor.fetchone()[0])


# Check repeated order details
cursor.execute("""
SELECT COUNT(*) FROM (
    SELECT customer_id, order_ts, status, total_amount
    FROM orders
    GROUP BY customer_id, order_ts, status, total_amount
    HAVING COUNT(*) > 1
)
""")

print("Repeated order groups:", cursor.fetchone()[0])


conn.close()
