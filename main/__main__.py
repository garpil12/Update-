import asyncio
import sys
from importlib import import_module

from aiorun import run, shutdown_waits_for
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import BANNER_IMG_URL, HELP_COMMANDS, LOG_GROUP_ID
from loggers import logger
from main import bot
from main.core import load_modules

# try:
#     import uvloop
#
#     from loggers import logger
#
#     uvloop.install()
#     asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
#     logger(__name__).info("🚀 UvLoop event loop configured successfully")
# except ImportError:
#     asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
#     logger(__name__).info("📋 Using default event loop policy (uvloop not available)")
# except Exception as e:
#     logger(__name__).warning(f"⚠️ Failed to setup uvloop, using default policy: {e}")
#     asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())


async def stop_main():
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    logger(__name__).info(f"📌 Total task yang akan dihentikan: {len(tasks)}")

    if not tasks:
        logger(__name__).info("✅ Tidak ada task yang berjalan.")
        return

    for task in tasks:
        try:
            if not task.done():
                task.cancel()
        except Exception as e:
            logger(__name__).error(f"❗ Gagal cancel task: {e}")

    await asyncio.sleep(1)

    loop = asyncio.get_event_loop()
    results = []
    for task in tasks:
        if loop.is_closed():
            logger(__name__).warning("⚠️ Loop is closed, skip wait_for.")
            continue
        try:
            result = await asyncio.wait_for(asyncio.shield(task), timeout=5)
            results.append(result)
        except TimeoutError:
            logger(__name__).warning(
                f"⏳ Timeout saat menghentikan task: {task.get_name() or task}"
            )
            results.append(None)
        except asyncio.CancelledError:
            continue
        except Exception as e:
            logger(__name__).error(
                f"⚠️ Task {task.get_name() or task} mengalami error: {e}"
            )

        logger(__name__).info(
            f"Task: {task.get_name()}, Done: {task.done()}, Cancelled: {task.cancelled()}"
        )

    logger(__name__).info("✅ Semua task dihentikan.")


async def shutdown_callback(loop=None):
    try:
        if loop and loop.is_closed():
            logger(__name__).warning("Event loop sudah ditutup.")
            return
        await shutdown_waits_for(stop_main())
    except asyncio.CancelledError:
        logger(__name__).warning("Stopped All.")
    except Exception as e:
        logger(__name__).error(f"❌ Error saat shutdown: {e}")


async def load_module(module):
    try:
        imported_module = import_module(f"main.core.{module}")
        if hasattr(imported_module, "__MODULE__") and imported_module.__MODULE__:
            imported_module.__MODULE__ = imported_module.__MODULE__
            if hasattr(imported_module, "__HELP__") and imported_module.__HELP__:
                HELP_COMMANDS[imported_module.__MODULE__.replace(" ", "_").lower()] = (
                    imported_module
                )
        logger(__name__).info(f"Successfully loaded module: {module}")
    except Exception as e:
        logger(__name__).error(f"Failed to load module {module}: {str(e)}")


async def load_plugins():
    modules = load_modules()
    load_tasks = []
    for module in modules:
        load_tasks.append(asyncio.create_task(load_module(module)))
    await asyncio.gather(*load_tasks)
    text = await bot.cek_host()
    text += f"><b> 🤖 @{bot.me.username} Activated!</b>"
    buttons = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🚀 Update", callback_data="gitpull"),
                InlineKeyboardButton("🔃 Restart", callback_data="restart"),
            ],
            [InlineKeyboardButton("🗑️ Close", callback_data="CB_CLOSE")],
        ]
    )
    try:
        await bot.send_photo(
            LOG_GROUP_ID,
            BANNER_IMG_URL,
            caption=text,
            reply_markup=buttons,
        )
    except Exception:
        await bot.send_message(
            LOG_GROUP_ID,
            f"[🤖 @{bot.me.username} 🤖] [🔥 TELAH BERHASIL DIAKTIFKAN! 🔥]",
            reply_markup=buttons,
        )
    logger(__name__).info(
        f"[🤖 @{bot.me.username} 🤖] [🔥 TELAH BERHASIL DIAKTIFKAN! 🔥]"
    )


async def start_bot():
    logger(__name__).info("» Starting Bot ..")
    try:
        await bot.start()
        await load_plugins()
    except FloodWait as e:
        wait_time = int(e.value)
        logger(__name__).error(f"FloodWait for {wait_time} seconds")
        for remaining in range(wait_time, 0, -1):
            sys.stdout.write(f"\r» Wait for {remaining} seconds ..")
            sys.stdout.flush()
            await asyncio.sleep(1)
        logger(__name__).info("\n» Re-Running Bot")
        await bot.start()


async def start_up():
    await start_bot()


if __name__ == "__main__":
    run(
        start_up(),
        loop=bot.loop,
        shutdown_callback=shutdown_callback,
    )
