import asyncio
import re
import random
import logging
import os
import calendar
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import F
from aiogram.types import ReactionTypeEmoji

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = -1001234567890  
MAX_PLAN = 80             

# --- НАСТРОЙКИ МЕСЯЧНОГО ПЛАНА ---
MONTHLY_PLAN = 210         
WEEKDAY_BASE = 20          
COEF_FRIDAY = 1.25         
COEF_SATURDAY = 2.0        
COEF_SUNDAY = 1.5          
# ----------------------------------

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

daily_data = {} 
known_names = {} 
daily_goal = {"target": 0, "set_by": "auto", "is_auto_month": False} 
daily_total_checks = {} 
waiting_for_total = set() 

PRAISE_PHRASES = [
    "Ох, милок, прям как пирожки с полки разлетаются! 🥟🫖", 
    "Молодец! С таким темпом мы всю колбасу раскупим! 🥓🥖",
    "Слышь, а не хочешь ли премию? Я замолвлю словечко! 🍬💐",
    "Ну всё, ты сегодня главный по кассе! 🎩👑",
    "Так, где мои очки? Такой результат нужно записать в тетрадочку! 👓📝",
    "Зина довольна! А Зина плохого не посоветует! 💐❤️",
    "Ох, батюшки, да ты машина! 🤖🚜", 
    "Вот это по-нашему, по-советски! ⭐🇷🇺",
    "Прям как в лучшие годы! 🙌🥂",
    "Не подвела советская закалка! 💪❄️",
    "Зина тебя запомнила, будешь в передовиках! 📈🥇",
    "Так, кто там у нас в очереди за счастьем? 😄🎫",
    "Доска почета уже плачет от твоего результата! 🥇😭",
    "Да тебе памятник при жизни ставить надо! 🗿🌸",
    "Так держать, и не вздумай сдаваться! 🌟🤝",
    "Ну куда ты так разогнался, у меня ж сердце! ❤️‍🔥💊",
    "Касса плачет от восторга! 💸🥳",
    "СБП сегодня твой лучший друг! 🤝💳",
    "Еще один в копилку! 🐷💰",
    "Ты быстрее, чем Wi-Fi в магазине! 📶🥇",
    "Прямо в яблочко! 🎯🍎",
    "Это был красивый ход! ♟️🎩",
    "Ты как звезда на подиуме продаж! 🌟💃",
    "Не остановить! 🛑🚫🔥",
    "Зина в шоке (в хорошем смысле)! 🤯😍",
    "Ты сделал мой день! А я думала, что он уже удался! ☀️🥰",
    "Так, а ты точно кассир? Может, ты супергерой под прикрытием? 🦸‍♂️🦸‍♀️",
    "Мощь! 💥🥊", "Огонь! 🔥🚒", "Топ! 👑🏆", "Лучший! 🥇🏅", 
    "Так! 🚀🛸", "Есть! ✅📋", "Принято! 🤝🤗", "Красава! 😎🕶️",
    "Плюс в карму! 🌿🕊️", "Идем дальше! ➡️🚀", "Отлично! 👍👏", 
    "Великолепно! 💎👑", "Шикарно! ✨🌟", "Восхитительно! 🤩🎉",
    "Ох, уважила! 💯🙇‍♀️", "Ну, всё, ты в дамках! 👑💃",
    "Умничка! ❤️🤗", "Звезда! ✨🌠", "Класс! Так и надо! 👏👏"
]

SAD_PHRASES = [
    "Не переживай, {name}! Зина все понимает. Скинь, как сможешь 😉🤗",
    "Бывает, {name}! Главное, что не забыл, где магазин находится! 💙🛒",
    "{name}, не забудь, мы следим за твоим прогрессом! 👀🧐",
    "Окей, {name}, ждем тебя! Главное — не забудь до конца дня 🙌🕰️",
    "Понимаю, {name}. Отдохни, попей чайку с баранками и возвращайся! 🍵🥨",
    "{name}, мы тебя ждем! Время еще есть, но оно бежит ⏳🏃‍♀️",
    "С кем не бывает, {name}! Главное — не пропусти финальный отчет 📝🔔",
    "{name}, твой рекорд ждет тебя! Не подведи Зину! 🏆🙏",
    "Ладно, {name}, прощаем в этот раз 😄💐 Ждем цифры!",
    "{name}, не грусти! Завтра будет новый день и новые чеки ☀️🌈",
    "{name}, ты где? Мы уже волнуемся! Скинь отчет, не томи! 💐📞",
    "Зина все видит, {name}! И она ждет твой отчет! 🕵️‍♀️👁️",
    "{name}, нутычо как маленький! Давай, жми цифры! 🚀🔢",
    "На тебя вся надежда, {name}! Не подведи команду! 🙏🤝",
    "{name}, без тебя сегодняшний отчет неполный! Ждем! ❤️🥰"
]

