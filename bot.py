import asyncio
import re
import random
import logging
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import F
from aiogram.types import ReactionTypeEmoji

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = -1001234567890  # Позже поменяем на ID твоей группы
# ----------------

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

daily_data = {} 
known_names = {} 

PRAISE_PHRASES = [
    "Красота! 🚀 Так держать!", "Огонь! 🔥 Продолжай в том же духе!", 
    "Ты сегодня просто космос! 🌟", "Отличный темп! 💪 Не сбавляй обороты!",
    "Вау, это отличный результат! 🎯", "Ты в ударе! ⚡️", 
    "Супер! Каждый чек — это твоя победа! 🏆", "Мощно! 📈",
    "Вот это по-нашему! 🔥", "Звезда! ✨", "Умничка! ❤️",
    "Класс! Так и надо! 👏", "Бомбический результат! 💥",
    "Ого, да ты машина! 🤖💨", "Касса плачет от восторга! 💸", 
    "СБП сегодня твой лучший друг! 🤝", "Еще один в копилку! 🐷",
    "Ты быстрее, чем Wi-Fi в магазине! 📶", "Прямо в яблочко! 🎯",
    "Продажи идут, план выполняется! 📊", "Это был красивый ход! ♟️",
    "Ты как звезда на подиуме продаж! 🌟", "Не остановить! 🛑🚫",
    "Мощь! 💥", "Огонь! 🔥", "Топ! 👑", "Лучший! 🥇", 
    "Так! 🚀", "Есть! ✅", "Принято! 🤝", "Красава! 😎",
    "Плюс в карму! 🌿", "Идем дальше! ➡️", "Отлично! 👍", 
    "Великолепно! 💎", "Шикарно! ✨", "Восхитительно! 🤩"
]

SAD_PHRASES = [
    "Не переживай, {name}! Мы верим в тебя, скинь, как сможешь 😉",
    "Бывает! {name}, ждем твой отчет чуть позже! 💙",
    "{name}, не забудь, мы следим за твоим прогрессом! 👀",
    "Окей, {name}, ждем тебя! Главное — не забудь до конца дня 🙌",
    "Понимаю, {name}. Отдохни и возвращайся с силами! 💪",
    "{name}, мы тебя ждем! Время еще есть ⏳",
    "С кем не бывает, {name}! Главное — не пропусти финальный отчет 📝",
    "{name}, твой рекорд ждет тебя! Не подведи 🏆",
    "Ладно, {name}, прощаем в этот раз 😄 Ждем цифры!",
    "{name}, не грусти! Завтра будет новый день и новые чеки ☀️"
]

# Предлоги, которые бот НЕ будет считать именем
STOP_WORDS = ["у", "за", "для", "от", "до", "на", "в", "с", "по", "и", "а", "но", "я", "ты", "он", "она"]

def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")

async def generate_report(period="day", top_only=False):
    today = get_today_str()
    data = {}
    
    if period == "day":
        data = daily_data.get(today, {})
        header = f"📊 **ИТОГИ ДНЯ ({today})**\n"
    else:
        header = "🏆 **ИТОГИ ЗА 7 ДНЕЙ** 🏆\n"
        today_date = datetime.now().date()
        for date_str, day_data in daily_data.items():
            try:
                date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
                if (today_date - date_obj).days <= 7:
                    for name_key, info in day_data.items():
                        if name_key not in data:
                            data[name_key] = {"display_name": info["display_name"], "checks": 0}
                        data[name_key]["checks"] += info["checks"]
            except ValueError:
                pass

    if not data:
        return header + "\nПока нет данных за этот период 😔 Но вы можете это исправить!"

    total = 0
    lines = [header]
    sorted_data = sorted(data.items(), key=lambda item: item[1]["checks"], reverse=True)
    
    if top_only:
        lines.append("🏅 **Топ-3 кассира:**\n")
        for i, (name_key, info) in enumerate(sorted_data[:3], 1):
            lines.append(f"{i}. {info['display_name']} — {info['checks']} чеков")
    else:
        top_name = sorted_data[0][1]['display_name']
        top_checks = sorted_data[0][1]['checks']

        for name_key, info in sorted_data:
            lines.append(f"• {info['display_name']}: {info['checks']} чеков")
            total += info['checks']

        lines.append(f"\n💰 **Общая сумма: {total} чеков**")
        
        if period == "day":
            lines.append(f"\n👑 Лидер сегодня — **{top_name}** ({top_checks} чеков)!")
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
    
    if text.startswith('/'):
        cmd = text.split()[0].lower()
        
        if cmd in ['/итоги', '/day', '/день']:
            report = await generate_report("day")
            await message.reply(report, parse_mode="Markdown")
            return
        elif cmd in ['/неделя', '/week']:
            report = await generate_report("week")
            await message.reply(report, parse_mode="Markdown")
            return
        elif cmd in ['/топ', '/top']:
            report = await generate_report("day", top_only=True)
            await message.reply(report, parse_mode="Markdown")
            return
        else:
            return

    words = text.split()
    
    if len(words) > 4:
        try:
            await message.react([ReactionTypeEmoji(emoji="🔥")])
        except Exception:
            pass
        return

    bad_words = ["забыл", "забыла", "завтра", "позже", "привет", "как дела", "спасибо"]
    if any(word in text.lower() for word in bad_words):
        phrase = random.choice(SAD_PHRASES).format(name=sender_name)
        await message.reply(phrase)
        return

    match = re.search(r'(\d+)\s*$', text)
    if not match:
        return 

    num = int(match.group(1))
    
    target_name = None
    target_display_name = None

    # 1. Ищем известные имена в тексте (кроме цифр)
    for known_key, known_display in known_names.items():
        if re.search(rf'\b{known_key}\b', text.lower()):
            target_name = known_key
            target_display_name = known_display
            break

    # 2. Если имя не найдено, пытаемся вытащить его из текста
    if not target_name:
        # Берем слова без цифр
        clean_words = [w for w in words if not w.isdigit()]
        if clean_words:
            # Берем ПЕРВОЕ слово, если оно не предлог и не стоп-слово
            first_word = clean_words[0].lower()
            if first_word not in STOP_WORDS:
                target_name = first_word
                target_display_name = clean_words[0].capitalize()
                known_names[target_name] = target_display_name 

    # 3. Если имени нет вообще (просто "15" или "У 2"), берем отправителя
    if not target_name:
        target_name = sender_id
        target_display_name = sender_name

    today = get_today_str()
    if today not in daily_data:
        daily_data[today] = {}
    
    if target_name not in daily_data[today]:
        daily_data[today][target_name] = {"display_name": target_display_name, "checks": 0}
    
    daily_data[today][target_name]["checks"] += num
    
    # Убираем лишнее "Принято" из фразы, если оно там есть, и формируем ответ
    praise = random.choice(PRAISE_PHRASES).replace("Принято! ", "").replace("Принято!", "")
    await message.reply(f"{target_display_name}, принято! {num} чеков. {praise.strip()}")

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
