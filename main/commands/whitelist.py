from main.database_sqlite import groupdb, userdb
from main.utilities import notification

__MODULE__ = "Whiteuser"
__DESCRIPTION__ = "Add or remove users from the whitelist users. Whitelisted users are exempted from group restrictions."
__COMMANDS__ = """
🤖 <code>/addwhite [reply/mention/user_id]</code>
📚 Add user to the whitelist users.
🤖 <code>/remwhite [reply/mention/user_id]</code>
📚 Remove user from the whitelist users.
"""
__ISPRO__ = True


async def add_whitelist_func(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    is_pro = await groupdb.is_pro(chat_id)
    if not is_pro:
        return await notification(
            client,
            message,
            None,
            "⚠️ Whitelist feature is only available for pro groups.",
        )

    user_id, _ = await client.extract_user_and_reason(message)
    if not user_id:
        return await notification(
            client,
            message,
            None,
            "❌ Please mention a user, reply to their message, or provide a valid user ID.",
        )

    user_mention = await client.get_mention_from_user_id(user_id)
    try:
        added = await userdb.add_to_whitelist(chat_id, user_id)
        if added:
            return await notification(
                client,
                message,
                None,
                f"✅ {user_mention} has been added to {chat_title} whitelist.",
            )
        else:
            return await notification(
                client,
                message,
                None,
                f"⚠️ {user_mention} is already in {chat_title} whitelist.",
            )
    except Exception as e:
        return await notification(
            client,
            message,
            None,
            f"❌ Failed to add user to whitelist:\n<code>{e}</code>",
        )


async def remove_whitelist_func(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    is_pro = await groupdb.is_pro(chat_id)
    if not is_pro:
        return await notification(
            client,
            message,
            None,
            "⚠️ Whitelist feature is only available for pro groups.",
        )

    user_id, _ = await client.extract_user_and_reason(message)
    if not user_id:
        return await notification(
            client,
            message,
            None,
            "❌ Please mention a user, reply to their message, or provide a valid user ID.",
        )

    user_mention = await client.get_mention_from_user_id(user_id)
    try:
        removed = await userdb.remove_from_whitelist(chat_id, user_id)
        if removed:
            return await notification(
                client,
                message,
                None,
                f"✅ {user_mention} has been removed from {chat_title} whitelist.",
            )
        else:
            return await notification(
                client,
                message,
                None,
                f"⚠️ {user_mention} is not in {chat_title} whitelist.",
            )
    except Exception as e:
        return await notification(
            client,
            message,
            None,
            f"❌ Failed to remove user from whitelist:\n<code>{e}</code>",
        )
