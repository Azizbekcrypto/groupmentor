"""Конфиг проекта. Секреты берутся из переменных окружения (.env локально / GitLab CI/CD Variables)."""
import os

# Локально читаем .env; в CI переменные уже в окружении (dotenv тихо пропустит).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── Правила подбора ─────────────────────────────────────────────
MIN_CONVERSION = 0.75   # конверсия ментора не ниже 75% за 3 мес
MAX_CHURN      = 0.10   # отток не выше 10% за 3 мес
MAX_LOAD       = 4      # макс. групп на одного ментора одновременно

W_CONVERSION = 0.6      # веса ранжирования (в сумме = 1.0)
W_CHURN      = 0.4

# Порог лидов на открытие группы — своё число под каждое направление.
# >>> проставь реальные значения академии
LEAD_THRESHOLDS = {
    "robotics": 8,
    "design":   8,
    "web":      8,
    "english": 10,
    "math":    10,
}

DIRECTION_RU = {
    "robotics": "Робототехника", "design": "Дизайн", "web": "Веб-разработка",
    "english": "Английский", "math": "Математика",
}

# ── Секреты и режим (из окружения) ──────────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
MANAGER_CHAT_ID    = os.getenv("MANAGER_CHAT_ID", "")   # филиал-менеджер (кому уходит рекомендация)
HEAD_CHAT_ID       = os.getenv("HEAD_CHAT_ID", "")      # руководитель (эскалация)
ACADEMIC_ID        = os.getenv("academic_ID") or os.getenv("ACADEMIC_ID", "")  # кто присылает CSV с данными LMS

USE_MOCK = os.getenv("USE_MOCK", "true").lower() == "true"  # (legacy) true = встроенные тестовые данные

# Источник данных LMS: mock | csv | lms. Если не задан — выводим из USE_MOCK.
LMS_SOURCE = os.getenv("LMS_SOURCE", "").lower() or ("mock" if USE_MOCK else "lms")
DATA_DIR   = os.getenv("DATA_DIR", "data")  # где лежат intakes.csv / mentors.csv для режима csv
