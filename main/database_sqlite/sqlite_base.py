import aiosqlite
import json
from typing import Optional

class SQLiteDB:
    def __init__(self, path: str):
        self.path = path

    async def connect(self):
        conn = await aiosqlite.connect(self.path)
        await conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    async def close(self, conn):
        await conn.close()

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
