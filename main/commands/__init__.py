from main.commands.antibc import antibc_func
from main.commands.antispam import antispam_func
from main.commands.artificial import blackbox_func, chatgpt_func, gemini_func
from main.commands.blockword import (
    add_blockword,
    check_blockword,
    list_blockwords,
    remove_blockword,
)
from main.commands.broadcast import (
    broadcast_func,
    broadcaststart_func,
)
from main.commands.customer import (
    add_free_customer_func,
    add_pro_customer_func,
    get_page_content,
    list_customer_func,
    remove_pro_customer_func,
    send_paginated_message,
)
from main.commands.eval import (
    convert_seconds,
    eval_command,
    eval_tasks,
    restart_func,
    restart_process,
    shell_func,
    stop_main,
    update_command,
)
from main.commands.help import help_func
from main.commands.leavechat import leave_func
from main.commands.livechat import (
    endlivechat_func,
    livechat_func,
    livechaton_func,
    replivechat_func,
)
from main.commands.message import message_func, word_to_char_set
from main.commands.misc import get_mention_from_user, get_text, tag_admins
from main.commands.start import start_func
from main.commands.tagall import cantag_func, tagstatus_func, utag_func
from main.commands.whitelist import (
    add_whitelist_func,
    remove_whitelist_func,
)

# import asyncio
#
# from loggers import logger
#
# try:
#     import uvloop
#
#     uvloop.install()
#     logger(__name__).info("🚀 Uvloop event loop configured successfully")
# except ImportError:
#     asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
#     logger(__name__).info(
#         "📋 Using default asyncio event loop policy (uvloop not installed)"
#     )
# except Exception as e:
#     asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
#     logger(__name__).warning(f"⚠️ Failed to configure uvloop, using default policy: {e}")
#
# from glob import glob
# from os.path import basename, dirname, isfile
#
# from .antibc import antibc_func
# from .antispam import antispam_func
# from .artificial import blackbox_func, chatgpt_func, gemini_func
# from .blockword import add_blockword, check_blockword, list_blockwords, remove_blockword
# from .broadcast import (
#     broadcast_func,
#     broadcaststart_func,
#     format_broadcast_report,
#     process_broadcast,
# )
# from .customer import (
#     add_free_customer_func,
#     add_pro_customer_func,
#     get_page_content,
#     list_customer_func,
#     remove_pro_customer_func,
#     send_paginated_message,
# )
# from .eval import (
#     convert_seconds,
#     eval_command,
#     eval_tasks,
#     restart_process,
#     stop_main,
#     update_command,
# )
# from .leavechat import leave_func
# from .livechat import endlivechat_func, livechat_func, livechaton_func, replivechat_func
# from .message import message_func, word_to_char_set
# from .misc import get_mention_from_user, get_text, tag_admins
# from .start import start_func
# from .tagall import (
#     add_chat_process,
#     build_delete_button,
#     cantag_func,
#     delete_mentions_callback,
#     get_chat_process,
#     process_tagall_reply,
#     process_tagall_text,
#     remove_chat_process,
#     send_reply_with_content,
#     tagstatus_func,
#     update_chat_process,
#     utag_func,
# )
# from .whitelist import (
#     add_whitelist_func,
#     get_user_id_and_mention,
#     remove_whitelist_func,
# )
#
#
# def import_modular():
#     mod_paths = glob(f"{dirname(__file__)}/*.py")
#     return sorted(
#         [
#             basename(f)[:-3]
#             for f in mod_paths
#             if isfile(f) and f.endswith(".py") and not f.endswith("__init__.py")
#         ]
#     )
#
#
# PLUGINS = import_modular()
#
#
# __all__ = [
#     "antibc_func",
#     "antispam_func",
#     "blackbox_func",
#     "chatgpt_func",
#     "gemini_func",
#     "add_blockword",
#     "check_blockword",
#     "list_blockwords",
#     "remove_blockword",
#     "broadcast_func",
#     "broadcaststart_func",
#     "format_broadcast_report",
#     "process_broadcast",
#     "add_free_customer_func",
#     "add_pro_customer_func",
#     "get_page_content",
#     "list_customer_func",
#     "remove_pro_customer_func",
#     "send_paginated_message",
#     "convert_seconds",
#     "eval_command",
#     "eval_tasks",
#     "restart_process",
#     "stop_main",
#     "update_command",
#     "leave_func",
#     "endlivechat_func",
#     "livechat_func",
#     "livechaton_func",
#     "replivechat_func",
#     "message_func",
#     "word_to_char_set",
#     "get_mention_from_user",
#     "get_text",
#     "tag_admins",
#     "start_func",
#     "add_chat_process",
#     "build_delete_button",
#     "cantag_func",
#     "delete_mentions_callback",
#     "get_chat_process",
#     "process_tagall_reply",
#     "process_tagall_text",
#     "remove_chat_process",
#     "send_reply_with_content",
#     "tagstatus_func",
#     "update_chat_process",
#     "utag_func",
#     "add_whitelist_func",
#     "get_user_id_and_mention",
#     "remove_whitelist_func",
# ]
