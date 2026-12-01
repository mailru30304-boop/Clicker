import os, json, ssl, uuid, traceback, urllib.request
from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.behaviors import ButtonBehavior
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.metrics import dp
import settings, storage

Window.clearcolor = (0.09, 0.09, 0.14, 1)
SUPABASE_URL = "https://wikysgymjgenyshcwwmc.supabase.co"
SUPABASE_KEY = "sb_publishable_b10K8t0n9KNVa1B9_rl0bQ_C2VOEpqP"

class КликабельнаяКартинка(ButtonBehavior, Image):
    pass

class VovaClickerApp(App):
    def build(self):
        try:
            return self.собрать_интерфейс()
        except Exception:
            box = BoxLayout(orientation="vertical", padding=20)
            box.add_widget(Label(text=traceback.format_exc(), font_size="12sp"))
            return box

    def собрать_интерфейс(self):
        self.папка_кода = os.path.dirname(os.path.abspath(__file__))
        self.файл_сейва = os.path.join(self.user_data_dir, "vova_save.json")
        try:
            storage.обновить_из_сети(self.user_data_dir)
        except Exception as e:
            print("Сеть недоступна:", e)

        self.игрок = storage.загрузить_сейв(self.файл_сейва)
        self.игрок.setdefault("id", str(uuid.uuid4())[:12])
        self.игрок.setdefault("ник", "Игрок")

        корень = FloatLayout()
        верх = BoxLayout(orientation="vertical", size_hint=(1, 0.25), pos_hint={"top": 0.93}, spacing=5)
        self.текст_монет = Label(text=f"Кочкоины: {self.игрок['монеты']}", font_size="26sp", bold=True, color=(0.98, 0.89, 0.69, 1))
        self.текст_статов = Label(text="", font_size="16sp", color=(0.8, 0.84, 0.96, 1))
        self.кн_уровень = Button(text="", size_hint=(0.65, 0.7), pos_hint={"center_x": 0.5}, background_normal="", background_color=(0.19, 0.2, 0.27, 1), color=(0.65, 0.89, 0.63, 1), bold=True, on_release=self.открыть_уровень)
        верх.add_widget(self.текст_монет)
        верх.add_widget(self.текст_статов)
        верх.add_widget(self.кн_уровень)
        корень.add_widget(верх)

        self.кнопка_клик = КликабельнаяКартинка(size_hint=(0.65, 0.4), pos_hint={"center_x": 0.5, "center_y": 0.46}, allow_stretch=True, on_press=self.клик)
        self.поставить_скин(self.игрок["скин"])
        корень.add_widget(self.кнопка_клик)
        кн_маг = Button(text="МАГАЗИН", font_size="20sp", bold=True, size_hint=(0.7, 0.1), pos_hint={"center_x": 0.5, "y": 0.05}, background_normal="", background_color=(0.8, 0.65, 0.97, 1), color=(0.07, 0.07, 0.11, 1), on_release=self.открыть_магазин)
        корень.add_widget(кн_маг)
        self.тик = 0
        Clock.schedule_interval(self.таймер, 1.0)

        self.музыка = None
        путь_музыки = self.путь_к_файлу("fonpesnya.mp3")
        if os.path.exists(путь_музыки):
            try:
                self.музыка = SoundLoader.load(путь_музыки)
                if self.музыка:
                    self.музыка.loop = True
                    self.музыка.volume = 0.5
                    self.музыка.play()
            except Exception as e:
                print("Ошибка музыки:", e)

        self.обновить_экран()
        return корень

    def путь_к_файлу(self, имя):
        for p in (имя, os.path.join(self.user_data_dir, имя), os.path.join(self.папка_кода, имя)):
            if os.path.exists(p):
                return p
        return os.path.join(self.папка_кода, "vova.jpg")

    def бонус_скина(self):
        инфо = settings.СКИНЫ.get(self.игрок.get("скин", "Вова"), {})
        return инфо.get("бонус_клик", 0), инфо.get("бонус_авто", 0)

    def скин_доступен(self, имя):
        инфо = settings.СКИНЫ.get(имя)
        return bool(инфо and инфо.get("включен", True) and инфо.get("enabled", True))

    def поставить_скин(self, имя):
        if not self.скин_доступен(имя):
            имя = "Вова"
        данные = settings.СКИНЫ.get(имя, settings.СКИНЫ["Вова"])
        self.фото1 = self.путь_к_файлу(данные["фото1"])
        self.фото2 = self.путь_к_файлу(данные["фото2"])
        self.игрок["скин"] = имя
        self.кнопка_клик.source = self.фото1

    def вернуть_фото(self, dt):
        self.кнопка_клик.source = self.фото1

    def клик(self, instance):
        self.кнопка_клик.source = self.фото2
        Clock.unschedule(self.вернуть_фото)
        Clock.schedule_once(self.вернуть_фото, 0.15)
        б_клик, _ = self.бонус_скина()
        self.игрок["монеты"] += self.игрок["клик"] + б_клик
        self.игрок["опыт"] += 1
        if self.игрок["опыт"] >= self.игрок["нужно_опыта"]:
            self.игрок["уровень"] += 1
            self.игрок["опыт"] = 0
            self.игрок["нужно_опыта"] = int(self.игрок["нужно_опыта"] * 1.5)
            self.игрок["клик"] += 1
        self.обновить_экран()

    def обновить_экран(self):
        б_клик, б_авто = self.бонус_скина()
        self.текст_монет.text = f"Кочкоины: {self.игрок['монеты']}"
        self.текст_статов.text = f"Клик: +{self.игрок['клик'] + б_клик}  |  Авто: +{self.игрок['авто'] + б_авто}/сек"
        self.кн_уровень.text = f"Уровень: {self.игрок['уровень']} ({self.игрок['опыт']}/{self.игрок['нужно_опыта']})"
    def таймер(self, dt):
        _, б_авто = self.бонус_скина()
        прибавка = self.игрок["авто"] + б_авто
        if прибавка > 0:
            self.игрок["монеты"] += прибавка
            self.обновить_экран()
        self.тик += 1
        if self.тик >= 5:
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
            self.тик = 0

    def синхронизировать_топ(self):
        мой = {"nickname": self.игрок.get("ник", "Игрок"), "coins": int(self.игрок["монеты"]), "level": int(self.игрок["уровень"])}
        if not SUPABASE_URL or not SUPABASE_KEY:
            return [мой], "База ещё не подключена (показан твой рекорд)"
        headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates"}
        ctx = ssl._create_unverified_context()
        try:
            payload = json.dumps({"device_id": self.игрок["id"], "nickname": мой["nickname"][:16], "coins": мой["coins"], "level": мой["level"]}).encode("utf-8")
            urllib.request.urlopen(urllib.request.Request(f"{SUPABASE_URL}/rest/v1/leaderboard?on_conflict=device_id", data=payload, headers=headers, method="POST"), timeout=5, context=ctx).close()
            with urllib.request.urlopen(urllib.request.Request(f"{SUPABASE_URL}/rest/v1/leaderboard?select=nickname,coins,level&order=coins.desc&limit=10", headers=headers, method="GET"), timeout=5, context=ctx) as resp:
                return json.loads(resp.read().decode("utf-8")), "Топ-10 игроков онлайн"
        except Exception as e:
            return [мой], f"Офлайн: {str(e)[:24]}"

    def открыть_лидерборд(self, instance):
        окно_топ = ModalView(size_hint=(0.92, 0.85), background_color=(0.12, 0.12, 0.18, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="ТАБЛИЦА ЛИДЕРОВ", font_size="22sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.89, 0.69, 1)))
        блок_ника = BoxLayout(size_hint=(1, 0.09), spacing=8)
        поле_ника = TextInput(text=self.игрок.get("ник", "Игрок"), multiline=False, font_size="16sp", hint_text="Введи ник")
        кн_ник = Button(text="ОК", size_hint=(0.28, 1), bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.11, 1))
        блок_ника.add_widget(поле_ника)
        блок_ника.add_widget(кн_ник)
        макет.add_widget(блок_ника)
        статус = Label(text="Загрузка...", font_size="13sp", size_hint=(1, 0.06), color=(0.8, 0.84, 0.96, 1))
        макет.add_widget(статус)
        скролл = ScrollView(size_hint=(1, 0.55), do_scroll_x=False)
        список = BoxLayout(orientation="vertical", size_hint_y=None, spacing=6)
        список.bind(minimum_height=список.setter("height"))
        скролл.add_widget(список)
        макет.add_widget(скролл)

        def обновить_таблицу(btn=None):
            if поле_ника.text.strip():
                self.игрок["ник"] = поле_ника.text.strip()[:16]
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
            список.clear_widgets()
            игроки, инфо = self.синхронизировать_топ()
            статус.text = инфо
            for idx, п in enumerate(игроки, start=1):
                цвет = (0.98, 0.89, 0.69, 1) if idx == 1 else ((0.54, 0.71, 0.98, 1) if idx <= 3 else (0.19, 0.2, 0.27, 1))
                цвет_т = (0.07, 0.07, 0.11, 1) if idx <= 3 else (0.9, 0.92, 0.98, 1)
                список.add_widget(Button(text=f"#{idx}  {п.get('nickname', 'Игрок')}  |  Ур.{п.get('level', 1)}  |  {п.get('coins', 0)}", font_size="15sp", bold=True, size_hint_y=None, height=dp(52), background_normal="", background_color=цвет, color=цвет_т))

        кн_ник.bind(on_release=обновить_таблицу)
        обновить_таблицу()
        низ = BoxLayout(size_hint=(1, 0.11), spacing=10)
        низ.add_widget(Button(text="ОБНОВИТЬ", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.11, 1), on_release=обновить_таблицу))
        низ.add_widget(Button(text="ЗАКРЫТЬ", bold=True, background_normal="", background_color=(0.95, 0.55, 0.66, 1), color=(0.07, 0.07, 0.11, 1), on_release=окно_топ.dismiss))
        макет.add_widget(низ)
        окно_топ.add_widget(макет)
        окно_топ.open()

    def открыть_магазин(self, instance):
        окно_маг = ModalView(size_hint=(0.92, 0.85), background_color=(0.12, 0.12, 0.18, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        счет = Label(text=f"Баланс: {self.игрок['монеты']} кочкоинов", font_size="20sp", bold=True, size_hint=(1, 0.1), color=(0.98, 0.89, 0.69, 1))
        вкладки = BoxLayout(size_hint=(1, 0.1), spacing=10)
        скролл = ScrollView(size_hint=(1, 0.65), do_scroll_x=False)
        список = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8)
        список.bind(minimum_height=список.setter("height"))
        скролл.add_widget(список)

        def показать_улучшения(btn=None):
            список.clear_widgets()
            скролл.scroll_y = 1
            for т in settings.УЛУЧШЕНИЯ:
                цена = self.игрок["цены"].get(т["id"], т["цена"])
                бонус = f"+{т['бонус']} клик" if т["тип"] == "клик" else f"+{т['бонус']}/сек"
                кн = Button(text=f"{т['имя']} ({бонус}) — Цена: {цена}", font_size="16sp", bold=True, size_hint_y=None, height=dp(65), background_normal="", background_color=т["цвет"], color=(0.07, 0.07, 0.11, 1))
                def купить(inst, товар=т):
                    ц = self.игрок["цены"].get(товар["id"], товар["цена"])
                    if self.игрок["монеты"] >= ц:
                        self.игрок["монеты"] -= ц
                        if товар["тип"] == "клик":
                            self.игрок["клик"] += товар["бонус"]
                        else:
                            self.игрок["авто"] += товар["бонус"]
                        self.игрок["цены"][товар["id"]] = int(ц * товар["рост"])
                        storage.сохранить_сейв(self.файл_сейва, self.игрок)
                        self.обновить_экран()
                        счет.text = f"Баланс: {self.игрок['монеты']} кочкоинов"
                        показать_улучшения()
                кн.bind(on_release=купить)
                список.add_widget(кн)

        def показать_скины(btn=None):
            список.clear_widgets()
            скролл.scroll_y = 1
            for имя, инфо in settings.СКИНЫ.items():
                if not self.скин_доступен(имя):
                    continue
                б_к, б_а = инфо.get("бонус_клик", 0), инфо.get("бонус_авто", 0)
                доп = [f"+{б_к} клик"] if б_к > 0 else []
                if б_а > 0:
                    доп.append(f"+{б_а}/сек")
                суф = f" ({', '.join(доп)})" if доп else ""
                if self.игрок["скин"] == имя:
                    текст, цвет = f"{имя}{суф} [ВЫБРАНО]", (0.65, 0.89, 0.63, 1)
                elif имя in self.игрок["купленные_скины"]:
                    текст, цвет = f"{имя}{суф} [НАДЕТЬ]", (0.58, 0.89, 0.84, 1)
                else:
                    текст, цвет = f"Купить: {имя}{суф} — Цена: {инфо['цена']}", (0.98, 0.89, 0.69, 1)
                кн = Button(text=текст, font_size="15sp", bold=True, size_hint_y=None, height=dp(65), background_normal="", background_color=цвет, color=(0.07, 0.07, 0.11, 1))
                def нажать_скин(inst, с=имя, ц=инфо["цена"]):
                    if с in self.игрок["купленные_скины"]:
                        self.поставить_скин(с)
                    elif self.игрок["монеты"] >= ц:
                        self.игрок["монеты"] -= ц
                        self.игрок["купленные_скины"].append(с)
                        self.поставить_скин(с)
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    счет.text = f"Баланс: {self.игрок['монеты']} кочкоинов"
                    показать_скины()
                кн.bind(on_release=нажать_скин)
                список.add_widget(кн)

        вкладки.add_widget(Button(text="УЛУЧШЕНИЯ", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_улучшения))
        вкладки.add_widget(Button(text="СКИНЫ", bold=True, background_normal="", background_color=(0.98, 0.70, 0.53, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_скины))
        показать_улучшения()
        макет.add_widget(счет)
        макет.add_widget(вкладки)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.95, 0.55, 0.66, 1), color=(0.07, 0.07, 0.11, 1), on_release=окно_маг.dismiss))
        окно_маг.add_widget(макет)
        окно_маг.open()

    def открыть_уровень(self, instance):
        окно_ур = ModalView(size_hint=(0.85, 0.6), background_color=(0.12, 0.12, 0.18, 1))
        макет = BoxLayout(orientation="vertical", padding=20, spacing=10)
        ранг = "Новичок кочтапатель"
        for мин_ур, название in settings.ЗВАНИЯ.items():
            if self.игрок["уровень"] >= мин_ур:
                ранг = название
        макет.add_widget(Label(text="СТАТУС ИГРОКА", font_size="22sp", bold=True, color=(0.65, 0.89, 0.63, 1)))
        макет.add_widget(Label(text=f"Уровень: {self.игрок['уровень']}", font_size="18sp", bold=True))
        макет.add_widget(Label(text=f"Ранг: {ранг}", font_size="16sp", color=(0.98, 0.89, 0.69, 1)))
        макет.add_widget(Label(text=f"Опыт: {self.игрок['опыт']} / {self.игрок['нужно_опыта']}", font_size="16sp"))
        макет.add_widget(Button(text="ЗАКРЫТЬ", size_hint=(1, 0.22), bold=True, background_normal="", background_color=(0.95, 0.55, 0.66, 1), color=(0.07, 0.07, 0.11, 1), on_release=окно_ур.dismiss))
        окно_ур.add_widget(макет)
        окно_ур.open()

