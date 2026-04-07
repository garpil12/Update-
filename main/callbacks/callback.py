import importlib
import math
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Union

from pykeyboard import InlineButton, InlineKeyboard
from pyrogram.errors import MessageNotModified
from pyrogram.types import CallbackQuery, InlineKeyboardButton, Message

from config import BANNER_IMG_URL, OWNER_USERNAME, SUPPORT_GROUP, UPDATES_CHANNEL
from loggers import logger
from main.commands.livechat import livechat_func
from main.database_sqlite import groupdb
from main.utilities import BOT
from utils.forcejoin import force_join

MODULES_PER_PAGE = 4
BUTTONS_PER_ROW = 2

START_TEXT_TEMPLATE = """> <b>Hi, {} 👋

<blockquote expandable><b>🌐 Koneksi:</b> {} grup
<b>📝 Tentang:</b>
<b>✨ Bot ini dirancang untuk membantu menjaga ketertiban dan kebersihan dalam grup dengan mendeteksi dan menghapus spam atau pesan yang tidak teratur.</b>

<b>Pesan yang berpotensi berasal dari sumber siaran, yang seringkali berisi informasi yang tidak relevan atau mengganggu, akan difilter secara otomatis.</b></blockquote>

<b>Harga perbulan 15K, Minat hub Seller</b>
"""


class StateType(Enum):
    HELP = "HELP"
    MODULE = "MODULE"


@dataclass
class ModuleInfo:
    description: str
    is_premium: bool = False
    commands: str = "No commands available."


@dataclass
class NavigationState:
    state_type: StateType
    data: Any


class ModuleLoader:
    @staticmethod
    def load_all_modules(base_dir: str = "main") -> Dict[str, ModuleInfo]:
        modules = {}
        base_path = Path(base_dir)

        for dir_path in base_path.iterdir():
            if not dir_path.is_dir() or dir_path.name.startswith("__"):
                continue

            for file_path in dir_path.glob("*.py"):
                if file_path.name.startswith("__"):
                    continue

                try:
                    module_path = f"{base_dir}.{dir_path.name}.{file_path.stem}"
                    module = importlib.import_module(module_path)

                    if hasattr(module, "__MODULE__") and hasattr(
                        module, "__DESCRIPTION__"
                    ):
                        modules[module.__MODULE__] = ModuleInfo(
                            description=module.__DESCRIPTION__,
                            is_premium=getattr(module, "__ISPRO__", False),
                            commands=getattr(
                                module, "__COMMANDS__", "No commands available."
                            ),
                        )
                except ImportError as e:
                    logger(__name__).warning(f"Failed to import {module_path}: {e}")

        return modules


class NavigationHistory:
    def __init__(self):
        self._history: Dict[int, List[NavigationState]] = defaultdict(list)

    def push(self, user_id: int, state: NavigationState) -> None:
        if self._history[user_id] and self._history[user_id][-1] == state:
            return
        self._history[user_id].append(state)

    def pop(self, user_id: int) -> NavigationState:
        if self._history[user_id]:
            self._history[user_id].pop()
        return (
            self._history[user_id][-1]
            if self._history[user_id]
            else NavigationState(StateType.HELP, 1)
        )

    def reset(self, user_id: int) -> None:
        self._history[user_id].clear()
        self._history[user_id].append(NavigationState(StateType.HELP, 1))


class KeyboardBuilder:
    @staticmethod
    def create_module_keyboard(
        modules: Dict[str, ModuleInfo], page: int = 1
    ) -> InlineKeyboard:
        keyboard = InlineKeyboard()
        modules_list = sorted(list(modules.items()), key=lambda x: x[0].lower())
        total_pages = math.ceil(len(modules_list) / MODULES_PER_PAGE)
        start_idx = (page - 1) * MODULES_PER_PAGE
        end_idx = page * MODULES_PER_PAGE

        for i in range(start_idx, min(end_idx, len(modules_list)), BUTTONS_PER_ROW):
            row_buttons = []
            for j in range(i, min(i + BUTTONS_PER_ROW, len(modules_list))):
                if j >= end_idx:
                    break

                module_name, module_info = modules_list[j]
                button_text = (
                    f"{module_name} ✨ Pro" if module_info.is_premium else module_name
                )
                row_buttons.append(
                    InlineKeyboardButton(
                        button_text, callback_data=f"CB_HELP_MODULE_{module_name}"
                    )
                )

            if row_buttons:
                keyboard.row(*row_buttons)

        nav_buttons = []
        if page > 1:
            nav_buttons.append(
                InlineKeyboardButton("◀ Prev", callback_data=f"CB_HELP_PAGE_{page-1}")
            )
        if page < total_pages:
            nav_buttons.append(
                InlineKeyboardButton("Next ▶", callback_data=f"CB_HELP_PAGE_{page+1}")
            )

        if nav_buttons:
            keyboard.row(*nav_buttons)

        keyboard.row(
            InlineKeyboardButton("⌂ Home", callback_data="CB_START"),
        )
        keyboard.row(InlineKeyboardButton("✖ Close", callback_data="CB_CLOSE"))

        return keyboard

    @staticmethod
    def create_start_keyboard(bot_username: str) -> InlineKeyboard:
        keyboard = InlineKeyboard()
        keyboard.row(
            InlineButton(
                "➕ Add to your group",
                url=f"https://t.me/{bot_username}?startgroup=true",
            )
        )
        keyboard.row(
            InlineButton("📚 Help", "CB_HELP"),
            InlineButton("🧑🏼‍💻 Owner", url=f"https://t.me/{OWNER_USERNAME}"),
        )
        keyboard.row(
            InlineButton("🗳 Support", url=f"https://t.me/{SUPPORT_GROUP}"),
            InlineButton("🛒 Store", url=f"https://t.me/{UPDATES_CHANNEL}"),
        )
        keyboard.row(InlineButton("💬 Livechat", "CB_LIVECHAT"))
        keyboard.row(InlineButton("✖ Close", "CB_CLOSE"))
        return keyboard

    @staticmethod
    def create_module_detail_keyboard() -> InlineKeyboard:
        keyboard = InlineKeyboard()
        keyboard.row(
            InlineKeyboardButton("◀ Back", callback_data="CB_BACK"),
            InlineKeyboardButton("⌂ Home", callback_data="CB_START"),
        )
        return keyboard


