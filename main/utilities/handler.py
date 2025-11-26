import asyncio

from pyrogram import enums, filters
from pyrogram.errors import FloodPremiumWait, FloodWait

from config import OWNER_IDS
from main import bot
from main.database_sqlite import groupdb, userdb


class BOT:
    @staticmethod
    def COMMAND(command, extra_filter=None):
        def wrapper(func):
            message_filters = (
                filters.command(command) & extra_filter
                if extra_filter
                else filters.command(command)
            )

            @bot.on_message(message_filters)
            @BOT.DATABASE
            async def wrapped_func(client, message):
                return await func(client, message)

            return wrapped_func

        return wrapper

    @staticmethod
    def DATABASE(func):
        async def wrapper(client, message):
            if not message:
                return

            user = message.from_user or message.sender_chat
            chat = message.chat
            if not user or not chat:
                return

            user_id = getattr(user, "id", None)
            chat_id = getattr(chat, "id", None)
            chat_type = getattr(chat, "type", None)

            if not chat_id:
                return

            if chat_type == enums.ChatType.PRIVATE and user_id:
                if user_id:
                    await userdb.add_served_user(user_id)
            elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
                if chat_id:
                    await groupdb.add_served_group(chat_id)

            return await func(client, message)

        return wrapper

    @staticmethod
    def REGEX(command):
        def wrapper(func):
            # @BOT.FLOOD_HANDLER
            @bot.on_message(filters.regex(command))
            async def wrapped_func(client, message):
                return await func(client, message)

            return wrapped_func

        return wrapper

    @staticmethod
    def FLOOD_HANDLER(func):
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except (FloodWait, FloodPremiumWait) as e:
                await asyncio.sleep(e.value)
                return await func(*args, **kwargs)

        return wrapper

    @staticmethod
    def NONOWNER(func):
        async def function(client, message):
            user = message.from_user if message.from_user else message.sender_chat
            if not user:
                return
            user_id = user.id
            if user_id not in OWNER_IDS:
                return await func(client, message)

        return function

    @staticmethod
    def NONADMIN(func):
        async def wrapper(client, message):
            user = message.from_user or message.sender_chat
            if not user:
                return
            if user.id in OWNER_IDS or user.id in await client.admin_list(message):
                return
            return await func(client, message)

        return wrapper

    @staticmethod
    def ONLY_GROUP(func):
        async def function(client, message):
            if message.chat.type not in [
                enums.ChatType.GROUP,
                enums.ChatType.SUPERGROUP,
            ]:
                return await message.reply(
                    "><b>Perintah ini hanya bisa digunakan di grup.</b>"
                )
            return await func(client, message)

        return function

    @staticmethod
    def ADMIN(func):
        async def wrapper(client, message):
            user = message.from_user if message.from_user else message.sender_chat
            if not user:
                return
            user_id = user.id
            admin_lists = await client.admin_list(message)
            if user_id in admin_lists or user_id in OWNER_IDS:
                return await func(client, message)

        return wrapper

    @staticmethod
    def ONMESSAGE(filter=None):
        def wrapper(func):
            message_filters = filter

            # @BOT.FLOOD_HANDLER
            @bot.on_message(message_filters)
            async def wrapped_func(client, message):
                return await func(client, message)

            return wrapped_func

        return wrapper

    @staticmethod
    def CALLBACK(command):
        def wrapper(func):
            # @BOT.FLOOD_HANDLER
            @bot.on_callback_query(filters.regex(command))
            async def wrapped_func(client, message):
                return await func(client, message)

            return wrapped_func

        return wrapper

    @staticmethod
    def OWNER(func):
        async def function(client, message):
            user = message.from_user if message.from_user else message.sender_chat
            if user and user.id in OWNER_IDS:
                return await func(client, message)

        return function

