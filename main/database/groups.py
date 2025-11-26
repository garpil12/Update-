from datetime import datetime, timedelta
from typing import Optional, Union

from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo.results import DeleteResult, InsertOneResult, UpdateResult

DEFAULT_PRO_DAYS = 30


class GroupsDB:
    def __init__(self, db):
        self.collection: AsyncIOMotorCollection = db["groups"]

    @staticmethod
    def _to_str_id(chat_id: Union[int, str]) -> str:
        return str(chat_id)

    @staticmethod
    def _now() -> datetime:
        return datetime.utcnow()

    async def get_group(self, chat_id: Union[int, str]) -> Optional[dict]:
        return await self.collection.find_one({"chat_id": self._to_str_id(chat_id)})

    async def get_all_groups(self) -> list[dict]:
        return await self.collection.find({}).to_list(length=None)

    async def count_all_groups(self) -> int:
        return await self.collection.count_documents({})

    async def get_all_group_ids(self) -> list[str]:
        groups = await self.get_all_groups()
        return [str(g["chat_id"]) for g in groups]

    async def remove_group(self, chat_id: Union[int, str]) -> bool:
        chat_id = self._to_str_id(chat_id)
        result: DeleteResult = await self.collection.delete_one({"chat_id": chat_id})
        return result.deleted_count > 0

    async def is_pro(self, chat_id: Union[int, str]) -> bool:
        group = await self.get_group(chat_id)
        expiry: datetime = group.get("expiry_date") if group else None
        return bool(expiry and self._now() <= expiry)

    async def get_all_pro(self) -> list[dict]:
        return await self.collection.find(
            {"expiry_date": {"$gte": self._now()}}
        ).to_list(length=None)

    async def add_free(self, chat_id: Union[int, str]) -> bool:
        chat_id = self._to_str_id(chat_id)
        existing = await self.get_group(chat_id)

        if existing:
            result: UpdateResult = await self.collection.update_one(
                {"chat_id": chat_id}, {"$unset": {"expiry_date": ""}}
            )
            return result.modified_count > 0
        else:
            result: InsertOneResult = await self.collection.insert_one(
                {
                    "chat_id": chat_id,
                    "antibc_state": False,
                    "antispam_state": False,
                    "served": False,
                }
            )
            return result.inserted_id is not None

    async def add_pro(
        self, chat_id: Union[int, str], days: int = DEFAULT_PRO_DAYS
    ) -> bool:
        chat_id = self._to_str_id(chat_id)
        expiry_date = self._now() + timedelta(days=days)

        existing = await self.get_group(chat_id)
        if existing:
            result: UpdateResult = await self.collection.update_one(
                {"chat_id": chat_id}, {"$set": {"expiry_date": expiry_date}}
            )
            return result.modified_count > 0
        else:
            result: InsertOneResult = await self.collection.insert_one(
                {
                    "chat_id": chat_id,
                    "expiry_date": expiry_date,
                    "antibc_state": False,
                    "antispam_state": False,
                    "served": False,
                }
            )
            return result.inserted_id is not None

    async def remove_pro(self, chat_id: Union[int, str]) -> bool:
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": self._to_str_id(chat_id)}, {"$unset": {"expiry_date": ""}}
        )
        return result.modified_count > 0

    async def extend_pro(
        self, chat_id: Union[int, str], days: int = DEFAULT_PRO_DAYS
    ) -> Optional[datetime]:
        chat_id = self._to_str_id(chat_id)
        group = await self.get_group(chat_id)
        new_expiry = None

        if group:
            current_expiry: Optional[datetime] = group.get("expiry_date")
            base_date = max(current_expiry or self._now(), self._now())
            new_expiry = base_date + timedelta(days=days)

            result: UpdateResult = await self.collection.update_one(
                {"chat_id": chat_id}, {"$set": {"expiry_date": new_expiry}}
            )
            return new_expiry if result.modified_count > 0 else None

        return await self.add_pro(chat_id, days)

    async def get_expiry_date(self, chat_id: Union[int, str]) -> Optional[datetime]:
        group = await self.get_group(chat_id)
        return group.get("expiry_date") if group else None

    async def _set_state(
        self, chat_id: Union[int, str], field: str, state: bool
    ) -> bool:
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": self._to_str_id(chat_id)},
            {"$set": {field: state}},
            upsert=True,
        )
        return result.modified_count > 0 or result.upserted_id is not None

    async def _get_state(self, chat_id: Union[int, str], field: str) -> bool:
        group = await self.get_group(chat_id)
        return bool(group.get(field, False)) if group else False

    async def set_antibc_state(self, chat_id: Union[int, str], state: bool) -> bool:
        return await self._set_state(chat_id, "antibc_state", state)

    async def get_antibc_state(self, chat_id: Union[int, str]) -> bool:
        return await self._get_state(chat_id, "antibc_state")

    async def set_antispam_state(self, chat_id: Union[int, str], state: bool) -> bool:
        return await self._set_state(chat_id, "antispam_state", state)

    async def get_antispam_state(self, chat_id: Union[int, str]) -> bool:
        return await self._get_state(chat_id, "antispam_state")

    async def add_served_group(self, chat_id: Union[int, str]) -> bool:
        chat_id = self._to_str_id(chat_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id},
            {"$set": {"served": True}},
            upsert=True,
        )
        return result.modified_count > 0 or result.upserted_id is not None

    async def remove_served_group(self, chat_id: Union[int, str]) -> bool:
        chat_id = self._to_str_id(chat_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id}, {"$unset": {"served": ""}}
        )
        return result.modified_count > 0

    async def get_list_served_groups(self) -> list[str]:
        cursor = self.collection.find({"served": True})
        groups = await cursor.to_list(length=None)
        return [str(g["chat_id"]) for g in groups]