class MessageRenderer:
    def __init__(self, modules: Dict[str, ModuleInfo]):
        self.modules = modules

    def render_help_text(self) -> str:
        free_count = sum(1 for m in self.modules.values() if not m.is_premium)
        pro_count = sum(1 for m in self.modules.values() if m.is_premium)

        return (
            f"> <b>📚 Here are the available Modules:</b>\n"
            f"> <b>✨ Pro:</b> {pro_count} modules\n"
            f"> <b>⭐ Free:</b> {free_count}modules"
        )

    def render_module_text(self, module_name: str) -> str:
        info = self.modules.get(
            module_name, ModuleInfo(description="No description available.")
        )
        premium_badge = "[✨ Pro] " if info.is_premium else ""

        return (
            f"> <b>📑 Docs:</b> {premium_badge}{module_name}\n\n"
            f"<blockquote expandable><b>📖 Description:</b>\n> {info.description}\n"
            f"<b>❕ Command:</b>\n{info.commands}</blockquote>"
        )

    @staticmethod
    def render_start_text(user_mention: str, group_count: int) -> str:
        return START_TEXT_TEMPLATE.format(user_mention, group_count)


class CallbackHandler:
    def __init__(self):
        self.modules = ModuleLoader.load_all_modules()
        self.history = NavigationHistory()
        self.keyboard_builder = KeyboardBuilder()
        self.renderer = MessageRenderer(self.modules)

    async def safe_edit_message(
        self,
        callback: Union[Message, CallbackQuery],
        text: str,
        reply_markup: InlineKeyboard,
    ) -> None:
        try:
            if isinstance(callback, CallbackQuery):
                return await callback.edit_message_text(text, reply_markup=reply_markup)
            elif isinstance(callback, Message):
                return await callback.reply_photo(
                    BANNER_IMG_URL, caption=text, reply_markup=reply_markup
                )
        except MessageNotModified:
            pass

    async def render_help_page(
        self, callback: Union[Message, CallbackQuery], page: int = 1
    ) -> None:
        text = self.renderer.render_help_text()
        keyboard = self.keyboard_builder.create_module_keyboard(self.modules, page)
        return await self.safe_edit_message(callback, text, keyboard)

    async def render_module_page(
        self, callback: Union[Message, CallbackQuery], module_name: str
    ) -> None:
        text = self.renderer.render_module_text(module_name)
        keyboard = self.keyboard_builder.create_module_detail_keyboard()
        return await self.safe_edit_message(callback, text, keyboard)


handler = CallbackHandler()


@BOT.CALLBACK("^CB_HELP$")
async def help_callback(client, callback: CallbackQuery) -> None:
    handler.history.reset(callback.from_user.id)
    return await handler.render_help_page(callback, 1)


@BOT.CALLBACK("^CB_HELP_PAGE_")
async def help_page_callback(client, callback: CallbackQuery) -> None:
    page = int(callback.data.split("_")[-1])
    handler.history.push(callback.from_user.id, NavigationState(StateType.HELP, page))
    return await handler.render_help_page(callback, page)


@BOT.CALLBACK("^CB_HELP_MODULE_")
async def module_callback(client, callback: CallbackQuery) -> None:
    module_name = callback.data.split("_", 3)[-1]
    handler.history.push(
        callback.from_user.id, NavigationState(StateType.MODULE, module_name)
    )
    return await handler.render_module_page(callback, module_name)


@BOT.CALLBACK("^CB_BACK$")
async def back_callback(client, callback: CallbackQuery) -> None:
    prev_state = handler.history.pop(callback.from_user.id)
    logger(__name__).info(f"Previous State: {prev_state}")
    if prev_state.state_type == StateType.HELP:
        return await handler.render_help_page(callback, prev_state.data)
    elif prev_state.state_type == StateType.MODULE:
        return await handler.render_module_page(callback, prev_state.data)
    else:
        return await help_callback(client, callback)


@BOT.CALLBACK("^CB_CLOSE")
async def close_callback(client, callback: CallbackQuery) -> None:
    return await callback.message.delete()


@BOT.CALLBACK("^CB_START")
async def start_callback(client, callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    user_mention = await client.get_mention_from_user(callback.from_user)
    group_count = await groupdb.count_all_groups()
    text = handler.renderer.render_start_text(user_mention, group_count)
    keyboard = handler.keyboard_builder.create_start_keyboard(client.me.username)
    handler.history.reset(user_id)
    return await callback.edit_message_text(text, reply_markup=keyboard)


@BOT.CALLBACK("CB_LIVECHAT")
async def livechat_callback(client, callback: CallbackQuery) -> None:
    return await livechat_func(client, callback)


@BOT.CALLBACK(".*")
async def debug_callback(client, callback: CallbackQuery) -> None:
    logger(__name__).info(f"Received callback data: {callback.data}")
