import os
import json
import ssl
import urllib.request
import settings

БАЗА = "https://github.com/mailru30304-boop/Clicker/blob/4aa662e471dfe68279d6d29cb898b93256ccd63f/config.json"
ССЫЛКА_КОНФИГА = БАЗА + "config.json"


def обновить_из_сети(папка_данных):
    try:
        контекст = ssl._create_unverified_context()
        req = urllib.request.Request(ССЫЛКА_КОНФИГА, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5, context=контекст) as ответ:
            данные = json.loads(ответ.read().decode("utf-8"))
            if "скины" in данные:
                for имя, инфо in данные["скины"].items():
                    for ключ in ("фото1", "фото2"):
                        файл = инфо.get(ключ, "").strip()
                        if файл:
                            ссылка = файл if файл.startswith("http") else БАЗА + файл
                            путь = os.path.join(папка_данных, файл.split("/")[-1])
                            if not os.path.exists(путь):
                                req_img = urllib.request.Request(ссылка, headers={"User-Agent": "Mozilla/5.0"})
                                with urllib.request.urlopen(req_img, timeout=5, context=контекст) as r_img, open(путь, "wb") as f_img:
                                    f_img.write(r_img.read())
                            инфо[ключ] = путь
                    settings.СКИНЫ[имя] = инфо
            if "звания" in данные:
                for ур, название in данные["звания"].items():
                    settings.ЗВАНИЯ[int(ур)] = название
    except Exception as e:
        print("Ошибка сети:", e)


def загрузить_сейв(файл_сейва):
    игрок = {
        "монеты": 0, "клик": 1, "авто": 0,
        "уровень": 1, "опыт": 0, "нужно_опыта": 50,
        "скин": "Вова", "купленные_скины": ["Вова"],
        "цены": {т["id"]: т["цена"] for т in settings.УЛУЧШЕНИЯ}
    }
    if os.path.exists(файл_сейва):
        try:
            with open(файл_сейва, "r", encoding="utf-8") as f:
                игрок.update(json.load(f))
        except Exception:
            pass
    return игрок


def сохранить_сейв(файл_сейва, игрок):
    with open(файл_сейва, "w", encoding="utf-8") as f:
        json.dump(игрок, f)

