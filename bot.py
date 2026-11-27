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
CHAT_ID = -1001234567890  # Сюда впишем ID твоей группы
MAX_PLAN = 80             # Максимальный план (потолок для авто-цели)
# ----------------

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

daily_data = {} 
# База имен: {"дима": {"id": "12345", "display": "Дима"}}
known_names = {} 
daily_goal = {"target": 0, "set_by": "auto"} 

# --- ФРАЗЫ ДЛЯ ПОХВАЛЫ ---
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

# --- ФРАЗЫ ДЛЯ ТЕХ, КТО ЗАБЫЛ ---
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

# Стоп-слова (предлоги и частые фразы, которые не являются именами)
STOP_WORDS = ["у", "за", "для", "от", "до", "на", "в", "с", "по", "и", "а", "но", 
              "я", "ты", "он", "она", "супер", "круто", "молодец", "тупой", 
              "бот", "дурак", "сделал", "сделала", "сдал", "сдала", "сбп", "чеков", 
              "нал", "наличные", "показатель", "процент", "итог", "итоги", "мой", "мне"]

def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")

def get_total_today():
    today = get_today_str()
    data = daily_data.get(today, {})
    return sum(info["checks"] for info in data.values())

def get_best_day_record():
    max_day = 0
    for date_str, day_data in daily_data.items():
        day_total = sum(info["checks"] for info in day_data.values())
        if day_total > max_day:
            max_day = day_total
    return max_day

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
                            data[name_key] = {"display_name": info["display_name"], "checks": 0, "sbp": 0, "cash": 0}
                        data[name_key]["checks"] += info["checks"]
                        data[name_key]["sbp"] += info.get("sbp", 0)
                        data[name_key]["cash"] += info.get("cash", 0)
            except ValueError:
                pass

    if not data:
        return header + "\nПока нет данных за этот период 😔 Но вы можете это исправить!"

    total = 0
    total_sbp = 0
    total_cash = 0
    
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
            if info.get("sbp", 0) > 0 or info.get("cash", 0) > 0:
                lines.append(f"• {info['display_name']}: {info['checks']} (СБП: {info.get('sbp', 0)}, Нал: {info.get('cash', 0)})")
            else:
                lines.append(f"• {info['display_name']}: {info['checks']} чеков")
            total += info['checks']
            total_sbp += info.get("sbp", 0)
            total_cash += info.get("cash", 0)

        lines.append(f"\n💰 **Общая сумма: {total} чеков**")
        if total_sbp > 0 or total_cash > 0:
            lines.append(f"🔹 Из них СБП: {total_sbp} | Наличные: {total_cash}")
            
        if period == "day":
            lines.append(f"\n👑 Лидер сегодня — **{top_name}** ({top_checks} чеков)!")
            
            if len(sorted_data) >= 2:
                first = sorted_data[0][1]
                second = sorted_data[1][1]
                if first["checks"] - second["checks"] <= 2:
                    lines.append(f"🥊 **Жаркая дуэль!** {first['display_name']} ({first['checks']}) vs {second['display_name']} ({second['checks']})! Борьба идет!")
            
            if daily_goal["target"] > 0:
                progress = int((total / daily_goal["target"]) * 100) if daily_goal["target"] > 0 else 0
                lines.append(f"🎯 **Цель:** {total} / {daily_goal['target']} ({progress}%)")
                if total >= daily_goal["target"]:
                    lines.append("🎉 **ЦЕЛЬ ДОСТИГНУТА! ВЫ СУПЕР!** 🎉")
                else:
                    lines.append(f"Осталось сделать: {daily_goal['target'] - total} чеков!")
            lines.append("\nВы сегодня отлично поработали! Завтра новый день и новые возможности! 🌅")
        else:
            best_day_info = "Не установлен"
            max_day_checks = 0
            for date_str, day_data in daily_data.items():
                day_total = sum(info["checks"] for info in day_data.values())
                if day_total > max_day_checks:
                    max_day_checks = day_total
                    best_day_info = f"{date_str} ({day_total} чеков)"
            
            lines.append(f"\n🔥 **Рекорд недели:** {best_day_info}")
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
        await bot.send_message(CHAT_ID, "🔔 **Напоминание!** Ребята, не забываем скидывать ваши отчеты по СБП и наличным за сегодня! У вас отлично получается! 💪")

