from main.database_sqlite import blockwordsdb, groupdb
from main.utilities import command_parser, notification

__MODULE__ = "Blockword"
__DESCRIPTION__ = "Add or remove text from blocklist in this group. If a user sends a message that contains the text in the blocklist, the message will be deleted."
__COMMANDS__ = """
🤖 <code>/blockword [text] </code>
📚 Add words to blockword list.
🤖 <code>/unblockword [text] </code>
📚 Remove words from blockword list.
🤖 <code>/blockwords</code>
📚 List all blocked words in this group.
🤖 <code>/checkword</code>
📚 Check this words this group blocked words.
"""
__ISPRO__ = True


async def add_blockword(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    is_pro = await groupdb.is_pro(chat_id)
    if not is_pro:
        return await notification(
            client,
            message,
            message,
            f"Blocklist feature is only available for pro groups. {chat_title} is currently a free group.",
            prefix="⚠️ Warning",
        )

    word = command_parser(message)
    if not word:
        return await notification(
            client,
            message,
            message,
            "Please provide a word to block.",
            prefix="⚠️ Warning",
        )

    success = await blockwordsdb.add_blockword(chat_id, word)
    if success:
        return await notification(
            client,
            message,
            message,
            f"<b>{word}</b> has been added to {chat_title} blocklist.",
            prefix="✅ Success",
        )
    else:
        return await notification(
            client,
            message,
            message,
            f"<b>{word}</b> is already in {chat_title} blocklist.",
            prefix="⚠️ Info",
        )


async def remove_blockword(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    word = command_parser(message)
    if not word:
        return await notification(
            client,
            message,
            message,
            "Please provide a word to unblock.",
            prefix="⚠️ Warning",
        )

    success = await blockwordsdb.remove_blockword(chat_id, word)
    if success:
        return await notification(
            client,
            message,
            message,
            f"<b>{word}</b> has been removed from {chat_title} blocklist.",
            prefix="✅ Success",
        )
    else:
        return await notification(
            client,
            message,
            message,
            f"<b>{word}</b> is not in the {chat_title} blocklist.",
            prefix="⚠️ Info",
        )


async def list_blockwords(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    blockwords = await blockwordsdb.get_blockwords(chat_id)
    if blockwords:
        word_list = ", ".join(blockwords)
        return await client.send_message(
            chat_id, f"📚 Blocked words in <b>{chat_title}</b>:\n> {word_list}"
        )
    else:
        return await notification(
            client,
            message,
            message,
            f"There are no blocked words in {chat_title} group.",
            prefix="ℹ️ Info",
        )


async def check_blockword(client, message):
    chat_id = message.chat.id
    chat = await client.get_chat(chat_id)
    chat_title = chat.title

    word = command_parser(message)
    if not word:
        return await notification(
            client,
            message,
            message,
            "Please provide a word to check.",
            prefix="⚠️ Warning",
        )

    is_blocked = await blockwordsdb.is_blocked(chat_id, word)
    if is_blocked:
        return await notification(
            client,
            message,
            message,
            f"<b>{word}</b> is blocked in {chat_title} group.",
            prefix="🚫 Blocked",
        )
    else:
        return await notification(
            client,
            message,
            message,
            f"<b>{word}</b> is not blocked in {chat_title} group.",
            prefix="✅ Allowed",
        )
