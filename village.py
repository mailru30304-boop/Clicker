# village.py — КочКленс (телефонная версия)
import os
import json
import datetime
import threading
import urllib.request
import urllib.parse

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.modalview import ModalView
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.graphics import Color, Line, Rectangle, Ellipse, Mesh
from kivy.metrics import dp
from kivy.clock import Clock

import settings
import storage
from ui_kit import ИгроваяКнопка, КликабельнаяКартинка, ЗданиеДеревни, ЮнитДеревни

СЕТКА = 12

SUPABASE_URL = "https://cbvbshbicewqfqbzaiaw.supabase.co/rest/v1/villages"
SUPABASE_KEY = "sb_publishable_Pp7QtNHLCeMyhAvAc1SfjQ_MVX6t1SV"

РАТУША_ВРЕМЯ_СЕК = 24 * 3600
ОБЫЧНОЕ_ВРЕМЯ_СЕК = 2 * 3600


def _конф_здания(здание_id):
    return next((b for b in settings.ПОСТРОЙКИ_ДЕРЕВНИ if b["id"] == здание_id), None)


def _цена_апгрейда(конф, ур):
    return int(конф["цена"] * (конф["рост"] ** ур))


def _конф_воина(воин_id):
    return next((w for w in settings.ВОИНЫ_ДЕРЕВНИ if w["id"] == воин_id), None)


# ============================================================
# ОНЛАЙН
# ============================================================

def _сохранить_деревню_в_облако(app):
    def worker():
        try:
            ник_код = urllib.parse.quote(app.игрок["ник"])
            данные = json.dumps({
                "nick": app.игрок["ник"],
                "kochkubki": app.игрок.get("кочкубки", 0),
                "buildings": app.игрок.get("деревня_здания", [])
            }).encode("utf-8")

            req_del = urllib.request.Request(
                f"{SUPABASE_URL}?nick=eq.{ник_код}",
                method="DELETE",
                headers={"apikey": SUPABASE_KEY}
            )
            urllib.request.urlopen(req_del, timeout=5)

            req = urllib.request.Request(
                SUPABASE_URL,
                data=данные,
                method="POST",
                headers={
                    "apikey": SUPABASE_KEY,
                    "Content-Type": "application/json",
                    "Prefer": "return=minimal"
                }
            )
            urllib.request.urlopen(req, timeout=5)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()


def _найти_игрока_в_облаке(app):
    try:
        ник_код = urllib.parse.quote(app.игрок["ник"])
        req = urllib.request.Request(
            f"{SUPABASE_URL}?nick=neq.{ник_код}&limit=1",
            headers={"apikey": SUPABASE_KEY}
        )
        res = urllib.request.urlopen(req, timeout=5)
        данные = json.loads(res.read().decode("utf-8"))
        if данные:
            б = данные[0]
            return {
                "имя": f"Игрок {б.get('nick', 'Игрок')}",
                "кубки": б.get("kochkubki", 0),
                "здания": б.get("buildings", [])
            }
    except Exception:
        pass
    return None


# ============================================================
# КООРДИНАТЫ
# ============================================================

def _клетка_в_пиксели(карта, x, y):
    к = карта.width / СЕТКА
    cx = карта.x + (x - y) * (к * 0.5) + (СЕТКА * к * 0.5)
    cy = карта.y - (x + y) * (к * 0.25) + (СЕТКА * к * 0.75)
    return cx, cy


def _пиксели_в_клетку(карта, px, py):
    к = карта.width / СЕТКА
    local_x = (px - карта.x - (СЕТКА * к * 0.5)) / (к * 0.5)
    local_y = -(py - карта.y - (СЕТКА * к * 0.75)) / (к * 0.25)
    x = int((local_x + local_y) / 2)
    y = int((local_y - local_x) / 2)
    return max(0, min(СЕТКА - 1, x)), max(0, min(СЕТКА - 1, y))


# ============================================================
# БАЗА
# ============================================================

