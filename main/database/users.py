from typing import List, Optional, Union
import json
from .sqlite_base import SQLiteDB

class UsersDB:
    def __init__(self, db: SQLiteDB):
        self.db = db

    async def _ensure_table(self):
        conn = await self.db.connect()
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                chat_id TEXT PRIMARY KEY,
                served INTEGER DEFAULT 0,
                pro_until TEXT,
                user_whitelist TEXT
            )
            """
        )
        await conn.commit()

    async def get_user(self, chat_id: Union[int, str]) -> Optional[dict]:
        await self._ensure_table()
        conn = await self.db.connect()
        cur = await conn.execute("SELECT chat_id, served, pro_until, user_whitelist FROM users WHERE chat_id = ?", (str(chat_id),))
        row = await cur.fetchone()
        await cur.close()
        if not row:
            return None
        return {
            "chat_id": row[0],
            "served": bool(row[1]),
            "pro_until": row[2],
            "user_whitelist": json.loads(row[3]) if row[3] else []
        }

    async def create_user(self, chat_id: Union[int, str], served: bool = False) -> bool:
        await self._ensure_table()
        if await self.get_user(chat_id):
            return False
        conn = await self.db.connect()
        await conn.execute("INSERT INTO users (chat_id, served, user_whitelist) VALUES (?,?,?)", (str(chat_id), int(served), json.dumps([])))
        await conn.commit()
        return True

    async def set_pro_until(self, chat_id: Union[int, str], until: str) -> bool:
        await self._ensure_table()
        conn = await self.db.connect()
        await conn.execute("UPDATE users SET pro_until = ? WHERE chat_id = ?", (until, str(chat_id)))
        await conn.commit()
        return True

    async def add_to_whitelist(self, chat_id: Union[int, str], user_id: Union[int, str]) -> bool:
        await self._ensure_table()
        data = await self.get_user(chat_id)
        if not data:
            await self.create_user(chat_id)
            data = await self.get_user(chat_id)
        wl = data.get("user_whitelist", [])
        sid = str(user_id)
        if sid in wl:
            return False
        wl.append(sid)
        conn = await self.db.connect()
        await conn.execute("UPDATE users SET user_whitelist = ? WHERE chat_id = ?", (json.dumps(wl), str(chat_id)))
        await conn.commit()
        return True

    async def remove_from_whitelist(self, chat_id: Union[int, str], user_id: Union[int, str]) -> bool:
        await self._ensure_table()
        data = await self.get_user(chat_id)
        if not data:
            return False
        wl = data.get("user_whitelist", [])
        sid = str(user_id)
        if sid not in wl:
            return False
        wl.remove(sid)
        conn = await self.db.connect()
        await conn.execute("UPDATE users SET user_whitelist = ? WHERE chat_id = ?", (json.dumps(wl), str(chat_id)))
        await conn.commit()
        return True

    async def get_whitelist(self, chat_id: Union[int, str]) -> List[str]:
        data = await self.get_user(chat_id)
        return data.get("user_whitelist", []) if data else []

    async def is_whitelisted(self, chat_id: Union[int, str], user_id: Union[int, str]) -> bool:
        return str(user_id) in await self.get_whitelist(chat_id)

    async def clear_whitelist(self, chat_id: Union[int, str]) -> bool:
        await self._ensure_table()
        conn = await self.db.connect()
        await conn.execute("UPDATE users SET user_whitelist = ? WHERE chat_id = ?", (json.dumps([]), str(chat_id)))
        await conn.commit()
        return True
