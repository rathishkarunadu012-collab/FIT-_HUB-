import sqlite3

conn = sqlite3.connect("database.db")

conn.execute("""

INSERT INTO workout_progress(

user_id,
age,
gender,
weight,
height,
max_bpm,
avg_bpm,
rest_bpm,
duration,
calories,
workout_type,
fat,
water,
frequency,
level,
bmi

)

VALUES(

1,
22,
'Male',
75,
1.75,
180,
145,
70,
1.5,
520,
'Strength',
18,
3,
5,
2,
24.5

)

""")

conn.commit()
conn.close()

print("Workout data added successfully")