import sqlite3
import json
from contextlib import contextmanager

class BaselineDB:
    def __init__(self, db_path: str = "baselines.sqlite"):
        self.db_path = db_path
        self._initialize_schema()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def _initialize_schema(self):
        """Creates the baseline table for storing successful DOM node states."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dom_baselines (
                    locator_id TEXT PRIMARY KEY,
                    url TEXT,
                    tag_name TEXT,
                    inner_text TEXT,
                    pos_x REAL,
                    pos_y REAL,
                    width REAL,
                    height REAL,
                    parent_depth INTEGER,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def save_baseline(self, locator_id: str, url: str, metadata: dict):
        """Upserts the structural metadata of a successfully found element."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO dom_baselines (
                    locator_id, url, tag_name, inner_text, pos_x, pos_y, width, height, parent_depth, last_seen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(locator_id) DO UPDATE SET
                    url=excluded.url,
                    tag_name=excluded.tag_name,
                    inner_text=excluded.inner_text,
                    pos_x=excluded.pos_x,
                    pos_y=excluded.pos_y,
                    width=excluded.width,
                    height=excluded.height,
                    parent_depth=excluded.parent_depth,
                    last_seen=CURRENT_TIMESTAMP
            """, (
                locator_id, url, metadata['tag'], metadata['text'], 
                metadata['x'], metadata['y'], metadata['width'], 
                metadata['height'], metadata['depth']
            ))
            conn.commit()
            
    def get_baseline(self, locator_id: str) -> dict:
        """Retrieves the last known state of an element for the heuristic engine."""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM dom_baselines WHERE locator_id = ?", (locator_id,))
            row = cursor.fetchone()
            return dict(row) if row else None