def открыть_базу(app):
    тема = app.текущая_тема()
    окно = ModalView(size_hint=(1, 1), background_color=tuple(тема["фон"]))

    корень = BoxLayout(orientation="vertical", padding=dp(4), spacing=dp(4))

    _сохранить_деревню_в_облако(app)

    # Верхняя панель — 7% высоты
    верх = BoxLayout(size_hint=(1, 0.07), spacing=dp(4))
    верх.add_widget(Label(
        text="КОЧКЛЕНС",
        font_size="15sp",
        bold=True,
        color=tuple(тема["акцент"]),
        size_hint=(0.35, 1)
    ))
    верх.add_widget(Label(
        text=f"Кочкоины: {storage.формат_числа(app.игрок['монеты'])}",
        font_size="11sp",
        color=(1, 0.9, 0.6, 1),
        size_hint=(0.4, 1)
    ))
    верх.add_widget(ИгроваяКнопка(
        text="РЕЙД",
        font_size="10sp",
        size_hint=(0.25, 1),
        цвет_фона=(0.82, 0.28, 0.36, 1),
        color=(1, 1, 1, 1),
        on_release=lambda inst: _открыть_рейд(app, окно)
    ))
    корень.add_widget(верх)

    # Карта — 68% высоты
    карта_контейнер = FloatLayout(size_hint=(1, 0.68))

    карта = Widget(size_hint=(None, None))
    карта_контейнер.add_widget(карта)

    корень.add_widget(карта_контейнер)

    # Панель выбранного здания — 13%
    панель_выбора = BoxLayout(
        size_hint=(1, 0.13),
        spacing=dp(4),
        padding=dp(2)
    )
    панель_выбора.add_widget(Label(
        text="Тапни здание для управления",
        font_size="11sp",
        color=(0.8, 0.85, 1, 1)
    ))
    корень.add_widget(панель_выбора)

    # Магазин — 8%
    низ = BoxLayout(size_hint=(1, 0.08), spacing=dp(3))
    for конф in settings.ПОСТРОЙКИ_ДЕРЕВНИ:
        if конф["id"] == "townhall":
            continue

        кн = ИгроваяКнопка(
            text=f"{конф['имя']}\n{storage.формат_числа(конф['цена'])} коч.",
            font_size="7sp",
            цвет_фона=конф["цвет"],
            color=(0.05, 0.05, 0.08, 1)
        )
        кн.bind(on_release=lambda inst, c=конф: _купить_и_поставить(app, c, окно))
        низ.add_widget(кн)

    корень.add_widget(низ)

    # Закрыть — 4%
    корень.add_widget(ИгроваяКнопка(
        text="ЗАКРЫТЬ",
        size_hint=(1, 0.04),
        font_size="10sp",
        цвет_фона=(0.82, 0.3, 0.38, 1),
        color=(1, 1, 1, 1),
        on_release=окно.dismiss
    ))

    виджеты_зданий = {}
    активное_здание = [None]

    def _нарисовать_сетку():
        карта.canvas.before.clear()
        к = карта.width / СЕТКА

        with карта.canvas.before:
            Color(0.10, 0.16, 0.10, 1)
            Rectangle(pos=карта.pos, size=карта.size)

            for y in range(СЕТКА):
                for x in range(СЕТКА):
                    cx, cy = _клетка_в_пиксели(карта, x, y)

                    if (x + y) % 2 == 0:
                        Color(0.22, 0.36, 0.20, 1)
                    else:
                        Color(0.16, 0.28, 0.15, 1)

                    points = [
                        cx, cy + к * 0.25,
                        cx + к * 0.5, cy,
                        cx, cy - к * 0.25,
                        cx - к * 0.5, cy
                    ]
                    Mesh(
                        vertices=[
                            points[0], points[1], 0, 0,
                            points[2], points[3], 0, 0,
                            points[4], points[5], 0, 0,
                            points[6], points[7], 0, 0
                        ],
                        indices=[0, 1, 2, 0, 2, 3],
                        mode="triangles"
                    )

            Color(1, 0.15, 0.15, 0.12)
            cx, cy = _клетка_в_пиксели(карта, 4, 8)
            Rectangle(pos=(cx, cy), size=(к * 4, к * 4))

    def _пересчитать(*args):
        сторона = min(карта_контейнер.width, карта_контейнер.height) * 0.96
        if сторона < 50:
            return

        карта.size = (сторона, сторона)
        карта.pos = (
            карта_контейнер.center_x - сторона / 2,
            карта_контейнер.center_y - сторона / 2
        )

        _нарисовать_сетку()
        _расставить_здания()

    def _спавн_ратуши():
        for зд in app.игрок["деревня_здания"]:
            if isinstance(зд, dict) and зд.get("id") == "townhall":
                return

        app.игрок["деревня_здания"].append({
            "id": "townhall",
            "x": 5,
            "y": 5,
            "ур": 1
        })
        storage.сохранить_сейв(app.файл_сейва, app.игрок)

    def _расставить_здания():
        for в in list(виджеты_зданий.values()):
            if в.parent:
                карта.remove_widget(в)

        виджеты_зданий.clear()

        if карта.width < 10:
            return

        _спавн_ратуши()

        for зд in app.игрок["деревня_здания"]:
            if not isinstance(зд, dict):
                continue

            if "id" not in зд or "x" not in зд or "y" not in зд:
                continue

            if "стройка_до" in зд:
                if datetime.datetime.now() >= datetime.datetime.fromisoformat(зд["стройка_до"]):
                    зд["ур"] = зд.pop("новый_ур")
                    del зд["стройка_до"]
                    storage.сохранить_сейв(app.файл_сейва, app.игрок)

            конф = _конф_здания(зд["id"])
            if not конф:
                continue

            размер = конф.get("размер", 1)
            базовое_фото = конф.get("фото", "X")

            if базовое_фото in ["townhall", "arma"]:
                фото_уровня = f"arma_{зд.get('ур', 1)}.png"
                if not os.path.exists(фото_уровня):
                    фото_уровня = f"townhall_{зд.get('ур', 1)}.png"
            else:
                фото_уровня = f"{базовое_фото}_{зд.get('ур', 1)}.png"

            if not os.path.exists(фото_уровня):
                фото_уровня = "X.jpg"

            в = ЗданиеДеревни(
                здание_id=зд["id"],
                размер=размер,
                ур=зд.get("ур", 1),
                цвет=конф.get("цвет", (0.8, 0.6, 0.3, 1)),
                фото=фото_уровня
            )
            в.size_hint = (None, None)

            def _поставить(instance=в, данные=зд, conf=конф):
                if карта.width < 10:
                    return

                к_тек = карта.width / СЕТКА
                размер_зд = conf.get("размер", 1)

                instance.size = (
                    к_тек * размер_зд * 1.1,
                    к_тек * размер_зд * 1.1
                )

                cx, cy = _клетка_в_пиксели(карта, данные["x"], данные["y"])

                instance.pos = (
                    cx - instance.width * 0.5,
                    cy - instance.height * 0.35
                )

            _поставить()

            touch_start = [0, 0]
            dragging = [False]

            def on_press(instance, touch, вид=в, данные=зд):
                if not instance.collide_point(*touch.pos):
                    return False

                for other in виджеты_зданий.values():
                    if other != instance:
                        other.выделить(False)

                instance.выделить(True)
                активное_здание[0] = instance

                touch_start[0] = touch.x - instance.x
                touch_start[1] = touch.y - instance.y
                dragging[0] = False
                return True

            def on_move(instance, touch, вид=в):
                if активное_здание[0] != instance:
                    return False

                if abs(touch.x - touch_start[0] - instance.x) > 10 or abs(touch.y - touch_start[1] - instance.y) > 10:
                    dragging[0] = True

                if dragging[0]:
                    instance.pos = (
                        touch.x - touch_start[0],
                        touch.y - touch_start[1]
                    )
                    return True

                return False

            def on_release(instance, touch, з=зд, вид=в, конф_з=конф):
                if активное_здание[0] != instance:
                    return False

                if dragging[0]:
                    new_x, new_y = _пиксели_в_клетку(
                        карта,
                        вид.center_x,
                        вид.center_y
                    )

                    з["x"] = new_x
                    з["y"] = new_y

                    storage.сохранить_сейв(app.файл_сейва, app.игрок)
                    _поставить()
                    dragging[0] = False

                _выбрать_здание(app, з, конф_з, панель_выбора, окно)
                return True

            в.bind(on_touch_down=on_press)
            в.bind(on_touch_move=on_move)
            в.bind(on_touch_up=on_release)

            карта.add_widget(в)
            виджеты_зданий[зд["id"]] = в

    карта_контейнер.bind(
        pos=lambda *a: _пересчитать(),
        size=lambda *a: _пересчитать()
    )

    Clock.schedule_once(lambda dt: _пересчитать(), 0.15)

    окно.add_widget(корень)
    окно.open()


