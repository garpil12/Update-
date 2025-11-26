from main.database_sqlite import groupdb
from main.utilities import command_parser, notification

__MODULE__ = "Antibcast"
__DESCRIPTION__ = "Enable or disable anti-broadcast system in group. If enabled, bot will delete messages that indicate a broadcast message."
__COMMANDS__ = """
🤖 <code>/antibc on</code>
📚 To enable anti-broadcast in your group.
🤖 <code>/antibc off</code>
📚 To disable anti-broadcast in your group.
"""
__ISPRO__ = False


async def antibc_func(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    if not await groupdb.get_group(chat_id):
        await groupdb.add_free(chat_id)

    command = (command_parser(message) or "").lower()

    if command not in ["on", "off"]:
        return await notification(
            client,
            message,
            message,
            "⚠️ Invalid command.\n\nUse:\n- <b>/antibc on</b> to enable\n- <b>/antibc off</b> to disable.",
            prefix="❕ Info",
        )

    state = command == "on"
    run_antibc = await groupdb.set_antibc_state(chat_id, state)

    if run_antibc:
        return await notification(
            client,
            message,
            message,
            f"✅ Anti-broadcast has been <b>{'enabled' if state else 'disabled'}</b> for <b>{chat_title}</b>.",
            prefix="🔧 Updated",
        )
    else:
        return await notification(
            client,
            message,
            message,
            f"ℹ️ Anti-broadcast is already <b>{'enabled' if state else 'disabled'}</b> for <b>{chat_title}</b>.",
            prefix="ℹ️ Info",
        )
