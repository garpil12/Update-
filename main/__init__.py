import asyncio
import html
import platform
import sys
from datetime import datetime
from importlib import import_module
from typing import Callable, List, Optional, Union

import psutil
import pyrogram
from pyrogram import enums
from pyrogram import filters as Filters
from pyrogram import types
from pyrogram.errors import FloodWait, PeerIdInvalid, RPCError
from pyrogram.handlers import CallbackQueryHandler, MessageHandler
from pyrogram.types import (
    BotCommand,
    BotCommandScopeAllChatAdministrators,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
    BotCommandScopeChatMember,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from clients.baseclient import BaseClient
from config import (
    API_HASH,
    API_ID,
    APP_VERSION,
    BANNER_IMG_URL,
    BOT_ID,
    BOT_NAME,
    BOT_TOKEN,
    HELP_COMMANDS,
    LOG_GROUP_ID,
    OWNER_IDS,
)
from loggers import logger
from main.database_sqlite import groupdb


class Bot(BaseClient):
    def __init__(self, **kwargs):
        super().__init__(
            name="Bot",
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=BOT_TOKEN,
            in_memory=False,
            plugins={"root": "main.callbacks"},
            **kwargs,
        )

        self.id: Optional[int] = None
        self.username: Optional[str] = None
        self.mention: Optional[str] = None

    def on_message(
        self, filters: Optional[Filters.Filter] = None, group: int = -1
    ) -> Callable:
        def decorator(function: Callable) -> Callable:
            self.add_handler(MessageHandler(function, filters), group)
            return function

        return decorator

    def on_callback_query(
        self, filters: Optional[Filters.Filter] = None, group: int = -1
    ) -> Callable:
        def decorator(function: Callable) -> Callable:
            self.add_handler(CallbackQueryHandler(function, filters), group)
            return function

        return decorator

    def _get_private_commands(self) -> List[BotCommand]:
        return [
            BotCommand("start", "Memulai Bot"),
            BotCommand("help", "Menu Bantuan"),
            BotCommand("balaslc", "Balas Live Chat"),
            BotCommand("endlc", "Akhiri Live Chat"),
        ]

    def _get_admin_commands(self) -> List[BotCommand]:
        return [
            BotCommand("batal", "Membatalkan Proses"),
            BotCommand("antispam", "On/Off Anti Spam"),
            BotCommand("antibc", "On/Off Anti Broadcast"),
            BotCommand("tagall", "Mention Seluruh Anggota"),
            BotCommand("tagstatus", "Cek Status Mention"),
            BotCommand("aigpt", "Bertanya ke ChatGPT"),
            BotCommand("aigemini", "Bertanya ke GeminiAI"),
            BotCommand("aiblackbox", "Bertanya ke BlackBoxAI"),
            BotCommand("addwhite", "Menambahkan Pengguna ke Whitelist"),
            BotCommand("remwhite", "Menghapus Pengguna dari Whitelist"),
            BotCommand("blockword", "Menambahkan Kata ke Blacklist"),
            BotCommand("unblockword", "Menghapus Kata dari Blacklist"),
            BotCommand("blockwords", "Menampilkan Daftar Blacklist"),
            BotCommand("checkword", "Cek Kata di Blacklist"),
        ]

    def _get_owner_commands(self) -> List[BotCommand]:
        return [
            BotCommand("eval", "Evaluasi"),
            BotCommand("sh", "Eksekusi Perintah Shell"),
            BotCommand("update", "Mendapatkan Pembaruan"),
            BotCommand("reboot", "Mulai Ulang Bot"),
            BotCommand("leave", "Meninggalkan Grup Chat"),
            BotCommand("broadcast", "Mengirimkan Pesan Siaran"),
            BotCommand("addprogroup", "Menambahkan Grup Pro"),
            BotCommand("listgroups", "Melihat Daftar Grup Pro"),
        ]

    async def _set_private_commands(self, private_commands: List[BotCommand]) -> None:
        try:
            await self.set_bot_commands(
                private_commands, scope=BotCommandScopeAllPrivateChats()
            )
            logger(__name__).info(f"{self.name} Private commands set successfully")
        except Exception as e:
            logger(__name__).error(f"{self.name} Failed to set private commands: {e}")

    async def _set_admin_commands(self, admin_commands: List[BotCommand]) -> None:
        try:
            await self.set_bot_commands(
                admin_commands, scope=BotCommandScopeAllChatAdministrators()
            )
            logger(__name__).info(f"{self.name} Admin commands set successfully")
        except Exception as e:
            logger(__name__).error(f"{self.name} Failed to set admin commands: {e}")

    async def _set_owner_group_commands(
        self, owner_commands: List[BotCommand], served_groups: List[int]
    ) -> None:
        tasks = []
        for owner_id in OWNER_IDS:
            for group_id in served_groups:
                tasks.append(
                    self.set_bot_commands(
                        owner_commands,
                        scope=BotCommandScopeChatMember(
                            chat_id=int(group_id), user_id=owner_id
                        ),
                    )
                )

        batch_size = 10
        successful = 0
        failed = 0

        for i in range(0, len(tasks), batch_size):
            batch = tasks[i : i + batch_size]
            results = await asyncio.gather(*batch, return_exceptions=True)

            for result in results:
                if isinstance(result, PeerIdInvalid):
                    continue
                elif isinstance(result, Exception):
                    failed += 1
                    logger(__name__).debug(
                        f"{self.name} Failed to set owner command: {result}"
                    )
                else:
                    successful += 1

            if i + batch_size < len(tasks):
                await asyncio.sleep(0.5)

        logger(__name__).info(
            f"{self.name} Owner group commands: {successful} successful, {failed} failed"
        )

    async def _set_owner_private_commands(
        self,
        private_commands: List[BotCommand],
        owner_commands: List[BotCommand],
        admin_commands: List[BotCommand],
    ) -> None:
        all_commands = private_commands + owner_commands + admin_commands
        successful = 0
        failed = 0

        for owner_id in OWNER_IDS:
            try:
                await self.set_bot_commands(
                    all_commands,
                    scope=BotCommandScopeChat(chat_id=owner_id),
                )
                successful += 1
            except Exception as e:
                failed += 1
                logger(__name__).error(
                    f"{self.name} Failed to set private owner commands for {owner_id}: {e}"
                )

        logger(__name__).info(
            f"{self.name} Owner private commands: {successful} successful, {failed} failed"
        )

    async def _set_default_commands(self) -> None:
        logger(__name__).info(f"{self.name} Setting up default commands...")

        private_commands = self._get_private_commands()
        admin_commands = self._get_admin_commands()
        owner_commands = self._get_owner_commands()

        try:
            served_groups = await groupdb.get_all_group_ids()
        except Exception as e:
            logger(__name__).error(f"{self.name} Failed to get served groups: {e}")
            served_groups = []

        await asyncio.gather(
            self._set_private_commands(private_commands),
            self._set_admin_commands(admin_commands),
            return_exceptions=True,
        )

        if served_groups and OWNER_IDS:
            await self._set_owner_group_commands(owner_commands, served_groups)

        if OWNER_IDS:
            await self._set_owner_private_commands(
                private_commands, owner_commands, admin_commands
            )

        logger(__name__).info(f"{self.name} Successfully completed command setup")

    async def start(self) -> None:
        await super().start()
        self.id = self.me.id
        self.name = f"{self.me.first_name} {self.me.last_name or ''}".strip()
        self.username = self.me.username
        self.mention = self.me.mention

        logger(__name__).info(
            f"Bot started successfully\n"
            f"├─ Name: {self.name}\n"
            f"├─ Username: @{self.username}\n"
            f"├─ ID: {self.id}\n"
            f"└─ Pyrogram: v{pyrogram.__version__}"
        )

        await self._set_default_commands()
        logger(__name__).info(f"Importing plugins for @{self.username}...")

    async def stop(self) -> None:
        if not self.is_connected:
            logger(__name__).warning(f"{self.name} Already disconnected")
            return

        try:
            logger(__name__).info(f"{self.name} Stopping bot...")
            await super().stop()
            logger(__name__).info(f"{self.name} Bot stopped successfully")
        except Exception as e:
            logger(__name__).error(f"{self.name} Error during stop: {e}")
            raise


bot = Bot()