# ============================================================
# ПОКУПКА / УПРАВЛЕНИЕ
# ============================================================

def _купить_и_поставить(app, конф, окно):
    if app.игрок["монеты"] < конф["цена"]:
        app.эффект_всплывающего_текста("Не хватает кочкоинов!", цвет=(1, 0.4, 0.4, 1))
        return

    свободная = _найти_свободную_клетку(app, конф.get("размер", 1))
    if not свободная:
        app.эффект_всплывающего_текста("Нет места!", цвет=(1, 0.4, 0.4, 1))
        return

    app.игрок["монеты"] -= конф["цена"]
    app.игрок["деревня_здания"].append({
        "id": конф["id"],
        "x": свободная[0],
        "y": свободная[1],
        "ур": 1
    })

    storage.сохранить_сейв(app.файл_сейва, app.игрок)
    app.обновить_экран()
    окно.dismiss()
    открыть_базу(app)


def _найти_свободную_клетку(app, размер):
    занято = set()

    for зд in app.игрок["деревня_здания"]:
        if not isinstance(зд, dict):
            continue

        конф = _конф_здания(зд.get("id"))
        р = конф.get("размер", 1) if конф else 1

        for dx in range(р):
            for dy in range(р):
                занято.add((зд["x"] + dx, зд["y"] + dy))

    for y in range(СЕТКА - размер + 1):
        for x in range(СЕТКА - размер + 1):
            if all((x + dx, y + dy) not in занято
                   for dx in range(размер)
                   for dy in range(размер)):
                return (x, y)

    return None


def _описание_здания(конф):
    if конф["id"] == "townhall":
        return "Главное здание. Повышает лимит войск и открывает новые постройки."
    if конф.get("доход_авто", 0) > 0:
        return f"Приносит +{конф['доход_авто']} кочкоинов в секунду за каждый уровень."
    if конф["id"] == "barracks":
        return "Тренирует войска для рейдов."
    if конф["id"] == "cannon":
        return "Стреляет по вражеским юнитам во время рейда."
    if конф["id"] == "wall":
        return "Задерживает врагов и защищает базу."
    return "Постройка базы."


