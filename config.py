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
 
API_ID = int(os.environ.get("API_ID", 31281523)) 
API_HASH = os.environ.get("API_HASH", "2092508e5193a359caf693f47fbcd36c") 
BOT_TOKEN = os.environ.get( 
    "BOT_TOKEN", "8653381098:AAG1Wl3mt73El5gTaboMwT2dpswU_VDydq4" 
) 
BOT_ID = BOT_TOKEN.split(":")[0] 
BOT_NAME = os.getenv("BOT_NAME", "Garfield protect") 
APP_VERSION = os.getenv("APP_VERSION", "v11.13.0-dev") 
LOG_FILE_NAME = os.environ.get("LOG_FILE_NAME", "ankes") 
LOG_GROUP_ID = int(os.environ.get("LOG_GROUP_ID", -1003802768398)) 
BANNER_IMG_URL = os.environ.get("BANNER_IMG_URL", "https://files.catbox.moe/06h4f2.jpg") 
GEMINI_API = os.environ.get("GEMINI_API", "AIzaSyCMaQjZeBObimi1CjJMfTajeqc8coFhRQs") 
SUPPORT_GROUP = os.environ.get("SUPPORT_GROUP", "garfsup") 
UPDATES_CHANNEL = os.environ.get("UPDATES_CHANNEL", "storegarf") 
OWNER_USERNAME = os.environ.get("OWNER_USERNAME", "Brsik23") 
OWNER_ID = int(os.environ.get("OWNER_ID", 8209644174)) 
WATERMARK = "\n\n•𝙋𝙤𝙬𝙚𝙧𝙚𝙙 𝘽𝙮 @storegarf"

OWNER_IDS = [ 
    int(x) 
    for x in os.environ.get( 
        "OWNER_IDS", "8209644174" 
    ).split() 
] 
 
 
class CBOT: 
    API_ID = int(os.getenv("API_ID", 31281523)) 
    API_HASH = os.getenv("API_HASH", "2092508e5193a359caf693f47fbcd36c") 
    BOT_TOKEN = os.getenv("BOT_TOKEN", "8653381098:AAG1Wl3mt73El5gTaboMwT2dpswU_VDydq4") 
    BOT_NAME = os.getenv("BOT_NAME", "Garfield protect") 
    LOG_FILE_NAME = "ankes" 
    LOG_GROUP_ID = -1003802768398
    BANNER_IMG_URL = "https://ibb.co.com/LdpH6L5Y" 
    GEMINI_API = os.getenv("GEMINI_API", "AQ.Ab8RN6KSqKNzLR-") 
    SUPPORT_GROUP = "garfsup" 
    UPDATES_CHANNEL = "storegarf" 
 
 
class COWNER: 
    OWNER_USERNAME = "Brsik23" 
    OWNER_ID = [ 8209644174
    ] 
 
 






