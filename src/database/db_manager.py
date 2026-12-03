import sqlite3
from pathlib import Path
from datetime import datetime

class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.execute("""CREATE TABLE IF NOT EXISTS history(
                id INTEGER PRIMARY KEY AUTOINCREMENT, gesture TEXT, confidence REAL,
                action TEXT, module TEXT, created_at TEXT)""")
            con.execute("""CREATE TABLE IF NOT EXISTS devices(
                name TEXT PRIMARY KEY, state TEXT NOT NULL)""")
            for name in ["Light", "Fan", "Television", "Air Conditioner"]:
                con.execute("INSERT OR IGNORE INTO devices(name,state) VALUES(?,?)", (name, "OFF"))

    def connect(self):
        return sqlite3.connect(self.path)

    def add(self, gesture, confidence, action, module):
        with self.connect() as con:
            con.execute("INSERT INTO history(gesture,confidence,action,module,created_at) VALUES(?,?,?,?,?)",
                        (gesture, confidence, action, module, datetime.now().isoformat(timespec="seconds")))

    def recent(self, limit=100):
        with self.connect() as con:
            rows = con.execute("SELECT gesture,confidence,action,module,created_at FROM history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"gesture":r[0],"confidence":r[1],"action":r[2],"module":r[3],"time":r[4]} for r in rows]

    def devices(self):
        with self.connect() as con:
            rows = con.execute("SELECT name,state FROM devices").fetchall()
        return [{"name":r[0],"state":r[1]} for r in rows]

    def set_device(self, name, state):
        with self.connect() as con:
            con.execute("UPDATE devices SET state=? WHERE name=?", (state,name))