def _выбрать_здание(app, зд, конф, панель, окно):
    панель.clear_widgets()

    if "стройка_до" in зд:
        осталось = (
            datetime.datetime.fromisoformat(зд["стройка_до"]) - datetime.datetime.now()
        ).total_seconds()

        if осталось > 0:
            часов = int(осталось // 3600)
            минут = int((осталось % 3600) // 60)
            текст_времени = f"{часов}ч {минут}м" if часов > 0 else f"{минут}м"

            инфо = BoxLayout(orientation="vertical", spacing=dp(3))
            инфо.add_widget(Label(
                text=f"{конф['имя']} — улучшается...",
                font_size="12sp",
                bold=True,
                color=(1, 0.6, 0.2, 1)
            ))
            инфо.add_widget(Label(
                text=f"Осталось: {текст_времени}",
                font_size="10sp",
                color=(0.85, 0.85, 0.85, 1)
            ))
            панель.add_widget(инфо)
            return

    инфо = BoxLayout(orientation="vertical", spacing=dp(2))
    инфо.add_widget(Label(
        text=f"{конф['имя']} — Ур.{зд.get('ур', 1)}",
        font_size="13sp",
        bold=True,
        color=(1, 0.9, 0.6, 1)
    ))
    инфо.add_widget(Label(
        text=_описание_здания(конф),
        font_size="9sp",
        color=(0.82, 0.88, 1, 1),
        halign="center"
    ))

    if конф.get("доход_авто", 0) > 0:
        инфо.add_widget(Label(
            text=f"Доход: +{конф['доход_авто'] * зд.get('ур', 1)}/с",
            font_size="9sp",
            color=(0.7, 0.95, 0.7, 1)
        ))

    кнопки = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))

    if зд["id"] == "barracks":
        кн_каз = ИгроваяКнопка(
            text="КАЗАРМА",
            size_hint_x=0.4,
            font_size="9sp",
            цвет_фона=(0.7, 0.4, 0.3, 1),
            color=(1, 1, 1, 1)
        )
        кн_каз.bind(on_release=lambda inst: (окно.dismiss(), открыть_казарму(app)))
        кнопки.add_widget(кн_каз)

    цена_ап = _цена_апгрейда(конф, зд.get("ур", 1))

    if зд.get("ур", 1) < конф.get("макс_ур", 10):
        кн_ап = ИгроваяКнопка(
            text=f"УЛУЧШИТЬ\n{storage.формат_числа(цена_ап)} коч.",
            font_size="8sp",
            цвет_фона=(0.3, 0.7, 0.4, 1),
            color=(1, 1, 1, 1)
        )
        кн_ап.bind(on_release=lambda inst: _апгрейд(app, зд, конф, цена_ап, окно))
        кнопки.add_widget(кн_ап)
    else:
        кнопки.add_widget(Label(
            text="МАКС. УРОВЕНЬ",
            font_size="9sp",
            color=(1, 0.85, 0.3, 1)
        ))

    if зд["id"] != "townhall":
        кн_сн = ИгроваяКнопка(
            text=f"СНЕСТИ\n+{storage.формат_числа(int(конф['цена'] * 0.5))} коч.",
            font_size="8sp",
            цвет_фона=(0.8, 0.3, 0.35, 1),
            color=(1, 1, 1, 1)
        )
        кн_сн.bind(on_release=lambda inst: _снос(app, зд, конф, окно))
        кнопки.add_widget(кн_сн)

    панель.add_widget(инфо)
    панель.add_widget(кнопки)


def _апгрейд(app, зд, конф, цена, окно):
    if app.игрок["монеты"] < цена:
        app.эффект_всплывающего_текста("Не хватает кочкоинов!", цвет=(1, 0.4, 0.4, 1))
        return

    if "стройка_до" in зд:
        app.эффект_всплывающего_текста("Здание уже строится!", цвет=(1, 0.6, 0.2, 1))
        return

    app.игрок["монеты"] -= цена

    время_сек = РАТУША_ВРЕМЯ_СЕК if зд["id"] == "townhall" else ОБЫЧНОЕ_ВРЕМЯ_СЕК

    зд["стройка_до"] = (
        datetime.datetime.now() + datetime.timedelta(seconds=время_сек)
    ).isoformat()
    зд["новый_ур"] = зд.get("ур", 1) + 1

    storage.сохранить_сейв(app.файл_сейва, app.игрок)
    app.обновить_экран()
    окно.dismiss()
    открыть_базу(app)


def _снос(app, зд, конф, окно):
    if зд["id"] == "townhall":
        app.эффект_всплывающего_текста("Ратушу снести нельзя!", цвет=(1, 0.4, 0.4, 1))
        return

    возврат = int(конф["цена"] * 0.5 * зд.get("ур", 1))
    app.игрок["монеты"] += возврат

    app.игрок["деревня_здания"] = [
        з for з in app.игрок["деревня_здания"]
        if not (isinstance(з, dict) and з.get("id") == зд["id"] and з.get("x") == зд["x"] and з.get("y") == зд["y"])
    ]

    storage.сохранить_сейв(app.файл_сейва, app.игрок)
    app.обновить_экран()
    окно.dismiss()
    открыть_базу(app)


# ============================================================
# КАЗАРМА / РЕЙД
# ============================================================

