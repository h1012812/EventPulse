
import sqlite3
from pathlib import Path


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

SQL_FILE = PROJECT_ROOT / "src" / "warehouse" / "create_tables.sql"

DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"


# Create database folder
DB_FILE.parent.mkdir(parents=True, exist_ok=True)


# Connect to database
conn = sqlite3.connect(DB_FILE)

cursor = conn.cursor()


# Read SQL file
with open(SQL_FILE, "r", encoding="utf-8") as file:
    sql_script = file.read()


# Execute SQL commands
cursor.executescript(sql_script)


# Check created tables
cursor.execute("""
SELECT name
FROM sqlite_master
WHERE type = 'table'
ORDER BY name
""")

tables = cursor.fetchall()


print("Data Warehouse created successfully!")

print("\nTables:")

for table in tables:
    print(table[0])

print(f"\nTotal tables: {len(tables)}")


conn.commit()
conn.close()
