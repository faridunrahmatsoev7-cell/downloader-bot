import asyncio
import os
import uuid
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import yt_dlp
from shazamio import Shazam
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, ReplyKeyboardMarkup, KeyboardButton

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
PORT = int(os.getenv("PORT", 10000))

bot = Bot(token=TOKEN)
dp = Dispatcher()

music_titles = {}
video_urls = {}
USERS_FILE = "users.json"

# --- ФАЛЬШИВЫЙ САЙТ ДЛЯ RENDER ---
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive!")
    def log_message(self, *args):
        pass

def run_web_server():
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()

threading.Thread(target=run_web_server, daemon=True).start()

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_user(user: types.User):
    users = load_users()
    uid = str(user.id)
    if uid not in users:
        users[uid] = {"id": user.id, "username": user.username or "нет ника", "name": user.full_name, "count": 0}
    users[uid]["count"] += 1
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)
    return users[uid]

async def notify_admin(text: str):
    if ADMIN_ID != 0:
        try:
            await bot.send_message(ADMIN_ID, text)
        except:
            pass

def download_audio_from_link(url: str):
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
        'postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}],
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get('title', 'Музыка')
        uploader = info.get('uploader', '')
        if uploader and uploader not in title:
            title = f"{uploader} - {title}"
    return f"{folder}/{file_id}.mp3", title

def download_video_from_link(url: str):
    folder = "downloads"
    os.makedirs(folder, exist_ok=True)
    file_id = str(uuid.uuid4())[:8]
    out_path = f"{folder}/{file_id}.%(ext)s"
    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': out_path,
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get('title', 'Видео')
    for f in os.listdir(folder):
        if f.startswith(file_id):
            return f"{folder}/{f}", title
    return None, title

# --- ТВОЯ ИДЕЯ: БЕРЁМ МУЗЫКУ ИЗ ИКОНКИ ВНИЗУ РИЛСА ---
def get_instagram_music_name(url: str):
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            info = ydl.extract_info(url, download=False)
            track = info.get('track') or info.get('alt_title') or info.get('music')
            artist = info.get('artist') or info.get('uploader')
            print(f"DEBUG INSTAGRAM: track={track}, artist={artist}, title={info.get('title')}")
            if track and track.lower() not in ['original audio', 'original sound', 'original_audio']:
                if artist and artist not in track:
                    return f"{artist} - {track}"
                return track
            return None
    except Exception as e:
        print(f"Не смог взять музыку из Инсты: {e}")
        return None

def clean_song_name(title: str):
    title = re.sub(r'[^\w\s\-]', ' ', title)
    title = title.replace('Video by', '').replace('TikTok', '').replace('video', '')
    title = ' '.join(title.split())
    return title

def search_full_music(title: str):
    ydl_opts = {'format': 'bestaudio/best','noplaylist': True,'quiet': True,'no_warnings': True}
    clean = clean_song_name(title)
    queries = [
        f"{clean} song",
        f"{clean}",
        f"{clean.split('-')[0]} song",
    ]
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for q in queries:
            try:
                info = ydl.extract_info(f"ytsearch5:{q}", download=False)
                entries = info.get('entries', [])
                entries = [e for e in entries if e and e.get('duration')]
                if entries:
                    best = max(entries, key=lambda x: x.get('duration', 0))
                    return best['webpage_url'], best['title'], best.get('duration', 0)
            except:
                continue
    raise Exception("Не нашёл такую песню на YouTube. Попробуй другую музыку.")

def get_admin_keyboard():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="👥 Кто использовал бота")]], resize_keyboard=True)

@dp.message(Command("start"))
async def start(message: types.Message):
    user = message.from_user
    save_user(user)
    await notify_admin(f"🆕 Новый юзер зашёл в бот!\n\n👤 Имя: {user.full_name}\n🔗 Ник: @{user.username or 'нет ника'}\n🆔 ID: {user.id}")
    if user.id == ADMIN_ID:
        await message.answer("Салом Админ! 👋\nТы админ, тебе видна кнопка «Кто использовал».", reply_markup=get_admin_keyboard())
    else:
        await message.answer("Салом бро! 👋\n\nКидай мне ссылку с ЛЮБОЙ соц.сети:\nTikTok • Instagram • YouTube • VK • Facebook\n\nЯ найду и видео, и музыку 🎬🎵")

@dp.message(F.text == "👥 Кто использовал бота")
async def show_users(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    users = load_users()
    if not users:
        await message.answer("Пока никто не использовал 😢")
        return
    text = f"👥 Всего пользователей: {len(users)}\n\n"
    for u in list(users.values())[-20:]:
        text += f"👤 {u['name']} | @{u['username']} | ID: {u['id']} | Запросов: {u['count']}\n"
    await message.answer(text)

@dp.message(F.text.startswith("http"))
async def handle_link(message: types.Message):
    url = message.text.strip()
    user = message.from_user
    save_user(user)
    await notify_admin(f"🔗 Юзер кинул ссылку\n\n👤 {user.full_name} | @{user.username or 'нет ника'}\n🔗 {url}")
    link_id = str(uuid.uuid4())[:8]
    video_urls[link_id] = url
    music_titles[link_id] = url
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Скачать видео", callback_data=f"video:{link_id}")],
        [InlineKeyboardButton(text="🎵 Скачать музыку", callback_data=f"music:{link_id}")],
    ])
    await message.answer("Нашёл твою ссылку! ✅\n\nЧто скачать?\n👇 Выбери внизу:", reply_markup=keyboard)

