from main.callbacks.callback import handler


async def help_func(client, message):
    handler.history.reset(message.from_user.id)
    return await handler.render_help_page(message, 1)