REMINDER_PHRASES = [
    "🔔 **Напоминание!** Тётя Зина не дремлет! Скидывайте ваши отчеты по СБП за сегодня! У вас отлично получается! 💪🥟",
    "🔔 **Эй, кассиры!** Зина тут подумала... А вы отчеты по СБП-то сдали? Не томите старушку! 📝☕",
    "🔔 **Вечерний обход!** Тётя Зина проверяет отчеты СБП. У кого пусто — быстренько исправляемся! 👀🧹",
    "🔔 **Напоминалка от Зины:** Не забудьте скинуть циферки по СБП за смену! А то Зина расстроится 😉🥨",
    "🔔 **Внимание!** До конца дня осталось не так много времени. Скидываем отчеты по СБП, не подводим команду! 🙌⏰"
]

TOTAL_CHECKS_REMINDERS = [
    "🔔 **Менеджер, внимание!** 🥨 Не забудь скинуть общие итоги чеков (всех оплат) за сегодня через команду `Всего 150` (где 150 — твое число). Зина ждет для расчета процента СБП! 😉📊",
    "🔔 **Уважаемый менеджер!** 🌸 Тётя Зина напоминает: пора скинуть общее количество чеков за день. Напиши `Всего 150` (или `Итого 150`), чтобы я посчитала процент СБП! 🙏🥨",
    "🔔 **Менеджер, не подведи!** ☕ Где общие итоги чеков? Скинь цифру через `Всего 150`, иначе я не смогу посчитать процент СБП! 🕵️‍♀️📉",
    "🔔 **Зина ждет!** 🥐 Менеджер, напиши `Всего 150` (где 150 — общее число чеков всех оплат), и я сразу рассчитаю процент СБП в итогах! 📈💐",
    "🔔 **Напоминалочка для менеджера!** 🧹 Чтобы я посчитала процент СБП, скинь общие итоги чеков через `Всего 150`. Не томи Зину! 💪⏰"
]

STOP_WORDS = ["у", "за", "для", "от", "до", "на", "в", "с", "по", "и", "а", "но", 
              "я", "ты", "он", "она", "оно", "мы", "вы", "они",
              "супер", "круто", "молодец", "тупой", "бот", "дурак", 
              "сделал", "сделала", "сдал", "сдала", "сбп", "чеков", "чек",
              "показатель", "процент", "итог", "итоги", 
              "мой", "мне", "тебе", "его", "ее", "нас", "вас", "себя", "яб",
              "всего", "итого", "общие", "общее"]

def get_today_str():
    return datetime.now().strftime("%Y-%m-%d")

def get_yesterday_str():
    return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

def get_total_today():
    today = get_today_str()
    data = daily_data.get(today, {})
    return sum(info["checks"] for info in data.values())

def get_total_yesterday():
    yest = get_yesterday_str()
    data = daily_data.get(yest, {})
    return sum(info["checks"] for info in data.values())

def get_total_month():
    current_month = datetime.now().strftime("%Y-%m")
    total = 0
    for date_str, day_data in daily_data.items():
        if date_str.startswith(current_month):
            total += sum(info["checks"] for info in day_data.values())
    return total

def get_best_day_record():
    max_day = 0
    for date_str, day_data in daily_data.items():
        day_total = sum(info["checks"] for info in day_data.values())
        if day_total > max_day:
            max_day = day_total
    return max_day

def get_daily_target_for_today():
    today = datetime.now()
    weekday = today.weekday() 
    
    if weekday <= 3: 
        base_target = WEEKDAY_BASE
    elif weekday == 4: 
        base_target = int(WEEKDAY_BASE * COEF_FRIDAY)
    elif weekday == 5: 
        base_target = int(WEEKDAY_BASE * COEF_SATURDAY)
    else: 
        base_target = int(WEEKDAY_BASE * COEF_SUNDAY)
    
    yesterday_total = get_total_yesterday()
    if yesterday_total > 0: 
        yesterday_target = base_target 
        
        diff = yesterday_target - yesterday_total
        if diff > 0:
            final_target = base_target + diff
        elif diff < 0:
            final_target = max(10, base_target + diff)
        else:
            final_target = base_target
    else:
        final_target = base_target
        
    return final_target

