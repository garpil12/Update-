import asyncio
import html
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional, Union

from pyrogram import enums, types
from pyrogram.errors import ChatAdminRequired, FloodWait
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import BANNER_IMG_URL, SUPPORT_GROUP, UPDATES_CHANNEL
from loggers import logger
from main.utilities import BOT

MODULE = "Misc"
DESCRIPTION = "This module contains various additional plugins that extend the bot's functionality, covering a wide range of miscellaneous features."
COMMANDS = """
🤖 <code>@admin [text]</code>
📚 Mentions all admins in the group to bring important information.
"""
ISPRO = False


mention_sessions = defaultdict(
    lambda: {"messages": [], "timestamp": None, "user_id": None}
)
SESSION_EXPIRY = timedelta(minutes=3)


def build_admin_buttons(
    bot_username: str,
    support_group: str,
    support_channel: str,
    session_id: str,
):
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "➕ Add To Your Group",
                    url=f"https://t.me/{bot_username}?startgroup=true",
                )
            ],
            [
                InlineKeyboardButton("💬 Support", url=f"https://t.me/{support_group}"),
                InlineKeyboardButton("🛒 Store", url=f"https://t.me/{support_channel}"),
            ],
            [
                InlineKeyboardButton(
                    "🗑️ Delete Messages",
                    callback_data=f"delete_mentions_admins:{session_id}",
                )
            ],
        ]
    )


def cleanup_expired_sessions():
    now = datetime.now()
    expired = [
        sid
        for sid, data in mention_sessions.items()
        if data["timestamp"] and now - data["timestamp"] > SESSION_EXPIRY
    ]
    for sid in expired:
        del mention_sessions[sid]
    if expired:
        logger(__name__).info(f"Cleaned up {len(expired)} expired sessions")


async def get_text(
    message: Union[types.Message, types.CallbackQuery],
    with_message_text: Optional[bool] = True,
) -> Optional[str]:
    quote = getattr(message, "quote", None)
    command_text = ""

    if hasattr(message, "command") and len(message.command) >= 2 and with_message_text:
        command_text = message.text.split(None, 1)[1]

    if quote and (quote.text or quote.caption):
        base = html.escape(quote.text or quote.caption or "")
        return f"{base}\n\n{html.escape(command_text)}" if command_text else base
    elif message.reply_to_message:
        base = html.escape(
            message.reply_to_message.text or message.reply_to_message.caption or ""
        )
        return f"{base}\n\n{html.escape(command_text)}" if command_text else base
    elif with_message_text and command_text:
        return html.escape(command_text)

    return ""


def get_mention_from_user(user: types.User) -> str:
    user_id = user.id
    first_name = html.escape(user.first_name or "")
    last_name = html.escape(user.last_name or "")
    full_name = f"{first_name} {last_name}".strip()

    return f"<a href='tg://user?id={user_id}'>{full_name}</a>"


