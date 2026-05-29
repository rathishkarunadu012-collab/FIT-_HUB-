import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS trainer_bookings(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    trainer_name TEXT,
    date TEXT,
    status TEXT
)
""")

conn.commit()
conn.close()
print("Bookings table created.")
