import asyncio
import os
import uuid
import yt_dlp
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

# --- Токен берём из Render -> Environment -> BOT_TOKEN ---
# В GitHub токен НЕ пишем!
TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Храним названия музыки для кнопки
music_titles = {}

def download_audio_from_link(url: str):
    """Качает аудио с ЛЮБОЙ ссылки соц.сети"""
    folder = "downloads"
    os.makedirs(folder, exist_ok=True)
    file_id = str(uuid.uuid4())[:8]
    out_path = f"{folder}/{file_id}.%(ext)s"

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': out_path,
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get('title', 'Музыка')
        uploader = info.get('uploader', '')
        if uploader and uploader not in title:
            title = f"{uploader} - {title}"

    file_path = f"{folder}/{file_id}.mp3"
    return file_path, title

def search_full_music(title: str):
    """Ищет полную версию музыки на YouTube"""
    ydl_opts = {
        'format': 'bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
    }
    clean_title = title.replace('TikTok', '').replace('#', '').strip()
    search_query = f"{clean_title} full song"

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch3:{search_query}", download=False)
        best = max(info['entries'], key=lambda x: x.get('duration', 0))
        return best['webpage_url'], best['title'], best.get('duration', 0)

@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "Салом бро! 👋\n\n"
        "Кидай мне ссылку с ЛЮБОЙ соц.сети:\n"
        "TikTok • Instagram • YouTube • VK • Facebook\n\n"
        "Я найду музыку и отправлю тебе 🎵\n"
        "А внизу будет кнопка «Найти полную музыку»"
    )

@dp.message(F.text.startswith("http"))
async def handle_link(message: types.Message):
    url = message.text.strip()
    wait_msg = await message.answer("Ищу музыку... ⏳🎵")

    try:
        file_path, title = download_audio_from_link(url)

        music_id = str(uuid.uuid4())[:8]
        music_titles[music_id] = title

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Найти полную музыку", callback_data=f"full:{music_id}")],
        ])

        await message.answer_audio(
            audio=FSInputFile(file_path),
            title=title[:60],
            caption=f"🎵 Нашёл музыку:\n<b>{title}</b>\n\nНажми внизу, чтобы найти полную версию 👇",
            parse_mode="HTML",
            reply_markup=keyboard
        )
        await wait_msg.delete()
        if os.path.exists(file_path):
            os.remove(file_path)

    except Exception as e:
        await wait_msg.edit_text(f"Не смог найти музыку 😢\nПопробуй другую ссылку.\n\nОшибка: {e}")

@dp.callback_query(F.data.startswith("full:"))
async def find_full(callback: types.CallbackQuery):
    music_id = callback.data.split("full:", 1)[1]
    title = music_titles.get(music_id, "музыка")

    await callback.message.answer(f"Ищу полную версию...\n🎵 {title} ⏳")

    try:
        full_url, full_title, duration = search_full_music(title)

        folder = "downloads"
        file_id = str(uuid.uuid4())[:8]
        out_path = f"{folder}/{file_id}.%(ext)s"

        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': out_path,
            'noplaylist': True,
            'quiet': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([full_url])

        file_path = f"{folder}/{file_id}.mp3"
        mins = duration // 60 if duration else 0
        secs = duration % 60 if duration else 0

        await callback.message.answer_audio(
            audio=FSInputFile(file_path),
            title=full_title[:60],
            caption=f"✅ Вот полная версия!\n\n🎵 <b>{full_title}</b>\n⏱ Длительность: {mins}:{secs:02d}",
            parse_mode="HTML"
        )
        if os.path.exists(file_path):
            os.remove(file_path)

    except Exception as e:
        await callback.message.answer(f"Не нашёл полную версию 😢\nПопробуй другую музыку.\nОшибка: {e}")

    await callback.answer()

async def main():
    print("Бот запущен! ✅")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
