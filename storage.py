import os, json, time, ssl, urllib.request
import settings

URL_КОНФИГА = "https://api.tabrica.ru/public/v2/databases/1/tables/2/records"
URL_ПАПКИ = "https://raw.githubusercontent.com/mailru30304-boop/Clicker/main/"
TABRICA_TOKEN = "tab_2k95iW_6EgfzJ83C0ie4vCyhlnxThqOVBapzjfJBzTna5lntnR9h5BM_5iaGgHPR"

def обновить_из_сети(папка_данных):
    ctx = ssl._create_unverified_context()
    файл_кэша = os.path.join(папка_данных, "config_cache.json")
    данные = None
    try:
        url = f"{URL_КОНФИГА}?limit=500&response_format=names"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TABRICA_TOKEN}"}, method="GET")
        with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
            rows = raw.get("data", {}).get("records", []) if isinstance(raw, dict) else []
            собранное = {}
            for r in rows:
                k = str(r.get("key") or "").strip()
                v = r.get("json_data")
                if k and v is not None and str(v).strip() != "":
                    if isinstance(v, (dict, list)):
                        собранное[k] = v
                    else:
                        try:
                            собранное[k] = json.loads(str(v).strip())
                        except Exception:
                            собранное[k] = str(v).strip()
            if собранное:
                данные = собранное
                with open(файл_кэша, "w", encoding="utf-8") as f:
                    json.dump(данные, f, ensure_ascii=False)
    except Exception:
        if os.path.exists(файл_кэша):
            try:
                with open(файл_кэша, "r", encoding="utf-8") as f:
                    данные = json.load(f)
            except Exception:
                pass
    if not данные:
        return
    if "скины" in данные:
        settings.СКИНЫ.clear()
        settings.СКИНЫ.update(данные["скины"])
    if "улучшения" in данные:
        settings.УЛУЧШЕНИЯ[:] = данные["улучшения"]
    if "звания" in данные:
        settings.ЗВАНИЯ.clear()
        settings.ЗВАНИЯ.update({int(k): v for k, v in данные["звания"].items()})
    if "снаряжение" in данные:
        settings.СНАРЯЖЕНИЕ.clear()
        settings.СНАРЯЖЕНИЕ.update(данные["снаряжение"])
    if "боссы" in данные:
        settings.БОССЫ[:] = данные["боссы"]
    if "титулы" in данные:
        settings.ТИТУЛЫ_ПЕРЕРОЖДЕНИЯ.clear()
        settings.ТИТУЛЫ_ПЕРЕРОЖДЕНИЯ.update({int(k): v for k, v in данные["титулы"].items()})
    if "цвета_титулов" in данные:
        settings.ЦВЕТА_ТИТУЛОВ.update(данные["цвета_титулов"])
    if "квесты" in данные:
        settings.КВЕСТЫ[:] = данные["квесты"]
    if "ачивки" in данные:
        settings.АЧИВКИ[:] = данные["ачивки"]
    if "промокоды" in данные:
        settings.ПРОМОКОДЫ.clear()
        settings.ПРОМОКОДЫ.update({str(k).upper(): v for k, v in данные["промокоды"].items()})
    if "версия" in данные:
        settings.ВЕРСИЯ_СЕРВЕРА = str(данные["версия"]).strip().strip('"')
    if "админ_правки" in данные and isinstance(данные["админ_правки"], dict):
        settings.АДМИН_ПРАВКИ = данные["админ_правки"]
    else:
        settings.АДМИН_ПРАВКИ = {}

    for скин in settings.СКИНЫ.values():
        for ключ in ("фото1", "фото2"):
            имя_ф = скин.get(ключ)
            if имя_ф and not os.path.exists(имя_ф):
                путь = os.path.join(папка_данных, имя_ф)
                if not os.path.exists(путь):
                    try:
                        urllib.request.urlretrieve(URL_ПАПКИ + имя_ф, путь)
                    except Exception:
                        pass
    for босс in settings.БОССЫ:
        имя_ф = босс.get("фото")
        if имя_ф and not os.path.exists(имя_ф):
            путь = os.path.join(папка_данных, имя_ф)
            if not os.path.exists(путь):
                try:
                    urllib.request.urlretrieve(URL_ПАПКИ + имя_ф, путь)
                except Exception:
                    pass

def загрузить_сейв(путь):
    база = {
        "монеты": 0, "клик": 1, "авто": 0, "уровень": 1, "опыт": 0, "нужно_опыта": 25,
        "скин": "Вова", "купленные_скины": ["Вова"], "цены": {},
        "инвентарь": [], "надето": {"оружие": None, "броня": None, "артефакт": None}, "этаж": 1,
        "престиж": 0, "титулы": [], "активный_титул": "",
        "квесты_готовы": [], "ачивки_готовы": [], "промо_готовы": [],
        "всего_кликов": 0, "всего_критов": 0, "побед_боссов": 0,
        "последний_вход": time.time(), "дейли_день": 0, "дейли_дата": "",
        "вибро": True, "уст_версия": settings.ВЕРСИЯ
    }
    if os.path.exists(путь):
        try:
            with open(путь, "r", encoding="utf-8") as f:
                база.update(json.load(f))
        except Exception:
            pass
    for k, v in [
        ("инвентарь", []), ("надето", {"оружие": None, "броня": None, "артефакт": None}), ("этаж", 1),
        ("престиж", 0), ("титулы", []), ("активный_титул", ""),
        ("квесты_готовы", []), ("ачивки_готовы", []), ("промо_готовы", []),
        ("всего_кликов", 0), ("всего_критов", 0), ("побед_боссов", 0),
        ("последний_вход", time.time()), ("дейли_день", 0), ("дейли_дата", ""),
        ("вибро", True), ("уст_версия", settings.ВЕРСИЯ)
    ]:
        база.setdefault(k, v)
    return база

def сохранить_сейв(путь, игрок):
    игрок["последний_вход"] = time.time()
    try:
        with open(путь, "w", encoding="utf-8") as f:
            json.dump(игрок, f, ensure_ascii=False)
    except Exception:
        pass
