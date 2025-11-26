import aiosqlite
import json
from typing import Optional

class SQLiteDB:
    def __init__(self, path: str):
        self.path = path
        self._conn = None

    async def connect(self):
        if self._conn is None:
            self._conn = await aiosqlite.connect(self.path)
            await self._conn.execute("PRAGMA foreign_keys = ON;")
            await self._conn.commit()
        return self._conn

    async def close(self):
        if self._conn:
            await self._conn.close()
            self._conn = None

    @staticmethod
    def _json_load(s: Optional[str], default):
        if s is None:
            return default
        try:
            return json.loads(s)
        except:
            return default

    @staticmethod
    def _json_dump(obj):
        return json.dumps(obj)
