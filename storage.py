import os, json, ssl, urllib.request
import settings

URL_КОНФИГА = "https://api.tabrica.ru/public/v2/databases/1/tables/2/records"
URL_ПАПКИ = "https://raw.githubusercontent.com/mailru30304-boop/Clicker/main/"
TABRICA_TOKEN = "tab_2k95iW_6EgfzJ83C0ie4vCyhlnxThqOVBapzjfJBzTna5lntnR9h5BM_5iaGgHPR"

def обновить_из_сети(папка_данных):
    ctx = ssl._create_unverified_context()
    файл_кэша = os.path.join(папка_данных, "config_cache.json")
    данные = None
    try:
        url = f"{URL_КОНФИГА}?limit=50&response_format=names"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TABRICA_TOKEN}"}, method="GET")
        with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
            rows = raw.get("data", {}).get("records", []) if isinstance(raw, dict) else []
            собранное = {}
            for r in rows:
                k = str(r.get("key", "")).strip()
                v = r.get("json_data", "")
                if k and v:
                    try:
                        собранное[k] = json.loads(v) if isinstance(v, str) else v
                    except Exception as err:
                        print(f"ОШИБКА JSON в строке '{k}':", err)
            print("TABRICA CONFIG OK:", list(собранное.keys()))
            if собранное:
                данные = собранное
                with open(файл_кэша, "w", encoding="utf-8") as f:
                    json.dump(данные, f, ensure_ascii=False)
    except Exception as e:
        print("TABRICA CONFIG ERR:", e)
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
        "монеты": 0, "клик": 1, "авто": 0, "уровень": 1, "опыт": 0, "нужно_опыта": 20,
        "скин": "Вова", "купленные_скины": ["Вова"], "цены": {},
        "инвентарь": [], "надето": {"оружие": None, "броня": None, "артефакт": None}, "этаж": 1
    }
    if os.path.exists(путь):
        try:
            with open(путь, "r", encoding="utf-8") as f:
                база.update(json.load(f))
        except Exception:
            pass
    база.setdefault("инвентарь", [])
    база.setdefault("надето", {"оружие": None, "броня": None, "артефакт": None})
    база.setdefault("этаж", 1)
    return база

def сохранить_сейв(путь, игрок):
    try:
        with open(путь, "w", encoding="utf-8") as f:
            json.dump(игрок, f, ensure_ascii=False)
    except Exception:
        pass
