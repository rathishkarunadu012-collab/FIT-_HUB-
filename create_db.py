import sqlite3
import os

if os.path.exists("database.db"):
    os.remove("database.db")
    
conn = sqlite3.connect("database.db")

cursor = conn.cursor()

# USERS
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT,
email TEXT,
phone TEXT,
password TEXT,
role TEXT
)
""")

# MEMBERS
cursor.execute("""
CREATE TABLE IF NOT EXISTS members(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT,
phone TEXT,
plan TEXT,
amount INTEGER,
join_date TEXT,
expiry_date TEXT,
trainer TEXT,
payment_status TEXT
)
""")

# TRAINERS  ← THIS WAS MISSING
cursor.execute("""
CREATE TABLE IF NOT EXISTS trainers(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT,
phone TEXT,
specialization TEXT,
experience TEXT,
salary INTEGER
)
""")

# PAYMENTS
cursor.execute("""
CREATE TABLE IF NOT EXISTS payments(
id INTEGER PRIMARY KEY AUTOINCREMENT,
member_id INTEGER,
amount INTEGER,
date TEXT,
method TEXT,
status TEXT
)
""")

# ATTENDANCE
cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance(
id INTEGER PRIMARY KEY AUTOINCREMENT,
member_id INTEGER,
date TEXT,
status TEXT
)
""")

conn.commit()

conn.close()

print("Database Created Successfully")