def добавить_верхние_кнопки(dt):
    app = App.get_running_app()
    if not app or not app.root or not hasattr(app, "открыть_лидерборд"):
        return
    app.звук_вкл = True
    кн_звук = Button(text="Звук: ВКЛ", font_size="14sp", bold=True, size_hint=(0.24, 0.045), pos_hint={"right": 0.96, "top": 0.985}, background_normal="", background_color=(0.19, 0.2, 0.27, 1), color=(0.8, 0.84, 0.96, 1))
    def переключить(inst):
        app.звук_вкл = not app.звук_вкл
        кн_звук.text = "Звук: ВКЛ" if app.звук_вкл else "Звук: ВЫКЛ"
        if getattr(app, "музыка", None):
            app.музыка.volume = 0.5 if app.звук_вкл else 0.0
    кн_звук.bind(on_release=переключить)
    app.root.add_widget(кн_звук)
    app.root.add_widget(Button(text="ТОП ИГРОКОВ", font_size="14sp", bold=True, size_hint=(0.32, 0.045), pos_hint={"x": 0.04, "top": 0.985}, background_normal="", background_color=(0.98, 0.89, 0.69, 1), color=(0.07, 0.07, 0.11, 1), on_release=app.открыть_лидерборд))

Clock.schedule_once(добавить_верхние_кнопки, 0.1)

if __name__ == "__main__":
    VovaClickerApp().run()
