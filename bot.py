import asyncio
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiohttp import web
import yt_dlp

TOKEN = os.getenv("TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()
user_links = {}

def main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Видео", callback_data="choose_video"),
         InlineKeyboardButton(text="🎵 Музыка", callback_data="choose_music")]
    ])

def quality_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="360p", callback_data="q_360"),
         InlineKeyboardButton(text="480p", callback_data="q_480")],
        [InlineKeyboardButton(text="720p HD", callback_data="q_720"),
         InlineKeyboardButton(text="1080p Full HD", callback_data="q_1080")],
        [InlineKeyboardButton(text="🔝 Лучшее качество", callback_data="q_best")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back")]
    ])

@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Привет! 👋\n\nЗдесь вы можете отправить ссылку от YouTube, TikTok, Instagram, Facebook — я скачаю.\n\nОтправьте ссылку и выберите: Видео или Музыка"
    )

@dp.message(F.text.startswith("http"))
async def get_link(message: types.Message):
    user_links[message.from_user.id] = message.text.strip()
    await message.answer("Ссылка получена ✅\n\nЧто скачать?", reply_markup=main_keyboard())

@dp.callback_query(F.data == "choose_video")
async def choose_video(callback: types.CallbackQuery):
    await callback.message.edit_text("Выберите качество видео 👇", reply_markup=quality_keyboard())
    await callback.answer()

@dp.callback_query(F.data == "back")
async def back(callback: types.CallbackQuery):
    await callback.message.edit_text("Что скачать?", reply_markup=main_keyboard())
    await callback.answer()

@dp.callback_query(F.data == "choose_music")
async def download_music(callback: types.CallbackQuery):
    url = user_links.get(callback.from_user.id)
    if not url:
        await callback.answer("Сначала отправьте ссылку!")
        return
    await callback.message.edit_text("Скачиваю музыку... 🎵 Подождите ⏳")
    await callback.answer()
    try:
        os.makedirs("downloads", exist_ok=True)
        ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3'}],
            'outtmpl': 'downloads/%(title)s.%(ext)s',
            'quiet': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info).rsplit(".", 1)[0] + ".mp3"
        await callback.message.answer_audio(audio=types.FSInputFile(filename), caption="Готово! 🎵 Ваша музыка")
        os.remove(filename)
    except Exception as e:
        await callback.message.answer(f"Не получилось 😔\nПопробуйте другую ссылку.\nОшибка: {e}")

@dp.callback_query(F.data.startswith("q_"))
async def download_video(callback: types.CallbackQuery):
    url = user_links.get(callback.from_user.id)
    quality = callback.data.replace("q_", "")
    await callback.message.edit_text(f"Скачиваю видео в {quality}... 🎬 Подождите ⏳")
    await callback.answer()
    formats = {
        "360": "best[height<=360]/best",
        "480": "best[height<=480]/best",
        "720": "best[height<=720]/best",
        "1080": "best[height<=1080]/best",
        "best": "best"
    }
    try:
        os.makedirs("downloads", exist_ok=True)
        ydl_opts = {'format': formats.get(quality, "best"), 'outtmpl': 'downloads/%(title)s.%(ext)s', 'quiet': True, 'merge_output_format': 'mp4'}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
        await callback.message.answer_video(video=types.FSInputFile(filename), caption=f"Готово! 🎬 Качество: {quality}")
        os.remove(filename)
    except Exception as e:
        await callback.message.answer(f"Не получилось 😔\nПопробуйте другое качество.\nОшибка: {e}")

async def handle(request):
    return web.Response(text="Bot is alive!")

async def main():
    # Маленький веб-сервер для Render Web Service (бесплатный)
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"Web server started on port {port}")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
