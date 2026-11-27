import asyncio
import re
import random
import logging
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import F
from aiogram.types import ReactionTypeEmoji

# --- НАСТРОЙКИ ---
BOT_TOKEN = "9123340142:AAEyrJqWgRgwQyrSeGvTs79QyJ6f9N-oPrQ"
CHAT_ID = -1001234567890  # Пока оставляем так, поменяем на Шаге 4.6
# ----------------

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

daily_data = {} 
known_names = {} 

PRAISE_PHRASES = [
    "Отличный темп! 🚀", "Ты сегодня звезда! 🌟", "Так держать! 💪", 
    "Красавчик! 🔥", "Прогресс на лицо! 📈", "Супер, продолжаем! 🎉",
    "Ты в ударе! ⚡️", "Еще чуть-чуть до цели! 🎯"
]

def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")

async def generate_report(period="day"):
    today = get_today_str()
    data = {}
    
    if period == "day":
        data = daily_data.get(today, {})
        header = f"📊 **ИТОГИ ДНЯ ({today})**\n"
    else:
        header = "🏆 **ИТОГИ НЕДЕЛИ** 🏆\n"
        for date_str, day_data in daily_data.items():
            for name_key, info in day_data.items():
                if name_key not in data:
                    data[name_key] = {"display_name": info["display_name"], "checks": 0}
                data[name_key]["checks"] += info["checks"]

    if not data:
        return header + "\nПока нет данных за этот период 😔"

    total = 0
    lines = [header]
    sorted_data = sorted(data.items(), key=lambda item: item[1]["checks"], reverse=True)
    
    for name_key, info in sorted_data:
        lines.append(f"• {info['display_name']}: {info['checks']} чеков")
        total += info['checks']

    lines.append(f"\n💰 **Общая сумма: {total} чеков**")
    
    if period == "day":
        lines.append("\nВы сегодня отлично поработали! Завтра новый день и новые возможности! 🌅")
    else:
        lines.append("\n🎉 **Вы лучшие!** Эта неделя была продуктивной. Отдохните и наберитесь сил! ❤️")
    
    return "\n".join(lines)

async def scheduled_day_report():
    if CHAT_ID != -1001234567890:
        report = await generate_report("day")
        await bot.send_message(CHAT_ID, report, parse_mode="Markdown")

async def scheduled_week_report():
    if CHAT_ID != -1001234567890:
        report = await generate_report("week")
        await bot.send_message(CHAT_ID, report, parse_mode="Markdown")

async def send_reminder():
    if CHAT_ID != -1001234567890:
        await bot.send_message(CHAT_ID, "🔔 **Напоминание!** Ребята, не забываем скидывать ваши отчеты по СБП за сегодня! У вас отлично получается! 💪")

@dp.message(F.text)
async def handle_message(message: types.Message):
    text = message.text.strip()
    sender_id = str(message.from_user.id)
    sender_name = message.from_user.first_name or "Кассир"
    
    if text.startswith('/') and text != '/итоги':
        return
    
    words = text.split()
    
    if len(words) > 4:
        try:
            await message.react([ReactionTypeEmoji(emoji="🔥")])
        except Exception as e:
            logging.error(f"Не удалось поставить реакцию: {e}")
        return

    bad_words = ["забыл", "забыла", "завтра", "позже", "привет", "как дела", "спасибо"]
    if any(word in text.lower() for word in bad_words):
        await message.reply(f"Не переживай, {sender_name}! Мы тебя ждем, скинь, как сможешь 😉")
        return

    match = re.search(r'(\d+)\s*$', text)
    if not match:
        return 

    num = int(match.group(1))
    
    target_name = None
    target_display_name = None

    for known_key, known_display in known_names.items():
        if re.search(rf'\b{known_key}\b', text.lower()):
            target_name = known_key
            target_display_name = known_display
            break

    if not target_name:
        if words[0] and not words[0].isdigit():
            target_name = words[0].lower()
            target_display_name = words[0].capitalize()
            known_names[target_name] = target_display_name 

    if not target_name:
        target_name = sender_id
        target_display_name = sender_name

    today = get_today_str()
    if today not in daily_data:
        daily_data[today] = {}
    
    if target_name not in daily_data[today]:
        daily_data[today][target_name] = {"display_name": target_display_name, "checks": 0}
    
    daily_data[today][target_name]["checks"] += num
    
    praise = random.choice(PRAISE_PHRASES)
    await message.reply(f"Принято! {target_display_name}: {num} чеков. {praise}")

@dp.message(Command("итоги"))
async def cmd_report(message: types.Message):
    report = await generate_report("day")
    await message.reply(report, parse_mode="Markdown")

async def main():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(scheduled_day_report, 'cron', hour=23, minute=0)
    scheduler.add_job(scheduled_week_report, 'cron', day_of_week='sun', hour=23, minute=0)
    scheduler.add_job(send_reminder, 'cron', hour=20, minute=0)
    scheduler.start()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
