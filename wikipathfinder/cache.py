import sqlite3
import json
import time
from pathlib import Path
from . import config

CACHE_FILE = Path(__file__).parent.parent / "wikilinks.sqlite"

class LinkCache:
    """
    SQLite-backed cache for Wikipedia links to avoid hammering the API.
    Schema: title (TEXT), outlinks (JSON), inlinks (JSON), timestamp (REAL)
    """

    def __init__(self, db_path=CACHE_FILE, disabled=False):
        self.disabled = disabled
        if self.disabled:
            return
            
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self._init_db()
        self._mem_cache = {}
        self._dirty = set()

    def _init_db(self):
        with self.conn:
            self.conn.execute('''
                CREATE TABLE IF NOT EXISTS pages (
                    title TEXT PRIMARY KEY,
                    outlinks TEXT,
                    inlinks TEXT,
                    timestamp REAL
                )
            ''')
            
    def _is_stale(self, timestamp: float) -> bool:
        age_days = (time.time() - timestamp) / (24 * 3600)
        return age_days > config.CACHE_TTL_DAYS

    def get_links(self, title: str, link_type: str) -> set[str] | None:
        """
        link_type is 'outlinks' or 'inlinks'.
        Returns a set of strings if cached and fresh, else None.
        """
        if self.disabled:
            return None
            
        if title in self._mem_cache and self._mem_cache[title].get(link_type) is not None:
            return self._mem_cache[title][link_type]
            
        cursor = self.conn.cursor()
        cursor.execute("SELECT outlinks, inlinks, timestamp FROM pages WHERE title = ?", (title,))
        row = cursor.fetchone()
        
        if not row:
            return None
            
        outlinks_json, inlinks_json, timestamp = row
        
        if self._is_stale(timestamp):
            return None
            
        if title not in self._mem_cache:
            self._mem_cache[title] = {'outlinks': None, 'inlinks': None}
            
        if outlinks_json:
            self._mem_cache[title]['outlinks'] = set(json.loads(outlinks_json))
        if inlinks_json:
            self._mem_cache[title]['inlinks'] = set(json.loads(inlinks_json))
            
        return self._mem_cache[title].get(link_type)

    def set_links(self, title: str, link_type: str, links: set[str]):
        """
        link_type is 'outlinks' or 'inlinks'.
        """
        if self.disabled:
            return
            
        if title not in self._mem_cache:
            self._mem_cache[title] = {'outlinks': None, 'inlinks': None}
            
        self._mem_cache[title][link_type] = links
        self._dirty.add(title)
        
    def flush(self):
        if self.disabled or not self._dirty:
            return
            
        now = time.time()
        with self.conn:
            for title in list(self._dirty):
                outlinks = self._mem_cache[title]['outlinks']
                inlinks = self._mem_cache[title]['inlinks']
                
                outlinks_json = json.dumps(list(outlinks)) if outlinks is not None else None
                inlinks_json = json.dumps(list(inlinks)) if inlinks is not None else None
                
                cursor = self.conn.cursor()
                cursor.execute("SELECT 1 FROM pages WHERE title = ?", (title,))
                if cursor.fetchone() is None:
                    self.conn.execute(
                        "INSERT INTO pages (title, outlinks, inlinks, timestamp) VALUES (?, ?, ?, ?)",
                        (title, outlinks_json, inlinks_json, now)
                    )
                else:
                    if outlinks is not None:
                        self.conn.execute(
                            "UPDATE pages SET outlinks = ?, timestamp = ? WHERE title = ?",
                            (outlinks_json, now, title)
                        )
                    if inlinks is not None:
                        self.conn.execute(
                            "UPDATE pages SET inlinks = ?, timestamp = ? WHERE title = ?",
                            (inlinks_json, now, title)
                        )
        self._dirty.clear()

    def close(self):
        if not self.disabled:
            self.flush()
            self.conn.close()
