import asyncio
import contextlib
import html
import io
import os
import shutil
import subprocess
from time import perf_counter, time
from typing import Any, Dict, Union

import aiofiles
import pyrogram
from meval import meval

import config
from loggers import logger
from main.database_sqlite import blockwordsdb, groupdb, userdb
from main.utilities import BOT

eval_tasks: Dict[int, Any] = {}


def convert_seconds(seconds: Union[int, float]) -> str:
    if seconds == 0:
        return "-"

    result_converted = []
    if seconds >= 1:
        result_converted.append(
            f"{int(seconds)} Second{'s' if int(seconds) > 1 else ''}"
        )
    elif seconds > 0:
        result_converted.append(
            f"{'{:.3f}'.format(seconds).rstrip('0').rstrip('.')} Seconds"
        )

    return ", ".join(result_converted)


async def eval_command(client, message):
    if len(message.text.split()) == 1:
        return await message.reply_text("<b>No Code!</b>", quote=True)

    reply_text = await message.reply_text(
        f">Executing `{message.text.split(maxsplit=1)[1]}`...",
        reply_markup=pyrogram.helpers.ikb([[("Cancel", "Canceleval")]]),
    )
    t1 = time()

    async def eval_func() -> None:
        eval_code = message.text.split(maxsplit=1)[1]
        eval_vars = {
            # PARAMETERS
            "q": message.quote,
            "c": client,
            "m": message,
            "u": (message.reply_to_message or message).from_user,
            "r": message.reply_to_message,
            "chat": message.chat,
            "p": print,
            # PYROGRAM
            "asyncio": asyncio,
            "pyrogram": pyrogram,
            "raw": pyrogram.raw,
            "enums": pyrogram.enums,
            "types": pyrogram.types,
            "errors": pyrogram.errors,
            "utils": pyrogram.utils,
            "helpers": pyrogram.helpers,
            # LOCAL
            "config": config,
            # DATABASE
            "group": groupdb,
            "user": userdb,
            "blw": blockwordsdb,
        }

        start_time = client.loop.time()

        file = io.StringIO()
        with contextlib.redirect_stdout(file):
            try:
                meval_out = await meval(eval_code, globals(), **eval_vars)
                print_out = file.getvalue().strip() or str(meval_out) or "None"
            except Exception as exception:
                print_out = repr(exception)

        elapsed_time = client.loop.time() - start_time

        converted_time = convert_seconds(elapsed_time)

        final_output = (
            f"<blockquote expandable>{html.escape(print_out)}</blockquote>\n"
            f"<b>Elapsed:</b> {converted_time}"
        )
        if len(final_output) > 4096:
            filename = "output.txt"
            async with aiofiles.open(filename, "w+", encoding="utf8") as out_file:
                await out_file.write(str(print_out))
            t2 = time()
            keyboard = pyrogram.helpers.ikb([[("⏳", f"runtime {t2 - t1} Seconds")]])
            await message.reply_document(
                document=filename,
                caption=f"<b>EVAL :</b>\n<code>{eval_code[0:980]}</code>\n\n<b>Results:</b>\nAttached Document",
                quote=False,
                reply_markup=keyboard,
            )
            os.remove(filename)
            await reply_text.delete()
        else:
            t2 = time()
            keyboard = pyrogram.helpers.ikb(
                [
                    [
                        ("⏳", f"runtime {round(t2 - t1, 3)} Seconds"),
                        ("🗑", f"forceclose abc|{message.from_user.id}"),
                    ]
                ]
            )
            await message.reply(final_output, reply_markup=keyboard)
            await reply_text.delete()

    task_id = message.id
    _e_task = asyncio.create_task(eval_func())

    eval_tasks[task_id] = _e_task

    try:
        await _e_task
    except asyncio.CancelledError:
        await reply_text.edit_text("<b>Process Cancelled!</b>")
    finally:
        if task_id in eval_tasks:
            del eval_tasks[task_id]


@BOT.CALLBACK("forceclose")
async def forceclose_command(_, query):
    callback_data = query.data.strip()
    callback_request = callback_data.split(None, 1)[1]
    queries, user_id = callback_request.split("|")
    if query.from_user.id != int(user_id):
        try:
            return await query.answer(
                "This is not for you stay away from here", show_alert=True
            )
        except Exception:
            return
    try:
        await query.message.delete()
    except Exception:
        return


@BOT.CALLBACK("Canceleval")
async def canceleval_cq(_, callback_query):
    await callback_query.answer()
    reply_message_id = callback_query.message.reply_to_message_id
    if not reply_message_id:
        return

    def cancel_task(task_id) -> bool:
        task = eval_tasks.get(task_id, None)
        if task and not task.done():
            task.cancel()
            return True
        return False

    canceled = cancel_task(reply_message_id)
    if not canceled:
        return


