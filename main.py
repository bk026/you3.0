import os
import yt_dlp
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler,
    MessageHandler, CallbackQueryHandler,
    filters, ContextTypes
)
from config import BOT_TOKEN, CHANNEL_USERNAME

async def is_user_joined_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_member = await context.bot.get_chat_member(CHANNEL_USERNAME, user_id)
    return chat_member.status in ["member", "administrator", "creator"]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome! Send a YouTube link to download MP3 or Video."
    )

async def handle_youtube(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_user_joined_channel(update, context):
        await update.message.reply_text(
            f"🚫 First join our channel {CHANNEL_USERNAME} to use this bot!"
        )
        return

    url = update.message.text
    buttons = [
        [InlineKeyboardButton("🎵 Download MP3", callback_data=f"mp3|{url}")],
        [InlineKeyboardButton("📹 Download Video", callback_data=f"video|{url}")]
    ]
    await update.message.reply_text(
        "Choose format:",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data.split("|")
    choice, url = data[0], data[1]

    if choice == "video":
        qualities = ["144p", "360p", "480p", "720p", "1080p"]
        buttons = [[InlineKeyboardButton(q, callback_data=f"{q}|{url}")] for q in qualities]
        await query.edit_message_text(
            "Select video quality:",
            reply_markup=InlineKeyboardMarkup(buttons)
        )
    elif choice == "mp3":
        await download_media(query, url, "mp3")
    elif "p" in choice:
        await download_media(query, url, choice)

async def download_media(query, url, mode):
    await query.edit_message_text("⬇️ Downloading... please wait")

    ydl_opts = {}
    filename = "output"

    if mode == "mp3":
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": f"{filename}.mp3",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
        output_path = f"{filename}.mp3"
    else:
        ydl_opts = {
            "format": f"bestvideo[height<={mode[:-1]}]+bestaudio/best",
            "outtmpl": f"{filename}.mp4",
        }
        output_path = f"{filename}.mp4"

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    await query.edit_message_text("✅ Done! Uploading...")
    await query.message.reply_document(open(output_path, "rb"))
    os.remove(output_path)

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_youtube))
    app.add_handler(CallbackQueryHandler(button_callback))
    print("✅ Bot started...")
    app.run_polling()

if __name__ == "__main__":
    main()
