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
 
API_ID = int(os.environ.get("API_ID", )) 
API_HASH = os.environ.get("API_HASH", "l") 
BOT_TOKEN = os.environ.get( 
    "BOT_TOKEN", "" 
) 
BOT_ID = BOT_TOKEN.split(":")[0] 
BOT_NAME = os.getenv("BOT_NAME", "Bot tester") 
APP_VERSION = os.getenv("APP_VERSION", "v11.13.0-dev") 
LOG_FILE_NAME = os.environ.get("LOG_FILE_NAME", "ankes") 
LOG_GROUP_ID = int(os.environ.get("LOG_GROUP_ID", -)) 
BANNER_IMG_URL = os.environ.get("BANNER_IMG_URL", "") 
GEMINI_API = os.environ.get("GEMINI_API", "AQ.Ab8RN6KSqKNzLR-") 
SUPPORT_GROUP = os.environ.get("SUPPORT_GROUP", "") 
UPDATES_CHANNEL = os.environ.get("UPDATES_CHANNEL", "elzstore_id") 
OWNER_USERNAME = os.environ.get("OWNER_USERNAME", "") 
OWNER_ID = int(os.environ.get("OWNER_ID", )) 
WATERMARK = "\n\n•𝙋𝙤𝙬𝙚𝙧𝙚𝙙 𝘽𝙮 "

OWNER_IDS = [ 
    int(x) 
    for x in os.environ.get( 
        "OWNER_IDS", "5734902794" 
    ).split() 
] 
 
 
class CBOT: 
    API_ID = int(os.getenv("API_ID", "26884118")) 
    API_HASH = os.getenv("API_HASH", "") 
    BOT_TOKEN = os.getenv("BOT_TOKEN", "8441655379:-3zhk") 
    BOT_NAME = os.getenv("BOT_NAME", "Bot tester") 
    LOG_FILE_NAME = "ankes" 
    LOG_GROUP_ID = -
    BANNER_IMG_URL = "https://ibb.co.com/LdpH6L5Y" 
    GEMINI_API = os.getenv("GEMINI_API", "AQ.Ab8RN6KSqKNzLR-") 
    SUPPORT_GROUP = "" 
    UPDATES_CHANNEL = "" 
 
 
class COWNER: 
    OWNER_USERNAME = "" 
    OWNER_ID = [ 
    ] 
 
 






