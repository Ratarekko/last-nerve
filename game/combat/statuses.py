from game.text import nerves

STATUSES = {
    # гравець
    "caffeine": {"name": "Кофеїн", "icon": "coffee", "kind": "buff", "decay": True,
                 "desc": "+2 до прогресу кожної карти. Коли закінчується – Втома."},
    "focus": {"name": "Фокус", "icon": "target", "kind": "buff", "decay": False,
              "desc": "+{v} до прогресу кожної карти до кінця бою."},
    "fatigue": {"name": "Втома", "acc": "Втому", "icon": "zzz", "kind": "debuff", "decay": True,
                "desc": "Прогрес менший на 25%. Ходів: {v}."},
    "panic": {"name": "Паніка", "acc": "Паніку", "icon": "exclaim", "kind": "debuff", "decay": True,
              "desc": "Отримуєш на 50% більше стресу. Ходів: {v}."},
    "inspiration": {"name": "Натхнення", "icon": "bulb", "kind": "buff", "decay": False,
                    "desc": "Наступна карта розігрується двічі (зарядів: {v})."},
    # вороги
    "exposed": {"name": "Розкриття", "icon": "eye", "kind": "debuff", "decay": True,
                "desc": "Отримує на 50% більше прогресу. Ходів: {v}."},
    "confused": {"name": "Розгубленість", "icon": "question", "kind": "debuff", "decay": True,
                 "desc": "Завдає на 25% менше стресу. Ходів: {v}."},
    "pressure": {"name": "Тиск", "icon": "arrow_up", "kind": "buff", "decay": False,
                 "desc": "+{v} до стресу кожного удару."},
    "approaching": {"name": "Наближення", "icon": "clock", "kind": "buff", "decay": False,
                    "desc": "Наприкінці кожного ходу отримує {v} Тиску."},
    "pedant": {"name": "Педантизм", "icon": "ruler", "kind": "buff", "decay": False,
               "desc": "Коли граєш Навичку, втрачаєш {nerves}."},
    "antiplagiat": {"name": "Антиплагіат", "icon": "plagiarism", "kind": "buff", "decay": False,
                    "desc": "Коли граєш «шпаргалку», отримуєш 2 Паніки і втрачаєш {nerves}."},
}


def accusative(sid):
    """Назва статусу після «отримай», «знімає»: Втому, Паніку."""
    s = STATUSES[sid]
    return s.get("acc", s["name"])


def status_desc(sid, value):
    return STATUSES[sid]["desc"].format(v=value, nerves=nerves(value))


def describe(sid, value):
    return STATUSES[sid]["name"], status_desc(sid, value)
