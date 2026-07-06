"""
Опционально. Обрабатывает нажатия кнопок из пуша (Открыть / Другой / Отклонить).
Нужен хостинг с публичным HTTPS. Запуск: python bot_webhook.py

После деплоя привяжи вебхук один раз:
  https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<твой-домен>/webhook
"""
import requests
from flask import Flask, request
from config import TELEGRAM_BOT_TOKEN

app = Flask(__name__)


def answer_callback(callback_id, text):
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery",
        json={"callback_query_id": callback_id, "text": text},
    )


@app.route("/webhook", methods=["POST"])
def webhook():
    upd = request.get_json(force=True)
    cq = upd.get("callback_query")
    if not cq:
        return "ok"

    action, *args = cq["data"].split(":")
    manager = cq["from"].get("username", cq["from"]["id"])

    if action == "open":
        intake_id, mentor_id = args
        # >>> TODO: создать группу в LMS: lms.create_group(intake_id, mentor_id)
        # >>> TODO: залогировать решение (accepted) для дообучения формулы
        answer_callback(cq["id"], "Группа открывается ✅")
        _log(manager, "accepted", intake_id, mentor_id)

    elif action == "other":
        intake_id = args[0]
        # >>> TODO: показать топ-3 (переслать следующего кандидата)
        answer_callback(cq["id"], "Подбираю другого ментора…")
        _log(manager, "requested_other", intake_id, None)

    elif action == "reject":
        intake_id, mentor_id = args
        # >>> TODO: залогировать отказ (+ причину) для дообучения
        answer_callback(cq["id"], "Рекомендация отклонена ✖️")
        _log(manager, "rejected", intake_id, mentor_id)

    return "ok"


def _log(manager, decision, intake_id, mentor_id):
    print(f"[LOG] {manager}: {decision} intake={intake_id} mentor={mentor_id}")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