@dp.callback_query(F.data.startswith("video:"))
async def send_video(callback: types.CallbackQuery):
    link_id = callback.data.split("video:", 1)[1]
    url = video_urls.get(link_id)
    await callback.message.answer("Качаю видео... ⏳🎬")
    try:
        file_path, title = download_video_from_link(url)
        if file_path:
            await callback.message.answer_video(video=FSInputFile(file_path), caption=f"🎬 Вот твоё видео:\n<b>{title}</b>", parse_mode="HTML")
            if os.path.exists(file_path):
                os.remove(file_path)
        else:
            await callback.message.answer("Не смог скачать видео 😢")
    except Exception as e:
        await callback.message.answer(f"Не смог скачать видео 😢\nОшибка: {e}")
    await callback.answer()

@dp.callback_query(F.data.startswith("music:"))
async def send_music(callback: types.CallbackQuery):
    link_id = callback.data.split("music:", 1)[1]
    url = video_urls.get(link_id)
    await callback.message.answer("Качаю музыку... ⏳🎵")
    try:
        file_path, title = download_audio_from_link(url)
        music_titles[link_id] = title
        full_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Найти полную музыку", callback_data=f"full:{link_id}")],
        ])
        await callback.message.answer_audio(audio=FSInputFile(file_path), title=title[:60], caption=f"🎵 Вот твоя музыка:\n<b>{title}</b>", parse_mode="HTML", reply_markup=full_keyboard)
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        await callback.message.answer(f"Не смог найти музыку 😢\nОшибка: {e}")
    await callback.answer()

# --- НАЙТИ ПОЛНУЮ: СНАЧАЛА ИНСТА -> ПОТОМ SHAZAM -> ПОТОМ YOUTUBE ---
@dp.callback_query(F.data.startswith("full:"))
async def find_full(callback: types.CallbackQuery):
    link_id = callback.data.split("full:", 1)[1]
    url = video_urls.get(link_id)
    title = music_titles.get(link_id, "музыка")
    await callback.message.answer("Проверяю музыку из Инсты... 🎵🔍")
    try:
        insta_music = get_instagram_music_name(url)
        search_title = None
        if insta_music:
            await callback.message.answer(f"Нашёл музыку в Инсте! 🎉\n\n🎵 Это: <b>{insta_music}</b>\n\nИщу полную версию...", parse_mode="HTML")
            search_title = insta_music
        else:
            await callback.message.answer("В Инсте нет названия, слушаю как Shazam... 🎧")
            folder = "downloads"
            os.makedirs(folder, exist_ok=True)
            file_id = str(uuid.uuid4())[:8]
            out_path = f"{folder}/{file_id}.%(ext)s"
            ydl_opts = {'format': 'bestaudio/best','outtmpl': out_path,'noplaylist': True,'quiet': True,'postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}]}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            file_path = f"{folder}/{file_id}.mp3"
            shazam = Shazam()
            result = await shazam.recognize(file_path)
            song = result.get('track', {}).get('title', '')
            artist = result.get('track', {}).get('subtitle', '')
            if os.path.exists(file_path):
                os.remove(file_path)
            if song:
                search_title = f"{artist} - {song}" if artist else song
                await callback.message.answer(f"Shazam узнал! 🎉\n\n🎵 Это: <b>{search_title}</b>", parse_mode="HTML")
            else:
                search_title = title
                await callback.message.answer("Shazam не узнал, ищу по названию видео...")
        full_url, full_title, duration = search_full_music(search_title)
        folder = "downloads"
        file_id2 = str(uuid.uuid4())[:8]
        out_path2 = f"{folder}/{file_id2}.%(ext)s"
        ydl_opts2 = {'format': 'bestaudio/best','outtmpl': out_path2,'noplaylist': True,'quiet': True,'postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}]}
        with yt_dlp.YoutubeDL(ydl_opts2) as ydl:
            ydl.download([full_url])
        file_path2 = f"{folder}/{file_id2}.mp3"
        mins = duration // 60 if duration else 0
        secs = duration % 60 if duration else 0
        await callback.message.answer_audio(audio=FSInputFile(file_path2), title=full_title[:60], caption=f"✅ Вот полная версия!\n\n🎵 <b>{full_title}</b>\n⏱ Длительность: {mins}:{secs:02d}", parse_mode="HTML")
        if os.path.exists(file_path2):
            os.remove(file_path2)
    except Exception as e:
        await callback.message.answer(f"Не нашёл полную версию 😢\n{e}")
    await callback.answer()

async def main():
    print("Бот запущен! ✅")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
