from datetime import datetime, timedelta
from typing import Optional, Union, List
import json
from .sqlite_base import SQLiteDB

DEFAULT_PRO_DAYS = 30

class GroupsDB:
    def __init__(self, db: SQLiteDB):
        self.db = db

    async def _ensure_table(self):
        conn = await self.db.connect()
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS groups (
                chat_id TEXT PRIMARY KEY,
                title TEXT,
                served INTEGER DEFAULT 0,
                pro_until TEXT,
                other JSON
            )
            """
        )
        await conn.commit()

    @staticmethod
    def _to_str_id(chat_id: Union[int, str]) -> str:
        return str(chat_id)

    async def add_served_group(self, chat_id: Union[int, str], title: Optional[str] = None) -> bool:
        await self._ensure_table()
        conn = await self.db.connect()
        await conn.execute(
            "INSERT OR REPLACE INTO groups (chat_id, title, served) VALUES (?, ?, ?)",
            (str(chat_id), title or "", 1),
        )
        await conn.commit()
        return True

    async def remove_served_group(self, chat_id: Union[int, str]) -> bool:
        await self._ensure_table()
        conn = await self.db.connect()
        await conn.execute("UPDATE groups SET served = 0 WHERE chat_id = ?", (str(chat_id),))
        await conn.commit()
        return True

    async def get_list_served_groups(self) -> List[str]:
        await self._ensure_table()
        conn = await self.db.connect()
        cur = await conn.execute("SELECT chat_id FROM groups WHERE served = 1")
        rows = await cur.fetchall()
        await cur.close()
        return [str(r[0]) for r in rows]