async def shell_func(client, message):
    if len(message.command) < 2:
        return await message.reply("Noob!!")

    cmd_text = message.text.split(maxsplit=1)[1]
    text = f"> <b>Command:</b>\n<pre><code>{cmd_text}</code></pre>\n\n"
    start_time = perf_counter()

    proses = await message.reply(
        f"> <b>Executing:</b>\n\n<pre><code>{cmd_text}</code></pre>"
    )

    try:
        stdout, stderr = await client.bash(cmd_text)
    except asyncio.TimeoutError:
        text += "> <b>Timeout expired!!</b>"
        await message.reply(text)
        return await proses.delete()
    finally:
        duration = perf_counter() - start_time

    stdout = stdout or ""
    stderr = stderr or ""

    try:
        if cmd_text.startswith("cat "):
            filepath = cmd_text.split("cat ", 1)[1].strip()
            output_filename = os.path.basename(filepath)
        else:
            safe_name = cmd_text.replace(" ", "_").replace("/", "_")
            output_filename = f"{safe_name}.txt"

        if len(stdout) > 4000:
            await proses.edit("> <b>Result oversize, sending as file ..</b>")
            with open(output_filename, "w", encoding="utf-8") as file:
                file.write(stdout)

            await message.reply_document(
                output_filename,
                caption=f"> <b>Command completed in {duration:.2f} seconds.</b>",
            )
        else:
            if stdout.strip():
                text += f"<blockquote expandable><code>{stdout}</code></blockquote>"
            if stderr.strip():
                text += f"<blockquote expandable><b>stderr:</b>\n{stderr}</blockquote>"

            text += f"\n<b>Completed in {duration:.2f} seconds.</b>"
            await message.reply(text)
    except Exception as e:
        await message.reply(f"> <b>Error:</b>\n\n<pre><code>{e}</code></pre>")
    finally:
        if os.path.exists(output_filename):
            os.remove(output_filename)
        return await proses.delete()


async def stop_main():
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    logger(__name__).info(f"📌 Total task yang akan dihentikan: {len(tasks)}")

    if not tasks:
        logger(__name__).info("✅ Tidak ada task yang berjalan.")
        return

    for task in tasks:
        if not task.done():
            task.cancel()

    await asyncio.sleep(1)

    results = []
    for task in tasks:
        try:
            result = await asyncio.wait_for(asyncio.shield(task), timeout=5)
            results.append(result)
        except asyncio.TimeoutError:
            logger(__name__).error(
                f"⏳ Timeout saat menghentikan task: {task.get_name() or task}"
            )
            results.append(None)
        except asyncio.CancelledError:
            continue
        except Exception as e:
            logger(__name__).error(
                f"⚠️ Task {task.get_name() or task} mengalami error: {e}"
            )

    logger(__name__).info("✅ Semua task dihentikan.")


async def restart_process():
    try:
        await stop_main()
        await asyncio.sleep(2)
        logger(__name__).info("🔄 Menjalankan ulang ..")
        os.execvp("bash", ["chmod", "+x", "./start.sh"])
        os.execvp("bash", ["bash", "-c", "./start.sh"])
    except Exception as e:
        logger(__name__).error(f"❌ Gagal restart: {e}")


async def update_command(client, message):
    try:
        out = subprocess.check_output(
            ["git", "pull", "--rebase", "-f"], stderr=subprocess.STDOUT
        ).decode("utf-8")

    except subprocess.CalledProcessError as err:
        out = err.output.decode("utf-8")

        if "unstaged changes" in out or "please commit or stash them" in out:
            await message.reply("Menyimpan perubahan lokal (stash)...")
            try:
                stash_out = subprocess.check_output(
                    ["git", "stash"], stderr=subprocess.STDOUT
                ).decode("utf-8")
            except subprocess.CalledProcessError as stash_err:
                stash_out = stash_err.output.decode("utf-8")
                return await message.reply(f"Gagal stash:\n<pre>{stash_out}</pre>")

            try:
                out = subprocess.check_output(
                    ["git", "pull", "--rebase", "-f"], stderr=subprocess.STDOUT
                ).decode("utf-8")
            except subprocess.CalledProcessError as final_err:
                out = final_err.output.decode("utf-8")
                return await message.reply(
                    f"❌ Git pull tetap gagal:\n<pre>{out}</pre>"
                )
        else:
            return await message.reply(f"❌ Git pull error:\n<pre>{out}</pre>")

    if "Already up to date." in out:
        return await message.reply(f"<pre>{out}</pre>")
    elif len(out) > 4096:
        await client.send_large_output(message, out)
    else:
        await message.reply(f"<pre>{out}</pre>")

    await restart_process()


async def restart_func(client, message):
    response = await message.reply_text("Restarting...")
    try:
        shutil.rmtree("downloads")
        shutil.rmtree("raw_files")
        shutil.rmtree("cache")
    except Exception:
        pass
    await response.edit_text(
        "Restart process started, please wait for few seconds until the bot starts..."
    )
    asyncio.create_task(restart_process())


@BOT.CALLBACK("gitpull")
async def cb_gitpull(client, cq):
    await cq.message.delete()
    return await update_command(client, cq.message)


@BOT.CALLBACK("restart")
async def cb_restart(client, cq):
    await cq.message.delete()
    return await restart_process()
