from dataclasses import dataclass, field
from typing import List

from pyrogram.errors import PeerIdInvalid

from config import BROADCAST_STATUS
from loggers import logger
from main.database_sqlite import groupdb


@dataclass
class BroadcastResult:
    total_groups: int
    successful_count: int = 0
    failed_count: int = 0
    failed_pro: List[int] = field(default_factory=list)
    failed_non_pro: List[int] = field(default_factory=list)
    left_groups: List[int] = field(default_factory=list)


class BroadcastManager:
    def __init__(self, client):
        self.client = client
        self.max_retries = 3

    async def forward_to_group(
        self, group_id: int, from_chat_id: int, message_id: int
    ) -> bool:
        try:
            await self.client.forward_messages(
                chat_id=int(group_id),
                from_chat_id=int(from_chat_id),
                message_ids=int(message_id),
            )
            return True
        except PeerIdInvalid:
            await groupdb.remove_served_group(group_id)
            logger(__name__).error(f"Error forwarding to {group_id}")
            logger(__name__).error(f"{group_id} Has been deleted from Database.")
            return False
        except Exception as e:
            logger(__name__).error(f"Error forwarding to {group_id}: {e}")
            return False

    async def leave_group_safe(self, group_id: int) -> bool:
        try:
            await self.client.leave_chat(int(group_id))
            return True
        except PeerIdInvalid:
            await groupdb.remove_served_group(group_id)
            logger(__name__).error(f"Error Leaving {group_id}")
            logger(__name__).error(f"{group_id} Has been deleted from Database.")
            return False
        except Exception as e:
            logger(__name__).error(f"Error leaving group {group_id}: {e}")
            return False

    async def process_broadcast(
        self, group_ids: List[int], original_chat_id: int, message_id: int
    ) -> BroadcastResult:
        result = BroadcastResult(total_groups=len(group_ids))

        for group_id in group_ids:
            is_pro_group = await groupdb.is_pro(group_id)
            success = await self.forward_to_group(
                int(group_id), original_chat_id, message_id
            )

            if success:
                result.successful_count += 1
            else:
                result.failed_count += 1

                if is_pro_group:
                    result.failed_pro.append(group_id)
                else:
                    result.failed_non_pro.append(group_id)

                    if await self.leave_group_safe(group_id):
                        result.left_groups.append(group_id)

        return result

    async def send_with_retry(self, user_id: int, text: str) -> bool:
        for attempt in range(self.max_retries):
            try:
                await self.client.send_message(chat_id=user_id, text=text)
                return True
            except Exception as e:
                logger(__name__).error(
                    f"Error sending message (attempt {attempt + 1}/{self.max_retries}): {e}"
                )
                if attempt == self.max_retries - 1:
                    return False
        return False


class BroadcastReportFormatter:
    @staticmethod
    def format_report(result: BroadcastResult) -> str:
        report = [
            "><b>📡 Broadcast complete!</b>\n\n",
            f"><b>👥 Total groups:</b> {result.total_groups}",
            f"><b>✅ Successful:</b> {result.successful_count}",
            f"><b>❌ Failed:</b> {result.failed_count}",
        ]

        if result.failed_pro:
            report.append(
                f"\n><b>⚠️ Failed Pro Groups ({len(result.failed_pro)}):</b>\n"
                f"<code>{'\n '.join(map(str, result.failed_pro))}</code>"
            )

        if result.failed_non_pro:
            report.append(
                f"\n><b>🚫 Failed Non-Pro Groups ({len(result.failed_non_pro)}):</b>\n"
                f"<code>{'\n '.join(map(str, result.failed_non_pro))}</code>"
            )

        if result.left_groups:
            report.append(
                f"\n><b>🚶‍♂️ Left Groups ({len(result.left_groups)}):</b>\n"
                f"<code>{'\n '.join(map(str, result.left_groups))}</code>"
            )

        return "\n".join(report)


async def broadcast_func(client, message):
    user_id = message.from_user.id
    try:
        BROADCAST_STATUS[user_id] = True
        return await message.reply(
            "><b>📡 Anda telah masuk mode broadcast.</b>\n\n><b>Silahkan kirim/teruskan pesan yang ingin Anda kirim ke semua grup.</b>"
        )
    except Exception as e:
        logger(__name__).error(f"Error broadcast_func: {e}")
        BROADCAST_STATUS[user_id] = False
        return await message.reply(
            f"><b>Terjadi kesalahan saat memulai mode broadcast:</b>\n\n<pre><code>{e}</code></pre>"
        )


async def broadcaststart_func(client, message):
    user_id = message.from_user.id
    if user_id not in BROADCAST_STATUS or not BROADCAST_STATUS[user_id]:
        return
    group_ids = await groupdb.get_list_served_groups()
    if not group_ids:
        if user_id in BROADCAST_STATUS:
            del BROADCAST_STATUS[user_id]
        return await message.reply(
            "><b>Tidak ada grup yang tersedia untuk disiarkan.</b>"
        )
    proses = await message.reply("><b>📡 Memproses broadcast ..</b>")
    try:
        broadcast_manager = BroadcastManager(client)
        formatter = BroadcastReportFormatter()

        result = await broadcast_manager.process_broadcast(
            group_ids, message.chat.id, message.id
        )

        broadcast_report = formatter.format_report(result)
        await broadcast_manager.send_with_retry(user_id, broadcast_report)

    except Exception as e:
        logger(__name__).error(f"Error broadcaststart_func: {e}")
        try:
            await client.send_message(
                user_id, "❌ Terjadi kesalahan saat melakukan broadcast."
            )
        except Exception:
            pass

    finally:
        if user_id in BROADCAST_STATUS:
            del BROADCAST_STATUS[user_id]
        return await proses.delete()
