import sqlite3, pathlib
DB = pathlib.Path(__file__).parent / "biaschecker.db"
conn = sqlite3.connect(DB); cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tabelas:", [r[0] for r in cur.fetchall()])
cur.execute("SELECT COUNT(*) FROM analysis")
print("Registros em analysis:", cur.fetchone()[0])
conn.close()
