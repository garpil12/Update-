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
        try:
            await message.delete()
        except MessageDeleteForbidden:
            pass
        except RPCError as e:
            logger(__name__).warning(f"Failed delete message: {e}")

        if proses:
            try:
                await proses.delete()
            except RPCError as e:
                logger(__name__).warning(f"Failed delete proses: {e}")

        notification_text = f"><b>{prefix}</b>\n\n{text}"
        notif = await client.send_message(message.chat.id, notification_text)

        await asyncio.sleep(duration)

        try:
            await notif.delete()
        except RPCError as e:
            logger(__name__).warning(f"Failed delete notif: {e}")

        return True

    except Exception as e:
        logger(__name__).error(f"Notification error: {e}")
        return False