async def generate_report(period="day", top_only=False):
    today = get_today_str()
    data = {}
    
    if period == "day":
        data = daily_data.get(today, {})
        header = f"📊 **ИТОГИ ДНЯ ({today})** 🥨\n"
    else:
        header = "🏆 **ИТОГИ ЗА 7 ДНЕЙ** 🏆\n"
        today_date = datetime.now().date()
        for date_str, day_data in daily_data.items():
            try:
                date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
                if (today_date - date_obj).days <= 7:
                    for name_key, info in day_data.items():
                        display = info["display_name"]
                        if display not in data:
                            data[display] = {"display_name": display, "checks": 0}
                        data[display]["checks"] += info["checks"]
            except ValueError:
                pass

    if not data:
        return header + "\nПока нет данных за этот период 😔 Но вы можете это исправить!"

    total = 0
    merged_data = {}
    for key, info in data.items():
        display = info["display_name"]
        if display not in merged_data:
            merged_data[display] = {"display_name": display, "checks": 0}
        merged_data[display]["checks"] += info["checks"]
    
    data = merged_data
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

        lines.append(f"\n💰 **Общая сумма СБП: {total} чеков**")
        
        month_total = get_total_month()
        if month_total > 0:
            month_progress = int((month_total / MONTHLY_PLAN) * 100) if MONTHLY_PLAN > 0 else 0
            lines.append(f"📅 **Итоги месяца:** {month_total} / {MONTHLY_PLAN} чеков ({month_progress}%)")

        if period == "day":
            day_total_checks = daily_total_checks.get(today, 0)
            if day_total_checks > 0:
                percent = round((total / day_total_checks) * 100, 2)
                lines.append(f"📈 **Общее кол-во чеков (все оплаты): {day_total_checks}**")
                lines.append(f"🔹 **Процент СБП: {percent}%**")
            else:
                lines.append("⚠️ **Общее кол-во чеков не введено. Процент СБП не рассчитан.**")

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
                    lines.append("🎉 **ЦЕЛЬ ДОСТИГНУТА! ВЫ СУПЕР!** 🎉🥳")
                else:
                    lines.append(f"Осталось сделать: {daily_goal['target'] - total} чеков!")
            lines.append("\nВы сегодня отлично поработали! Завтра новый день и новые возможности! 🌅🥨")
        else:
            best_day_info = "Не установлен"
            max_day_checks = 0
            for date_str, day_data in daily_data.items():
                day_total = sum(info["checks"] for info in day_data.values())
                if day_total > max_day_checks:
                    max_day_checks = day_total
                    best_day_info = f"{date_str} ({day_total} чеков)"
            
            lines.append(f"\n🔥 **Рекорд недели:** {best_day_info}")
            
            weekly_outros = [
                "\n🎉 **Вы лучшие!** Эта неделя была продуктивной. Отдохните и наберитесь сил! ❤️🍵",
                "\n🍵 **Ну что, орлы, отбой!** Неделя закрыта. Зина вами гордится! Отдыхайте! 🌸🛋️",
                "\n🏆 **Пора на покой!** Вы отлично потрудились. Завтра — новый день, новые чеки! ☀️🛌",
                "\n👏 **Зина довольна!** Всем спасибо за работу. Отдыхайте, мои хорошие! 💐🥰",
                "\n🎯 **Отличный результат!** Неделя была жаркой. Восстанавливайте силы, и до встречи в понедельник! 🚀🌸"
            ]
            lines.append(random.choice(weekly_outros))
    
    return "\n".join(lines)

