# storage.py — сохранения в SQLite + форматирование + OTA
import os, json, urllib.request, datetime, random, sqlite3

def формат_числа(n):
    try: n = float(n)
    except Exception: return "0"
    if n < 1000: return str(int(n))
    for суффикс, порог in (("K", 1e3), ("M", 1e6), ("B", 1e9), ("T", 1e12), ("Qa", 1e15)):
        if n < порог * 1000:
            значение = n / порог
            return f"{значение:.2f}{суффикс}".rstrip("0").rstrip(".")
    return f"{n:.2e}"

def _базовый_сейв():
    return {
        "id": "", "ник": "Игрок", "монеты": 0, "гемы": 0, "эликсир": 0,
        "клик": 1, "авто": 0, "уровень": 1, "престиж": 0, "этаж": 1,
        "тема_меню": "classic", "выбранный_скин": "vova",
        "купленные_скины": ["vova"], "надетое_снаряжение": "s1",
        "инвентарь": ["s1"], "уровни_улучшений": {},
        "активные_петы": [], "петы": [],
        "титулы": ["Новичок"], "активный_титул": "Новичок",
        "выполненные_квесты": [], "выполненные_скрытые": [],
        "промокоды": [], "посл_бонус_дата": "", "бонус_день": 1,
        "деревня_здания": [], "деревня_раскладка": {},
        "лимит_армии": 20, "занято_мест_армии": 0, "армия": [],
        "кочкубки": 0, # <--- ДОБАВЛЕНО
        "стата": {"кликов": 0, "всего_заработано": 0, "боссов_побеждено": 0, "яиц_вылуплено": 0, "рейдов_выиграно": 0},
        "звук": True, "музыка": True, "вибро": True,
        "последний_вход": datetime.datetime.now().isoformat(),
    }

def _создать_таблицу(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS save_data (id TEXT PRIMARY KEY, data TEXT)")
    conn.commit()

def загрузить_сейв(путь):
    db_путь = путь.replace(".json", ".db")
    conn = sqlite3.connect(db_путь)
    _создать_таблицу(conn)
    cur = conn.execute("SELECT data FROM save_data WHERE id='player'")
    row = cur.fetchone()
    if row:
        try:
            данные = json.loads(row[0])
            conn.close()
            return данные
        except Exception: pass
    if os.path.exists(путь):
        try:
            with open(путь, "r", encoding="utf-8") as f:
                данные = json.load(f)
            сохранить_сейв(путь, данные)
            conn.close()
            return данные
        except Exception: pass
    conn.close()
    return _базовый_сейв()

def сохранить_сейв(путь, игрок):
    try:
        игрок["последний_вход"] = datetime.datetime.now().isoformat()
        db_путь = путь.replace(".json", ".db")
        os.makedirs(os.path.dirname(db_путь), exist_ok=True)
        conn = sqlite3.connect(db_путь)
        _создать_таблицу(conn)
        data_str = json.dumps(игрок, ensure_ascii=False)
        conn.execute("INSERT OR REPLACE INTO save_data (id, data) VALUES ('player', ?)", (data_str,))
        conn.commit()
        conn.close()
        return True
    except Exception: return False

def получить_случайную_деревню():
    имя = random.choice(["База Новичка", "Логово Качка", "Ферма Титана", "Зал Славы", "Ангар Протеина"])
    кубки = random.randint(50, 800)
    
    здания = []
    # Ратуша в центре
    здания.append({"id": "townhall", "x": 5, "y": 5, "ур": random.randint(1, 3)})
    
    # Заполняем случайными зданиями вокруг
    for _ in range(random.randint(8, 20)):
        # Выбираем случайное здание (шахта, ферма, пушка или стена)
        здание_id = random.choice(["mine", "farm", "cannon", "wall"])
        x = random.randint(0, 10)
        y = random.randint(0, 10)
        ур = random.randint(1, 2)
        
        # Проверяем, чтобы не спавнить друг на друге
        занято = False
        for з in здания:
            if abs(з["x"] - x) < 2 and abs(з["y"] - y) < 2:
                занято = True
                break
        if not занято:
            здания.append({"id": здание_id, "x": x, "y": y, "ур": ур})
            
    return {"имя": имя, "кубки": кубки, "здания": здания}

def обновить_из_сети(user_data_dir):
    # Твой репозиторий для обновлений
    URL = "https://raw.githubusercontent.com/mailru30304-boop/Clicker/main/ota_update.json"
    try:
        папка = os.path.join(user_data_dir, "ota_update")
        os.makedirs(папка, exist_ok=True)
        req = urllib.request.Request(URL, headers={"User-Agent": "KochClicker/2.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            данные = json.loads(r.read().decode("utf-8"))
        for имя, содержимое in данные.get("files", {}).items():
            with open(os.path.join(папка, имя), "w", encoding="utf-8") as f:
                f.write(содержимое)
        return данные.get("version")
    except Exception:
        return None