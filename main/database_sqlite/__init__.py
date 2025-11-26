from pathlib import Path
from .sqlite_base import SQLiteDB
from .users import UsersDB
from .groups import GroupsDB
from .blockwords import BlockwordsDB
import os

data_dir = Path(__file__).parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)
sqlite_path = str(data_dir / "antigcast_local.db")

# create shared SQLiteDB instance
_db = SQLiteDB(sqlite_path)

userdb = UsersDB(_db)
groupdb = GroupsDB(_db)
blockwordsdb = BlockwordsDB(_db)


