import sqlite3, pathlib

BASE = pathlib.Path(__file__).parent
DB = BASE / "biaschecker.db"
SCHEMA = BASE / "schema.sql"

conn = sqlite3.connect(DB)
with open(SCHEMA, "r", encoding="utf-8") as f:
    conn.executescript(f.read())
conn.commit()
conn.close()
print(f"DB criado em: {DB}")
