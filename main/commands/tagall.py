import asyncio
from datetime import datetime, timedelta, timezone

from pyrogram.errors import FloodPremiumWait, FloodWait
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import (
    PENDING_MENTIONS,
    SPAM_CHATS,
    SUPPORT_GROUP,
    UPDATES_CHANNEL,
    # WATERMARK removed
)
from loggers import logger
from main.database_sqlite import groupdb
from main.utilities import BOT

__MODULE__ = "Tagall"
__DESCRIPTION__ = "Tagging module for tag all member / admin."
__COMMANDS__ = """
🤖 <code>/tagall [text/reply message]</code>
📚 To tag all members in group
🤖 <code>/batal</code>
📚 To stop tagging process.
🤖 <code>/tagstatus</code>
📚 To check tagging process status.
"""
__ISPRO__ = True


WIB = timezone(timedelta(hours=7))


def get_chat_process(chat_id: int) -> dict | None:
    for process in SPAM_CHATS:
        if process["chat_id"] == chat_id:
            return process
    return None


def add_chat_process(
    chat_id: int, total_members: int, duration_minutes: int | None
) -> dict:
    process = {
        "chat_id": chat_id,
        "status": "running",
        "total_members": total_members,
        "mentioned": 0,
        "skipped": 0,
        "start_time": datetime.now(WIB),
        "last_update": datetime.now(WIB),
        "end_time": (
            None
            if duration_minutes is None
            else datetime.now(WIB) + timedelta(minutes=duration_minutes)
        ),
        "duration_minutes": duration_minutes,
        "batch_sent": 0,
        "message_ids": [],
    }
    SPAM_CHATS.append(process)
    return process


def update_chat_process(chat_id: int, **kwargs) -> dict | None:
    process = get_chat_process(chat_id)
    if process:
        for key, value in kwargs.items():
            if key == "message_ids" and isinstance(value, list):
                process["message_ids"].extend(value)
            else:
                process[key] = value
        process["last_update"] = datetime.now(WIB)
    return process


def stop_chat_process(chat_id: int) -> bool:
    process = get_chat_process(chat_id)
    if process:
        process["status"] = "stopped"
        process["last_update"] = datetime.now(WIB)
        logger(__name__).info(f"Process stopped:\n\n{process}")
        return True
    return False


def is_process_expired(process: dict) -> bool:
    if process and "end_time" in process and process["end_time"] is not None:
        return datetime.now(WIB) >= process["end_time"]
    return False


def remove_chat_process(chat_id: int) -> bool:
    process = get_chat_process(chat_id)
    if process:
        SPAM_CHATS.remove(process)
        return True
    return False


def build_duration_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("5 Menit", callback_data="duration:5"),
                InlineKeyboardButton("7 Menit", callback_data="duration:7"),
                InlineKeyboardButton("10 Menit", callback_data="duration:10"),
            ],
            [
                InlineKeyboardButton("12 Menit", callback_data="duration:12"),
                InlineKeyboardButton("15 Menit", callback_data="duration:15"),
                InlineKeyboardButton("20 Menit", callback_data="duration:20"),
            ],
            [
                InlineKeyboardButton("♾️ Unlimited", callback_data="duration:unlimited"),
            ],
            [
                InlineKeyboardButton("❌ Batal", callback_data="duration:cancel"),
            ],
        ]
    )


def build_delete_button(bot_username: str, chat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "➕ Add To Your Group",
                    url=f"https://t.me/{bot_username}?startgroup=true",
                )
            ],
            [
                InlineKeyboardButton("💬 Support", url=f"https://t.me/{SUPPORT_GROUP}"),
                InlineKeyboardButton("🛒 Store", url=f"https://t.me/{UPDATES_CHANNEL}"),
            ],
            [
                InlineKeyboardButton(
                    "🗑️ Delete All Mentions", callback_data=f"delete_mentions:{chat_id}"
                )
            ],
        ]
    )


