import sqlite3

conn=sqlite3.connect("database.db")

cursor=conn.cursor()

cursor.execute("INSERT INTO trainers(name,phone,specialization,experience,salary) VALUES('John','9999999999','Strength','5 years',20000)")

cursor.execute("INSERT INTO payments(member_id,amount,date,method,status) VALUES(1,1000,'2026-03-10','cash','paid')")

conn.commit()

conn.close()

print("Test data added")