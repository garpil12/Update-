import asyncio 
import os 
 
from dotenv import load_dotenv 
 
load_dotenv() 
 
HELP_COMMANDS = {} 
ACTIVE_LIVECHATS = {} 
BROADCAST_STATUS = {} 
PENDING_MENTIONS = {} 
SHUTDOWN_EVENT = asyncio.Event() 
SPAM_CHATS = [] 
EFFECT_IDS = { 
    "THUMB": 5107584321108051014, 
    "NOOB": 5104858069142078462, 
    "LOVE": 5159385139981059251, 
    "FIRE": 5104841245755180586, 
    "PARTY": 5046509860389126442, 
    "POOP": 5046589136895476101, 
} 
 
API_ID = int(os.environ.get("API_ID", 26884118)) 
API_HASH = os.environ.get("API_HASH", "e1bf7bff9947a8009e69080b82a666eb") 
BOT_TOKEN = os.environ.get( 
    "BOT_TOKEN", "8268464208:AAFp6hC_v3L4XavhV4-LfwVgrwA66Xq_bf0" 
) 
BOT_ID = BOT_TOKEN.split(":")[0] 
BOT_NAME = os.getenv("BOT_NAME", "Bot tester") 
APP_VERSION = os.getenv("APP_VERSION", "v11.13.0-dev") 
LOG_FILE_NAME = os.environ.get("LOG_FILE_NAME", "ankes") 
LOG_GROUP_ID = int(os.environ.get("LOG_GROUP_ID", -1002860355900)) 
BANNER_IMG_URL = os.environ.get("BANNER_IMG_URL", "https://ibb.co.com/LdpH6L5Y") 
GEMINI_API = os.environ.get("GEMINI_API", "AQ.Ab8RN6KSqKNzLR-LuqTQJ3wswcSGQaEUwNIZ3jpNuc4M1FAokw") 
SUPPORT_GROUP = os.environ.get("SUPPORT_GROUP", "ytmusicclub") 
UPDATES_CHANNEL = os.environ.get("UPDATES_CHANNEL", "elzstore_id") 
OWNER_USERNAME = os.environ.get("OWNER_USERNAME", "bukan_founder") 
OWNER_ID = int(os.environ.get("OWNER_ID", 5734902794)) 
WATERMARK = "\n\n•𝙋𝙤𝙬𝙚𝙧𝙚𝙙 𝘽𝙮 @elzstore_id"

OWNER_IDS = [ 
    int(x) 
    for x in os.environ.get( 
        "OWNER_IDS", "5734902794" 
    ).split() 
] 
 
DATABASE_URL = os.environ.get( 
    "DATABASE_URL", "mongodb+srv://vipstream:Malik10_@cluster0.prmhpyh.mongodb.net/?appName=Cluster0", 
) 
 
 
class CBOT: 
    API_ID = int(os.getenv("API_ID", "26884118")) 
    API_HASH = os.getenv("API_HASH", "e1bf7bff9947a8009e69080b82a666eb") 
    BOT_TOKEN = os.getenv("BOT_TOKEN", "8441655379:AAHH4ueAGCz9DJ2yTjy8AGgBpU7dGD-3zhk") 
    BOT_NAME = os.getenv("BOT_NAME", "Bot tester") 
    LOG_FILE_NAME = "ankes" 
    LOG_GROUP_ID = -1002860355900
    BANNER_IMG_URL = "https://ibb.co.com/LdpH6L5Y" 
    GEMINI_API = os.getenv("GEMINI_API", "AQ.Ab8RN6KSqKNzLR-LuqTQJ3wswcSGQaEUwNIZ3jpNuc4M1FAokw") 
    SUPPORT_GROUP = "ytmusicclub" 
    UPDATES_CHANNEL = "elzstore_id" 
 
 
class COWNER: 
    OWNER_USERNAME = "bukan_founder" 
    OWNER_ID = [ 
        5918905984, 
        5734902794, 
        5063590108,
    ] 
 
 
class CDATABASE: 
    DATABASE_URL = os.getenv( 
        "DATABASE_URL", 
        "mongodb+srv://vipstream:Malik10_@cluster0.prmhpyh.mongodb.net/?appName=Cluster0", 
    )