def _add_store_button_to_markup(reply_markup: InlineKeyboardMarkup | None) -> InlineKeyboardMarkup:
    """
    Merge existing reply_markup (if any) with a bottom row that contains
    the My Store button linking to UPDATES_CHANNEL.
    """
    try:
        buttons = []
        if reply_markup and hasattr(reply_markup, "inline_keyboard"):
            # copy existing rows
            buttons = [row[:] for row in reply_markup.inline_keyboard]
        # append store button row
        buttons.append(
            [InlineKeyboardButton("🛍️ My Store", url=f"https://t.me/{UPDATES_CHANNEL}")]
        )
        return InlineKeyboardMarkup(buttons)
    except Exception:
        return InlineKeyboardMarkup(
            [[InlineKeyboardButton("🛍️ My Store", url=f"https://t.me/{UPDATES_CHANNEL}")]]
        )


@BOT.CALLBACK(r"^duration:(.+)$")
async def duration_callback(client, cq):
    try:
        duration_value = cq.matches[0].group(1)
        chat_id = cq.message.chat.id
        user_id = cq.from_user.id

        pending_key = f"{chat_id}_{user_id}"
        if pending_key not in PENDING_MENTIONS:
            return await cq.answer(
                "❌ Session expired! Please try again.", show_alert=True
            )

        pending_data = PENDING_MENTIONS[pending_key]

        if duration_value == "cancel":
            del PENDING_MENTIONS[pending_key]
            await cq.message.delete()
            return await cq.answer("❌ Mention process cancelled.", show_alert=True)

        if duration_value == "unlimited":
            duration_minutes = None
            await cq.answer("✅ Durasi unlimited dipilih!", show_alert=True)
            duration_text = "♾️ Unlimited"
        else:
            duration_minutes = int(duration_value)
            await cq.answer(
                f"✅ Durasi {duration_minutes} menit dipilih!", show_alert=True
            )
            duration_text = f"{duration_minutes} menit"

        await cq.message.edit_text(
            f"><b>⏱️ Durasi: {duration_text}</b>\n"
            f"><b>🔄 Calculating total members...</b>"
        )

        message = pending_data["message"]
        replied = pending_data.get("replied")

        total_members = await client.get_chat_members_count(chat_id)
        if total_members == 0:
            del PENDING_MENTIONS[pending_key]
            return await cq.message.edit_text(
                "><b>⚠️ No valid members found to mention.</b>"
            )

        await cq.message.edit_text(
            f"><b>✅ Found {total_members} members to mention.</b>\n"
            f"<b>⏱️ Duration: {duration_text}</b>\n"
            f"<b>🚀 Starting mention process...</b>"
        )

        process = add_chat_process(chat_id, total_members, duration_minutes)

        if replied:
            await process_tagall_reply(client, message, replied, process)
        else:
            await process_tagall_text(client, message, process)

        del PENDING_MENTIONS[pending_key]

        final_process = get_chat_process(chat_id)
        if final_process:
            elapsed = (datetime.now(WIB) - final_process["start_time"]).seconds
            elapsed_minutes = elapsed / 60
            reply_markup = None
            if final_process["message_ids"]:
                reply_markup = build_delete_button(client.me.username, chat_id)

            status_text = "✅ Mention process completed!"
            if is_process_expired(final_process):
                status_text = "⏱️ Mention process stopped (time limit reached)!"

            duration_display = (
                "♾️ Unlimited"
                if final_process["duration_minutes"] is None
                else f"{final_process['duration_minutes']} minutes"
            )

            try:
                await cq.message.reply_text(
                    f"><b>{status_text}</b>\n"
                    f"<b>👥 Mentioned: {final_process['mentioned']} members</b>\n"
                    f"<b>⏭ Skipped: {final_process['skipped']} members</b>\n"
                    f"<b>📤 Batches sent: {final_process['batch_sent']}</b>\n"
                    f"<b>⏱ Duration: {elapsed_minutes:.1f} minutes / {duration_display}</b>",
                    reply_markup=reply_markup,
                )
                await cq.message.delete()
            except Exception:
                await cq.message.edit_text(
                    f"><b>{status_text}</b>\n"
                    f"<b>👥 Mentioned: {final_process['mentioned']} members</b>\n"
                    f"<b>⏭ Skipped: {final_process['skipped']} members</b>\n"
                    f"<b>📤 Batches sent: {final_process['batch_sent']}</b>\n"
                    f"<b>⏱ Duration: {elapsed_minutes:.1f} minutes / {duration_display}</b>",
                    reply_markup=reply_markup,
                )

        stop_chat_process(chat_id)

    except Exception as e:
        logger(__name__).error(f"Error in duration_callback: {e}")
        return await cq.answer(f"❌ Error: {str(e)}", show_alert=True)


