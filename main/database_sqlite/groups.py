from datetime import datetime, timedelta
from typing import Optional, Union, List
import json
from .sqlite_base import SQLiteDB

DEFAULT_PRO_DAYS = 30


class GroupsDB:
    def __init__(self, db: SQLiteDB):
        self.db = db

    # ─────────────────────────────
    # TABLE
    # ─────────────────────────────
    async def _ensure_table_full(self):
        conn = await self.db.connect()
        await conn.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            chat_id TEXT PRIMARY KEY,
            title TEXT,
            served INTEGER DEFAULT 0,
            pro_until TEXT,
            antibc_state INTEGER DEFAULT 0,
            antispam_state INTEGER DEFAULT 0,
            is_pro INTEGER DEFAULT 0,
            other TEXT DEFAULT '{}'
        )
        """)
        await conn.commit()

    # ─────────────────────────────
    # GET GROUP
    # ─────────────────────────────
    async def get_group(self, chat_id: Union[int, str]) -> Optional[dict]:
        await self._ensure_table_full()

        conn = await self.db.connect()
        cur = await conn.execute("""
            SELECT chat_id, title, served, pro_until,
                   antibc_state, antispam_state, is_pro, other
            FROM groups
            WHERE chat_id = ?
        """, (str(chat_id),))

        row = await cur.fetchone()
        await cur.close()

        if not row:
            return None

        return {
            "chat_id": row[0],
            "title": row[1],
            "served": bool(row[2]),
            "pro_until": row[3],
            "antibc_state": bool(row[4]),
            "antispam_state": bool(row[5]),
            "is_pro": bool(row[6]),
            "other": json.loads(row[7]) if row[7] else {},
        }

    # ─────────────────────────────
    # PRO SYSTEM (DEBUG CLEAN)
    # ─────────────────────────────
    async def is_pro(self, chat_id: Union[int, str]) -> bool:
        await self._ensure_table_full()
        conn = await self.db.connect()

        chat_id = str(chat_id)

        cur = await conn.execute(
            "SELECT is_pro FROM groups WHERE chat_id = ?",
            (chat_id,)
        )
        row = await cur.fetchone()
        await cur.close()

        print(f"[DEBUG is_pro] chat_id={chat_id} row={row}")

        return row is not None and int(row[0]) == 1

    async def add_pro(self, chat_id: Union[int, str], days: int = DEFAULT_PRO_DAYS):
        await self._ensure_table_full()
        conn = await self.db.connect()

        chat_id = str(chat_id)
        expire = (datetime.utcnow() + timedelta(days=days)).isoformat()

        print(f"[DEBUG add_pro] chat_id={chat_id} expire={expire}")

        await conn.execute("""
            INSERT INTO groups (chat_id, is_pro, pro_until)
            VALUES (?, 1, ?)
            ON CONFLICT(chat_id) DO UPDATE SET
                is_pro = 1,
                pro_until = excluded.pro_until
        """, (chat_id, expire))

        await conn.commit()
        return True

    async def remove_pro(self, chat_id: Union[int, str]):
        await self._ensure_table_full()
        conn = await self.db.connect()

        chat_id = str(chat_id)

        await conn.execute("""
            UPDATE groups
            SET is_pro = 0,
                pro_until = NULL
            WHERE chat_id = ?
        """, (chat_id,))

        await conn.commit()
        return True

    # ─────────────────────────────
    # ANTISPAM / ANTIBC
    # ─────────────────────────────
    async def set_antispam_state(self, chat_id: Union[int, str], state: bool):
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute("""
            UPDATE groups
            SET antispam_state = ?
            WHERE chat_id = ?
        """, (1 if state else 0, str(chat_id)))

        await conn.commit()
        return True

    async def get_antispam_state(self, chat_id: Union[int, str]) -> bool:
        row = await self.get_group(chat_id)
        return bool(row and row["antispam_state"])

    async def set_antibc_state(self, chat_id: Union[int, str], state: bool):
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute("""
            UPDATE groups
            SET antibc_state = ?
            WHERE chat_id = ?
        """, (1 if state else 0, str(chat_id)))

        await conn.commit()
        return True

    async def get_antibc_state(self, chat_id: Union[int, str]) -> bool:
        row = await self.get_group(chat_id)
        return bool(row and row["antibc_state"])

    # ─────────────────────────────
    # SERVED
    # ─────────────────────────────
    async def add_served_group(self, chat_id: Union[int, str], title: str = ""):
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute("""
            INSERT INTO groups (chat_id, title, served)
            VALUES (?, ?, 1)
            ON CONFLICT(chat_id) DO UPDATE SET
                served = 1,
                title = excluded.title
        """, (str(chat_id), title))

        await conn.commit()
        return True

    async def remove_served_group(self, chat_id: Union[int, str]):
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute("""
            UPDATE groups
            SET served = 0
            WHERE chat_id = ?
        """, (str(chat_id),))

        await conn.commit()
        return True

    async def get_list_served_groups(self) -> List[str]:
        await self._ensure_table_full()
        conn = await self.db.connect()

        cur = await conn.execute("SELECT chat_id FROM groups WHERE served = 1")
        rows = await cur.fetchall()
        await cur.close()

        return [str(r[0]) for r in rows]

    async def count_all_groups(self) -> int:
        await self._ensure_table_full()
        conn = await self.db.connect()

        cur = await conn.execute("SELECT COUNT(*) FROM groups")
        row = await cur.fetchone()
        await cur.close()

        return int(row[0]) if row else 0

    # ─────────────────────────────
    # MASS
    # ─────────────────────────────
    async def get_all_groups(self) -> List[dict]:
        await self._ensure_table_full()
        conn = await self.db.connect()

        cur = await conn.execute("""
            SELECT chat_id, title, served, pro_until,
                   antibc_state, antispam_state, is_pro, other
            FROM groups
        """)

        rows = await cur.fetchall()
        await cur.close()

        return [
            {
                "chat_id": r[0],
                "title": r[1],
                "served": bool(r[2]),
                "pro_until": r[3],
                "antibc_state": bool(r[4]),
                "antispam_state": bool(r[5]),
                "is_pro": bool(r[6]),
                "other": json.loads(r[7]) if r[7] else {},
            }
            for r in rows
        ]