def открыть_казарму(app):
    тема = app.текущая_тема()
    окно = ModalView(size_hint=(0.95, 0.9), background_color=tuple(тема["фон"]))
    корень = BoxLayout(orientation="vertical", padding=dp(6), spacing=dp(4))

    корень.add_widget(Label(
        text="КАЗАРМА",
        font_size="15sp",
        bold=True,
        size_hint_y=None,
        height=dp(26),
        color=tuple(тема["акцент"])
    ))

    корень.add_widget(Label(
        text=f"Мест: {app.игрок['занято_мест_армии']} / {app.игрок['лимит_армии']}",
        font_size="11sp",
        size_hint_y=None,
        height=dp(20),
        color=(0.8, 0.9, 1, 1)
    ))

    скролл = ScrollView()
    список = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None)
    список.bind(minimum_height=список.setter("height"))

    for в in settings.ВОИНЫ_ДЕРЕВНИ:
        ряд = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(4))
        ряд.add_widget(КликабельнаяКартинка(
            source=в.get("фото", "X.jpg"),
            size_hint=(None, 1),
            width=dp(48)
        ))

        инфо = Label(
            text=f"{в['имя']}\nМест: {в['места']} • Урон: {в['урон']} • HP: {в['хп']}",
            font_size="9sp",
            halign="left",
            valign="middle",
            color=(0.9, 0.95, 1, 1)
        )
        инфо.bind(size=lambda i, val: setattr(i, "text_size", val))
        ряд.add_widget(инфо)

        кн = ИгроваяКнопка(
            text="НАБРАТЬ",
            font_size="9sp",
            size_hint_x=0.3,
            цвет_фона=(0.3, 0.65, 0.4, 1),
            color=(1, 1, 1, 1)
        )
        кн.bind(on_release=lambda inst, w=в: _набрать_воина(app, w, окно))
        ряд.add_widget(кн)

        список.add_widget(ряд)

    скролл.add_widget(список)
    корень.add_widget(скролл)

    корень.add_widget(Label(
        text="ТВОЯ АРМИЯ",
        font_size="11sp",
        bold=True,
        size_hint_y=None,
        height=dp(20),
        color=tuple(тема["акцент"])
    ))

    армия_лейбл = Label(
        text=_текст_армии(app),
        font_size="9sp",
        halign="left",
        valign="top",
        color=(0.85, 0.9, 1, 1),
        size_hint_y=None,
        height=dp(50)
    )
    армия_лейбл.bind(size=lambda i, v: setattr(i, "text_size", v))
    корень.add_widget(армия_лейбл)

    def _очистить(inst):
        app.игрок["армия"] = []
        app.игрок["занято_мест_армии"] = 0
        storage.сохранить_сейв(app.файл_сейва, app.игрок)
        окно.dismiss()
        открыть_казарму(app)

    корень.add_widget(ИгроваяКнопка(
        text="ОЧИСТИТЬ",
        size_hint_y=None,
        height=dp(30),
        цвет_фона=(0.8, 0.35, 0.35, 1),
        color=(1, 1, 1, 1),
        on_release=_очистить
    ))

    корень.add_widget(ИгроваяКнопка(
        text="ЗАКРЫТЬ",
        size_hint_y=None,
        height=dp(30),
        цвет_фона=(0.82, 0.3, 0.38, 1),
        color=(1, 1, 1, 1),
        on_release=окно.dismiss
    ))

    окно.add_widget(корень)
    окно.open()


def _текст_армии(app):
    if not app.игрок["армия"]:
        return "Пусто. Набери воинов."

    строки = []
    for в in app.игрок["армия"]:
        конф = _конф_воина(в.get("id"))
        if конф:
            строки.append(f"• {конф['имя']} x{в.get('кол', 1)}")
    return "\n".join(строки)


def _набрать_воина(app, конф, окно):
    if app.игрок["занято_мест_армии"] + конф["места"] > app.игрок["лимит_армии"]:
        app.эффект_всплывающего_текста("Армия переполнена!", цвет=(1, 0.4, 0.4, 1))
        return

    for в in app.игрок["армия"]:
        if в["id"] == конф["id"]:
            в["кол"] = в.get("кол", 1) + 1
            break
    else:
        app.игрок["армия"].append({"id": конф["id"], "кол": 1})

    app.игрок["занято_мест_армии"] += конф["места"]
    storage.сохранить_сейв(app.файл_сейва, app.игрок)

    окно.dismiss()
    открыть_казарму(app)


def _открыть_рейд(app, родительское_окно):
    родительское_окно.dismiss()

    окно_поиска = ModalView(
        size_hint=(0.6, 0.25),
        background_color=(0.1, 0.1, 0.15, 1),
        auto_dismiss=False
    )

    м_поиска = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
    м_поиска.add_widget(Label(
        text="ПОИСК ПРОТИВНИКА...",
        font_size="15sp",
        bold=True,
        color=(1, 0.8, 0.3, 1)
    ))

    статус_поиска = Label(text="Ищем игроков...", font_size="11sp", halign="center")
    м_поиска.add_widget(статус_поиска)

    окно_поиска.add_widget(м_поиска)
    окно_поиска.open()

    def _искать(dt):
        база = _найти_игрока_в_облаке(app)

        if база:
            статус_поиска.text = f"Найден игрок: {база['имя']}!"
            база["это_бот"] = False
        else:
            статус_поиска.text = "Игроки не найдены. Атакуем бота!"
            база = storage.получить_случайную_деревню()
            база["это_бот"] = True

        Clock.schedule_once(lambda dt: _запустить_бой(app, база, окно_поиска), 1.0)

    Clock.schedule_once(_искать, 1.5)


