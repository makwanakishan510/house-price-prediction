import sqlite3
from pathlib import Path

db_path = Path(r"backend/house_price_dev.db")
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Get all tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
tables = [row[0] for row in cur.fetchall()]
print(f"Total tables: {len(tables)}")
print(f"Tables: {tables}")

expected_9 = [
    'ADMIN',
    'CATEGORY',
    'CUSTOMER',
    'ML_MODEL',
    'PAYMENT',
    'PREDICTION',
    'PROPERTY',
    'REVIEW',
    'SHORTLIST'
]

assert set(tables) == set(expected_9), f"Tables do not match expected 9: {tables}"
assert 'USER' not in tables
assert 'ENQUIRY' not in tables

print("\n--- TABLE ROW COUNTS ---")
for t in tables:
    cur.execute(f"SELECT COUNT(*) FROM `{t}`;")
    count = cur.fetchone()[0]
    print(f"  {t}: {count} records")

print("\n--- CUSTOMER SAMPLE ---")
cur.execute("SELECT Customer_ID, Name, Email, Role, Status FROM `CUSTOMER` LIMIT 3;")
for row in cur.fetchall():
    print(" ", row)

print("\n--- FOREIGN KEYS IN PROPERTY ---")
cur.execute("PRAGMA foreign_key_list(PROPERTY);")
for row in cur.fetchall():
    print(" ", row)

print("\n--- FOREIGN KEYS IN PREDICTION ---")
cur.execute("PRAGMA foreign_key_list(PREDICTION);")
for row in cur.fetchall():
    print(" ", row)

print("\n--- FOREIGN KEYS IN PAYMENT ---")
cur.execute("PRAGMA foreign_key_list(PAYMENT);")
for row in cur.fetchall():
    print(" ", row)

conn.close()
print("\n[SUCCESS] Final SQLite database schema and foreign key verification complete!")
