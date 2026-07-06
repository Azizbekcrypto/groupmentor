"""
Слой доступа к данным LMS.

Единственное место, зависящее от вашей LMS. Формат возврата зафиксирован —
остальной код (recommender, push) его не трогает.

  conversion_3m = последний столбец аналитики (напр. 90.5%) → 0.905
  churn_3m      = % в скобках из блока `0 | 2 | 0 (1.82%)` → 0.0182

USE_MOCK=true  → отдаёт встроенные тестовые данные (7 реальных менторов).
USE_MOCK=false → идёт в реальную LMS через MCP/REST (методы с пометкой >>> TODO).
"""
import csv
import os
from config import LEAD_THRESHOLDS, LMS_SOURCE, DATA_DIR


class LMSClient:
    """Реальный клиент. Заполни три метода запросами к своей LMS."""

    def ready_intakes(self):
        """
        Наборы, готовые к открытию (lead_count >= порога направления).
        Возврат: [{intake_id, filial_id, filial_name, direction, level, lead_count}]
        >>> TODO: заменить на MCP-вызов / SQL к LMS.
        """
        rows = self._fetch_intakes()
        return [r for r in rows if r["lead_count"] >= LEAD_THRESHOLDS.get(r["direction"], 999)]

    def mentors_for(self, filial_id, direction):
        """
        Менторы филиала, ведущие направление, с метриками за 3 мес.
        Возврат: [{mentor_id, name, conversion_3m, churn_3m,
                   current_load, has_free_slot}]
        >>> TODO: заменить на MCP-вызов / SQL к LMS.
        """
        raise NotImplementedError("Подключи запрос к LMS: список менторов + метрики")

    def send_lms_notification(self, user_id, title, body):
        """Уведомление внутри LMS. >>> TODO: реальный вызов."""
        raise NotImplementedError("Подключи API уведомлений LMS")

    def _fetch_intakes(self):
        raise NotImplementedError("Подключи запрос к LMS: наборы + количество лидов")


class MockLMSClient:
    """Тестовые данные из реальной аналитики академии — для проверки пуша без LMS."""

    _MENTORS = [
        # name,                              conv,   churn,  load
        ("AKRAMOV MUHAMMADBOBUR",            0.914, 0.0,    0),
        ("EGAMBERDIYEV ABBOS",              0.921, 0.03,   0),
        ("UMAROV AHMAD",                     0.905, 0.0182, 0),
        ("ABDUVAHOBOV AHRORJON",             0.894, 0.0,    0),
        ("MAMAMTQULOV BOBURBEK",             0.863, 0.0404, 0),
        ("Aziz Toxirov",                     0.667, 0.0,    0),  # отсеется: конверсия < 75%
        ("Komilhon",                         0.0,   0.0,    0),  # отсеется: нет данных
    ]

    def ready_intakes(self):
        return [{
            "intake_id": "INT-2026-041",
            "filial_id": "F-YUNUSABAD",
            "filial_name": "Юнусабад",
            "direction": "robotics",
            "level": 2,
            "lead_count": 12,
        }]

    def mentors_for(self, filial_id, direction):
        return [{
            "mentor_id": f"M{i}",
            "name": name,
            "conversion_3m": conv,
            "churn_3m": churn,
            "current_load": load,
            "has_free_slot": True,
        } for i, (name, conv, churn, load) in enumerate(self._MENTORS, 1)]

    def send_lms_notification(self, user_id, title, body):
        print(f"[MOCK LMS] → {user_id}: {title}\n{body}")


class CsvLMSClient:
    """
    Данные из CSV-файлов, которые ты выгружаешь из LMS вручную.
    Пока нет прямого доступа к LMS — копируешь аналитику в data/mentors.csv и data/intakes.csv.

    data/intakes.csv:
        intake_id,filial_id,filial_name,direction,level,lead_count
    data/mentors.csv:
        filial_id,direction,mentor_id,name,conversion_3m,churn_3m,current_load,has_free_slot

      conversion_3m, churn_3m — доли: 90.5% → 0.905, отток 1.82% → 0.0182
      has_free_slot — true/false (или 1/0)
    """

    def __init__(self, data_dir=None):
        self.data_dir = data_dir or DATA_DIR

    def _read(self, filename):
        path = os.path.join(self.data_dir, filename)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Нет файла {path}. Выгрузи данные из LMS в этот CSV (см. шаблон в data/)."
            )
        with open(path, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    @staticmethod
    def _as_bool(v):
        return str(v).strip().lower() in ("true", "1", "yes", "да", "+")

    def ready_intakes(self):
        rows = []
        for r in self._read("intakes.csv"):
            rows.append({
                "intake_id":   r["intake_id"].strip(),
                "filial_id":   r["filial_id"].strip(),
                "filial_name": r["filial_name"].strip(),
                "direction":   r["direction"].strip(),
                "level":       int(r["level"]),
                "lead_count":  int(r["lead_count"]),
            })
        return [r for r in rows if r["lead_count"] >= LEAD_THRESHOLDS.get(r["direction"], 999)]

    def mentors_for(self, filial_id, direction):
        out = []
        for r in self._read("mentors.csv"):
            if r["filial_id"].strip() != filial_id or r["direction"].strip() != direction:
                continue
            out.append({
                "mentor_id":     r["mentor_id"].strip(),
                "name":          r["name"].strip(),
                "conversion_3m": float(r["conversion_3m"]),
                "churn_3m":      float(r["churn_3m"]),
                "current_load":  int(r["current_load"]),
                "has_free_slot": self._as_bool(r["has_free_slot"]),
            })
        return out

    def send_lms_notification(self, user_id, title, body):
        print(f"[CSV LMS] → {user_id}: {title}\n{body}")


def get_client():
    if LMS_SOURCE == "csv":
        return CsvLMSClient()
    if LMS_SOURCE == "mock":
        return MockLMSClient()
    return LMSClient()
