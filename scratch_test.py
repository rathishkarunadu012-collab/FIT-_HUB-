import sqlite3
import os

BASE_DIR=os.path.dirname(os.path.abspath(__file__))
DB_PATH=os.path.join(BASE_DIR,"database.db")

def db():
    conn=sqlite3.connect(DB_PATH)
    conn.row_factory=sqlite3.Row
    return conn

conn = db()

try:
    session_user = 1 # Assuming a user ID
    
    data = conn.execute("SELECT * FROM workout_progress WHERE user_id=?", (session_user,)).fetchone()
    if data is None:
        print("Inserting workout progress...")
        conn.execute("""
        INSERT INTO workout_progress(
        user_id,age,gender,weight,height,
        max_bpm,avg_bpm,rest_bpm,
        duration,calories,workout_type,
        fat,water,frequency,level,bmi
        )
        VALUES(
        ?,22,'Male',70,1.7,
        170,140,65,
        1,400,'Cardio',
        20,2.5,4,1,24
        """, (session_user,))
        conn.commit()
        data = conn.execute("SELECT * FROM workout_progress WHERE user_id=?", (session_user,)).fetchone()

except Exception as e:
    import traceback
    traceback.print_exc()

finally:
    conn.close()
