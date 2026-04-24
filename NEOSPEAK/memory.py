"""
Persistent storage for NEOSPEAK transcriptions and learnings.
Uses SQLite — consistent with the NEO per-module memory architecture.
"""

import sqlite3
import datetime
from pathlib import Path
from typing import List, Tuple, Optional

DB_PATH = Path(__file__).parent / "neospeak_memory.db"


class TranscriptionMemory:
    def __init__(self, db_path: Path = DB_PATH):
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._init_schema()

    def _init_schema(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS transcriptions (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT    NOT NULL,
                session   TEXT    NOT NULL,
                text      TEXT    NOT NULL
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS learnings (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT    NOT NULL,
                session   TEXT    NOT NULL,
                text      TEXT    NOT NULL,
                note      TEXT
            )
        """)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_session ON transcriptions(session)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_learn_session ON learnings(session)")
        self.conn.commit()

    def save(self, text: str, session: str) -> int:
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        cur = self.conn.execute(
            "INSERT INTO transcriptions (timestamp, session, text) VALUES (?, ?, ?)",
            (ts, session, text),
        )
        self.conn.commit()
        return cur.lastrowid

    def save_learning(self, text: str, session: str, note: Optional[str] = None) -> int:
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        cur = self.conn.execute(
            "INSERT INTO learnings (timestamp, session, text, note) VALUES (?, ?, ?, ?)",
            (ts, session, text, note),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_learnings(self, session: Optional[str] = None) -> List[Tuple]:
        if session:
            cur = self.conn.execute(
                "SELECT timestamp, text, note FROM learnings WHERE session = ? ORDER BY id",
                (session,),
            )
        else:
            cur = self.conn.execute(
                "SELECT timestamp, text, note FROM learnings ORDER BY id"
            )
        return cur.fetchall()

    def get_session(self, session: str) -> List[Tuple[str, str]]:
        cur = self.conn.execute(
            "SELECT timestamp, text FROM transcriptions WHERE session = ? ORDER BY id",
            (session,),
        )
        return cur.fetchall()

    def export_session(self, session: str, output_path: Path):
        rows = self.get_session(session)
        with open(output_path, "w", encoding="utf-8") as f:
            for ts, text in rows:
                f.write(f"[{ts}] {text}\n")
        return len(rows)

    def list_sessions(self) -> List[str]:
        cur = self.conn.execute(
            "SELECT DISTINCT session FROM transcriptions ORDER BY session"
        )
        return [r[0] for r in cur.fetchall()]

    def close(self):
        self.conn.close()