async def month_end_report():
    if CHAT_ID == -1001234567890: return
    
    month_total = get_total_month()
    if month_total == 0:
        return

    month_progress = int((month_total / MONTHLY_PLAN) * 100) if MONTHLY_PLAN > 0 else 0
    
    month_data = {}
    current_month = datetime.now().strftime("%Y-%m")
    for date_str, day_data in daily_data.items():
        if date_str.startswith(current_month):
            for name_key, info in day_data.items():
                display = info["display_name"]
                if display not in month_data:
                    month_data[display] = {"display_name": display, "checks": 0}
                month_data[display]["checks"] += info["checks"]
    
    sorted_month = sorted(month_data.items(), key=lambda item: item[1]["checks"], reverse=True)
    
    lines = [f"📅 **ИТОГИ МЕСЯЦА ЗАКРЫТЫ!** 🥨\n"]
    lines.append(f"Общая сумма СБП: **{month_total} чеков**")
    lines.append(f"Выполнение плана ({MONTHLY_PLAN}): **{month_progress}%**\n")
    
    lines.append("🏆 **Рейтинг кассиров за месяц:**")
    for i, (name_key, info) in enumerate(sorted_month, 1):
        medal = ""
        if i == 1: medal = "🥇 "
        elif i == 2: medal = "🥈 "
        elif i == 3: medal = "🥉 "
        lines.append(f"{medal}{i}. {info['display_name']} — {info['checks']} чеков")
    
    if month_total >= MONTHLY_PLAN:
        praise = "🎉 **ВЫ ПЕРЕВЫПОЛНИЛИ ПЛАН! ЗИНА ГОРДИТСЯ ВАМИ!** 🎉"
    else:
        praise = f"😔 **Немного не дотянули. Но в следующем месяце обязательно получится!**"
        
    lines.append(f"\n{praise}")
    lines.append("\nОтдыхайте, мои хорошие! Завтра первый день нового месяца. Жду вас с новыми силами! 🌸🥟")
    
    await bot.send_message(CHAT_ID, "\n".join(lines), parse_mode="Markdown")

async def scheduled_day_report():
    if CHAT_ID != -1001234567890:
        report = await generate_report("day")
        await bot.send_message(CHAT_ID, report, parse_mode="Markdown")

async def scheduled_week_report():
    if CHAT_ID != -1001234567890:
        report = await generate_report("week")
        await bot.send_message(CHAT_ID, report, parse_mode="Markdown")

async def send_reminder(chat_id=None):
    target = chat_id if chat_id else CHAT_ID
    if target == -1001234567890: return
    await bot.send_message(target, random.choice(REMINDER_PHRASES))

async def send_total_checks_reminder(chat_id=None):
    target = chat_id if chat_id else CHAT_ID
    if target == -1001234567890: return
    await bot.send_message(target, random.choice(TOTAL_CHECKS_REMINDERS))

async def set_morning_goal(chat_id=None):
    target = chat_id if chat_id else CHAT_ID
    if target == -1001234567890: return
    
    morning_phrases = [
        "Доброе утро, соколики! ☀️🥨 Тётя Зина уже на посту. ",
        "Всем привет! ☕🥐 Тётя Зина чай допила, можно и поработать. ",
        "Ох, утро добрым не бывает, но с вами — точно будет! 🌅🌻 ",
        "Просыпаемся, красавцы! Зина уже давно не спит. ⏰🧹 ",
        "Здравствуйте, мои хорошие! 🌸🌺 Ну что, покорим сегодня новые вершины? "
    ]
    greeting = random.choice(morning_phrases)

    if daily_goal["is_auto_month"] or daily_goal["target"] == 0:
        new_target = get_daily_target_for_today()
        message = f"{greeting}Сегодня по плану нужно сделать **{new_target} чеков** (с учетом вчерашнего дня). Давайте справимся! 💪🥟"
        daily_goal["target"] = new_target
        daily_goal["set_by"] = "auto"
    else:
        message = f"{greeting}Напоминаю, что на сегодня установлена цель: **{daily_goal['target']} чеков**. Вперед! 🚀🌸"
    
    await bot.send_message(target, message, parse_mode="Markdown")

async def ask_for_monthly_plan():
    if CHAT_ID == -1001234567890: return
    await bot.send_message(CHAT_ID, "📅 **Доброе утро, любимые менеджеры!** 🥨 Начался новый месяц. Пора поставить новую цель!\nНапишите команду `/новая_цель_210` (где 210 — это общее количество чеков на месяц).", parse_mode="Markdown")

