import traceback
import asyncio
from datetime import datetime
from functools import wraps
from typing import Optional


from config import OWNER_IDS
from loggers import logger
from main import bot


class ErrorHandler:
    def __init__(self):
        self.logger = logger(__name__)

    async def format_error_report(
        self,
        error: Exception,
        update: Optional[object] = None,
        context: Optional[str] = None,
    ) -> str:
        timestamp = datetime.now().strftime("%d-%b-%y %H:%M:%S")

        error_report = [
            "🚨 Error Report 🚨\n",
            f"**Timestamp:** {timestamp}",
            f"**Error Type:** {type(error).__name__}",
        ]

        if context:
            error_report.append(f"Context: {context}")

        if update:
            if hasattr(update, "chat"):
                error_report.extend(
                    [
                        f"**Chat ID:** {update.chat.id}",
                        f"**Chat Type:** {update.chat.type}",
                    ]
                )
            if hasattr(update, "from_user"):
                error_report.extend(
                    [
                        f"**User ID:** {update.from_user.id}",
                        (
                            f"**Username:** @{update.from_user.username}"
                            if update.from_user.username
                            else "Username: N/A"
                        ),
                    ]
                )
            if hasattr(update, "text"):
                error_report.append(f"**Message Text:** {update.text[:100]}...")

        return "\n".join(error_report)

    async def handle_error(
        self,
        client: bot,
        error: Exception,
        update: Optional[object] = None,
        context: Optional[str] = None,
        notify_user: bool = True,
    ):
        try:
            error_report = await self.format_error_report(error, update, context)
            self.logger.error(error_report)

            if notify_user and update and hasattr(update, "reply"):
                try:
                    await update.reply(
                        "Terjadi kesalahan saat memproses permintaan Anda. "
                        "Admin bot telah diberitahu tentang masalah ini."
                    )
                except Exception as e:
                    self.logger.error(f"Failed to notify user: {str(e)}")

            for owner_id in OWNER_IDS:
                try:
                    await client.send_message(owner_id, error_report)
                except Exception as e:
                    self.logger.error(f"Failed to notify owner {owner_id}: {str(e)}")

        except Exception as e:
            self.logger.critical(f"Error in error handler: {str(e)}")

def error_handler(func):
    error_handler_instance = ErrorHandler()

    @wraps(func)
    async def wrapper(client, update, *args, **kwargs):
        try:
            return await func(client, update, *args, **kwargs)

        except Exception as e:
            err_trace = traceback.format_exc()

            print(f"\n[ERROR] {func.__name__}")
            print(e)
            print(err_trace)

            try:
                await error_handler_instance.handle_error(
                    client,
                    e,
                    update,
                    context=f"Function: {func.__name__}\n\n{err_trace[-2000:]}"
                )
            except Exception as log_err:
                print(f"[LOG ERROR] {log_err}")

            return None

    return wrapper


def timeout_handler(seconds: int):
    error_handler_instance = ErrorHandler()

    def decorator(func):
        @wraps(func)
        async def wrapper(client, update, *args, **kwargs):
            try:
                return await asyncio.wait_for(
                    func(client, update, *args, **kwargs),
                    timeout=seconds
                )

            except asyncio.TimeoutError:
                err = TimeoutError(f"Timeout after {seconds}s")

                print(f"\n[TIMEOUT] {func.__name__}")

                try:
                    await error_handler_instance.handle_error(
                        client,
                        err,
                        update,
                        context=f"Timeout in {func.__name__}"
                    )
                except Exception as log_err:
                    print(f"[LOG ERROR] {log_err}")

                return None

            except Exception as e:
                err_trace = traceback.format_exc()

                print(f"\n[ERROR] {func.__name__}")
                print(err_trace)

                try:
                    await error_handler_instance.handle_error(
                        client,
                        e,
                        update,
                        context=f"Function: {func.__name__}\n\n{err_trace[-2000:]}"
                    )
                except Exception as log_err:
                    print(f"[LOG ERROR] {log_err}")

                return None

        return wrapper

    return decorator