async def tag_admins(client, message):
    user = message.from_user
    if not user:
        return

    try:
        member = await client.get_chat_member(message.chat.id, client.me.id)
        if member.status not in [
            enums.ChatMemberStatus.OWNER,
            enums.ChatMemberStatus.ADMINISTRATOR,
        ]:
            return await message.reply(
                "> <b>⚠️ Saya tidak memiliki cukup akses Administrator untuk menjalankan perintah ini.</b>"
            )
    except Exception as e:
        logger(__name__).error(f"Failed to check bot permissions: {e}")
        return await message.reply(
            f"> <b>Error:</b>\n\n<pre><code>{html.escape(str(e))}</code></pre>"
        )

    cleanup_expired_sessions()
    chat_title = html.escape(message.chat.title or "Grup ini")
    pros = await message.reply(f"> <b>⏳ Proses Mention Admins di {chat_title} ..</b>")

    user_mention = get_mention_from_user(user)
    extra_text = await get_text(message)
    session_id = f"{message.chat.id}:{user.id}:{message.id}"
    current_mentions = []

    total_admins = 0
    success_count = 0
    failed_chunks = 0
    batch = []

    try:
        async for member in client.get_chat_members(
            message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS
        ):
            if not member.user or member.user.is_bot or member.user.is_deleted:
                continue

            total_admins += 1
            batch.append(get_mention_from_user(member.user))

            if len(batch) == 5:
                text = (
                    f"> <b>📢 Attention Admins!</b>\n"
                    f"{extra_text}\n"
                    f"<blockquote expandable>{chr(10).join(batch)}</blockquote>"
                )
                try:
                    msg = await client.send_message(
                        message.chat.id, text, disable_web_page_preview=True
                    )
                    current_mentions.append((msg.chat.id, msg.id))
                    success_count += 1
                    await asyncio.sleep(2.5)
                except FloodWait as e:
                    logger(__name__).warning(f"FloodWait: sleeping {e.value} seconds")
                    await asyncio.sleep(e.value)
                    try:
                        msg = await client.send_message(
                            message.chat.id, text, disable_web_page_preview=True
                        )
                        current_mentions.append((msg.chat.id, msg.id))
                        success_count += 1
                    except Exception as retry_error:
                        logger(__name__).error(f"Retry failed: {retry_error}")
                        failed_chunks += 1
                except Exception as e:
                    logger(__name__).error(f"Error sending chunk: {e}")
                    failed_chunks += 1

                batch = []

        if batch:
            text = (
                f"> <b>📢 Attention Admins!</b>\n"
                f"{extra_text}\n"
                f"<blockquote expandable>{chr(10).join(batch)}</blockquote>"
            )
            try:
                msg = await client.send_message(
                    message.chat.id, text, disable_web_page_preview=True
                )
                current_mentions.append((msg.chat.id, msg.id))
                success_count += 1
            except Exception as e:
                logger(__name__).error(f"Error sending last batch: {e}")
                failed_chunks += 1

        mention_sessions[session_id] = {
            "messages": current_mentions,
            "timestamp": datetime.now(),
            "user_id": user.id,
            "chat_id": message.chat.id,
        }

        total_batches = success_count + failed_chunks
        status_emoji = "✅" if failed_chunks == 0 else "⚠️"

        text_done = f"""<blockquote expandable><b>{status_emoji} Proses Mention Selesai</b>
<b>💂 Total Admins:</b> {total_admins}
<b>📨 Pesan Terkirim:</b> {success_count}/{total_batches} batch
<b>🏢 Grup Chat:</b> {chat_title}
<b>👤 Mentioned by:</b> {user_mention}
</blockquote>"""

        buttons = build_admin_buttons(
            bot_username=client.me.username,
            support_group=SUPPORT_GROUP,
            support_channel=UPDATES_CHANNEL,
            session_id=session_id,
        )

        await pros.delete()
        try:
            return await message.reply_photo(
                BANNER_IMG_URL, caption=text_done, reply_markup=buttons
            )
        except Exception:
            return await message.reply(text_done, reply_markup=buttons)

    except ChatAdminRequired:
        return await pros.edit(
            "> <b>⚠️ Bot memerlukan hak admin untuk melihat daftar admin.</b>"
        )
    except FloodWait as e:
        return await pros.edit(
            f"> <b>⚠️ Terlalu banyak request. Coba lagi dalam {e.value} detik.</b>"
        )
    except Exception as e:
        logger(__name__).error(f"Error in tag_admins: {e}")
        return await pros.edit(
            f"> <b>⚠️ Gagal Mention Admins:</b>\n\n<code>{html.escape(str(e))}</code>"
        )


@BOT.CALLBACK(r"^delete_mentions_admins:(.+)$")
async def delete_mentions_callback(client, cq):
    try:
        session_id = cq.matches[0].group(1)
        if session_id not in mention_sessions:
            return await cq.answer(
                "⚠️ Sesi sudah expired atau tidak ditemukan.", show_alert=True
            )
        session_data = mention_sessions[session_id]
        if session_data["user_id"] != cq.from_user.id:
            return await cq.answer(
                "❌ Anda tidak memiliki izin untuk menghapus pesan ini.",
                show_alert=True,
            )

        try:
            member = await client.get_chat_member(
                session_data["chat_id"], cq.from_user.id
            )
            if member.status not in [
                enums.ChatMemberStatus.OWNER,
                enums.ChatMemberStatus.ADMINISTRATOR,
            ]:
                return await cq.answer(
                    "❌ Anda bukan admin, tidak bisa menghapus pesan.", show_alert=True
                )
        except Exception as e:
            logger(__name__).error(f"Failed to verify admin status: {e}")

        deleted = 0
        failed = 0
        for chat_id, msg_id in session_data["messages"]:
            try:
                await client.delete_messages(int(chat_id), int(msg_id))
                deleted += 1
            except Exception as e:
                logger(__name__).error(f"Failed to delete {chat_id}:{msg_id} -> {e}")
                failed += 1

        del mention_sessions[session_id]
        await cq.answer(
            f"✅ Berhasil menghapus {deleted} pesan mention.", show_alert=True
        )
        return await cq.message.delete()

    except Exception as e:
        logger(__name__).error(f"Error in delete_mentions_callback: {e}")
        return await cq.answer(f"❌ Gagal hapus: {str(e)}", show_alert=True)
