import re

from MukeshAPI import api

from main.database_sqlite import groupdb
from main.utilities import command_parser, notification

__MODULE__ = "AI"
__DESCRIPTION__ = "Generate text using AI. The AI model is powered by Gemini."
__COMMANDS__ = """
🤖 <code>/aigpt [text]</code>
📚 To generate answer using ChatGPT AI
🤖 <code>/aigemini [text]</code>
📚 To generate answer using Gemini AI
🤖 <code>/aiblackbox [text]</code>
📚 To generate answer using Blackbox AI
"""
__ISPRO__ = True


async def chatgpt_func(client, message):
    chat_id = message.chat.id
    if not await groupdb.is_pro(chat_id):
        return await notification(
            client,
            message,
            message,
            "This feature is only available for pro groups.",
            prefix="⚠️ Warning",
        )

    prompt = command_parser(message)
    if not prompt:
        return await notification(
            client, message, message, "Please provide a prompt.", prefix="⚠️ Warning"
        )

    result = await message.reply("⏳ Generating response...")
    try:
        response = api.chatgpt(prompt)
        if isinstance(response, dict) and "results" in response:
            await result.edit(f"{response['results']}\n\n © @{client.me.username}")
        else:
            await result.edit(
                f"Unexpected response format: {response}\n\n © @{client.me.username}"
            )
    except Exception as e:
        return await notification(
            client, message, result, f"Error occurred: {e}", prefix="❌ Error"
        )


async def gemini_func(client, message):
    chat_id = message.chat.id
    if not await groupdb.is_pro(chat_id):
        return await notification(
            client,
            message,
            message,
            "This feature is only available for pro groups.",
            prefix="⚠️ Warning",
        )

    prompt = command_parser(message)
    if not prompt:
        return await notification(
            client, message, message, "Please provide a prompt.", prefix="⚠️ Warning"
        )

    result = await message.reply("⏳ Generating response...")
    try:
        response = api.gemini(prompt)
        if isinstance(response, dict) and "results" in response:
            await result.edit(f"{response['results']}\n\n © @{client.me.username}")
        else:
            await result.edit(
                f"Unexpected response format: {response}\n\n © @{client.me.username}"
            )
    except Exception as e:
        return await notification(
            client, message, result, f"Error occurred: {e}", prefix="❌ Error"
        )


async def blackbox_func(client, message):
    chat_id = message.chat.id
    if not await groupdb.is_pro(chat_id):
        return await notification(
            client,
            message,
            message,
            "This feature is only available for pro groups.",
            prefix="⚠️ Warning",
        )

    prompt = command_parser(message)
    if not prompt:
        return await notification(
            client, message, message, "Please provide a prompt.", prefix="⚠️ Warning"
        )

    result = await message.reply("⏳ Generating response...")
    try:
        response = api.blackbox(prompt)
        if isinstance(response, dict) and "results" in response:
            cleaned_response = re.sub(
                r"\$@\$v=undefined-rv1\$@\$", "", response["results"]
            )
            await result.edit(f"{cleaned_response}\n\n © @{client.me.username}")
        else:
            await result.edit(
                f"Unexpected response format: {response}\n\n © @{client.me.username}"
            )
    except Exception as e:
        return await notification(
            client, message, result, f"Error occurred: {e}", prefix="❌ Error"
        )
