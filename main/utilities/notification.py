import asyncio
from typing import Optional
from pyrogram.errors import MessageDeleteForbidden, RPCError
from pyrogram.types import Message
from loggers import logger


async def notification(
    client,
    message: Message,
    proses: Optional[Message],
    text: str,
    duration: int = 2,
    prefix: str = "⚠️ Notification",
) -> bool:
    try:
        # hapus message user (kalau bisa)
        try:
            await message.delete()
        except MessageDeleteForbidden:
            pass
        except RPCError as e:
            logger(__name__).warning(f"Failed delete message: {e}")

        # hapus pesan proses (kalau ada)
        if proses:
            try:
                await proses.delete()
            except RPCError as e:
                logger(__name__).warning(f"Failed delete proses: {e}")

        # format text
        notification_text = f"<b>{prefix}</b>\n\n{text}"

        # ✔ FIX UTAMA: reply ke chat yang sama (bukan send_message spam)
        notif = await message.reply(notification_text, quote=False)

        await asyncio.sleep(duration)

        # hapus notif sementara
        try:
            await notif.delete()
        except RPCError as e:
            logger(__name__).warning(f"Failed delete notif: {e}")

        return True

    except Exception as e:
        logger(__name__).error(f"Notification error: {e}")
        return False
