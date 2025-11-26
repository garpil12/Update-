from typing import List, Optional, Union

from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo.results import DeleteResult, InsertOneResult, UpdateResult


class UsersDB:
    def __init__(self, db):
        self.collection: AsyncIOMotorCollection = db["users"]

    async def get_user(self, chat_id: Union[int, str]) -> Optional[dict]:
        return await self.collection.find_one({"chat_id": str(chat_id)})

    async def create_user(self, chat_id: Union[int, str], served: bool = False) -> bool:
        chat_id = str(chat_id)
        if await self.get_user(chat_id):
            return False
        result: InsertOneResult = await self.collection.insert_one(
            {
                "chat_id": chat_id,
                "served": served,
                "user_blacklist": [],
                "user_whitelist": [],
            }
        )
        return result.inserted_id is not None

    async def remove_user(self, chat_id: Union[int, str]) -> bool:
        result: DeleteResult = await self.collection.delete_one(
            {"chat_id": str(chat_id)}
        )
        return result.deleted_count > 0

    async def add_served_user(self, chat_id: Union[int, str]) -> bool:
        chat_id = str(chat_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id},
            {"$set": {"served": True}},
            upsert=True,
        )
        return result.modified_count > 0 or result.upserted_id is not None

    async def remove_served_user(self, chat_id: Union[int, str]) -> bool:
        chat_id = str(chat_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id}, {"$unset": {"served": ""}}
        )
        return result.modified_count > 0

    async def get_list_served_users(self) -> List[str]:
        cursor = self.collection.find({"served": True})
        users = await cursor.to_list(length=None)
        return [str(user["chat_id"]) for user in users]

    async def add_to_blacklist(
        self, chat_id: Union[int, str], user_id: Union[int, str]
    ) -> bool:
        chat_id, user_id = str(chat_id), str(user_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id},
            {"$addToSet": {"user_blacklist": user_id}},
            upsert=True,
        )
        return result.modified_count > 0 or result.upserted_id is not None

    async def remove_from_blacklist(
        self, chat_id: Union[int, str], user_id: Union[int, str]
    ) -> bool:
        chat_id, user_id = str(chat_id), str(user_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id},
            {"$pull": {"user_blacklist": user_id}},
        )
        return result.modified_count > 0

    async def get_blacklist(self, chat_id: Union[int, str]) -> List[str]:
        data = await self.get_user(str(chat_id))
        return data.get("user_blacklist", []) if data else []

    async def is_blacklisted(
        self, chat_id: Union[int, str], user_id: Union[int, str]
    ) -> bool:
        return str(user_id) in await self.get_blacklist(chat_id)

    async def clear_blacklist(self, chat_id: Union[int, str]) -> bool:
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": str(chat_id)}, {"$set": {"user_blacklist": []}}
        )
        return result.modified_count > 0

    async def add_to_whitelist(
        self, chat_id: Union[int, str], user_id: Union[int, str]
    ) -> bool:
        chat_id, user_id = str(chat_id), str(user_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id},
            {"$addToSet": {"user_whitelist": user_id}},
            upsert=True,
        )
        return result.modified_count > 0 or result.upserted_id is not None

    async def remove_from_whitelist(
        self, chat_id: Union[int, str], user_id: Union[int, str]
    ) -> bool:
        chat_id, user_id = str(chat_id), str(user_id)
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": chat_id},
            {"$pull": {"user_whitelist": user_id}},
        )
        return result.modified_count > 0

    async def get_whitelist(self, chat_id: Union[int, str]) -> List[str]:
        data = await self.get_user(str(chat_id))
        return data.get("user_whitelist", []) if data else []

    async def is_whitelisted(
        self, chat_id: Union[int, str], user_id: Union[int, str]
    ) -> bool:
        return str(user_id) in await self.get_whitelist(chat_id)

    async def clear_whitelist(self, chat_id: Union[int, str]) -> bool:
        result: UpdateResult = await self.collection.update_one(
            {"chat_id": str(chat_id)}, {"$set": {"user_whitelist": []}}
        )
        return result.modified_count > 0
