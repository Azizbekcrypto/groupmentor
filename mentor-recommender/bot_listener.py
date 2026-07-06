"""
Слушающий бот (long-polling, БЕЗ публичного HTTPS).

Оператор academic (ACADEMIC_ID) присылает боту CSV-файл с данными LMS →
бот распознаёт файл (intakes / mentors), кладёт его в data/, пересчитывает
рекомендацию и отправляет её менеджеру (MANAGER_CHAT_ID).

Форматы CSV (колонки):
  intakes.csv → intake_id,filial_id,filial_name,direction,level,lead_count
  mentors.csv → filial_id,direction,mentor_id,name,conversion_3m,churn_3m,current_load,has_free_slot

Запуск:  python bot_listener.py   (крутится, пока не остановишь Ctrl+C)
"""
import os
import io
import csv
import requests

from config import TELEGRAM_BOT_TOKEN, ACADEMIC_ID, DATA_DIR
import run_scan

API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def send(chat_id, text):
    requests.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": text})


def download_file(file_id):
    """Скачивает содержимое присланного документа как текст."""
    meta = requests.get(f"{API}/getFile", params={"file_id": file_id}).json()
    file_path = meta["result"]["file_path"]
    url = f"https://api.telegram.org/file/bot{TELEGRAM_BOT_TOKEN}/{file_path}"
    return requests.get(url).content.decode("utf-8-sig")


def classify_and_save(text):
    """Определяет тип CSV по заголовку и сохраняет в data/. Возвращает имя файла или None."""
    headers = (csv.DictReader(io.StringIO(text)).fieldnames) or []
    if "lead_count" in headers:
        name = "intakes.csv"
    elif "conversion_3m" in headers:
        name = "mentors.csv"
    else:
        return None, headers
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, name), "w", encoding="utf-8") as f:
        f.write(text)
    return name, headers


def handle_document(msg):
    sender = str(msg["from"]["id"])
    chat = msg["chat"]["id"]

    if ACADEMIC_ID and sender != str(ACADEMIC_ID):
        send(chat, "⛔ Загружать данные LMS может только academic.")
        return

    text = download_file(msg["document"]["file_id"])
    saved, headers = classify_and_save(text)
    if not saved:
        send(chat, "⚠️ CSV не распознан. Нужны колонки intakes (…lead_count) "
                   f"или mentors (…conversion_3m). Пришло: {headers}")
        return

    send(chat, f"✅ Принял {saved}. Считаю рекомендацию…")
    try:
        run_scan.main()   # читает data/, шлёт рекомендацию менеджеру
        send(chat, "📤 Рекомендация отправлена менеджеру.")
    except Exception as e:
        send(chat, f"❌ Ошибка при расчёте: {e}")
        raise


def main():
    if not TELEGRAM_BOT_TOKEN:
        raise SystemExit("Нет TELEGRAM_BOT_TOKEN в .env")
    print("Бот слушает. Academic присылает CSV → рекомендация уходит менеджеру. Ctrl+C — выход.")

    offset = None
    while True:
        resp = requests.get(f"{API}/getUpdates",
                            params={"offset": offset, "timeout": 30}).json()
        for u in resp.get("result", []):
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            if msg.get("document"):
                try:
                    handle_document(msg)
                except Exception as e:
                    print("Ошибка обработки документа:", e)


if __name__ == "__main__":
    main()
