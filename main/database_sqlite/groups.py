from datetime import datetime, timedelta
from typing import Optional, Union, List
import json
from .sqlite_base import SQLiteDB

DEFAULT_PRO_DAYS = 30

class GroupsDB:
    def __init__(self, db: SQLiteDB):
        self.db = db

    #
    # ──────────────────────────────────────────────────────────────
    #   TABLE ENSURERS
    # ──────────────────────────────────────────────────────────────
    #

    async def _ensure_table_full(self):
        conn = await self.db.connect()
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS groups (
                chat_id TEXT PRIMARY KEY,
                title TEXT,
                served INTEGER DEFAULT 0,
                pro_until TEXT,
                antibc_state INTEGER DEFAULT 0,
                antispam_state INTEGER DEFAULT 0,
                is_pro INTEGER DEFAULT 0,
                other JSON
            )
            """
        )
        await conn.commit()

    #
    # ──────────────────────────────────────────────────────────────
    #   BASIC GROUP GETTER
    # ──────────────────────────────────────────────────────────────
    #

    async def get_group(self, chat_id: Union[int, str]) -> Optional[dict]:
        await self._ensure_table_full()

        conn = await self.db.connect()
        cur = await conn.execute(
            """
            SELECT chat_id, title, served, pro_until, antibc_state,
                   antispam_state, is_pro, other
            FROM groups
            WHERE chat_id = ?
            """,
            (str(chat_id),),
        )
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

    #
    # ──────────────────────────────────────────────────────────────
    #   ADD / REMOVE SERVED GROUP
    # ──────────────────────────────────────────────────────────────
    #

    async def add_served_group(self, chat_id: Union[int, str], title: Optional[str] = None) -> bool:
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute(
            """
            INSERT OR REPLACE INTO groups (chat_id, title, served)
            VALUES (?, ?, ?)
            """,
            (str(chat_id), title or "", 1),
        )
        await conn.commit()
        return True

    async def remove_served_group(self, chat_id: Union[int, str]) -> bool:
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute(
            "UPDATE groups SET served = 0 WHERE chat_id = ?",
            (str(chat_id),),
        )
        await conn.commit()
        return True

    async def get_list_served_groups(self) -> List[str]:
        await self._ensure_table_full()
        conn = await self.db.connect()

        cur = await conn.execute("SELECT chat_id FROM groups WHERE served = 1")
        rows = await cur.fetchall()
        await cur.close()

        return [str(r[0]) for r in rows]

    #
    # ──────────────────────────────────────────────────────────────
    #   FREE GROUP SYSTEM (NON-PRO)
    # ──────────────────────────────────────────────────────────────
    #

    async def add_free(self, chat_id: Union[int, str]) -> bool:
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute(
            """
            INSERT OR REPLACE INTO groups (chat_id, served, is_pro)
            VALUES (?, ?, ?)
            """,
            (str(chat_id), 0, 0),
        )
        await conn.commit()
        return True

# ──────────────────────────────────────────────────────────────
#   PRO SYSTEM
# ──────────────────────────────────────────────────────────────

async def is_pro(self, chat_id: Union[int, str]) -> bool:
    row = await self.get_group(chat_id)
    return bool(row and row.get("is_pro", 0))


async def add_pro(self, chat_id: Union[int, str], days: int) -> bool:
    await self._ensure_table_full()
    conn = await self.db.connect()

    expire_date = datetime.utcnow() + timedelta(days=days)
    expire_str = expire_date.isoformat()

    await conn.execute(
        """
        INSERT INTO groups (chat_id, is_pro, pro_until)
        VALUES (?, ?, ?)
        ON CONFLICT(chat_id) DO UPDATE SET
            is_pro = excluded.is_pro,
            pro_until = excluded.pro_until
        """,
        (str(chat_id), 1, expire_str),
    )

    await conn.commit()
    return True


async def remove_pro(self, chat_id: Union[int, str]) -> bool:
    await self._ensure_table_full()
    conn = await self.db.connect()

    await conn.execute(
        """
        UPDATE groups
        SET is_pro = 0, pro_until = NULL
        WHERE chat_id = ?
        """,
        (str(chat_id),),
    )

    await conn.commit()
    return True


    #
    # ──────────────────────────────────────────────────────────────
    #   ANTIBC / ANTISPAM STATES
    # ──────────────────────────────────────────────────────────────
    #

    async def set_antibc_state(self, chat_id: Union[int, str], state: bool) -> bool:
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute(
            "UPDATE groups SET antibc_state = ? WHERE chat_id = ?",
            (1 if state else 0, str(chat_id)),
        )
        await conn.commit()
        return True

    async def get_antibc_state(self, chat_id: Union[int, str]) -> bool:
        row = await self.get_group(chat_id)
        return bool(row and row.get("antibc_state", False))

    async def set_antispam_state(self, chat_id: Union[int, str], state: bool) -> bool:
        await self._ensure_table_full()
        conn = await self.db.connect()

        await conn.execute(
            "UPDATE groups SET antispam_state = ? WHERE chat_id = ?",
            (1 if state else 0, str(chat_id)),
        )
        await conn.commit()
        return True

    async def get_antispam_state(self, chat_id: Union[int, str]) -> bool:
        row = await self.get_group(chat_id)
        return bool(row and row.get("antispam_state", False))

    #
    # ──────────────────────────────────────────────────────────────
    #   MASS FETCH
    # ──────────────────────────────────────────────────────────────
    #

    async def get_all_group_ids(self) -> List[str]:
        await self._ensure_table_full()
        conn = await self.db.connect()

        cur = await conn.execute("SELECT chat_id FROM groups")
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

    async def get_all_groups(self) -> List[dict]:
        await self._ensure_table_full()
        conn = await self.db.connect()

        cur = await conn.execute(
            """
            SELECT chat_id, title, served, pro_until,
                   antibc_state, antispam_state, is_pro, other
            FROM groups
            """
        )
        rows = await cur.fetchall()
        await cur.close()

        result = []
        for r in rows:
            result.append({
                "chat_id": r[0],
                "title": r[1],
                "served": bool(r[2]),
                "pro_until": r[3],
                "antibc_state": bool(r[4]),
                "antispam_state": bool(r[5]),
                "is_pro": bool(r[6]),
                "other": json.loads(r[7]) if r[7] else {},
            })

        return result
