from config import ACTIVE_LIVECHATS, OWNER_IDS


async def livechaton_func(client, message):
    """
    Fungsi untuk meneruskan pesan livechat ke grup log.
    """
    if message.text and message.text.startswith("/"):
        return
    originmessage = message
    if message.from_user.id in ACTIVE_LIVECHATS:
        # Meneruskan pesan ke grup log
        for owner_id in OWNER_IDS:
            try:
                await client.send_message(
                    owner_id,
                    f"💬 ʟɪᴠᴇᴄʜᴀᴛ \n<blockquote> ꜰʀᴏᴍ : {message.from_user.mention}\n> ᴛᴇxᴛ : {message.text}</blockquote>",
                )
            except Exception as e:
                return await message.reply(
                    f"Terjadi kesalahan saat mengirim pesan ke admin: {e}"
                )
        return await client.send_message(
            chat_id=message.from_user.id,
            text="> Pesan Anda telah diteruskan ke admin.",
            reply_to_message_id=originmessage.id,
        )


async def livechat_func(client, callback):
    """
    Fungsi untuk memulai livechat dengan bot.
    """
    # Periksa apakah user sedang dalam livechat
    if callback.from_user.id in ACTIVE_LIVECHATS:
        await callback.message.reply(
            "Anda sudah berada dalam mode livechat. Ketik /endlc untuk mengakhiri."
        )
        return

    # Simpan info livechat ke dalam dictionary
    ACTIVE_LIVECHATS[callback.from_user.id] = {
        "chat_id": callback.from_user.id,
        "message_id": callback.from_user.id,
    }

    # Kirim pesan ke grup log
    for owner_id in OWNER_IDS:
        await client.send_message(
            owner_id,
            f"💬 ʟɪᴠᴇᴄʜᴀᴛ ᴅɪᴍᴜʟᴀɪ\n<blockquote>ᴜꜱᴇʀ :{callback.from_user.mention}\n<code>/balaslc {callback.from_user.id}</code> untuk membalas pesan.</blockquote>",
        )

    await callback.message.reply(
        "Livechat dimulai. Silakan kirim pesan Anda, Ketik /endlc untuk mengakhiri."
    )


async def replivechat_func(client, message):
    """
    Fungsi untuk membalas pesan livechat oleh admin.
    """
    originmessage = message
    # Periksa apakah ada livechat yang aktif
    if not ACTIVE_LIVECHATS:
        await message.reply("> Tidak ada livechat yang aktif saat ini.")
        return

    # Ambil ID pengguna yang akan dibalas
    user_id = int(message.text.split()[1])

    # Simpan info livechat yang akan dibalas
    livechat_info = ACTIVE_LIVECHATS.get(user_id)
    if not livechat_info:
        await message.reply("> Tidak ada livechat yang aktif untuk pengguna ini.")
        return

    # Kirim pesan balasan ke grup log
    await client.send_message(
        livechat_info["chat_id"],
        f"Admin {message.from_user.mention} membalas pesan livechat dari anda.\n> {' '.join(message.text.split()[2:])}",
    )

    return await client.send_message(
        chat_id=message.from_user.id,
        text="> Pesan Anda telah dikirim ke user yang memulai livechat.",
        reply_to_message_id=originmessage.id,
    )


async def endlivechat_func(client, message):
    """
    Fungsi untuk mengakhiri livechat.
    """
    # Periksa apakah user sedang dalam livechat
    if message.from_user.id not in ACTIVE_LIVECHATS:
        await message.reply("> Anda tidak sedang dalam mode livechat.")
        return

    # Hapus info livechat dari dictionary
    del ACTIVE_LIVECHATS[message.from_user.id]

    await message.reply("> Livechat telah berakhir.")
