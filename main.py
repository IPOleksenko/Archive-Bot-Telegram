import asyncio
from io import BytesIO
import zipfile
from os import getenv
import time
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command

load_dotenv()

API_TOKEN = getenv("TOKEN")

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

user_files = {}

@dp.message(Command("start"))
@dp.message(Command("help"))
async def help_command(message: types.Message):
    await message.reply(
        "📖 Instructions:\n\n"
        "1️⃣ Send me any content (files, photos, videos, audio, stickers, text, etc.).\n"
        "2️⃣ Use /get to download everything as a ZIP archive.\n"
        "3️⃣ Use /clear to delete all saved content.\n"
        "4️⃣ Use /help or /start to see this message again."
    )

@dp.message(Command("get"))
async def send_archive(message: types.Message):
    user_id = message.from_user.id
    files = user_files.get(user_id)

    if not files:
        await message.reply("❌ You don’t have any saved files yet.")
        return

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for filename, data in files:
            zipf.writestr(filename, data)
    buffer.seek(0)

    await message.reply_document(
        types.BufferedInputFile(buffer.read(), filename="files.zip")
    )

    user_files[user_id] = []

@dp.message(Command("clear"))
async def clear_files(message: types.Message):
    user_id = message.from_user.id
    if user_files.get(user_id):
        user_files[user_id] = []
        await message.reply("🗑️ Your files have been deleted.")
    else:
        await message.reply("❌ You don’t have any saved files.")

@dp.message(
    F.photo | F.video | F.document | F.audio |
    F.voice | F.video_note | F.animation | F.sticker
)
async def handle_file(message: types.Message):
    handlers = {
        "document": lambda m: (m.document.file_id, m.document.file_name),
        "photo": lambda m: (m.photo[-1].file_id, f"photo_{m.photo[-1].file_unique_id}.jpg"),
        "video": lambda m: (
            m.video.file_id,
            m.video.file_name or f"video_{m.video.file_unique_id}.mp4"
        ),
        "audio": lambda m: (
            m.audio.file_id,
            m.audio.file_name or f"audio_{m.audio.file_unique_id}.mp3"
        ),
        "voice": lambda m: (m.voice.file_id, f"voice_{m.voice.file_unique_id}.ogg"),
        "video_note": lambda m: (m.video_note.file_id, f"videonote_{m.video_note.file_unique_id}.mp4"),
        "animation": lambda m: (
            m.animation.file_id,
            m.animation.file_name or f"animation_{m.animation.file_unique_id}.mp4"
        ),
        "sticker": lambda m: (
            m.sticker.file_id,
            f"sticker_{m.sticker.file_unique_id}.{'tgs' if m.sticker.is_animated else 'webp'}"
        ),
    }

    for attr, extractor in handlers.items():
        if getattr(message, attr):
            file_id, filename = extractor(message)
            break
    else:
        await message.reply("❌ Unsupported file type.")
        return

    file = await bot.get_file(file_id)
    file_bytes = await bot.download_file(file.file_path)

    user_files.setdefault(message.from_user.id, []).append((filename, file_bytes.read()))
    await message.reply(f"✅ {filename} saved.")

@dp.message()
async def handle_other(message: types.Message):
    timestamp = time.time_ns()
    filename = f"text_{timestamp}.txt"

    content = []
    if message.text:
        content.append(message.text)
    elif message.caption:
        content.append(message.caption)
    else:
        content.append(str(message.model_dump(exclude_none=True)))

    data = "\n".join(content).encode("utf-8")

    user_files.setdefault(message.from_user.id, []).append((filename, data))
    await message.reply(f"📝 Saved text as {filename}.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
