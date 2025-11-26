from pyrogram import filters

from config import ACTIVE_LIVECHATS, BROADCAST_STATUS
from main import bot
from main.commands import (
    add_blockword,
    add_pro_customer_func,
    add_whitelist_func,
    antibc_func,
    antispam_func,
    blackbox_func,
    broadcast_func,
    broadcaststart_func,
    cantag_func,
    chatgpt_func,
    check_blockword,
    endlivechat_func,
    eval_command,
    gemini_func,
    help_func,
    leave_func,
    list_blockwords,
    list_customer_func,
    livechaton_func,
    message_func,
    remove_blockword,
    remove_whitelist_func,
    replivechat_func,
    restart_func,
    shell_func,
    start_func,
    tag_admins,
    tagstatus_func,
    update_command,
    utag_func,
)
from main.utilities import BOT
from main.utilities.logging import error_handler


# Basic Commands
@BOT.COMMAND("start")
# @error_handler
async def start_handler(client, message):
    return await start_func(client, message)


@BOT.COMMAND("help")
# @error_handler
async def help_handler(client, message):
    return await help_func(client, message)


# Admin Commands
@BOT.COMMAND("antispam")
@BOT.ONLY_GROUP
@BOT.ADMIN
@error_handler
async def antispam_handler(client, message):
    return await antispam_func(client, message)


@BOT.COMMAND("antibc")
@BOT.ONLY_GROUP
@BOT.ADMIN
@error_handler
async def antibc_handler(client, message):
    return await antibc_func(client, message)


@BOT.COMMAND(["all", "tagall", "utag", "mention"])
@BOT.ONLY_GROUP
@BOT.ADMIN
# @error_handler
async def tagall_handler(client, message):
    return await utag_func(client, message)

@BOT.COMMAND("repeat")
@BOT.ONLY_GROUP
@BOT.ADMIN
async def repeat_handler(client, message):
    try:
        from main.plugins.repeat import repeat_func
    except Exception:
        return await notification(client, message, message, "❌ Repeat feature not available.", prefix="Error")
    return await repeat_func(client, message)


@BOT.COMMAND("batal")
@BOT.ONLY_GROUP
@BOT.ADMIN
# @error_handler
async def cancel_handler(client, message):
    return await cantag_func(client, message)


@BOT.COMMAND("tagstatus")
@BOT.ONLY_GROUP
@BOT.ADMIN
async def statustag_cmd(client, message):
    return await tagstatus_func(client, message)


# Owner Commands
@BOT.COMMAND("leave")
@BOT.OWNER
@error_handler
async def leave_handler(client, message):
    return await leave_func(client, message)


@BOT.COMMAND("broadcast", filters.private)
@BOT.OWNER
@error_handler
async def broadcast_handler(client, message):
    return await broadcast_func(client, message)


# Live Chat Commands
@BOT.COMMAND("balaslc")
@BOT.OWNER
@error_handler
async def livechat_reply_handler(client, message):
    return await replivechat_func(client, message)


@BOT.COMMAND("endlc")
@error_handler
async def livechat_end_handler(client, message):
    return await endlivechat_func(client, message)


# AI Commands
@BOT.COMMAND("aigpt")
@BOT.ADMIN
@error_handler
async def aigpt_handler(client, message):
    return await chatgpt_func(client, message)


@BOT.COMMAND("aigemini")
@BOT.ADMIN
@error_handler
async def aigemini_handler(client, message):
    return await gemini_func(client, message)


@BOT.COMMAND("aiblackbox")
@BOT.ADMIN
@error_handler
async def aiblackbox_handler(client, message):
    return await blackbox_func(client, message)


# Whitelist Commands
@BOT.COMMAND("addwhite")
@BOT.ADMIN
@error_handler
async def add_whitelist_handler(client, message):
    return await add_whitelist_func(client, message)


@BOT.COMMAND("remwhite")
@BOT.ADMIN
@error_handler
async def remove_whitelist_handler(client, message):
    return await remove_whitelist_func(client, message)


# Customer Commands
@BOT.COMMAND("addprogroup")
@BOT.OWNER
@error_handler
async def add_pro_customer_handler(client, message):
    return await add_pro_customer_func(client, message)


@BOT.COMMAND("listgroups")
@BOT.OWNER
@error_handler
async def list_customer_handler(client, message):
    return await list_customer_func(client, message)


# Block Word Commands
@BOT.COMMAND("blockword")
@BOT.ONLY_GROUP
@BOT.ADMIN
@error_handler
async def blockword_handler(client, message):
    return await add_blockword(client, message)


@BOT.COMMAND("unblockword")
@BOT.ONLY_GROUP
@BOT.ADMIN
@error_handler
async def unblockword_handler(client, message):
    return await remove_blockword(client, message)


@BOT.COMMAND("blockwords")
@BOT.ONLY_GROUP
@BOT.ADMIN
@error_handler
async def list_blockwords_handler(client, message):
    return await list_blockwords(client, message)


@BOT.COMMAND("checkword")
@BOT.ONLY_GROUP
@BOT.ADMIN
@error_handler
async def check_blockword_handler(client, message):
    return await check_blockword(client, message)


@BOT.COMMAND("eval")
@BOT.OWNER
async def eval_handler(client, message):
    return await eval_command(client, message)


@BOT.COMMAND("sh")
@BOT.OWNER
async def shell_handler(client, message):
    return await shell_func(client, message)


@BOT.COMMAND("update")
@BOT.OWNER
async def update_handler(client, message):
    return await update_command(client, message)


@BOT.COMMAND("reboot")
@BOT.OWNER
async def reboot_handler(client, message):
    return await restart_func(client, message)


@bot.on_message(filters.command(["admin", "admins"], prefixes=["@", ",", "/"]))
@BOT.ONLY_GROUP
async def tag_admins_handler(client, message):
    return await tag_admins(client, message)


# Message Handlers
@BOT.ONMESSAGE(filters.private)
async def private_message_handler(client, message):
    if message.from_user.id in BROADCAST_STATUS:
        return await broadcaststart_func(client, message)
    if message.from_user.id in ACTIVE_LIVECHATS:
        return await livechaton_func(client, message)


@BOT.ONMESSAGE(filters.group & filters.incoming)
@BOT.NONADMIN
@error_handler
async def group_message_handler(client, message):
    return await message_func(client, message)









