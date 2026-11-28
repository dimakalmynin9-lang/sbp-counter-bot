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
                        # Слияние по имени
                        if display not in data:
                            data[display] = {"display_name": display, "checks": 0}
                        data[display]["checks"] += info["checks"]
            except ValueError:
                pass

    if not data:
        return header + "\nПока нет данных за этот период 😔 Но вы можете это исправить!"

    total = 0
    # ТЕПЕРЬ СЛИВАЕМ ДАННЫЕ ЗА ДЕНЬ ПО ИМЕНИ, ЧТОБЫ УБРАТЬ ДУБЛИ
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
