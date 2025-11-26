from typing import List, Optional, Union
import json
from .sqlite_base import SQLiteDB

class BlockwordsDB:
    def __init__(self, db: SQLiteDB):
        self.db = db

    async def _ensure_table(self):
        conn = await self.db.connect()
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS blockwords (
                chat_id TEXT PRIMARY KEY,
                blockwords TEXT,
                user_whitelist TEXT
            )
            """
        )
        await conn.commit()

    async def get_chat(self, chat_id: Union[int, str]) -> Optional[dict]:
        await self._ensure_table()
        conn = await self.db.connect()
        cur = await conn.execute(
            "SELECT blockwords, user_whitelist FROM blockwords WHERE chat_id = ?",
            (str(chat_id),),
        )
        row = await cur.fetchone()
        await cur.close()

        if not row:
            return None

        return {
            "chat_id": str(chat_id),
            "blockwords": json.loads(row[0]) if row[0] else [],
            "user_whitelist": json.loads(row[1]) if row[1] else [],
        }

    async def add_blockword(self, chat_id: Union[int, str], word: str) -> bool:
        await self._ensure_table()
        data = await self.get_chat(chat_id) or {"blockwords": [], "user_whitelist": []}
        bw = data["blockwords"]
        w = word.lower()
        if w in bw:
            return False
        bw.append(w)
        conn = await self.db.connect()
        await conn.execute(
            "INSERT OR REPLACE INTO blockwords (chat_id, blockwords, user_whitelist) VALUES (?, ?, ?)",
            (str(chat_id), json.dumps(bw), json.dumps(data.get("user_whitelist", []))),
        )
        await conn.commit()
        return True

    async def remove_blockword(self, chat_id: Union[int, str], word: str) -> bool:
        await self._ensure_table()
        data = await self.get_chat(chat_id)
        if not data:
            return False
        bw = data.get("blockwords", [])
        w = word.lower()
        if w not in bw:
            return False
        bw.remove(w)
        conn = await self.db.connect()
        await conn.execute(
            "UPDATE blockwords SET blockwords = ? WHERE chat_id = ?",
            (json.dumps(bw), str(chat_id)),
        )
        await conn.commit()
        return True

    async def get_blockwords(self, chat_id: Union[int, str]) -> List[str]:
        data = await self.get_chat(chat_id)
        return data.get("blockwords", []) if data else []

    async def is_blocked(self, chat_id: Union[int, str], word: str) -> bool:
        blockwords = await self.get_blockwords(chat_id)
        return word.lower() in blockwords

    async def clear_blockwords(self, chat_id: Union[int, str]) -> bool:
        await self._ensure_table()
        conn = await self.db.connect()
        await conn.execute(
            "INSERT OR REPLACE INTO blockwords (chat_id, blockwords, user_whitelist) VALUES (?, ?, ?)",
            (str(chat_id), json.dumps([]), json.dumps([])),
        )
        await conn.commit()
        return True
