from pyrogram.errors import PeerIdInvalid, UserNotParticipant

from main.database_sqlite import groupdb
from main.utilities import command_parser, notification


async def leave_func(client, message):
    chat_id = message.chat.id
    is_pro_group = await groupdb.is_pro(chat_id)

    if is_pro_group:
        return await notification(
            client, message, None, "> ❌ You can't leave a pro group."
        )

    group_id = command_parser(message)

    if not group_id:
        return await notification(
            client,
            message,
            None,
            "> ⚠️ Please provide a valid group ID or username.\n\nUsage: <code>/leave [group_id|@username]</code>",
        )

    try:
        await client.leave_chat(group_id)
        return await notification(
            client, message, None, f"> ✅ Successfully left the group <b>{group_id}</b>"
        )

    except PeerIdInvalid:
        return await notification(
            client,
            message,
            None,
            f"> ❌ Invalid group ID or username: <code>{group_id}</code>",
        )

    except UserNotParticipant:
        return await notification(
            client, message, None, f"> ⚠️ Bot is not a member of <code>{group_id}</code>"
        )

    except Exception as e:
        return await notification(
            client,
            message,
            None,
            f"> ❌ Error occurred while leaving <code>{group_id}</code>\n<code>{e}</code>",
        )
