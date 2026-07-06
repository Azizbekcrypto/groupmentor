"""Отправка пуша в Telegram-бота с кнопками действий менеджера."""
import requests
from config import TELEGRAM_BOT_TOKEN, DIRECTION_RU


def format_message(intake, mentor, below_threshold):
    d = DIRECTION_RU.get(intake["direction"], intake["direction"])
    head = "⚠️ Ниже порога качества\n" if below_threshold else ""
    return (
        f"{head}🔔 Готов набор: {d} · уровень {intake['level']} · {intake['filial_name']}\n"
        f"{intake['lead_count']} лидов — можно открывать группу\n\n"
        f"Рекомендуем: {mentor['name']}\n"
        f"Конверсия {mentor['conversion_3m']*100:.0f}% · "
        f"Отток {mentor['churn_3m']*100:.1f}% · "
        f"Ведёт {mentor['current_load']} групп"
    )


def send_telegram(chat_id, text, intake_id, mentor_id):
    if not TELEGRAM_BOT_TOKEN or not chat_id:
        print("[!] Нет TELEGRAM_BOT_TOKEN или chat_id — пуш не отправлен. Сообщение:\n" + text)
        return None

    keyboard = {"inline_keyboard": [[
        {"text": "✅ Открыть группу", "callback_data": f"open:{intake_id}:{mentor_id}"},
        {"text": "🔄 Другой ментор",  "callback_data": f"other:{intake_id}"},
        {"text": "✖️ Отклонить",       "callback_data": f"reject:{intake_id}:{mentor_id}"},
    ]]}
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": chat_id, "text": text, "reply_markup": keyboard})
    data = resp.json()
    if not data.get("ok"):
        desc = data.get("description", "")
        print(f"[!] Telegram отклонил (chat_id={chat_id}): {desc}")
        if "chat not found" in desc:
            print("    → Менеджер должен написать /start боту @gorupichishbot (бот пишет только тем, кто ему написал).")
        return None
    return data
