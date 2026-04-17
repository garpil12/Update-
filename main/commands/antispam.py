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

    print("\n[ANTISPAM DEBUG] =====================")
    print("[DEBUG 1] TRIGGERED")
    print("[DEBUG 2] chat_id =", chat_id)

    try:
        # PRO CHECK
        pro = await groupdb.is_pro(chat_id)
        print("[DEBUG 3] is_pro =", pro)

        if not pro:
            print("[DEBUG 4] BLOCKED (NOT PRO)")
            return await message.reply(
                "><b>Antispam feature is only available for pro groups</b>"
            )

        args = client.get_arg(message)
        cmd = (args or "").lower()

        print("[DEBUG 5] args =", args)
        print("[DEBUG 6] cmd =", cmd)

        ALLOWED_ARGS = ["on", "enable", "off", "disable"]

        if cmd not in ALLOWED_ARGS:
            print("[DEBUG 7] INVALID CMD")
            return await message.reply(
                "><b>Invalid argument!</b>"
            )

        print("[DEBUG 8] sending processing message")
        proses = await message.reply(
            f"><b>Processing AntiSpam {cmd}...</b>"
        )

        print("[DEBUG 9] get_chat() start")
        chat = await client.get_chat(chat_id)
        chat_title = chat.title
        print("[DEBUG 10] chat_title =", chat_title)

        print("[DEBUG 11] checking current state")
        current_state = await groupdb.get_antispam_state(chat_id)
        print("[DEBUG 11B] current_state =", current_state)

        # ENABLE
        if cmd in ["on", "enable"]:
            print("[DEBUG 12] ENABLE FLOW")

            if current_state:
                print("[DEBUG 13] already enabled")
                return await notification(
                    client,
                    message,
                    proses,
                    f"><b>Antispam already ENABLED in {chat_title}</b>",
                    3
                )

            print("[DEBUG 14] writing DB TRUE")
            ok = await groupdb.set_antispam_state(chat_id, True)
            print("[DEBUG 15] DB RESULT =", ok)

            return await notification(
                client,
                message,
                proses,
                f"><b>Antispam ENABLED in {chat_title}</b>",
                4
            )

        # DISABLE
        print("[DEBUG 16] DISABLE FLOW")

        if not current_state:
            print("[DEBUG 17] already disabled")
            return await notification(
                client,
                message,
                proses,
                f"><b>Antispam already DISABLED in {chat_title}</b>",
                3
            )

        print("[DEBUG 18] writing DB FALSE")
        ok = await groupdb.set_antispam_state(chat_id, False)
        print("[DEBUG 19] DB RESULT =", ok)

        return await notification(
            client,
            message,
            proses,
            f"><b>Antispam DISABLED in {chat_title}</b>",
            4
        )

    except Exception as e:
        print("[ANTISPAM ERROR]", e)
        return await message.reply(f"❌ ERROR: {e}")
