from motor.motor_asyncio import AsyncIOMotorClient

from config import CDATABASE

from .blockwords import BlockwordsDB
from .groups import GroupsDB
from .users import UsersDB

connection = AsyncIOMotorClient(CDATABASE.DATABASE_URL)
database = connection["ViiProtector"]

groupdb = GroupsDB(database)
userdb = UsersDB(database)
blockwordsdb = BlockwordsDB(database)
