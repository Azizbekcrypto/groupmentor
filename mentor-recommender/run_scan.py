"""
Точка входа. Проходит по готовым наборам, подбирает ментора, шлёт пуш.
Запускается по расписанию (GitLab Scheduled Pipeline) или вручную.

Каналы: TELEGRAM (по умолчанию) или LMS — переключается флагом CHANNEL.
"""
import os
from lms_client import get_client
from recommender import recommend, score
from telegram_push import format_message, send_telegram
from config import MANAGER_CHAT_ID, HEAD_CHAT_ID

CHANNEL = os.getenv("CHANNEL", "telegram")


def main():
    lms = get_client()
    intakes = lms.ready_intakes()
    print(f"Готовых наборов: {len(intakes)}")

    for intake in intakes:
        ranked, below = recommend(lms, intake)
        if not ranked:
            print(f"  {intake['intake_id']}: нет доступных менторов")
            continue

        top = ranked[0]
        text = format_message(intake, top, below)
        print(f"  {intake['intake_id']}: рекомендуем {top['name']} (балл {score(top):.3f})")

        if CHANNEL == "lms":
            lms.send_lms_notification(MANAGER_CHAT_ID, "Готов набор — рекомендация ментора", text)
        else:
            send_telegram(MANAGER_CHAT_ID, text, intake["intake_id"], top["mentor_id"])
            if below:
                send_telegram(HEAD_CHAT_ID, text, intake["intake_id"], top["mentor_id"])


if __name__ == "__main__":
    main()