async def set_morning_goal():
    if CHAT_ID == -1001234567890:
        return
    
    best_record = get_best_day_record()
    
    if best_record == 0:
        new_target = 20
        message = "Доброе утро! 🚀 Давайте сегодня сделаем **20 чеков** и отлично поработаем!"
    else:
        calculated_target = best_record + max(2, int(best_record * 0.1))
        
        if calculated_target > MAX_PLAN:
            new_target = MAX_PLAN
            message = f"Доброе утро! ☀️ Ваш рекорд — **{best_record} чеков**. Мы уже на пике формы!\nДавайте сегодня удержим планку в **{MAX_PLAN} чеков**! Вы сможете! 💪"
        else:
            new_target = calculated_target
            message = f"Доброе утро! ☀️ Ваш рекорд — **{best_record} чеков**.\nДавайте сегодня поставим цель **{new_target} чеков** и побьем рекорд! 🚀"
    
    daily_goal["target"] = new_target
    daily_goal["set_by"] = "auto"
    await bot.send_message(CHAT_ID, message, parse_mode="Markdown")

@dp.message(F.text)
async def handle_message(message: types.Message):
    text = message.text.strip()
    sender_id = str(message.from_user.id)
    sender_name = message.from_user.first_name or "Кассир"
    
    if text.startswith('/'):
        cmd_parts = text.split()
        cmd = cmd_parts[0].lower()
        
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
        elif cmd in ['/я', '/мой_итог']:
            today = get_today_str()
            today_data = daily_data.get(today, {})
            
            user_checks = 0
            if sender_id in today_data:
                user_checks = today_data[sender_id]["checks"]
            else:
                for key, info in today_data.items():
                    if info["display_name"].lower() == sender_name.lower():
                        user_checks += info["checks"]
            
            if user_checks == 0:
                await message.reply(f"{sender_name}, у тебя пока нет чеков за сегодня. Самое время начать! 🚀")
            else:
                all_sorted = sorted(today_data.values(), key=lambda x: x["checks"], reverse=True)
                place = 1
                for u in all_sorted:
                    if u["checks"] > user_checks:
                        place += 1
                
                await message.reply(f"Твой результат за сегодня, {sender_name}: **{user_checks} чеков**. Это **{place} место** в рейтинге! Так держать! 💪", parse_mode="Markdown")
            return
        elif cmd == '/цель':
            if len(cmd_parts) > 1:
                try:
                    new_target = int(cmd_parts[1])
                    daily_goal["target"] = new_target
                    daily_goal["set_by"] = sender_name
                    await message.reply(f"🎯 Цель на сегодня установлена вручную: **{new_target} чеков**! Погнали! 🚀", parse_mode="Markdown")
                except ValueError:
                    await message.reply("Пожалуйста, напиши число после команды. Например: `/цель 50`")
            else:
                total = get_total_today()
                if daily_goal["target"] == 0:
                    await message.reply("Цель на сегодня еще не установлена. Напиши `/цель 50`, чтобы задать её!")
                else:
                    progress = int((total / daily_goal["target"]) * 100) if daily_goal["target"] > 0 else 0
                    await message.reply(f"🎯 **Прогресс по цели:** {total} из {daily_goal['target']} ({progress}%). Осталось: {max(0, daily_goal['target'] - total)} чеков!", parse_mode="Markdown")
            return
        elif cmd == '/план':
            if len(cmd_parts) > 1:
                try:
                    new_plan = int(cmd_parts[1])
                    global MAX_PLAN
                    MAX_PLAN = new_plan
                    await message.reply(f"⚙️ Максимальный план обновлен: **{MAX_PLAN} чеков**. Бот не будет ставить цели выше этого значения.", parse_mode="Markdown")
                except ValueError:
                    await message.reply("Пожалуйста, напиши число после команды. Например: `/план 80`")
            else:
                await message.reply(f"Текущий максимальный план: **{MAX_PLAN} чеков**.")
            return
        else:
            return

    words = text.split()
    
    # Игнорируем длинные сообщения (отчеты, сводки)
    if len(words) > 4:
        try:
            await message.react([ReactionTypeEmoji(emoji="🔥")])
        except Exception:
            pass
        return

    # Реакция на "забыл" и т.д.
    bad_words = ["забыл", "забыла", "завтра", "позже", "привет", "как дела", "спасибо"]
    if any(word in text.lower() for word in bad_words):
        phrase = random.choice(SAD_PHRASES).format(name=sender_name)
        await message.reply(phrase)
        return

    # ФИЛЬТР ПРОЦЕНТОВ (ОЧЕНЬ ВАЖНО!)
    if "%" in text or "процент" in text.lower():
        try:
            await message.react([ReactionTypeEmoji(emoji="👍")]) 
        except Exception:
            pass
        return

    match = re.search(r'(\d+)\s*(сбп|нал|наличные|чеков)?', text.lower())
    if not match:
        return 

    num = int(match.group(1))
    check_type = match.group(2) if match.group(2) else None
    
    if num > 500:
        await message.reply(f"Ого, {sender_name}, это похоже на опечатку! Точно {num} чеков? 😅 Я пока не буду это записывать, проверь цифру.")
        return
    
    target_id = None
    target_display_name = None

    # 1. Ищем известное имя в тексте
    for known_key, data in known_names.items():
        if re.search(rf'\b{known_key}\b', text.lower()):
            target_id = data["id"]
            target_display_name = data["display"]
            break

    # 2. Ищем имя после предлога (У, за, для)
    if not target_id:
        match_prep = re.search(r'(?:у|за|для|от|до)\s+([а-яёa-z]+)', text.lower())
        if match_prep:
            pot_name = match_prep.group(1)
            if pot_name not in STOP_WORDS:
                found_in_db = False
                for k, v in known_names.items():
                    if k in pot_name or pot_name in k:
                        target_id = v["id"]
                        target_display_name = v["display"]
                        found_in_db = True
                        break
                
                if not found_in_db:
                    target_id = pot_name
                    target_display_name = pot_name.capitalize()
                    known_names[pot_name] = {"id": pot_name, "display": target_display_name}

    # 3. Берем первое слово (если это не стоп-слово и не цифра)
    if not target_id:
        clean_words = [w for w in words if not w.isdigit()]
        if clean_words:
            first_word = clean_words[0].lower()
            if first_word not in STOP_WORDS:
                found_in_db = False
                for k, v in known_names.items():
                    if k in first_word or first_word in v["display"].lower():
                        target_id = v["id"]
                        target_display_name = v["display"]
                        found_in_db = True
                        break
                
                if not found_in_db:
                    target_id = first_word
                    target_display_name = clean_words[0].capitalize()
                    known_names[first_word] = {"id": first_word, "display": target_display_name}

    # 4. Если никого не нашли — пишем на отправителя
    if not target_id:
        target_id = sender_id
        target_display_name = sender_name
        name_key = sender_name.lower()
        if name_key not in known_names:
            known_names[name_key] = {"id": sender_id, "display": sender_name}

    today = get_today_str()
    if today not in daily_data:
        daily_data[today] = {}
    
    if target_id not in daily_data[today]:
        daily_data[today][target_id] = {"display_name": target_display_name, "checks": 0, "sbp": 0, "cash": 0}
    
    daily_data[today][target_id]["checks"] += num
    
    if check_type in ["сбп"]:
        daily_data[today][target_id]["sbp"] = daily_data[today][target_id].get("sbp", 0) + num
    elif check_type in ["нал", "наличные"]:
        daily_data[today][target_id]["cash"] = daily_data[today][target_id].get("cash", 0) + num
    
    if daily_goal["target"] > 0:
        new_total = get_total_today()
        if new_total >= daily_goal["target"] and new_total - num < daily_goal["target"]:
             await message.reply(f"🎉 **УРА! ЦЕЛЬ {daily_goal['target']} ЧЕКОВ ДОСТИГНУТА!** 🎉\nВы невероятные! Так держать! 🚀")
             
    praise = random.choice(PRAISE_PHRASES).replace("Принято! ", "").replace("Принято!", "")
    await message.reply(f"{target_display_name}, принято! {num} чеков. {praise.strip()}")

async def main():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(set_morning_goal, 'cron', hour=10, minute=0)
    scheduler.add_job(scheduled_day_report, 'cron', hour=23, minute=0)
    scheduler.add_job(scheduled_week_report, 'cron', day_of_week='sun', hour=23, minute=0)
    scheduler.add_job(send_reminder, 'cron', hour=20, minute=0)
    
    scheduler.start()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
