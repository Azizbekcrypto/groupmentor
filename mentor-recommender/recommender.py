"""Логика подбора ментора: жёсткий фильтр + ранжирование."""
from config import MIN_CONVERSION, MAX_CHURN, MAX_LOAD, W_CONVERSION, W_CHURN


def passes_filter(m):
    return (
        m["conversion_3m"] >= MIN_CONVERSION and
        m["churn_3m"]      <= MAX_CHURN and
        m["current_load"]  <  MAX_LOAD and
        m["has_free_slot"]
    )


def score(m):
    return W_CONVERSION * m["conversion_3m"] + W_CHURN * (1 - m["churn_3m"])


def recommend(lms, intake):
    """Возвращает (ранжированный список менторов, below_threshold?)."""
    mentors = lms.mentors_for(intake["filial_id"], intake["direction"])
    passed  = [m for m in mentors if passes_filter(m)]

    if passed:
        ranked = sorted(passed, key=lambda m: (score(m), -m["current_load"]), reverse=True)
        return ranked, False

    # Никто не прошёл 75/10 → лучший из доступных + пометка + эскалация.
    available = [m for m in mentors if m["has_free_slot"] and m["current_load"] < MAX_LOAD]
    return sorted(available, key=score, reverse=True), True
