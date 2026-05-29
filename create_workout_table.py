import sqlite3

print("Starting table creation...")

conn = sqlite3.connect("database.db")

cursor = conn.cursor()

cursor.execute("""

CREATE TABLE IF NOT EXISTS workout_progress(

id INTEGER PRIMARY KEY AUTOINCREMENT,

user_id INTEGER,

age INTEGER,

gender TEXT,

weight REAL,

height REAL,

max_bpm INTEGER,

avg_bpm INTEGER,

rest_bpm INTEGER,

duration REAL,

calories INTEGER,

workout_type TEXT,

fat REAL,

water REAL,

frequency INTEGER,

level INTEGER,

bmi REAL

)

""")

conn.commit()

conn.close()

print("Workout table created successfully")