def _запустить_бой(app, база, окно_поиска):
    окно_поиска.dismiss()

    тема = app.текущая_тема()
    окно = ModalView(
        size_hint=(1, 1),
        background_color=tuple(тема["фон"]),
        auto_dismiss=False
    )

    корень = BoxLayout(orientation="vertical", padding=dp(4), spacing=dp(3))

    верх = BoxLayout(size_hint=(1, 0.06), spacing=dp(4))
    верх.add_widget(Label(
        text=f"БАЗА: {база['имя']}",
        font_size="11sp",
        bold=True,
        color=(1, 0.6, 0.6, 1),
        size_hint=(0.5, 1)
    ))

    звёзды_лейбл = Label(
        text="☆ ☆ ☆",
        font_size="13sp",
        bold=True,
        color=(1, 0.85, 0.3, 1),
        size_hint=(0.2, 1)
    )
    верх.add_widget(звёзды_лейбл)

    таймер_лейбл = Label(
        text="60",
        font_size="11sp",
        bold=True,
        color=(0.8, 0.9, 1, 1),
        size_hint=(0.15, 1)
    )
    верх.add_widget(таймер_лейбл)

    корень.add_widget(верх)

    арена_контейнер = FloatLayout(size_hint=(1, 0.75))
    арена = Widget(size_hint=(None, None))
    арена_контейнер.add_widget(арена)
    корень.add_widget(арена_контейнер)

    подсказка = Label(
        text="Выберите войска и тапните по краю карты",
        font_size="10sp",
        color=(0.7, 0.9, 0.7, 1),
        size_hint=(1, 0.03)
    )
    корень.add_widget(подсказка)

    низ = BoxLayout(size_hint=(1, 0.07), spacing=dp(3))
    выбранный = [None]
    кнопки_воинов = {}

    состояние = {
        "здания": [],
        "юниты": [],
        "снаряды": [],
        "звёзды": 0,
        "время": 60.0,
        "запущено": False,
        "клетка": 1,
        "макс_зданий": 0
    }

    def _обновить_кнопки():
        for wid, кн in кнопки_воинов.items():
            кол = sum(x.get("кол", 0) for x in app.игрок["армия"] if x["id"] == wid)
            конф = _конф_воина(wid)
            if конф:
                кн.text = f"{конф['имя'][:7]}\nx{кол}"
            кн.color = (1, 1, 1, 1) if wid != выбранный[0] else (1, 0.9, 0.3, 1)

    for в in settings.ВОИНЫ_ДЕРЕВНИ:
        кол = sum(x.get("кол", 0) for x in app.игрок["армия"] if x["id"] == в["id"])
        if кол <= 0:
            continue

        кн = ИгроваяКнопка(
            text=f"{в['имя'][:7]}\nx{кол}",
            font_size="8sp",
            цвет_фона=в["цвет"],
            color=(1, 1, 1, 1)
        )
        кн.bind(on_release=lambda inst, wid=в["id"]: (выбранный.__setitem__(0, wid), _обновить_кнопки()))
        кнопки_воинов[в["id"]] = кн
        низ.add_widget(кн)

    корень.add_widget(низ)

    корень.add_widget(ИгроваяКнопка(
        text="СДАТЬСЯ (0★)",
        size_hint=(1, 0.04),
        font_size="10sp",
        цвет_фона=(0.6, 0.3, 0.3, 1),
        color=(1, 1, 1, 1),
        on_release=lambda inst: _конец_рейда(app, окно, 0, база)
    ))

    def _пересчитать(*args):
        сторона = min(арена_контейнер.width, арена_контейнер.height) * 0.96
        арена.size = (сторона, сторона)
        арена.pos = (
            арена_контейнер.center_x - сторона / 2,
            арена_контейнер.center_y - сторона / 2
        )
        состояние["клетка"] = сторона / СЕТКА
        _нарисовать_арену()
        _разместить_здания()

    def _нарисовать_арену(*args):
        арена.canvas.before.clear()
        к = состояние["клетка"]

        with арена.canvas.before:
            Color(0.15, 0.25, 0.15, 1)
            Rectangle(pos=арена.pos, size=арена.size)

            for y in range(СЕТКА):
                for x in range(СЕТКА):
                    if (x + y) % 2 == 0:
                        Color(0.18, 0.28, 0.18, 1)
                    else:
                        Color(0.12, 0.22, 0.12, 1)
                    Rectangle(pos=(арена.x + x * к, арена.y + y * к), size=(к, к))

            Color(0, 0, 0, 0.08)
            for i in range(СЕТКА + 1):
                Line(points=[арена.x + i * к, арена.y, арена.x + i * к, арена.top], width=0.5)
                Line(points=[арена.x, арена.y + i * к, арена.right, арена.y + i * к], width=0.5)

            Color(1, 0.15, 0.15, 0.15)
            Rectangle(pos=(арена.x + 4 * к, арена.y + 4 * к), size=(4 * к, 4 * к))

    def _разместить_здания():
        for д in состояние["здания"]:
            if д["виджет"] and д["виджет"].parent:
                арена.remove_widget(д["виджет"])

        состояние["здания"].clear()
        к = состояние["клетка"]

        for з in база.get("здания", []):
            if not isinstance(з, dict):
                continue

            конф = _конф_здания(з.get("id"))
            if not конф:
                continue

            размер = конф.get("размер", 1)
            базовое_фото = конф.get("фото", "X")

            if базовое_фото in ["townhall", "arma"]:
                фото_уровня = f"arma_{з.get('ур', 1)}.png"
                if not os.path.exists(фото_уровня):
                    фото_уровня = f"townhall_{з.get('ур', 1)}.png"
            else:
                фото_уровня = f"{базовое_фото}_{з.get('ур', 1)}.png"

            if not os.path.exists(фото_уровня):
                фото_уровня = "X.jpg"

            вид = ЗданиеДеревни(
                здание_id=з["id"],
                размер=размер,
                ур=з.get("ур", 1),
                цвет=конф.get("цвет", (0.8, 0.6, 0.3, 1)),
                фото=фото_уровня
            )

            вид.size_hint = (None, None)
            вид.size = (к * размер * 1.05, к * размер * 1.05)

            cx, cy = _клетка_в_пиксели(арена, з.get("x", 5), з.get("y", 5))
            вид.pos = (cx - вид.width * 0.5, cy - вид.height * 0.35)

            арена.add_widget(вид)

            hp_макс = 100 * з.get("ур", 1) * размер
            состояние["здания"].append({
                "данные": з,
                "конф": конф,
                "виджет": вид,
                "хп": hp_макс,
                "хп_макс": hp_макс,
                "кулдаун": 0.0
            })

        состояние["макс_зданий"] = len(состояние["здания"])

    def _тап_арены(inst, touch):
        if not выбранный[0]:
            return

        к = состояние["клетка"]
        gx = int((touch.x - арена.x) // к)
        gy = int((touch.y - арена.y) // к)

        if 4 <= gx < 8 and 4 <= gy < 8:
            app.эффект_всплывающего_текста("Красная зона!", цвет=(1, 0.4, 0.4, 1))
            return

        if not (0 <= gx < СЕТКА and 0 <= gy < СЕТКА):
            return

        найдено = None
        for а in app.игрок["армия"]:
            if а.get("id") == выбранный[0] and а.get("кол", 0) > 0:
                найдено = а
                break

        if not найдено:
            return

        конф = _конф_воина(выбранный[0])
        if not конф:
            return

        if not состояние["запущено"]:
            состояние["запущено"] = True
            подсказка.text = "Бой начался!"
            подсказка.color = (1, 0.4, 0.4, 1)

        найдено["кол"] -= 1
        app.игрок["занято_мест_армии"] = max(0, app.игрок.get("занято_мест_армии", 0) - конф["места"])
        if найдено["кол"] <= 0:
            app.игрок["армия"].remove(найдено)
            if not any(a.get("id") == выбранный[0] for a in app.игрок["армия"]):
                выбранный[0] = None

        фото = конф.get("фото", "X.jpg")
        ю = ЮнитДеревни(
            воин_id=конф["id"],
            фото=фото,
            цвет=конф["цвет"]
        )
        ю.size = (к * 0.7, к * 0.7)
        ю.pos = (touch.x - ю.width / 2, touch.y - ю.height / 2)

        арена.add_widget(ю)
        состояние["юниты"].append({
            "виджет": ю,
            "конф": конф,
            "хп": конф["хп"],
            "хп_макс": конф["хп"],
            "цель": None,
            "кулдаун": 0.0
        })

        _обновить_кнопки()
        storage.сохранить_сейв(app.файл_сейва, app.игрок)

    арена.bind(
        on_touch_down=lambda inst, t: _тап_арены(inst, t) if inst.collide_point(*t.pos) else None
    )

    def _создать_снаряд(старт, цель, цвет, скорость):
        с = Widget(size_hint=(None, None), size=(dp(5), dp(5)))
        с.pos = (старт[0] - dp(2), старт[1] - dp(2))

        with с.canvas:
            Color(*цвет)
            Ellipse(pos=с.pos, size=с.size)

        арена.add_widget(с)
        состояние["снаряды"].append({
            "виджет": с,
            "цель": цель,
            "скорость": скорость
        })

    def _тик(dt):
        if not состояние["запущено"]:
            return True

        состояние["время"] -= dt
        таймер_лейбл.text = str(max(0, int(состояние["время"])))
        к = состояние["клетка"]

        for ю in list(состояние["юниты"]):
            if ю["хп"] <= 0:
                continue

            if ю["цель"] is None or ю["цель"]["хп"] <= 0:
                ближайшее = None
                мин_д = 9999

                for з in состояние["здания"]:
                    if з["хп"] <= 0:
                        continue

                    dx = (з["виджет"].center_x - ю["виджет"].center_x) / к
                    dy = (з["виджет"].center_y - ю["виджет"].center_y) / к
                    d = (dx * dx + dy * dy) ** 0.5

                    if d < мин_д:
                        мин_д = d
                        ближайшее = з

                ю["цель"] = ближайшее

            цель = ю["цель"]
            if not цель:
                continue

            dx = цель["виджет"].center_x - ю["виджет"].center_x
            dy = цель["виджет"].center_y - ю["виджет"].center_y
            d = (dx * dx + dy * dy) ** 0.5

            дальность_пикс = ю["конф"]["дальность"] * к + к * 0.5

            if d > дальность_пикс:
                шаг = 40 * dt
                if d > 0:
                    ю["виджет"].x += dx / d * шаг
                    ю["виджет"].y += dy / d * шаг
            else:
                ю["кулдаун"] -= dt
                if ю["кулдаун"] <= 0:
                    ю["кулдаун"] = 0.6
                    цель["хп"] -= ю["конф"]["урон"]

                    if ю["конф"]["дальность"] > 0:
                        _создать_снаряд(
                            ю["виджет"].center,
                            цель["виджет"].center,
                            (1, 0.9, 0.3, 1),
                            300
                        )

                    if цель["хп"] <= 0:
                        цель["хп"] = 0
                        if цель["виджет"].parent:
                            цель["виджет"].opacity = 0.25

        for з in состояние["здания"]:
            if з["конф"]["id"] != "cannon" or з["хп"] <= 0:
                continue

            з["кулдаун"] -= dt
            if з["кулдаун"] <= 0:
                з["кулдаун"] = 1.2
                ближайший = None
                мин_д = 9999

                for ю in состояние["юниты"]:
                    if ю["хп"] <= 0:
                        continue

                    dx = (ю["виджет"].center_x - з["виджет"].center_x) / к
                    dy = (ю["виджет"].center_y - з["виджет"].center_y) / к
                    d = (dx * dx + dy * dy) ** 0.5

                    if d < мин_д:
                        мин_д = d
                        ближайший = ю

                if ближайший and мин_д <= 6:
                    _создать_снаряд(
                        з["виджет"].center,
                        ближайший["виджет"].center,
                        (1, 0.3, 0.2, 1),
                        350
                    )
                    ближайший["хп"] -= 15 * з["данные"].get("ур", 1)

                    if ближайший["хп"] <= 0:
                        if ближайший["виджет"].parent:
                            ближайший["виджет"].opacity = 0

        for с in list(состояние["снаряды"]):
            if not с["виджет"].parent:
                состояние["снаряды"].remove(с)
                continue

            dx = с["цель"][0] - с["виджет"].center_x
            dy = с["цель"][1] - с["виджет"].center_y
            d = (dx * dx + dy * dy) ** 0.5

            if d < 12:
                арена.remove_widget(с["виджет"])
                состояние["снаряды"].remove(с)
            else:
                шаг = с["скорость"] * dt
                с["виджет"].x += dx / d * шаг
                с["виджет"].y += dy / d * шаг

        for ю in list(состояние["юниты"]):
            if ю["хп"] <= 0:
                if ю["виджет"].parent:
                    арена.remove_widget(ю["виджет"])
                состояние["юниты"].remove(ю)

        всего = состояние["макс_зданий"]
        разрушено = sum(1 for з in состояние["здания"] if з["хп"] <= 0)
        процент = (разрушено / всего) if всего else 0

        зв = 0
        if процент >= 0.5:
            зв += 1
        if процент >= 0.8:
            зв += 1
        if any(з["хп"] <= 0 and з["конф"]["id"] == "townhall" for з in состояние["здания"]):
            зв += 1

        if зв != состояние["звёзды"]:
            состояние["звёзды"] = зв
            звёзды_лейбл.text = "★" * зв + "☆" * (3 - зв)

        if состояние["время"] <= 0 or разрушено == всего or not состояние["юниты"]:
            _конец_рейда(app, окно, состояние["звёзды"], база)
            return False

        return True

    арена.bind(pos=_пересчитать, size=_пересчитать)
    арена_контейнер.bind(
        pos=lambda *a: _пересчитать(),
        size=lambda *a: _пересчитать()
    )

    Clock.schedule_once(lambda dt: _пересчитать(), 0.1)
    Clock.schedule_interval(_тик, 1.0 / 30.0)

    окно.add_widget(корень)
    окно.open()


def _конец_рейда(app, окно, звёзды, база):
    окно.dismiss()

    # --- Награда кочкоинами ---
    if база.get("это_бот"):
        награда_монет = 1
    else:
        награда_монет = int(200 * звёзды + база.get("кубки", 0) * 0.5)

    # --- Кочкубки ---
    if звёзды == 0:
        потеря = min(app.игрок.get("кочкубки", 0), 10 + база.get("кубки", 0) // 10)
        app.игрок["кочкубки"] = app.игрок.get("кочкубки", 0) - потеря
        награда_кубков = -потеря
    else:
        if база.get("это_бот"):
            награда_кубков = 1
        else:
            награда_кубков = int(звёзды * 15 + база.get("кубки", 0) * 0.1)
        app.игрок["кочкубки"] = app.игрок.get("кочкубки", 0) + награда_кубков

    # --- Начисление ---
    app.игрок["монеты"] += награда_монет
    app.игрок["стата"]["рейдов_выиграно"] = app.игрок["стата"].get("рейдов_выиграно", 0) + (1 if звёзды > 0 else 0)
    app.игрок["стата"]["всего_заработано"] += награда_монет

    storage.сохранить_сейв(app.файл_сейва, app.игрок)
    app.обновить_экран()

    # --- Окно результата ---
    тема = app.текущая_тема()
    рез = ModalView(size_hint=(0.8, 0.45), background_color=tuple(тема["фон"]))
    м = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

    заголовок = "ПОБЕДА!" if звёзды > 0 else "ПОРАЖЕНИЕ"
    цвет_заг = (1, 0.85, 0.3, 1) if звёзды > 0 else (1, 0.4, 0.4, 1)

    м.add_widget(Label(text=заголовок, font_size="16sp", bold=True, color=цвет_заг))

    текст_кубков = f"+{награда_кубков}" if награда_кубков >= 0 else f"{награда_кубков}"
    пометка = "\n(Награда за бота)" if база.get("это_бот") else ""

    м.add_widget(Label(
        text=(
            f"Звёзды: {'★' * звёзды + '☆' * (3 - звёзды)}\n"
            f"Кочкоины: +{награда_монет}\n"
            f"Кочкубки: {текст_кубков}\n"
            f"Всего Кочкубков: {app.игрок.get('кочкубки', 0)}{пометка}"
        ),
        font_size="12sp",
        halign="center",
        color=(0.9, 0.95, 1, 1)
    ))

    м.add_widget(ИгроваяКнопка(
        text="ОК",
        size_hint_y=None,
        height=dp(36),
        цвет_фона=(0.3, 0.7, 0.4, 1),
        color=(1, 1, 1, 1),
        on_release=рез.dismiss
    ))

    рез.add_widget(м)
    рез.open()