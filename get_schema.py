import sqlite3
c = sqlite3.connect('database.db')
print(c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='products'").fetchone()[0])
c.close()