@BOT.CALLBACK(r"^delete_mentions:(.+)$")
async def delete_mentions_callback(client, cq):
    logger(__name__).info(f"Data: {cq.data}")
    try:
        chat_id = int(cq.matches[0].group(1))
        process = get_chat_process(chat_id)
        if not process or not process["message_ids"]:
            await cq.answer(
                "❌ No messages to delete!\n\n⚠️ Please delete manually.",
                show_alert=True,
            )
            return await cq.message.delete()
        await cq.answer("🔄 Deleting mention messages...", show_alert=True)
        deleted_count = 0
        failed_count = 0
        for cid, mid in process["message_ids"]:
            try:
                await client.delete_messages(cid, mid)
                deleted_count += 1
            except Exception as e:
                logger(__name__).error(f"Failed to delete {cid}:{mid} - {e}")
                failed_count += 1
        await cq.message.delete()
        result_text = f"✅ Successfully deleted {deleted_count} messages"
        if failed_count > 0:
            result_text += f"\n⚠️ Failed to delete {failed_count} messages"
        await cq.answer(result_text, show_alert=True)
    except Exception as e:
        logger(__name__).error(f"Error in delete_mentions_callback: {e}")
        await cq.answer(f"❌ Error: {str(e)}", show_alert=True)
    remove_chat_process(chat_id)


async def utag_func(client, message):
    is_pro_group = await groupdb.is_pro(message.chat.id)
    if not is_pro_group:
        return await message.reply(
            "><b>⚠️ This feature is only available for pro groups.</b>"
        )
    process = get_chat_process(message.chat.id)
    if process and process["status"] == "running":
        elapsed = (datetime.now(WIB) - process["start_time"]).seconds
        remaining_text = ""
        if process["end_time"] is not None:
            remaining = (process["end_time"] - datetime.now(WIB)).seconds
            remaining_minutes = max(0, remaining / 60)
            remaining_text = (
                f"><b>⏳ Time remaining: {remaining_minutes:.1f} minutes</b>\n"
            )
        else:
            remaining_text = "><b>⏳ Duration: ♾️ Unlimited</b>\n"

        return await message.reply(
            f"><b>⚠️ Process Mention Members is Already running on this Chat.</b>\n"
            f"<b>📊 Progress: {process['mentioned']}/{process['total_members']} members</b>\n"
            f"<b>⏱ Running for: {elapsed}s</b>\n"
            f"{remaining_text}"
            f"><b>ℹ️ Use /batal to stop or /tagstatus for details.</b>"
        )

    replied = message.reply_to_message
    if len(message.command) < 2 and not replied:
        return await message.reply(
            "><b>⚠️ Please give me Text or Reply Message to Mention Members.</b>"
        )

    pending_key = f"{message.chat.id}_{message.from_user.id}"
    PENDING_MENTIONS[pending_key] = {
        "message": message,
        "replied": replied,
        "timestamp": datetime.now(WIB),
    }

    user_mention = await client.get_mention_from_user(message.from_user)
    return await message.reply(
        f"><b>Hi {user_mention} 👋</b>\n\n"
        f"><b>Anda ingin Saya mention Member dengan durasi berapa lama?</b>\n"
        f"<b>Silahkan pilih durasi dengan cara menekan tombol di bawah:</b>",
        reply_markup=build_duration_keyboard(),
    )


