import os

from pykeyboard import InlineButton, InlineKeyboard
from pyrogram.errors import PeerIdInvalid
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import (
    BANNER_IMG_URL,
    OWNER_IDS,
    OWNER_USERNAME,
    SUPPORT_GROUP,
    UPDATES_CHANNEL,
)
from loggers import logger
from main.database_sqlite import groupdb

TEXT_START = """> <b>Hi, {} 👋

<blockquote expandable><b>🌐 Koneksi:</b> {} grup
<b>📝 Tentang:</b>
<b>✨ Bot ini dirancang untuk membantu menjaga ketertiban dan kebersihan dalam grup dengan mendeteksi dan menghapus spam atau pesan gcast yang menggangu.</b></blockquote>

<b><blockquote>Harga perbulan 15K, Jika minat hub seller.</b></blockquote>
"""


async def start_func(client, message):
    user = message.from_user
    group_count = await groupdb.count_all_groups()
    user_mention = await client.get_mention_from_user(user)
    text = TEXT_START.format(user_mention, group_count)

    keyboard = InlineKeyboard()
    keyboard.row(
        InlineButton(
            "➕ Add to your group",
            url=f"https://t.me/{client.me.username}?startgroup=true",
        )
    )
    keyboard.row(
        InlineButton("📚 Help", "CB_HELP"),
        InlineButton("🧑🏼‍💻 Seller", url=f"https://t.me/{OWNER_USERNAME}"),
    )
    keyboard.row(
        InlineButton("🗳 Support", url=f"https://t.me/{SUPPORT_GROUP}"),
        InlineButton("🛒 Store", url=f"https://t.me/{UPDATES_CHANNEL}"),
    )
    keyboard.row(InlineButton("💬 Livechat", "CB_LIVECHAT"))
    keyboard.row(InlineButton("✖ Close", "CB_CLOSE"))

    await message.reply_photo(
        photo=BANNER_IMG_URL,
        caption=text,
        reply_markup=keyboard,
    )
    if user.id not in OWNER_IDS:
        return await send_to_owner(client, message)


async def send_to_owner(client, message):
    photo_user = None
    (
        text,
        user_id,
        user_dc_id,
        first_name,
        last_name,
        full_name,
        user_mention,
        user_bio,
        username,
        is_scam,
        is_support,
        is_premium,
        photo_user,
    ) = await client.extract_user_info(message)

    text_notif = f"""
><b>⚠️ Notification:</b>
><i>Someone just start Me ..</i>

<blockquote expandable><b>❕ Here is Information Details:</b>

  <b>• Extracted All User IDs:</b>

<b>User ID:</b> <code>{user_id}</code>
<b>User DC ID:</b> <code>{user_dc_id}</code>

  <b>• Extracted All User Names:</b>

<b>User First Name:</b> {first_name}
<b>User Last Name:</b> {last_name}
<b>User Full Name:</b> <code>{full_name}</code>
<b>User Mention:</b> {user_mention}
<b>User Username:</b> {username}

  <b>• Extracted All Users Info & Status:</b>

<b>User Scam:</b> {is_scam}
<b>User Support:</b> {is_support}
<b>User Premium:</b> {is_premium}
<b>User Bio:</b> {user_bio}

  <b>• Extracted All Messages:</b>
<b>Message ID:</b> <code>{message.id}</b>
<b>Message Type:</b> {'Media' if message.media else 'Text'}
<b>Message Text:</b>

{text}</blockquote>
"""
    button = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(text="Message Text", copy_text=str(text)),
                InlineKeyboardButton(text="User ID", copy_text=str(user_id)),
            ],
            [
                InlineKeyboardButton(text="User DC ID", copy_text=str(user_dc_id)),
                InlineKeyboardButton(text="Message ID", copy_text=str(message.id)),
            ],
            [
                InlineKeyboardButton(
                    text="User Profile", url=f"tg://openmessage?user_id={user_id}"
                )
            ],
            [InlineKeyboardButton(text="🗑️", callback_data="CB_CLOSE")],
        ]
    )
    for owner_id in OWNER_IDS:
        if photo_user:
            try:
                await client.send_photo(
                    owner_id,
                    photo_user,
                    text_notif,
                    reply_markup=button,
                )
            except PeerIdInvalid:
                continue
            except Exception as e:
                logger(__name__).error(f"Failed to send logs: {e}")
                try:
                    await client.send_message(owner_id, text_notif, reply_markup=button)
                except Exception as e:
                    logger(__name__).error(f"2) Failed to send logs: {e}")
                    continue
        else:
            try:
                await client.send_message(owner_id, text_notif, reply_markup=button)
            except PeerIdInvalid:
                continue
            except Exception as e:
                logger(__name__).error(f"3) Failed to send logs: {e}")
                continue
    if photo_user and os.path.exists(photo_user):
        os.remove(photo_user)






