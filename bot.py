import asyncio
import html
import logging
import os
import aiohttp
import feedparser
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# Configure Logging
logging.basicConfig(level=logging.INFO)

# Load configuration from environment variables
BOT_TOKEN = os.getenv("BOT_TOKEN")
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL")  # e.g., @YourChannelName
POST_INTERVAL = int(os.getenv("POST_INTERVAL", "600"))  # Seconds (default: 10 mins)

# Sports RSS Feed (Default: BBC Sports)
RSS_FEED_URL = os.getenv("RSS_FEED_URL", "http://feeds.bbci.co.uk/sport/rss.xml")

# Prevent duplicate posts
seen_links = set()

# Initialize Bot & Dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer(
        "👋 <b>Welcome to SportSphere Global!</b>\n\n"
        "Global sports news, live match updates, and real-time scores in multiple languages.\n\n"
        "<b>Channel Auto-Poster Status:</b>\n"
        f"• Target Channel: <code>{html.escape(TARGET_CHANNEL or 'Not Configured')}</code>\n"
        f"• Check Interval: <code>{POST_INTERVAL} seconds</code>\n\n"
        "To enable auto-posting:\n"
        "1. Add this bot as an <b>Admin</b> in your channel with <b>Post Messages</b> permissions.\n"
        "2. Set your <code>TARGET_CHANNEL</code> environment variable on Railway.",
        parse_mode="HTML"
    )

async def fetch_rss():
    """Fetches the latest news item asynchronously."""
    async with aiohttp.ClientSession() as session:
        async with session.get(RSS_FEED_URL) as response:
            if response.status == 200:
                content = await response.text()
                return feedparser.parse(content)
            return None

async def auto_post_loop():
    """Background task that runs continuously to fetch and post news."""
    while True:
        try:
            if TARGET_CHANNEL:
                feed = await fetch_rss()
                if feed and feed.entries:
                    latest = feed.entries[0]
                    link = latest.link

                    if link not in seen_links:
                        seen_links.add(link)
                        
                        title = html.escape(latest.title)
                        raw_summary = latest.get("summary", "")
                        clean_summary = html.escape(raw_summary[:200] + "..." if len(raw_summary) > 200 else raw_summary)
                        
                        caption = (
                            f"🏆 <b>SportSphere Global</b>\n\n"
                            f"📌 <b>{title}</b>\n\n"
                            f"{clean_summary}\n\n"
                            f"🌍 <i>Coverage by @SportSphereGlobal_bot</i>"
                        )
                        
                        keyboard = InlineKeyboardMarkup(
                            inline_keyboard=[
                                [InlineKeyboardButton(text="📖 Read Full Story", url=link)]
                            ]
                        )

                        await bot.send_message(
                            chat_id=TARGET_CHANNEL,
                            text=caption,
                            parse_mode="HTML",
                            reply_markup=keyboard
                        )
                        logging.info(f"Successfully posted: {latest.title}")

        except Exception as e:
            logging.error(f"Auto-post error: {e}")

        await asyncio.sleep(POST_INTERVAL)

async def main():
    # Start auto-posting background loop
    asyncio.create_task(auto_post_loop())
    
    # Start bot polling
    logging.info("Starting @SportSphereGlobal_bot...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