async def process_tagall_reply(client, message, replied, process):
    batch_size = 5
    delay_s = 3
    usernum = 0
    usertxt = ""
    chat_id = message.chat.id
    try:
        async for m in client.get_chat_members(chat_id):
            current_process = get_chat_process(chat_id)
            if not current_process or current_process["status"] != "running":
                break

            if is_process_expired(current_process):
                logger(__name__).info(f"Process expired for chat {chat_id}")
                break

            if m.user.is_deleted or m.user.is_bot or m.user.is_self:
                current_process["skipped"] += 1
                continue
            user = m.user
            user_mention = await client.get_mention_from_user(user)
            usernum += 1
            usertxt += f"\n<b>➾</b> {user_mention}"
            if usernum == batch_size:
                sent_msg = await send_reply_with_content(client, replied, usertxt)
                if sent_msg:
                    update_chat_process(
                        chat_id,
                        mentioned=current_process["mentioned"] + usernum,
                        batch_sent=current_process["batch_sent"] + 1,
                        message_ids=[(chat_id, sent_msg.id)],
                    )
                await asyncio.sleep(delay_s)
                usernum = 0
                usertxt = ""
        if usernum != 0:
            current_process = get_chat_process(chat_id)
            if current_process and not is_process_expired(current_process):
                sent_msg = await send_reply_with_content(client, replied, usertxt)
                if sent_msg and current_process:
                    update_chat_process(
                        chat_id,
                        mentioned=current_process["mentioned"] + usernum,
                        batch_sent=current_process["batch_sent"] + 1,
                        message_ids=[(chat_id, sent_msg.id)],
                    )
    except (FloodWait, FloodPremiumWait) as e:
        update_chat_process(chat_id, status="flood_wait")
        logger(__name__).warning(f"FloodWait in reply mode: {e.value}s")
        await asyncio.sleep(e.value)
        update_chat_process(chat_id, status="running")
    except Exception as e:
        logger(__name__).error(f"Error in process_tagall_reply: {e}")
        update_chat_process(chat_id, status="error")


async def process_tagall_text(client, message, process):
    batch_size = 5
    delay_s = 3
    usernum = 0
    usertxt = ""
    chat_id = message.chat.id
    try:
        text = await client.get_text(message)
        async for m in client.get_chat_members(chat_id):
            current_process = get_chat_process(chat_id)
            if not current_process or current_process["status"] != "running":
                break

            if is_process_expired(current_process):
                logger(__name__).info(f"Process expired for chat {chat_id}")
                break

            if m.user.is_deleted or m.user.is_bot or m.user.is_self:
                current_process["skipped"] += 1
                continue
            user = m.user
            user_mention = await client.get_mention_from_user(user)
            usernum += 1
            usertxt += f"\n<b>➾</b> {user_mention}"
            if usernum == batch_size:
                sent_msg = await client.send_message(
                    chat_id,
                    f"{text}\n{usertxt}",
                    disable_web_page_preview=True,
                    reply_markup=_add_store_button_to_markup(None),
                )
                if sent_msg:
                    update_chat_process(
                        chat_id,
                        mentioned=current_process["mentioned"] + usernum,
                        batch_sent=current_process["batch_sent"] + 1,
                        message_ids=[(chat_id, sent_msg.id)],
                    )
                await asyncio.sleep(delay_s)
                usernum = 0
                usertxt = ""
        if usernum != 0:
            current_process = get_chat_process(chat_id)
            if current_process and not is_process_expired(current_process):
                sent_msg = await client.send_message(
                    chat_id,
                    f"{text}\n{usertxt}",
                    disable_web_page_preview=True,
                    reply_markup=_add_store_button_to_markup(None),
                )
                if sent_msg and current_process:
                    update_chat_process(
                        chat_id,
                        mentioned=current_process["mentioned"] + usernum,
                        batch_sent=current_process["batch_sent"] + 1,
                        message_ids=[(chat_id, sent_msg.id)],
                    )
    except (FloodWait, FloodPremiumWait) as e:
        update_chat_process(chat_id, status="flood_wait")
        logger(__name__).warning(f"FloodWait in text mode: {e.value}s")
        await asyncio.sleep(e.value)
        update_chat_process(chat_id, status="running")
    except Exception as e:
        logger(__name__).error(f"Error in process_tagall_text: {e}")
        update_chat_process(chat_id, status="error")


