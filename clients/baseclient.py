import asyncio
import html
import io
import mimetypes
import os
import platform
import random
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from textwrap import shorten
from typing import Any, Optional, Tuple, Union
from urllib.parse import urlparse

import aiofiles
import aiofiles.os
import aiohttp
import httpx
import psutil
import pyrogram
import pytz
from bs4 import BeautifulSoup
from content_types import get_content_type
from gpytranslate import Translator
from pyrogram import Client, enums, raw, types
from pyrogram.enums import ChatType
from pyrogram.errors import (
    ChannelInvalid,
    ChatAdminRequired,
    ChatSendPhotosForbidden,
    PeerIdInvalid,
    UsernameInvalid,
    UsernameNotOccupied,
)
from pyrogram.raw.functions import Ping

from config import APP_VERSION, BOT_ID, EFFECT_IDS
from loggers import logger
from main.database_sqlite import groupdb


class BaseClient(Client):
    _url_youtube = re.compile(
        r"^(?:/yt\s+)?(https?://)?(www\.)?([a-zA-Z0-9_-]+)(\.[a-zA-Z]{2,})(/[^\s]*)?$"
    )
    _pastebin_url = "https://batbin.me/"
    _pinterest_api = "https://api.siputzx.my.id/api/d/pinterest"
    _carbon_api = "https://itzpire.com/maker/carbon"
    _default_headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/114.0.0.0 Safari/537.36"
        ),
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }
    _common_date_formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d-%m-%Y %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%d %B %Y %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
    ]
    _bulan_id = {
        "January": "Januari",
        "February": "Februari",
        "March": "Maret",
        "April": "April",
        "May": "Mei",
        "June": "Juni",
        "July": "Juli",
        "August": "Agustus",
        "September": "September",
        "October": "Oktober",
        "November": "November",
        "December": "Desember",
    }
    _hari_id = {
        "Monday": "Senin",
        "Tuesday": "Selasa",
        "Wednesday": "Rabu",
        "Thursday": "Kamis",
        "Friday": "Jumat",
        "Saturday": "Sabtu",
        "Sunday": "Minggu",
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._session: Optional[aiohttp.ClientSession] = None

    def to_float(self, value, default: float = 0.0) -> float:
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    async def get_bot_mention(self):
        bots = await self.get_users(BOT_ID)
        firstname = bots.first_name or ""
        lastname = bots.last_name or ""
        fullname = f"{firstname} {lastname}"
        mention = f"<a href='tg://user?id={BOT_ID}'>{fullname}</a>"
        return mention

    async def get_time(self, seconds: Union[int, float, str]):
        if isinstance(seconds, str):
            parts = [int(p) for p in seconds.split(":")]
            if len(parts) == 1:
                seconds = parts[0]
            elif len(parts) == 2:
                minutes, sec = parts
                seconds = minutes * 60 + sec
            elif len(parts) == 3:
                hours, minutes, sec = parts
                seconds = hours * 3600 + minutes * 60 + sec
            elif len(parts) == 4:
                days, hours, minutes, sec = parts
                seconds = days * 86400 + hours * 3600 + minutes * 60 + sec
            else:
                raise ValueError(
                    "Format waktu tidak valid. Gunakan SS, MM:SS, HH:MM:SS, atau DD:HH:MM:SS."
                )

        days, remainder = divmod(int(seconds), 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, sec = divmod(remainder, 60)

        time_list = []
        if days:
            time_list.append(f"{days}d")
        if hours:
            time_list.append(f"{hours}h")
        if minutes:
            time_list.append(f"{minutes}m")
        if sec or not time_list:
            time_list.append(f"{sec}s")

        return ":".join(time_list)

    async def get_chatid_and_name(self, message, arg: str = None):
        if not arg:
            chat = message.chat
        else:
            try:
                chat_id = int(arg)
                chat = await self.get_chat(chat_id)
            except ValueError:
                if arg.startswith("@"):
                    username = arg[1:]
                else:
                    username = arg
                chat = await self.get_chat(username)

        if chat.type in [ChatType.GROUP, ChatType.SUPERGROUP]:
            name = chat.title
        elif chat.type == ChatType.PRIVATE:
            name = f"{chat.first_name} {chat.last_name or ''}".strip()
        else:
            name = str(chat.id)

        return chat.id, name

    async def ping(self):
        start = datetime.now()
        await self.invoke(Ping(ping_id=await self._randint(1, 99999)))
        end = datetime.now()
        latency = round((end - start).microseconds / 10000, 1)
        return latency

    async def to_jakarta_time(
        self,
        date_input: Union[str, datetime],
        input_format: str = None,
        with_day: bool = False,
        to_datetime: bool = False,
    ) -> Union[str, datetime]:
        jakarta = pytz.timezone("Asia/Jakarta")
        if isinstance(date_input, datetime):
            dt = date_input
        else:
            dt = None
            if input_format:
                try:
                    dt = datetime.strptime(date_input, input_format)
                except ValueError:
                    raise ValueError(f"Input format mismatch: {input_format}")
            if not dt:
                for fmt in self._common_date_formats:
                    try:
                        dt = datetime.strptime(date_input, fmt)
                        break
                    except ValueError:
                        continue
                if not dt:
                    raise ValueError(
                        f"The date '{date_input}' does not match any known format."
                    )
        if dt.tzinfo is None:
            dt = pytz.utc.localize(dt)
        dt_jakarta = dt.astimezone(jakarta)
        if to_datetime:
            return dt_jakarta
        format_str = "%d %B %Y %H:%M WIB"
        if with_day:
            format_str = "%A, " + format_str
        result = dt_jakarta.strftime(format_str)
        for en, idn in self._bulan_id.items():
            result = result.replace(en, idn)
        for en, idn in self._hari_id.items():
            result = result.replace(en, idn)

        return result

    async def dl(
        self,
        url: str,
        output_path: Optional[str] = None,
        headers: Optional[dict] = None,
        timeout: Union[int, float, str] = 30.0,
    ) -> Optional[str]:
        headers = headers or self._default_headers
        try:
            async with httpx.AsyncClient(http2=True, timeout=timeout) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                if output_path is None:
                    parsed = urlparse(url)
                    name = Path(parsed.path).name or "downloaded_file"
                    ext = mimetypes.guess_extension(
                        response.headers.get("Content-Type", "").split(";")[0].strip()
                    )
                    if not name or "." not in name:
                        name = f"{name}{ext or ''}"
                    output_path = f"downloads/{name}"

                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, "wb") as f:
                    f.write(response.content)
            return output_path
        except Exception as e:
            logger.error(f"Failed Downloads {url}: {e}")
            return None

    def get_os_version(self):
        try:
            with open("/etc/os-release") as f:
                lines = f.readlines()
                os_info = {}
                for line in lines:
                    key, value = line.strip().split("=", 1)
                    os_info[key] = value.strip('"')
                return f"{os_info.get('NAME')} {os_info.get('VERSION')}"
        except Exception:
            return platform.version()

    def get_size(self, bytes, suffix="B"):
        factor = 1024
        for unit in ["", "K", "M", "G", "T", "P"]:
            if bytes < factor:
                return f"{bytes:.2f}{unit}{suffix}"
            bytes /= factor

    async def cek_host(self):
        uname = platform.uname()
        os_version = self.get_os_version()
        boot_time_timestamp = psutil.boot_time()
        bt = datetime.fromtimestamp(boot_time_timestamp)

        total_visitors = len(await groupdb.get_all_group_ids())

        cpufreq = psutil.cpu_freq()
        cpu_usage_per_core = "\n".join(
            [
                f"  <b>★ Core {i}: {percentage}%</b>"
                for i, percentage in enumerate(psutil.cpu_percent(percpu=True))
            ]
        )
        total_cpu_usage = psutil.cpu_percent()
        major = sys.version_info.major
        minor = sys.version_info.minor
        micro = sys.version_info.micro
        py_release = sys.version_info.releaselevel
        py_version = f"{major}.{minor}.{micro} {py_release}"
        net_io = psutil.net_io_counters()
        upload = self.get_size(net_io.bytes_sent)
        download = self.get_size(net_io.bytes_recv)

        svmem = psutil.virtual_memory()

        output = f"""
<blockquote expandable><b>📊 Statistics Global:</b>


<b>💹 User Statistics:</b>

<b>• Total Visitors:</b> <code>{total_visitors}</code> visitors


<b>👨‍💻 System Information:</b>

<b>• System:</b> <code>{uname.system}</code>
<b>• Kernel:</b> <code>{uname.release}</code>
<b>• Version:</b> <code>{os_version}</code>
<b>• Architecture:</b> <code>{uname.machine}</code>
<b>• Uptime:</b> <code>{bt.strftime('%d/%m/%Y %H:%M:%S')}</code>

<b>🐍 Program Information:</b>

<b> • Python Verion:</b> <code>{py_version}</code>
<b> • Pyrogram Version:</b> <code>{pyrogram.__version__}</code>
<b> • Bot Version:</b> <code>{APP_VERSION}</code>
<b> • Developer:</b> [Lucifer Reborns](tg://openmessage?user_id=6710439195)

<b>⚙️ CPU Information:</b>

<b>• Physical Cores:</b> <code>{psutil.cpu_count(logical=False)}</code> core
<b>• Total Cores:</b> <code>{psutil.cpu_count(logical=True)}</code> core
<b>• Max Frequency:</b> <code>{cpufreq.max:.2f} MHz</code>
<b>• Min Frequency:</b> <code>{cpufreq.min:.2f} MHz</code>
<b>• Current Frequency:</b> <code>{cpufreq.current:.2f} MHz</code>
<b>• CPU core usage:</b>

<code>{cpu_usage_per_core}</code>

<b>• Total CPU Usage:</b> <code>{total_cpu_usage}%</code>

<b>🌍 Bandwidth Statistics:</b>

<b>• Upload:</b> <code>{upload}</code>
<b>• Download:</b> <code>{download}</code>

<b>💾 Memory Statistics:</b>

<b>• Total RAM:</b> <code>{self.get_size(svmem.total)}</code>
<b>• Available RAM:</b> <code>{self.get_size(svmem.available)}</code>
<b>• Used RAM:</b> <code>{self.get_size(svmem.used)}</code>
<b>• Percentage:</b> <code>{svmem.percent}%</code></blockquote>
"""
        return output

    async def tr(self, message: types.Message, target_lang: str) -> Tuple[str, str]:
        text = (
            (getattr(message, "quote_text", None) and message.quote_text)
            or (
                getattr(message, "reply_to_message", None)
                and (message.reply_to_message.caption or message.reply_to_message.text)
            )
            or message.caption
            or message.text
        )

        if not text:
            return "❗ There is no text to translate.", ""

        try:
            translated = await message._client.translate_message_text(
                to_language_code=target_lang,
                text=text,
            )
            return text, translated.text or text

        except Exception:
            try:
                trans = Translator()
                src = await trans.detect(text)
                translated = await trans(
                    text,
                    sourcelang=src,
                    targetlang=target_lang,
                )
                return text, translated.text or text
            except Exception as e:
                return text, f"🚫 Translate error: {e}"

    async def ls_dir(self, path: Union[str, Path]) -> str:
        path = Path(path)
        max_width = 45

        if not await self.folder_exists(path):
            return f"⚠️ Undefined Folder: `{path}`"

        entries = list(path.iterdir())
        if not entries:
            return f"📭 Folder is Empty: `{path}`"

        output = [f"📂 Directory Listing: `{path}`", "```"]
        for entry in entries:
            icon = await self._get_icon(entry)
            name = shorten(entry.name, width=14, placeholder="…")

            if entry.is_dir():
                ftype = "Folder"
                size = await self.get_folder_size(entry)
            else:
                ftype = await self.get_mime_type(entry) or "File"
                ftype = shorten(ftype, width=10, placeholder="…")
                size = await self.get_file_size(entry)

            row = f"{icon} {name:<17} | {ftype:<11} | {size:>7}"
            output.append(row[:max_width])
        output.append("```")
        return "\n".join(output)

    async def remove_file(
        self, path: Union[str, Path], get_response: bool = False
    ) -> Union[str, bool, None]:
        path = Path(path)
        if not path:
            return "⚠️ Path is required for deletion." if get_response else None

        if await self.file_exists(path):
            await aiofiles.os.remove(str(path))
            return f"🗑️ File deleted: {path}" if get_response else True
        return f"⚠️ File {path} not found!" if get_response else False

    async def remove_folder(
        self, path: Union[str, Path], get_response: bool = False
    ) -> Union[str, bool, None]:
        path = Path(path)
        if not path:
            return "⚠️ Path is required for deletion." if get_response else None

        if await self.folder_exists(path):
            shutil.rmtree(path)
            return f"🗑️ Folder removed: {path}" if get_response else True
        return f"⚠️ Folder {path} not found!" if get_response else False

    async def create_folder(
        self, path: Union[str, Path], exist_ok: bool = True, get_response: bool = False
    ) -> Union[str, bool, None]:
        path = Path(path)
        path.mkdir(parents=True, exist_ok=exist_ok)
        return f"📁 Folder created: {path}" if get_response else False

    async def file_exists(self, path: Union[str, Path]) -> bool:
        path = Path(path)
        return path.exists() and path.is_file()

    async def folder_exists(self, path: Union[str, Path]) -> bool:
        path = Path(path)
        return path.exists() and path.is_dir()

    async def is_file(self, path: Union[str, Path]) -> bool:
        return Path(path).is_file()

    async def is_dir(self, path: Union[str, Path]) -> bool:
        return Path(path).is_dir()

    async def get_file_size(self, path: Union[str, Path]) -> str:
        path = Path(path)
        if await self.file_exists(path):
            status = await aiofiles.os.stat(str(path))
            return self._format_size(status.st_size)
        return f"Undefined file: {path}"

    async def get_folder_size(self, path: Union[str, Path]) -> str:
        path = Path(path)
        if not await self.folder_exists(path):
            return f"Undefined folder: {path}"
        total = 0
        for root, _, files in os.walk(path):
            for f in files:
                fp = os.path.join(root, f)
                if os.path.isfile(fp):
                    total += os.path.getsize(fp)
        return self._format_size(total)

    async def get_mime_type(self, path: Union[str, Path]) -> Optional[str]:
        path = Path(path)
        if await self.file_exists(path):
            mime, _ = mimetypes.guess_type(str(path))
            return mime or (
                "session/client-session"
                if str(path).endswith(".session")
                else "application/octet-stream"
            )
        return None

    async def _get_icon(self, path: Path) -> str:
        if path.is_dir():
            return "📁"
        if path.is_file():
            return {
                ".txt": "📄",
                ".md": "📝",
                ".py": "🐍",
                ".json": "🧾",
                ".csv": "📑",
                ".jpg": "🖼️",
                ".jpeg": "🖼️",
                ".png": "🖼️",
                ".gif": "🖼️",
                ".zip": "🗜️",
                ".tar": "🗜️",
                ".gz": "🗜️",
                ".mp3": "🎵",
                ".wav": "🎶",
                ".mp4": "🎬",
                ".mkv": "🎞️",
                ".pdf": "📕",
                ".exe": "⚙️",
                ".sh": "💻",
                ".session": "🔐",
            }.get(path.suffix.lower(), "📦")
        return "❓"

    async def _randint(self, start: int, end: int) -> int:
        return random.randint(start, end)

    def _format_size(self, size: int) -> str:
        units = ["B", "KB", "MB", "GB", "TB"]
        index = 0
        while size >= 1024 and index < len(units) - 1:
            size /= 1024
            index += 1
        return f"{size:.2f}{units[index]}"

    def build_header(self, icon: str, title: str) -> str:
        return (
            "<blockquote>┏━━━━━━━━━━━━━━━━━━━━━\n"
            f"  {icon} {title}\n"
            "┗━━━━━━━━━━━━━━━━━━━━━</blockquote>\n"
        )

    async def get_chat_name(self, chat_id: int) -> tuple[int, str, types.Chat | None]:
        try:
            chat = await self.get_chat(chat_id)
            return chat.id, chat.title or "Private Chat", chat
        except Exception as e:
            logger.error(f"Failed to fetch chat info for {chat_id}: {e}")
            return chat_id, "Private Chat", None

    async def format_participant_name(self, user_id: int) -> str:
        try:
            user = await self.get_users(user_id)
            return f"[{user.first_name} {user.last_name or ''}](tg://user?id={user.id})"
        except Exception as e:
            logger.warning(f"Failed to get user info: {e}")
            return f"`{user_id}`"

    async def send_large_output(self, output: str, output_path: Path | None = None):
        if output_path:
            output_path.write_text(output)

        out_file = io.BytesIO(output.encode())
        out_file.name = output_path.name if output_path else "output.txt"
        return out_file

    async def extract_user_info(self, message: types.Message) -> Tuple[
        str,
        int,
        Optional[int],
        str,
        Optional[str],
        str,
        str,
        Optional[str],
        Optional[str],
        Optional[str],
        Optional[str],
        Optional[str],
        Optional[str],
    ]:
        user = message.from_user
        if not user:
            return (
                "No user info available",
                0,
                None,
                "-",
                None,
                "-",
                "-",
                None,
                None,
                "Unknown",
                "Unknown",
                "Unknown",
                None,
            )
        try:
            user_info = await self.get_users(user.id)
        except Exception:
            user_info = user
        try:
            chat_info = await self.get_chat(user.id)
        except Exception:
            chat_info = None
        user_photo = None
        if user_info.photo and user_info.photo.big_file_id:
            user_photo = await self.download_media(user_info.photo.big_file_id)
        user_id = user_info.id
        user_dc_id = getattr(user_info, "dc_id", None)
        first_name = user_info.first_name or "-"
        last_name = user_info.last_name or "-"
        full_name = " ".join(filter(None, [first_name, last_name]))
        mention = (
            user_info.mention
            if hasattr(user_info, "mention")
            else f"<a href='tg://user?id={user_id}'>{first_name}</a>"
        )
        username = user_info.username if user_info.username else None
        user_bio = getattr(chat_info, "bio", None) if chat_info else None
        scam = bool(getattr(user_info, "is_scam", False))
        support = bool(getattr(user_info, "is_support", False))
        premium = bool(getattr(user_info, "is_premium", False))
        is_scam = "yes" if scam else "No"
        is_support = "yes" if support else "No"
        is_premium = "yes" if premium else "No"
        text = message.caption if message.caption else message.text

        return (
            text,
            user_id,
            user_dc_id,
            first_name,
            last_name,
            full_name,
            mention,
            user_bio,
            username,
            is_scam,
            is_support,
            is_premium,
            user_photo,
        )

    async def get_name(self, message: Union[types.Message, types.CallbackQuery]):
        if isinstance(message, types.CallbackQuery):
            message = message.message
            user = message.from_user if message.from_user else message.sender_chat
            first_name = (
                f"{user.first_name or '' if message.from_user else user.title or ''}"
            )
            last_name = f"{user.last_name or '' if message.from_user else ''}"
            full_name = f"{first_name} {last_name}"
            return full_name

        msg = message.reply_to_message if message.reply_to_message else message
        user = msg.from_user if msg.from_user else msg.sender_chat
        first_name = f"{user.first_name or '' if msg.from_user else user.title or ''}"
        last_name = f"{user.last_name or '' if msg.from_user else ''}"
        full_name = f"{first_name} {last_name}"
        return full_name

    async def _get_method(self, file_path: str):
        mime_type = get_content_type(file_path)

        if not mime_type:
            return self.message.reply_document

        if mime_type.startswith("image/"):
            return self.message.reply_photo
        elif mime_type.startswith("video/"):
            return self.message.reply_video
        elif mime_type.startswith("audio/"):
            return self.message.reply_audio
        elif mime_type.startswith("text/"):
            return self.message.reply_document
        else:
            return self.message.reply_document

    async def dl_media(self, url: str, output_dir="downloads") -> Optional[Path]:
        try:
            async with httpx.AsyncClient(
                follow_redirects=True, http2=True, timeout=httpx.Timeout(30)
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()

                filename = os.path.basename(url.split("?")[0])
                if not filename or "." not in filename:
                    ext = mimetypes.guess_extension(
                        resp.headers.get("Content-Type", "application/octet-stream")
                    )
                    filename = f"file_{int(os.times()[4])}{ext or '.bin'}"

                output_path = Path(output_dir) / filename
                output_path.parent.mkdir(parents=True, exist_ok=True)

                with open(output_path, "wb") as f:
                    f.write(resp.content)

                return output_path
        except Exception as e:
            logger.warning(f"Failed Download from URL: {url} → {e}")
            return None

    async def sortom(
        self,
        message: Union[types.Message, types.CallbackQuery],
        content: Union[str, Path, bytes, list[types.InputMedia]],
        text: Optional[str] = None,
        caption: Optional[str] = None,
        delete: bool = False,
        answer: bool = True,
        answer_text: Optional[str] = None,
        answer_alert: bool = False,
        **kwargs,
    ) -> Optional[types.Message]:
        if not message or not content:
            return None
        if isinstance(message, types.CallbackQuery):
            if answer:
                try:
                    await message.answer(
                        text=answer_text or f"Hai {self.get_name(message.message)} ..",
                        show_alert=answer_alert,
                    )
                except Exception:
                    pass
            message = message.message
        reply_target = message
        is_effect = reply_target.chat.type == enums.ChatType.PRIVATE
        effect_id = self.get_effect_id() if is_effect else None
        if effect_id and is_effect:
            kwargs.setdefault("effect_id", effect_id)
        do_reply = bool(message.reply_to_message)
        if delete:
            try:
                await message.delete()
            except Exception:
                pass
        if isinstance(content, list):
            try:
                return await self.send_media_group(
                    chat_id=reply_target.chat.id, media=content, **kwargs
                )
            except ChatSendPhotosForbidden:
                return await reply_target.reply_text(
                    "><b>Can't send media On this Group Chat.</b>"
                )
            except Exception as e:
                logger.error(f"Error Send Media Group: {e}")
                return await reply_target.reply_text(f"Error Send Media Group: {e}")
        file_data = None
        mime_type = None
        method = "send_message"
        if isinstance(content, (Path, os.PathLike)):
            file_data = Path(content)
            mime_type, _ = mimetypes.guess_type(str(file_data))
        elif isinstance(content, bytes):
            file_data = content
            mime_type = "application/octet-stream"
        elif isinstance(content, str):
            if re.match(r"^https?://[^\s]+$", content):
                downloaded = await self.dl_media(content)
                if downloaded:
                    file_data = downloaded
                    mime_type, _ = mimetypes.guess_type(str(downloaded))
                else:
                    text = content
            elif Path(content).is_file():
                file_data = Path(content)
                mime_type, _ = mimetypes.guess_type(str(file_data))
            else:
                text = content

        if file_data:
            if mime_type:
                if mime_type.startswith("image/") and not mime_type.endswith("gif"):
                    method = "send_photo"
                elif mime_type.startswith("video/"):
                    method = "send_video"
                elif mime_type.startswith("audio/"):
                    method = "send_audio"
                else:
                    method = "send_document"
            else:
                method = "send_document"
        else:
            method = "send_message"

        try:
            send_func = {
                "send_message": self.send_message,
                "send_photo": self.send_photo,
                "send_video": self.send_video,
                "send_audio": self.send_audio,
                "send_document": self.send_document,
            }.get(method)
            if method == "send_message":
                message_text = text or " "
                if not message_text.strip():
                    message_text = " "
                return (
                    await reply_target.reply(message_text, quote=True, **kwargs)
                    if do_reply
                    else await send_func(message.chat.id, message_text, **kwargs)
                )
            if do_reply:
                return await (
                    reply_target.reply_document(
                        file_data, caption=caption, quote=True, **kwargs
                    )
                    if method == "send_document"
                    else (
                        reply_target.reply_photo(
                            file_data, caption=caption, quote=True, **kwargs
                        )
                        if method == "send_photo"
                        else (
                            reply_target.reply_video(
                                file_data, caption=caption, quote=True, **kwargs
                            )
                            if method == "send_video"
                            else reply_target.reply_audio(
                                file_data, caption=caption, quote=True, **kwargs
                            )
                        )
                    )
                )
            return await send_func(
                message.chat.id, file_data, caption=caption, **kwargs
            )
        except Exception as e:
            logger.error(f"Failed To Send Error: {e}")
            return None

    async def _proses_file(self, message):
        file_path = await self.download_media(message)

        with open(file_path, "rb") as f:
            content = f.read()

        return file_path, content

    async def eoroda(
        self,
        message: Union[types.Message, types.CallbackQuery],
        text: Union[str, Path, os.PathLike, bytes] = "",
        delete: bool = False,
        answer: bool = True,
        answer_text: Optional[str] = None,
        answer_alert: bool = False,
        **kwargs,
    ) -> Optional[types.Message]:
        if isinstance(message, types.CallbackQuery):
            if answer:
                try:
                    await message.answer(
                        text=answer_text or f"Hi {self.get_name(message.message)} ..",
                        show_alert=answer_alert,
                    )
                except Exception:
                    pass
            message = message.message

        target = message
        is_effect = target.chat.type == enums.ChatType.PRIVATE
        effect_id = self.get_effect_id() if is_effect else None
        if effect_id and is_effect:
            kwargs.setdefault("effect_id", effect_id)
        is_outgoing = (
            message.from_user and message.from_user.is_self or message.outgoing
        )

        if isinstance(text, str):
            try:
                sent = await (
                    target.edit_text(text, **kwargs)
                    if is_outgoing
                    else target.reply_text(text, **kwargs)
                )
            except Exception as e:
                logger.error(f"Error: {e}")
                sent = await target.reply_text(text, **kwargs)
            if delete:
                return await message.delete()
            return sent

        file_path = None
        if isinstance(text, (Path, os.PathLike)):
            file_path = str(text)
        elif isinstance(text, bytes):
            file_path = "/tmp/tmp_media_" + str(random.randint(10000, 99999))
            with open(file_path, "wb") as f:
                f.write(text)
        if not file_path or not os.path.exists(file_path):
            return await target.reply_text("❌ File tidak ditemukan.")
        mime = get_content_type(file_path) or mimetypes.guess_type(file_path)[0] or ""
        try:
            if mime.startswith("image/"):
                sent = await target.reply_photo(file_path, **kwargs)
            elif mime.startswith("video/"):
                sent = await target.reply_video(file_path, **kwargs)
            elif mime.startswith("audio/"):
                sent = await target.reply_audio(file_path, **kwargs)
            elif mime.startswith("text/") or file_path.endswith((".log", ".txt")):
                sent = await target.reply_document(file_path, **kwargs)
            else:
                sent = await target.reply_document(file_path, **kwargs)
        except Exception as e:
            sent = await target.reply_text(f"❌ Gagal kirim media: {e}")

        if delete:
            return await sent.delete()

        return sent

    async def ReplyCheck(self, message):
        reply_id = None
        if message.reply_to_message:
            reply_id = message.reply_to_message.id
        elif not message.from_user.is_self:
            reply_id = message.id
        return reply_id

    async def get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def post(self, url: str, *args, **kwargs) -> Any:
        session = await self.get_session()
        if not session or session is None:
            session = aiohttp.ClientSession()
        async with session.post(url, *args, **kwargs) as resp:
            try:
                data = await resp.json()
            except Exception:
                data = await resp.text()
        return data

    def strip_html(self, text: str) -> str:
        return BeautifulSoup(text, "html.parser").get_text()

    def strip_markdown(self, text: str) -> str:
        text = re.sub(r"(\*\*|__)(.*?)\1", r"\2", text)
        text = re.sub(r"(\*|_)(.*?)\1", r"\2", text)
        text = re.sub(r"`([^`]*)`", r"\1", text)
        text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)
        text = re.sub(r"#+\s?", "", text)
        text = re.sub(r"> ?", "", text)
        return text

    def clean_text(self, text: str) -> str:
        text = self.strip_html(text)
        text = self.strip_markdown(text)
        return text.strip()

    async def paste(self, text: str) -> Optional[str]:
        content = self.clean_text(text)
        resp = await self.post(f"{self._pastebin_url}api/v2/paste", data=content)
        if not resp["success"]:
            return None
        return self._pastebin_url + resp["message"]

    async def dl_pin(self, url: str = None) -> Optional[str]:
        if not url:
            return None
        try:
            data = await self.post(self._pinterest_api, json={"url": url})
            media_list = data.get("data", {}).get("media_urls", [])
            if not media_list:
                logger.warning("Media Pinterest Not Found!")
                return None
            best = next(
                (m for m in media_list if m["quality"] == "original"), media_list[0]
            )
            image_url = best["url"]
            parsed = urlparse(image_url)
            file_name = (
                Path(parsed.path).name or f"pin_{datetime.now().timestamp()}.jpg"
            )
            file_path = f"downloads/{file_name}"
            return await self.download_image(image_url, file_path)
        except Exception as e:
            logger.error(f"Error dl_pin: {e}")
            return None

    async def download_image(self, url: str, filename: str) -> Optional[str]:
        session = await self.get_session()
        try:
            async with session.get(url) as resp:
                if resp.status == 200:
                    Path(filename).parent.mkdir(parents=True, exist_ok=True)
                    async with aiofiles.open(filename, "wb") as f:
                        await f.write(await resp.read())
                    return filename
                else:
                    print(f"[Download] Gagal: status {resp.status}")
        except Exception as e:
            print(f"[Download] Error: {e}")
        return None

    async def convert_seconds(self, seconds: Union[int, float, str]) -> str:
        if isinstance(seconds, str):
            parts = [int(p) for p in seconds.split(":")]
            if len(parts) == 1:
                seconds = parts[0]
            elif len(parts) == 2:
                minutes, sec = parts
                seconds = minutes * 60 + sec
            elif len(parts) == 3:
                hours, minutes, sec = parts
                seconds = hours * 3600 + minutes * 60 + sec
            elif len(parts) == 4:
                days, hours, minutes, sec = parts
                seconds = days * 86400 + hours * 3600 + minutes * 60 + sec
            else:
                raise ValueError(
                    "Format waktu tidak valid. Gunakan SS, MM:SS, HH:MM:SS, atau DD:HH:MM:SS."
                )

        if seconds == 0:
            return "-"

        days, remainder = divmod(int(seconds), 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, sec = divmod(remainder, 60)

        result_converted = []
        if days:
            result_converted.append(f"{days}D")
        if hours:
            result_converted.append(f"{hours}H")
        if minutes:
            result_converted.append(f"{minutes}M")
        if sec:
            result_converted.append(f"{sec}S")

        if not result_converted and isinstance(seconds, float) and seconds > 0:
            result_converted.append(f"{seconds:.3f}".rstrip("0").rstrip(".") + " S")

        return ", ".join(result_converted)

    async def get_nominal(self, text: str) -> int:
        if not text:
            return 0

        clean = (
            text.lower()
            .replace("rp", "")
            .replace(",", "")
            .replace("-", "")
            .replace("rb", "000")
            .replace("ribu", "000")
            .replace("ratus", "00")
            .strip()
        )

        match = re.findall(r"\d[\d.]*", clean)

        if not match:
            return 0

        try:
            number = match[0].replace(".", "")
            return int(number)
        except (ValueError, IndexError):
            return 0

    async def send_split_text(self, message, string):
        n = 4096
        out = [(string[i : i + n]) for i in range(0, len(string), n)]
        j = 0
        for x in out:
            if j <= 2:
                j += 1
                await message.reply_text(f"<blockquote expandable>{x}</blockquote>")
        return True

    def get_effect_id(self, name: Optional[str] = None) -> int:
        if not name:
            if EFFECT_IDS:
                return random.choice(list(EFFECT_IDS.values()))
            return 0

        name = name.upper()
        if name in EFFECT_IDS:
            return EFFECT_IDS[name]

        if EFFECT_IDS:
            return random.choice(list(EFFECT_IDS.values()))
        return 0

    async def get_chat_id(self, query):
        chat_types = {
            "global": [ChatType.CHANNEL, ChatType.GROUP, ChatType.SUPERGROUP],
            "all": [ChatType.GROUP, ChatType.SUPERGROUP, ChatType.PRIVATE],
            "group": [ChatType.GROUP, ChatType.SUPERGROUP],
            "bot": [ChatType.BOT],
            "usbot": [ChatType.PRIVATE, ChatType.BOT],
            "private": [ChatType.PRIVATE],
            "channel": [ChatType.CHANNEL],
            "zombie": [ChatType.PRIVATE, ChatType.BOT],
        }

        if query not in chat_types:
            return []

        valid_chat_types = chat_types[query]
        chat_ids = []

        try:
            async for dialog in self.get_dialogs():
                chat = dialog.chat
                if not chat:
                    continue
                if query == "zombie":
                    if chat.type in valid_chat_types and not chat.full_name:
                        chat_ids.append(chat.id)
                elif chat.type in valid_chat_types:
                    chat_ids.append(chat.id)

        except Exception as e:
            print(f"Error saat mengambil chat ID: {str(e)}")

        return chat_ids

    async def get_sticker_packs(self, query):
        queries = {
            "set": "set",
            "set_id": "set.id",
            "set_access_hash": "set.access_hash",
            "set_short_name": "set.short_name",
            "cover": "cover",
            "cover_id": "cover.id",
            "cover_access_hash": "cover.access_hash",
            "cover_file_reference": "cover.file_reference",
            "count": "count",
        }
        if query not in queries:
            return []
        my_stickers = await self.invoke(
            raw.functions.messages.GetMyStickers(offset_id=0, limit=50)
        )
        if not my_stickers.sets:
            return [] if query != "count" else 0
        results = []
        for pack in my_stickers.sets:
            if query == "count":
                return my_stickers.count
            keys = queries[query].split(".")
            value = pack
            for key in keys:
                value = getattr(value, key, None)
                if value is None:
                    break
            if value is not None:
                results.append(value)
        return results

    async def get_sticker_sets(self):
        sticker_set = []
        my_stickers = await self.invoke(
            raw.functions.messages.GetMyStickers(offset_id=0, limit=10)
        )
        for pack in my_stickers.sets:
            if pack.set and pack.set.id:
                sticker_set.append(pack.set)
        return sticker_set

    async def get_stiker_cover(self):
        sticker_cover = []
        my_stickers = await self.invoke(
            raw.functions.messages.GetMyStickers(offset_id=0, limit=10)
        )
        for pack in my_stickers.sets:
            if pack.cover and pack.cover.id:
                sticker_cover.append(pack.cover)
        return sticker_cover

    async def get_invite_link(self, chat_id):
        chat_member = await self.get_chat_member(chat_id, self.me.id)
        if not chat_member.privileges or not chat_member.privileges.can_invite_users:
            return None
        try:
            async for link in self.get_chat_admin_invite_links(
                chat_id, self.me.id, limit=1
            ):
                if link and link.invite_link:
                    return link.invite_link
        except ChatAdminRequired:
            try:
                link = await self.export_chat_invite_link(chat_id)
            except Exception:
                return None
        return None

    def get_file_id(self, message) -> Optional[str]:
        if message.photo:
            return message.photo.file_id
        elif message.video:
            return message.video.file_id
        elif message.animation:
            return message.animation.file_id
        elif message.audio:
            return message.audio.file_id
        elif message.document:
            return message.document.file_id
        elif message.sticker:
            return message.sticker.file_id
        elif message.voice:
            return message.voice.file_id
        else:
            return None

    def get_type_media(self, message) -> Optional[str]:
        if message.photo:
            return "photo"
        elif message.video:
            return "video"
        elif message.animation:
            return "animation"
        elif message.audio:
            return "audio"
        elif message.document:
            return "document"
        elif message.sticker:
            return "sticker"
        elif message.voice:
            return "voice"
        else:
            return None

    async def get_call(self, chat_id: int) -> Optional[raw.types.InputGroupCall]:
        try:
            chat = await self.resolve_peer(chat_id)
        except (PeerIdInvalid, ChannelInvalid):
            return None

        if isinstance(chat, raw.types.InputPeerChannel):
            full_chat = await self.invoke(
                raw.functions.channels.GetFullChannel(
                    channel=raw.types.InputChannel(
                        channel_id=chat.channel_id, access_hash=chat.access_hash
                    )
                )
            )
        else:
            full_chat = await self.send(
                raw.functions.messages.GetFullChat(chat_id=chat_id)
            )

        input_call = full_chat.full_chat.call

        if input_call is not None:
            call_details = await self.invoke(
                raw.functions.phone.GetGroupCall(call=input_call, limit=-1)
            )
            call = call_details.call

            if call is not None and call.schedule_date is not None:
                return None

            return call

        return None

    async def admin_list(self, message):
        return [
            member.user.id
            async for member in message._client.get_chat_members(
                message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS
            )
        ]

    def extract_type_and_text(self, message):
        args = message.text.split(None, 2)
        if len(args) < 2:
            return None, None

        type = args[1]
        msg = (
            message.reply_to_message.text
            if message.reply_to_message
            else args[2] if len(args) > 2 else None
        )
        return type, msg

    def new_arg(self, message):
        if message.reply_to_message and len(message.command) < 3:
            msg = message.reply_to_message.text or message.reply_to_message.caption
            if not msg:
                return ""
            msg = msg.encode().decode("UTF-8")
            msg = msg.replace(" ", "", 2) if msg[2] == " " else msg
            return msg
        elif len(message.command) > 2:
            return " ".join(message.command[2:])
        else:
            return ""

    def extract_type_and_msg(self, message, is_reply_text=False):
        args = message.text.split(None, 2)

        if len(args) < 2:
            return None, None

        type = args[1]

        if is_reply_text:
            msg = (
                message.reply_to_message.text
                if message.reply_to_message
                else args[2] if len(args) > 2 else None
            )
        else:
            msg = (
                message.reply_to_message
                if message.reply_to_message
                else args[2] if len(args) > 2 else None
            )

        return type, msg

    def get_m(self, message) -> types.Message:
        return message.reply_to_message if message.reply_to_message else message

    def get_message(self, message):
        if message.reply_to_message:
            return message.reply_to_message
        elif len(message.command) > 1:
            return " ".join(message.command[1:])
        return ""

    async def get_username(self, message):
        user = None
        if isinstance(message, types.Message):
            user = message.from_user or message.sender_chat
        elif isinstance(message, types.CallbackQuery):
            user = message.from_user or message.sender_chat
        if not user:
            return None
        return f"@{user.username}" if user.username else "-"

    async def get_mention_from_user(self, user: types.User) -> str:
        user_id = user.id
        first_name = user.first_name or ""
        last_name = user.last_name or ""
        full_name = f"{first_name} {last_name}"
        mention = f"<a href='tg://user?id={user_id}'>{full_name}</a>"
        return mention

    async def get_mention_from_user_id(self, user_id: int) -> str:
        try:
            user = await self.get_users(user_id)
            first_name = user.first_name or ""
            last_name = user.last_name or ""
            full_name = f"{first_name} {last_name}"
            mention = f"[{full_name}](tg://user?id={user_id})"
        except Exception:
            mention = f"[{user_id}](tg://user?id={user_id})"
        return mention

    async def get_mention(self, message):
        if message.reply_to_message:
            if message.reply_to_message.sender_chat:
                return None
            first_name = message.reply_to_message.from_user.first_name or ""
            last_name = message.reply_to_message.from_user.last_name or ""
            full_name = f"{first_name} {last_name}".strip()
            user_id = message.reply_to_message.from_user.id
            mention = f'<a href="tg://user?id={user_id}">{full_name}</a>'
            return mention
        else:
            if message.entities:
                for entity in message.entities:
                    if entity.type in ["mention", "text_mention"]:
                        if entity.type == "mention":
                            mention = message.text[
                                entity.offset : entity.offset + entity.length
                            ]
                            return mention
                        elif entity.type == "text_mention" and entity.user:
                            full_name = f"{entity.user.first_name} {entity.user.last_name or ''}".strip()
                            mention = f'<a href="tg://user?id={entity.user.id}">{full_name}</a>'
                            return mention
            first_name = message.from_user.first_name or ""
            last_name = message.from_user.last_name or ""
            full_name = f"{first_name} {last_name}".strip()
            mention = f'<a href="tg://user?id={message.from_user.id}">{full_name}</a>'
        return mention

    def get_arg(self, message):
        if message.reply_to_message and len(message.command) < 2:
            msg = message.reply_to_message.text or message.reply_to_message.caption
            if not msg:
                return ""
            msg = msg.encode().decode("UTF-8")
            msg = msg.replace(" ", "", 1) if msg[1] == " " else msg
            return msg
        elif len(message.command) > 1:
            return " ".join(message.command[1:])
        else:
            return ""

    async def get_text(
        self,
        message: Union[types.Message, types.CallbackQuery],
        with_message_text: Optional[bool] = True,
    ) -> Optional[str]:
        quote = getattr(message, "quote", None)
        command_text = ""

        if with_message_text and getattr(message, "text", None):
            parts = message.text.strip().split(None, 1)
            if len(parts) > 1:
                command_text = parts[1]

        if quote and (quote.text or quote.caption):
            base = html.escape(quote.text or quote.caption or "")
            return f"{base}\n\n{html.escape(command_text)}" if command_text else base

        elif getattr(message, "reply_to_message", None):
            base = html.escape(
                message.reply_to_message.text or message.reply_to_message.caption or ""
            )
            return f"{base}\n\n{html.escape(command_text)}" if command_text else base

        elif with_message_text and command_text:
            return html.escape(command_text)

        return ""

    async def bash(self, cmd: str) -> Tuple[str, str]:
        def sync_run():
            try:
                result = subprocess.run(
                    ["/bin/bash", "-c", cmd],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                return result.stdout.strip(), result.stderr.strip()
            except Exception as e:
                logger.error(f"Error BaseClient bash: {e}")
                return "", f"Failed to run bash: {e}"

        try:
            return await asyncio.to_thread(sync_run)
        except Exception as e:
            logger.error(f"Failed Fallback async: {e}")
            return "", f"Unhandled error: {e}"

    async def run_cmd(self, cmd: str):
        def sync_run():
            try:
                process = subprocess.run(
                    shlex.split(cmd),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                return (
                    process.stdout.strip(),
                    process.stderr.strip(),
                    process.returncode,
                    process.pid,
                )
            except Exception as e:
                logger.error(f"Error Run Cmd: {e}")
                return "", f"Unhandled Error: {e}", -1, -1

        return await asyncio.to_thread(sync_run)

    async def aexec(self, code: str, c, m):
        exec(
            "async def __aexec(c, m): "
            + "\n chat = m.chat"
            + "\n r = m.reply_to_message"
            + "\n c = c"
            + "\n m = m"
            + "\n p = print"
            + "".join(f"\n {line}" for line in code.split("\n"))
        )
        return await locals()["__aexec"](c, m)

    async def shell_exec(
        self, code: str, treat: bool = True
    ) -> Tuple[Union[str, bytes], object]:
        def sync_shell():
            try:
                process = subprocess.Popen(
                    ["/bin/bash", "-c", code],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=bool(treat),
                )
                stdout, stderr = process.communicate()
                return (
                    stdout.strip() if treat and stdout else stdout,
                    stderr.strip() if treat and stderr else stderr,
                    process,
                )
            except Exception as e:
                return (
                    f"shell_exec error: {e}" if treat else str(e).encode(),
                    None,
                    None,
                )

        try:
            stdout, stderr, process = await asyncio.to_thread(sync_shell)
            return stdout, process
        except Exception as e:
            logger.error(f"Shell Exec Fatal error: {e}")
            return (
                f"shell_exec fatal error: {e}" if treat else str(e).encode(),
                None,
            )

    async def extract_userid(self, message, text):
        def is_int(text):
            try:
                int(text)
            except ValueError:
                return False
            return True

        text = text.strip()

        if is_int(text):
            return int(text)

        try:
            entities = message.entities
            app = message._client
            entity = entities[1 if message.text.startswith("/") else 0]
            if entity.type == enums.MessageEntityType.MENTION:
                try:
                    return (await app.get_users(text)).id
                except (UsernameNotOccupied, UsernameInvalid):
                    return None
            if entity.type == enums.MessageEntityType.TEXT_MENTION:
                return entity.user.id
        except (AttributeError, IndexError, ValueError):
            return None

    async def extract_user_and_reason(self, message, sender_chat=False):
        args = message.text.strip().split()
        text = message.text
        user = None
        reason = None
        if message.reply_to_message:
            reply = message.reply_to_message
            if not reply.from_user:
                if (
                    reply.sender_chat
                    and reply.sender_chat != message.chat.id
                    and sender_chat
                ):
                    id_ = reply.sender_chat.id
                else:
                    return None, None
            else:
                id_ = reply.from_user.id

            if len(args) < 2:
                reason = None
            else:
                reason = text.split(None, 1)[1]
            return id_, reason

        if len(args) == 2:
            user = text.split(None, 1)[1]
            return await self.extract_userid(message, user), None

        if len(args) > 2:
            user, reason = text.split(None, 2)[1:]
            return await self.extract_userid(message, user), reason

        return user, reason

    async def extract_user(self, message):
        return (await self.extract_user_and_reason(message))[0]

    async def extract_chat_and_reason(
        self, message
    ) -> Tuple[int, Optional[Union[int, str]]]:
        args = self.get_arg(message)
        chat_id: Optional[int] = None
        reason: Optional[Union[int, str]] = None

        if message.reply_to_message:
            chat_id = await self.extract_chat_from_reply(message.reply_to_message)
            if message.reply_to_message.caption:
                reason = message.reply_to_message.caption
            elif message.reply_to_message.text:
                reason = message.reply_to_message.text
            else:
                reason = " ".join(args[1:]) if len(args) > 1 else None
            return chat_id or message.chat.id, self._normalize_reason(reason)

        if len(args) >= 2:
            candidate = args[1]
            if candidate.isdigit():
                chat_id = message.chat.id
                reason = message.text.split(None, 1)[1]
                return chat_id, self._normalize_reason(reason)

            chat_id = await self.resolve_chat_id(candidate, message)
            if chat_id:
                reason = " ".join(args[2:]) if len(args) > 2 else None
                return chat_id, self._normalize_reason(reason)
            else:
                chat_id = message.chat.id
                reason = " ".join(args[1:])
                return chat_id, self._normalize_reason(reason)

        return message.chat.id, self._normalize_reason(
            " ".join(args[1:]) if len(args) >= 1 else None
        )

    async def extract_chat_from_reply(self, rep) -> Optional[int]:
        reply = rep.caption if rep.caption else rep.text
        if not reply:
            return None

        patterns = [
            r"-100\d{9,13}",
            r"https?://t\.me/(?:joinchat/|)\+?[a-zA-Z0-9_-]+",
            r"@[a-zA-Z0-9_]{3,}",
        ]

        for pattern in patterns:
            match = re.search(pattern, reply)
            if match:
                return await self.resolve_chat_id(match.group(0), rep)

        return None

    async def resolve_chat_id(self, raw: str, message) -> Optional[int]:
        raw = raw.strip()

        if raw.startswith("@"):
            try:
                chat = await self.get_chat(raw)
                return chat.id
            except Exception:
                return None

        if raw.startswith("-100") or raw.isdigit():
            try:
                return int(raw)
            except ValueError:
                return None

        if "t.me/" in raw:
            try:
                chat = await self.get_chat(raw)
                return chat.id
            except Exception:
                return None

        return None

    def _normalize_reason(self, reason: Optional[str]) -> Optional[Union[int, str]]:
        if reason is None:
            return None
        reason = reason.strip()
        if reason.isdigit():
            try:
                return int(reason)
            except ValueError:
                return reason
        return reason

    async def extract_chat(self, message):
        args = message.text.strip().split()
        chat_id = None
        rep = message.reply_to_message

        if rep:
            chat_id = await self.extract_chat_from_reply(rep)

        if len(args) >= 2:
            chat = args[1]

            if chat.startswith("@"):
                try:
                    chat_info = await self.get_chat(chat)
                    chat_id = chat_info.id
                except Exception as e:
                    print(f"🔴 Error saat mendapatkan chat ID: {e}")
                    chat_id = None
            elif chat.startswith("-100") or chat.isdigit():
                try:
                    chat_id = int(chat)
                except ValueError:
                    chat_id = None
            else:
                chat_id = None

        if chat_id is None:
            chat_id = message.chat.id

        return chat_id

    def get_var_and_value(self, message, is_premium):
        if len(message.command) < 3:
            return None, None
        command, variable, value = message.command[:3]

        if is_premium:
            emoji_id = None
            if message.entities:
                for entity in message.entities:
                    if entity.custom_emoji_id:
                        emoji_id = entity.custom_emoji_id
                        break
            if emoji_id:
                return variable, f"<emoji id={emoji_id}>{value}</emoji>"

        return variable, value

    def extract_var_and_value(self, message):
        args = message.text.strip().split()
        cmd = None
        var = None
        value = None

        rep = message.reply_to_message
        if rep:
            if len(args) <= 1:
                return args[0], None, None
            elif len(args) == 2:
                return args[0], args[1], None

        if len(args) < 3:
            return args[0], None, None

        cmd, var, value = args[0], args[1], " ".join(args[2:])

        return cmd, var, value

    def extract_var(self, message):
        args = message.text.strip().split()
        cmd = None
        var = None

        rep = message.reply_to_message
        if rep:
            if len(args) <= 1:
                return args[0], None
            elif len(args) == 2:
                return args[0], args[1]

        if len(args) < 3:
            return args[0], None

        cmd, var = args[0], " ".join(args[0:])

        return cmd, var