@dp.message(F.text)
async def handle_message(message: types.Message):
    text = message.text.strip()
    sender_id = str(message.from_user.id)
    sender_name = message.from_user.first_name or "Кассир"
    
    if text.startswith('/'):
        cmd_parts = text.split()
        cmd = cmd_parts[0].lower()
        
        if cmd == '/новая_цель' or text.startswith('/новая_цель_'):
            new_monthly_plan = None
            if '_' in text and text.split('_')[-1].isdigit():
                new_monthly_plan = int(text.split('_')[-1])
            elif len(cmd_parts) > 1 and cmd_parts[1].isdigit():
                new_monthly_plan = int(cmd_parts[1])

            if new_monthly_plan:
                global MONTHLY_PLAN
                MONTHLY_PLAN = new_monthly_plan
                daily_goal["is_auto_month"] = True
                target_today = get_daily_target_for_today()
                daily_goal["target"] = target_today
                await message.reply(f"📅 Отлично! Новый план на месяц установлен: **{MONTHLY_PLAN} чеков**. 🥨\nСегодня по плану (с учетом вчера) нужно сделать: **{target_today} чеков**!", parse_mode="Markdown")
            else:
                await message.reply("Пожалуйста, укажи число. Например: `/новая_цель_210`")
            return

        if cmd in ['/test', '/тест']:
            await send_reminder(chat_id=message.chat.id)
            return
        elif cmd in ['/morning', '/утро']:
            await set_morning_goal(chat_id=message.chat.id)
            return
        elif cmd in ['/test_total', '/тест_общее']:
            await send_total_checks_reminder(chat_id=message.chat.id)
            return
        elif cmd in ['/test_month', '/тест_месяц']:
            await month_end_report()
            return

        if cmd in ['/удалить', '/delete']:
            today = get_today_str()
            if today not in daily_data:
                await message.reply("За сегодня еще нет данных для удаления.")
                return
            
            if len(cmd_parts) == 1:
                if sender_id in daily_data[today]:
                    del daily_data[today][sender_id]
                    await message.reply(f"✅ Все твои чеки за сегодня удалены из базы. 🧹")
                else:
                    await message.reply("У тебя нет чеков за сегодня.")
                return

            target_name = cmd_parts[1].lower()
            amount_to_remove = None
            if len(cmd_parts) > 2:
                try:
                    amount_to_remove = int(cmd_parts[2])
                except ValueError:
                    pass

            found_key = None
            for key, info in daily_data[today].items():
                if key == target_name or info["display_name"].lower() == target_name:
                    found_key = key
                    break
            
            if found_key:
                if amount_to_remove:
                    daily_data[today][found_key]["checks"] -= amount_to_remove
                    if daily_data[today][found_key]["checks"] <= 0:
                        del daily_data[today][found_key]
                        await message.reply(f"✅ Из базы удален {target_name} (все чеки списаны). 🧹")
                    else:
                        await message.reply(f"✅ У {daily_data[today][found_key]['display_name']} списано {amount_to_remove} чеков. Осталось: {daily_data[today][found_key]['checks']}.")
                else:
                    del daily_data[today][found_key]
                    await message.reply(f"✅ {target_name} полностью удален из отчета за сегодня. 🧹")
            else:
                await message.reply(f"Не нашел такого имени в отчете за сегодня.")
            return

        elif cmd in ['/сброс', '/reset']:
            today = get_today_str()
            if today in daily_data:
                daily_data[today] = {}
                if today in daily_total_checks:
                    del daily_total_checks[today]
                await message.reply("🧹 **Статистика за сегодня полностью очищена!** Можно начинать заново. 🥨")
            else:
                await message.reply("Сегодня еще нет данных для сброса.")
            return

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
                await message.reply(f"{sender_name}, у тебя пока нет чеков за сегодня. Самое время начать! 🚀🥨")
            else:
                all_sorted = sorted(today_data.values(), key=lambda x: x["checks"], reverse=True)
                place = 1
                for u in all_sorted:
                    if u["checks"] > user_checks:
                        place += 1
                
                await message.reply(f"Твой результат за сегодня, {sender_name}: **{user_checks} чеков**. Это **{place} место** в рейтинге! Так держать! 💪🍵", parse_mode="Markdown")
            return
        elif cmd == '/цель':
            if len(cmd_parts) > 1:
                try:
                    new_target = int(cmd_parts[1])
                    daily_goal["target"] = new_target
                    daily_goal["set_by"] = sender_name
                    daily_goal["is_auto_month"] = False
                    await message.reply(f"🎯 Цель на сегодня установлена вручную: **{new_target} чеков**! Погнали! 🚀🥨", parse_mode="Markdown")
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
                    await message.reply(f"⚙️ Максимальный план обновлен: **{MAX_PLAN} чеков**. Бот не будет ставить цели выше этого значения. 🥨", parse_mode="Markdown")
                except ValueError:
                    await message.reply("Пожалуйста, напиши число после команды. Например: `/план 80`")
            else:
                await message.reply(f"Текущий максимальный план: **{MAX_PLAN} чеков**.")
            return
        elif cmd == '/месяц':
            daily_goal["is_auto_month"] = True
            target = get_daily_target_for_today()
            daily_goal["target"] = target
            await message.reply(f"📅 Включен режим месячного плана (всего {MONTHLY_PLAN} чеков).\nСегодня (с учетом вчера) нужно сделать: **{target} чеков**! 🥨", parse_mode="Markdown")
            return
        else:
            return

    words = text.split()
    
    if text.lower().startswith(("всего", "итого", "общие", "общее")):
        match_total = re.search(r'(\d+)', text)
        if match_total:
            total_checks = int(match_total.group(1))
            today = get_today_str()
            daily_total_checks[today] = total_checks
            await message.reply(f"📊 Принято! Общее количество чеков за сегодня: **{total_checks}**. 🥨\nТеперь я могу рассчитать процент СБП в итогах! 📈")
            return
    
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

    if "%" in text or "процент" in text.lower():
        try:
            await message.react([ReactionTypeEmoji(emoji="👍")]) 
        except Exception:
            pass
        return

    match = re.search(r'(\d+)\s*(сбп|чеков)?', text.lower())
    if not match:
        return 

    num = int(match.group(1))
    
    if num > 500:
        await message.reply(f"Ого, {sender_name}, это похоже на опечатку! Точно {num} чеков? 😅 Я пока не буду это записывать, проверь цифру.")
        return
    
    target_id = None
    target_display_name = None

    for known_key, data in known_names.items():
        if re.search(rf'\b{known_key}\b', text.lower()):
            target_id = data["id"]
            target_display_name = data["display"]
            break

    if not target_id:
        match_prep = re.search(r'(?:у|за|для|от|до)\s+([а-яёa-z]+)', text.lower())
        if match_prep:
            pot_name = match_prep.group(1)
            if pot_name not in STOP_WORDS and not pot_name.startswith("я"):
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

    if not target_id:
        clean_words = [w for w in words if not w.isdigit()]
        if clean_words:
            first_word = clean_words[0].lower()
            if first_word not in STOP_WORDS and not first_word.startswith("я"):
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

    if not target_id:
        target_id = sender_id
        target_display_name = sender_name
        name_key = sender_name.lower()
        if name_key not in known_names:
            known_names[name_key] = {"id": sender_id, "display": sender_name}

    today = get_today_str()
    if today not in daily_data:
        daily_data[today] = {}
    
    for key, info in list(daily_data[today].items()):
        if info["display_name"].lower() == target_display_name.lower() and key != target_id:
            if target_id not in daily_data[today]:
                daily_data[today][target_id] = {"display_name": target_display_name, "checks": 0}
            daily_data[today][target_id]["checks"] += daily_data[today][key]["checks"]
            del daily_data[today][key]

    if target_id not in daily_data[today]:
        daily_data[today][target_id] = {"display_name": target_display_name, "checks": 0}
    
    daily_data[today][target_id]["checks"] += num
    
    if daily_goal["target"] > 0:
        new_total = get_total_today()
        if new_total >= daily_goal["target"] and new_total - num < daily_goal["target"]:
             await message.reply(f"🎉 **УРА! ЦЕЛЬ {daily_goal['target']} ЧЕКОВ ДОСТИГНУТА!** 🎉\nВы невероятные! Так держать! 🚀🥨")
             
    praise = random.choice(PRAISE_PHRASES).replace("Принято! ", "").replace("Принято!", "")
    await message.reply(f"{target_display_name}, принято! {num} чеков. {praise.strip()}")

async def main():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(set_morning_goal, 'cron', hour=10, minute=0)
    scheduler.add_job(scheduled_day_report, 'cron', hour=23, minute=0)
    scheduler.add_job(scheduled_week_report, 'cron', day_of_week='sun', hour=23, minute=0)
    scheduler.add_job(send_reminder, 'cron', hour=20, minute=0)
    scheduler.add_job(ask_for_monthly_plan, 'cron', day=1, hour=9, minute=0)
    scheduler.add_job(send_total_checks_reminder, 'cron', hour=22, minute=5)
    
    # Автоматический отчет в последний день месяца в 23:05
    # (Если сегодня последний день месяца, запускаем)
    today = datetime.now()
    last_day = calendar.monthrange(today.year, today.month)[1]
    if today.day == last_day:
        scheduler.add_job(month_end_report, 'cron', hour=23, minute=5)

    scheduler.start()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