async def send_reply_with_content(client, replied_msg, usertxt):
    chat_id = replied_msg.chat.id
    original_text = replied_msg.text or replied_msg.caption or ""
    reply_markup = replied_msg.reply_markup

    final_text = f"{original_text}\n{usertxt}" if original_text else f"{usertxt}"
    sent_message = None
    try:
        merged_markup = _add_store_button_to_markup(reply_markup)
        if replied_msg.photo:
            sent_message = await client.send_photo(
                chat_id=chat_id,
                photo=replied_msg.photo.file_id,
                caption=final_text,
                reply_markup=merged_markup,
            )
        elif replied_msg.video:
            sent_message = await client.send_video(
                chat_id=chat_id,
                video=replied_msg.video.file_id,
                caption=final_text,
                reply_markup=merged_markup,
            )
        elif replied_msg.document:
            sent_message = await client.send_document(
                chat_id=chat_id,
                document=replied_msg.document.file_id,
                caption=final_text,
                reply_markup=merged_markup,
            )
        elif replied_msg.audio:
            sent_message = await client.send_audio(
                chat_id=chat_id,
                audio=replied_msg.audio.file_id,
                caption=final_text,
                reply_markup=merged_markup,
            )
        elif replied_msg.voice:
            sent_message = await client.send_voice(
                chat_id=chat_id,
                voice=replied_msg.voice.file_id,
                caption=final_text,
                reply_markup=merged_markup,
            )
        elif replied_msg.video_note:
            sent_message = await client.send_video_note(
                chat_id=chat_id,
                video_note=replied_msg.video_note.file_id,
                reply_markup=merged_markup,
            )
            if usertxt.strip():
                await client.send_message(
                    chat_id=chat_id,
                    text=f"{usertxt}",
                    reply_markup=_add_store_button_to_markup(None),
                )
        elif replied_msg.sticker:
            sent_message = await client.send_sticker(
                chat_id=chat_id,
                sticker=replied_msg.sticker.file_id,
                reply_markup=merged_markup,
            )
            if usertxt.strip():
                await client.send_message(
                    chat_id=chat_id,
                    text=f"{usertxt}",
                    reply_markup=_add_store_button_to_markup(None),
                )
        elif replied_msg.animation:
            sent_message = await client.send_animation(
                chat_id=chat_id,
                animation=replied_msg.animation.file_id,
                caption=final_text,
                reply_markup=merged_markup,
            )
        elif replied_msg.poll:
            sent_message = await client.forward_messages(
                chat_id=chat_id, from_chat_id=chat_id, message_ids=replied_msg.id
            )
            if usertxt.strip():
                await client.send_message(
                    chat_id=chat_id,
                    text=f"{usertxt}",
                    reply_markup=_add_store_button_to_markup(None),
                )
        else:
            sent_message = await client.send_message(
                chat_id=chat_id,
                text=final_text,
                reply_markup=merged_markup,
            )

        await asyncio.sleep(1)
        return sent_message

    except (FloodWait, FloodPremiumWait) as e:
        logger(__name__).warning(f"FloodWait in send_reply: {e.value}s")
        await asyncio.sleep(e.value)
        return await send_reply_with_content(client, replied_msg, usertxt)
    except Exception as e:
        logger(__name__).error(f"Error in send_reply_with_content: {e}")
        try:
            sent_message = await client.send_message(
                chat_id=chat_id,
                text=f"{usertxt}",
                reply_markup=_add_store_button_to_markup(None),
            )
            return sent_message
        except Exception as fallback_error:
            logger(__name__).error(f"Fallback also failed: {fallback_error}")
            return None


