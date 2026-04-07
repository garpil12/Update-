from pyrogram.errors import UserNotParticipant
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import UPDATES_CHANNEL


async def is_joined(client, user_id):
    try:
        await client.get_chat_member(UPDATES_CHANNEL, user_id)
        return True
    except UserNotParticipant:
        return False
    except Exception:
        return False


async def force_join(client, message):
    if not await is_joined(client, message.from_user.id):
        await message.reply_text(
            "🔊 WOY JOIN CH OWNER GANTENG GUA KNTL!! 🗿",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🛒 JOIN STORE",
                            url="https://t.me/storegarf"
                        )
                    ]
                ]
            )
        )
        return True
    return False
