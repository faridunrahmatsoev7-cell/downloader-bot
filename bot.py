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
        "Привет! 👋\n\nЗдесь вы можете отправить ссылкы с YouTube, TikTok, Instagram, Facebook —
