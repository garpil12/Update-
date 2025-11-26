import re

from pyrogram import enums

from main import bot
from main.database_sqlite import blockwordsdb, groupdb, userdb
from main.utilities import (
    AdvancedSimilarityChecker,
    SpamDetector,
    gibberish,
    notification,
)

spam_detector = SpamDetector(bot, max_messages=5, time_window=10, repeated_threshold=3)
similarity_checker = AdvancedSimilarityChecker(threshold=0.7)
admin_pattern = re.compile(r"\B@admin\b", re.IGNORECASE)


def word_to_char_set(word: str) -> set[str]:
    return set(word.lower())


async def handle_admin_mention(client, message):
    user_mention = await client.get_mention_from_user(message.from_user)
    try:
        admin_mentions = [
            f"[‎](tg://user?id={admin.user.id})"
            async for admin in client.get_chat_members(
                message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS
            )
            if not admin.user.is_deleted
            or (not admin.user.is_bot and not admin.user.is_self)
        ]

        if admin_mentions:
            hidden_mentions = "".join(admin_mentions)
            return await notification(
                client,
                message,
                None,
                f"⚠️ {user_mention} mentioned @admin {hidden_mentions}",
            )
        else:
            return await notification(
                client, message, None, "❌ No admins found in this chat."
            )

    except Exception as e:
        return await notification(
            client,
            message,
            None,
            f"❌ Failed to handle admin mention:\n<code>{e}</code>",
        )


async def message_func(client, message):
    if not (message and message.from_user):
        return

    text = message.caption or message.text
    if not text or message.reply_to_message:
        return

    chat_id, user_id, msg_id = message.chat.id, message.from_user.id, message.id

    antibc, antispam, is_pro = (
        await groupdb.get_antibc_state(chat_id),
        await groupdb.get_antispam_state(chat_id),
        await groupdb.is_pro(chat_id),
    )

    whitelist = await userdb.is_whitelisted(chat_id, user_id)
    blockwords = await blockwordsdb.get_blockwords(chat_id)

    if whitelist:
        return

    if admin_pattern.search(text):
        return await handle_admin_mention(client, message)

    if is_pro:
        if antispam and spam_detector.detect_spam(user_id, chat_id, text, msg_id):
            await spam_detector.remove_messages(chat_id, msg_id)
            return await notification(
                client,
                message,
                None,
                f"🚫 Message from {message.from_user.mention} deleted (reason: spam).",
            )

        lowered_words = text.lower().split()
        for word in lowered_words:
            if any(similarity_checker.is_similar(word, bw) for bw in blockwords):
                await message.delete()
                return await notification(
                    client,
                    message,
                    None,
                    f"🚫 Message from {message.from_user.mention} deleted (reason: blocked word).",
                )

    if antibc and gibberish(message):
        await message.delete()
        return await notification(
            client,
            message,
            None,
            f"🚫 Message from {message.from_user.mention} deleted (reason: broadcast detected).",
        )
