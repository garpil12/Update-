from main.database_sqlite import groupdb
from main.utilities import notification

__MODULE__ = "Antispam"
__DESCRIPTION__ = "Enable or disable anti-spam system in group. If enabled, bot will delete spamming messages."
__COMMANDS__ = """
🤖 <code>/antispam on</code>
📚 To enable anti-spam in your group.
🤖 <code>/antispam off</code>
📚 To disable anti-spam in your group.
"""
__ISPRO__ = True


async def antispam_func(client, message):
    chat_id = message.chat.id
    if not await groupdb.is_pro(chat_id):
        return await message.reply(
            "><b>Antispam feature is only available for pro groups</b>"
        )
    args = client.get_arg(message)
    cmd = args.lower()
    ALLOWED_ARGS = ["on", "enable", "off", "disable"]
    if not args or cmd not in ALLOWED_ARGS:
        return await message.reply(
            "><b>Please Give me a Valid Argument!</b>\n\n><b>Example:</b>\n><code>/antispam on</code> to enable or <code>/antispam off</code> to disable.",
        )

    proses = await message.reply(f"><b>Process change AntiSpam to <i>{cmd}<i>..</b>")
    chat = await client.get_chat(chat_id)
    chat_title = chat.title
    if cmd in ["on", "enable"]:
        success_text = f"><b>Antispam is enabled for {chat_title}</b>"
        failed_text = f"><b>Antispam is already enabled for {chat_title}</b>"
        runantibc = await groupdb.set_antispam_state(chat_id, True)
        if runantibc:
            return await notification(client, message, proses, success_text, 4)
        else:
            return await notification(client, message, proses, failed_text, 3)
    elif cmd in ["off", "disable"]:
        success_text = f"><b>Antispam is disabled for {chat_title}</b>"
        failed_text = f"><b>Antispam is already disabled for {chat_title}</b>"
        runantibc = await groupdb.set_antispam_state(chat_id, False)
        if runantibc:
            return await notification(client, message, proses, success_text, 5)
        else:
            return await notification(client, message, proses, failed_text, 3)