async def tagstatus_func(client, message):
    is_pro_group = await groupdb.is_pro(message.chat.id)
    if not is_pro_group:
        return await message.reply(
            "><b>⚠️ This feature is only available for pro groups.</b>"
        )
    process = get_chat_process(message.chat.id)
    if not process:
        return await message.reply("><b>ℹ️ No mention process found in this chat.</b>")

    elapsed = (datetime.now(WIB) - process["start_time"]).seconds
    elapsed_minutes = elapsed / 60

    remaining_text = ""
    duration_text = ""
    if process.get("duration_minutes") is None:
        remaining_text = "<b>⏳ Remaining Time:</b> ♾️ Unlimited\n"
        duration_text = "<b>⏰ Duration Set:</b> ♾️ Unlimited\n"
    else:
        remaining = (process["end_time"] - datetime.now(WIB)).seconds
        remaining_minutes = max(0, remaining / 60)
        remaining_text = f"<b>⏳ Remaining Time:</b> {remaining_minutes:.1f} minutes\n"
        duration_text = (
            f"<b>⏰ Duration Set:</b> {process.get('duration_minutes', 0)} minutes\n"
        )

    progress_percentage = (
        (process["mentioned"] / process["total_members"] * 100)
        if process["total_members"] > 0
        else 0
    )
    bar_length = 10
    filled = int(bar_length * progress_percentage / 100)
    bar = "█" * filled + "░" * (bar_length - filled)
    status_emoji = {
        "running": "🟢",
        "flood_wait": "🟡",
        "error": "🔴",
        "cancelled": "⚫",
        "stopped": "⚪",
    }
    status_text = (
        f"><b>📊 Mention Process Status</b>\n\n"
        f"<blockquote expandable>"
        f"<b>Status:</b> {status_emoji.get(process['status'], '⚪')} {process['status'].upper()}\n"
        f"<b>Progress:</b> {bar} {progress_percentage:.1f}%\n\n"
        f"<b>👥 Total Members:</b> {process['total_members']}\n"
        f"<b>✅ Mentioned:</b> {process['mentioned']}\n"
        f"<b>⏭ Skipped:</b> {process['skipped']}\n"
        f"<b>📤 Batches Sent:</b> {process['batch_sent']}\n"
        f"<b>📨 Messages Sent:</b> {len(process['message_ids'])}\n\n"
        f"<b>⏱ Elapsed Time:</b> {elapsed_minutes:.1f} minutes\n"
        f"{remaining_text}"
        f"{duration_text}"
        f"<b>🕐 Started At:</b> {process['start_time'].strftime('%H:%M:%S')}\n"
        f"<b>🔄 Last Update:</b> {process['last_update'].strftime('%H:%M:%S')}"
        f"</blockquote>"
    )
    reply_markup = None
    if process["message_ids"]:
        reply_markup = build_delete_button(client.me.username, message.chat.id)
    return await message.reply(status_text, reply_markup=reply_markup)


async def cantag_func(client, message):
    is_pro_group = await groupdb.is_pro(message.chat.id)
    if not is_pro_group:
        return await message.reply(
            "><b>⚠️ This feature is only available for pro groups.</b>"
        )
    process = get_chat_process(message.chat.id)
    if not process:
        return await message.reply(
            "><b>⚠️ Tagall process is not running in this chat!</b>"
        )

    if process["status"] != "running":
        return await message.reply("><b>⚠️ Tagall process is not currently running!</b>")

    update_chat_process(message.chat.id, status="cancelled")
    elapsed = (datetime.now(WIB) - process["start_time"]).seconds
    elapsed_minutes = elapsed / 60

    duration_display = (
        "♾️ Unlimited"
        if process.get("duration_minutes") is None
        else str(process.get("duration_minutes", 0))
    )

    reply_markup = None
    if process["message_ids"]:
        bot_info = await client.get_me()
        reply_markup = build_delete_button(bot_info.username, message.chat.id)
    await message.reply(
        f"><b>🛑 Mention process has been cancelled!</b>\n\n"
        f"<blockquote expandable>"
        f"<b>📊 Summary:</b>\n"
        f"<b>👥 Mentioned:</b> {process['mentioned']}/{process['total_members']} members\n"
        f"<b>⏭ Skipped:</b> {process['skipped']} members\n"
        f"<b>📤 Batches Sent:</b> {process['batch_sent']}\n"
        f"<b>📨 Messages Sent:</b> {len(process['message_ids'])}\n"
        f"<b>⏱ Duration:</b> {elapsed_minutes:.1f} minutes / {duration_display}"
        f"</blockquote>",
        reply_markup=reply_markup,
    )

    stop_chat_process(message.chat.id)
