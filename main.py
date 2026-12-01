import os, json, ssl, uuid, random, traceback, urllib.request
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
TABRICA_URL = "https://api.tabrica.ru/public/v2/databases/1/tables/1/records"
TABRICA_TOKEN = "tab_2k95iW_6EgfzJ83C0ie4vCyhlnxThqOVBapzjfJBzTna5lntnR9h5BM_5iaGgHPR"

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
        self.текст_монет = Label(text="", font_size="25sp", bold=True, color=(0.98, 0.89, 0.69, 1))
        self.текст_статов = Label(text="", font_size="15sp", color=(0.8, 0.84, 0.96, 1))
        self.кн_уровень = Button(text="", size_hint=(0.68, 0.7), pos_hint={"center_x": 0.5}, background_normal="", background_color=(0.19, 0.2, 0.27, 1), color=(0.65, 0.89, 0.63, 1), bold=True, on_release=self.открыть_уровень)
        верх.add_widget(self.текст_монет)
        верх.add_widget(self.текст_статов)
        верх.add_widget(self.кн_уровень)
        корень.add_widget(верх)

        self.кнопка_клик = КликабельнаяКартинка(size_hint=(0.65, 0.4), pos_hint={"center_x": 0.5, "center_y": 0.47}, allow_stretch=True, on_press=self.клик)
        self.поставить_скин(self.игрок["скин"])
        корень.add_widget(self.кнопка_клик)
        низ_кнопки = BoxLayout(size_hint=(0.88, 0.095), pos_hint={"center_x": 0.5, "y": 0.04}, spacing=12)
        низ_кнопки.add_widget(Button(text="МАГАЗИН", font_size="18sp", bold=True, background_normal="", background_color=(0.8, 0.65, 0.97, 1), color=(0.07, 0.07, 0.11, 1), on_release=self.открыть_магазин))
        низ_кнопки.add_widget(Button(text="ПОДЗЕМЕЛЬЕ", font_size="18sp", bold=True, background_normal="", background_color=(0.95, 0.55, 0.66, 1), color=(0.07, 0.07, 0.11, 1), on_release=self.открыть_подземелье))
        корень.add_widget(низ_кнопки)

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

    def статы_снаряжения(self):
        статы = {"урон": 0, "авто_урон": 0, "время": 0, "крит_шанс": 0.05, "крит_множ": 2.0, "награда_бонус": 0.0}
        надето = self.игрок.get("надето", {})
        for слот in ("оружие", "броня", "артефакт"):
            ид = надето.get(слот)
            вещь = settings.СНАРЯЖЕНИЕ.get(ид)
            if вещь:
                for к in статы:
                    статы[к] += вещь.get(к, 0)
        return статы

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
        ст = self.статы_снаряжения()
        прибыль = self.игрок["клик"] + б_клик
        if random.random() < ст["крит_шанс"]:
            прибыль = int(прибыль * ст["крит_множ"])
        self.игрок["монеты"] += прибыль
        self.игрок["опыт"] += 1
        if self.игрок["опыт"] >= self.игрок["нужно_опыта"]:
            self.игрок["уровень"] += 1
            self.игрок["опыт"] = 0
            self.игрок["нужно_опыта"] = int(self.игрок["нужно_опыта"] * 1.5)
            self.игрок["клик"] += 1
        self.обновить_экран()

    def обновить_экран(self):
        б_клик, б_авто = self.бонус_скина()
        ст = self.статы_снаряжения()
        урон_клик = self.игрок["клик"] + б_клик + ст["урон"]
        self.текст_монет.text = f"Кочкоины: {self.игрок['монеты']}"
        self.текст_статов.text = f"Клик: +{self.игрок['клик'] + б_клик} | Авто: +{self.игрок['авто'] + б_авто}/с | Данж: {урон_клик}"
        self.кн_уровень.text = f"Ур.{self.игрок['уровень']} ({self.игрок['опыт']}/{self.игрок['нужно_опыта']}) | Этаж: {self.игрок['этаж']}"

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
        if not TABRICA_TOKEN:
            return [мой], "Токен Tabrica не вписан"
        headers = {"Authorization": f"Bearer {TABRICA_TOKEN}", "Content-Type": "application/json"}
        ctx = ssl._create_unverified_context()
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{TABRICA_URL}?limit=100&response_format=names", headers=headers, method="GET"), timeout=6, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rows = data.get("data", {}).get("records", []) if isinstance(data, dict) else []
            мой_номер = None
            игроки = []
            for r in rows:
                dev = str(r.get("device_id", ""))
                if dev == str(self.игрок["id"]):
                    мой_номер = r.get("number")
                    игроки.append(мой)
                elif r.get("nickname"):
                    игроки.append({"nickname": str(r.get("nickname")), "coins": int(r.get("coins") or 0), "level": int(r.get("level") or 1)})

            запись = json.dumps({"data": {"device_id": str(self.игрок["id"]), "nickname": мой["nickname"][:16], "coins": мой["coins"], "level": мой["level"]}}).encode("utf-8")
            if мой_номер is not None:
                urllib.request.urlopen(urllib.request.Request(f"{TABRICA_URL}/{мой_номер}", data=запись, headers=headers, method="PATCH"), timeout=6, context=ctx).close()
            else:
                urllib.request.urlopen(urllib.request.Request(TABRICA_URL, data=запись, headers=headers, method="POST"), timeout=6, context=ctx).close()
                игроки.append(мой)

            игроки.sort(key=lambda x: x["coins"], reverse=True)
            return (игроки[:10] if игроки else [мой]), "Топ-10 игроков онлайн"
        except Exception as e:
            детали = e.read().decode("utf-8", errors="ignore")[:80] if hasattr(e, "read") else str(e)[:40]
            return [мой], f"Офлайн: {детали}"
        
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
        окно_маг = ModalView(size_hint=(0.94, 0.88), background_color=(0.12, 0.12, 0.18, 1))
        макет = BoxLayout(orientation="vertical", padding=12, spacing=8)
        счет = Label(text=f"Баланс: {self.игрок['монеты']} кочкоинов", font_size="19sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.89, 0.69, 1))
        вкладки = BoxLayout(size_hint=(1, 0.09), spacing=6)
        скролл = ScrollView(size_hint=(1, 0.71), do_scroll_x=False)
        список = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8)
        список.bind(minimum_height=список.setter("height"))
        скролл.add_widget(список)
        def показать_улучшения(btn=None):
            список.clear_widgets()
            скролл.scroll_y = 1
            for т in settings.УЛУЧШЕНИЯ:
                цена = self.игрок["цены"].get(т["id"], т["цена"])
                бонус = f"+{т['бонус']} клик" if т["тип"] == "клик" else f"+{т['бонус']}/сек"
                кн = Button(text=f"{т['имя']} ({бонус}) — {цена}", font_size="15sp", bold=True, size_hint_y=None, height=dp(60), background_normal="", background_color=т["цвет"], color=(0.07, 0.07, 0.11, 1))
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
                    текст, цвет = f"{имя}{суф} — {инфо['цена']}", (0.98, 0.89, 0.69, 1)
                кн = Button(text=текст, font_size="14sp", bold=True, size_hint_y=None, height=dp(60), background_normal="", background_color=цвет, color=(0.07, 0.07, 0.11, 1))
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
        def показать_шмот(btn=None):
            список.clear_widgets()
            скролл.scroll_y = 1
            for ид, в in settings.СНАРЯЖЕНИЕ.items():
                есть = ид in self.игрок["инвентарь"]
                надето = self.игрок["надето"].get(в["слот"]) == ид
                if not есть and в.get("цена", 0) <= 0:
                    continue
                инфо_ст = f"+{в['урон']} ур"
                if в["авто_урон"] > 0:
                    инфо_ст += f" +{в['авто_урон']}/с"
                if в["время"] > 0:
                    инфо_ст += f" +{в['время']}с"
                if в["крит_шанс"] > 0:
                    инфо_ст += f" +{int(в['крит_шанс']*100)}%крит"
                if надето:
                    текст, цвет = f"[{в['слот'].upper()}] {в['имя']} ({инфо_ст}) [НАДЕТО]", (0.65, 0.89, 0.63, 1)
                elif есть:
                    текст, цвет = f"[{в['слот'].upper()}] {в['имя']} ({инфо_ст}) [НАДЕТЬ]", (0.58, 0.89, 0.84, 1)
                else:
                    текст, цвет = f"[{в['слот'].upper()}] {в['имя']} ({инфо_ст}) — {в['цена']}", (0.98, 0.89, 0.69, 1)
                кн = Button(text=текст, font_size="13sp", bold=True, size_hint_y=None, height=dp(62), background_normal="", background_color=цвет, color=(0.07, 0.07, 0.11, 1))
                def нажать_шмот(inst, item_id=ид, item=в):
                    if item_id in self.игрок["инвентарь"]:
                        if self.игрок["надето"].get(item["слот"]) == item_id:
                            self.игрок["надето"][item["слот"]] = None
                        else:
                            self.игрок["надето"][item["слот"]] = item_id
                    elif item.get("цена", 0) > 0 and self.игрок["монеты"] >= item["цена"]:
                        self.игрок["монеты"] -= item["цена"]
                        self.игрок["инвентарь"].append(item_id)
                        self.игрок["надето"][item["слот"]] = item_id
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    счет.text = f"Баланс: {self.игрок['монеты']} кочкоинов"
                    показать_шмот()
                кн.bind(on_release=нажать_шмот)
                список.add_widget(кн)

        вкладки.add_widget(Button(text="УЛУЧШЕНИЯ", font_size="14sp", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_улучшения))
        вкладки.add_widget(Button(text="СКИНЫ", font_size="14sp", bold=True, background_normal="", background_color=(0.98, 0.70, 0.53, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_скины))
        вкладки.add_widget(Button(text="ШМОТ", font_size="14sp", bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_шмот))
        показать_улучшения()
        макет.add_widget(счет)
        макет.add_widget(вкладки)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", size_hint=(1, 0.1), bold=True, background_normal="", background_color=(0.95, 0.55, 0.66, 1), color=(0.07, 0.07, 0.11, 1), on_release=окно_маг.dismiss))
        окно_маг.add_widget(макет)
        окно_маг.open()
    def открыть_подземелье(self, instance):
        if not settings.БОССЫ:
            return
        окно_выбор = ModalView(size_hint=(0.94, 0.86), background_color=(0.11, 0.09, 0.15, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="ВЫБЕРИ ЭТАЖ ПОДЗЕМЕЛЬЯ", font_size="20sp", bold=True, size_hint=(1, 0.09), color=(0.95, 0.55, 0.66, 1)))
        скролл = ScrollView(size_hint=(1, 0.78), do_scroll_x=False)
        список = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8)
        список.bind(minimum_height=список.setter("height"))
        скролл.add_widget(список)

        макс_этаж = self.игрок.get("этаж", 1)
        for босс in settings.БОССЫ:
            эт = босс["этаж"]
            открыт = эт <= макс_этаж
            лут_имена = [settings.СНАРЯЖЕНИЕ[x]["имя"] for x in босс.get("лут", []) if x in settings.СНАРЯЖЕНИЕ]
            лут_т = ", ".join(лут_имена) if лут_имена else "монеты"
            if открыт:
                текст = f"Этаж {эт}: {босс['имя']} ({босс['hp']} HP)\nНаграда: {босс['награда']} | Лут: {лут_т}"
                цвет = (0.19, 0.2, 0.28, 1)
                цвет_т = (0.98, 0.89, 0.69, 1)
            else:
                текст = f"Этаж {эт}: {босс['имя']} [ЗАКРЫТО — пройди Этаж {эт - 1}]"
                цвет = (0.14, 0.14, 0.18, 1)
                цвет_т = (0.55, 0.57, 0.65, 1)
            кн = Button(text=текст, font_size="13sp", bold=True, halign="center", size_hint_y=None, height=dp(68), background_normal="", background_color=цвет, color=цвет_т)
            if открыт:
                def выбрать(inst, б=босс):
                    окно_выбор.dismiss()
                    self.запустить_бой(б)
                кн.bind(on_release=выбрать)
            список.add_widget(кн)

        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", size_hint=(1, 0.11), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно_выбор.dismiss))
        окно_выбор.add_widget(макет)
        окно_выбор.open()

    def запустить_бой(self, босс):
        ст = self.статы_снаряжения()
        б_клик, б_авто = self.бонус_скина()
        урон_клик = max(1, int((self.игрок["клик"] + б_клик) * 0.2)) + ст["урон"]
        урон_авто = self.игрок["авто"] + б_авто + ст["авто_урон"]
        сост = {"hp": босс["hp"], "max_hp": босс["hp"], "время": босс["время"] + ст["время"], "конец": False}

        окно_данж = ModalView(size_hint=(0.94, 0.88), background_color=(0.11, 0.09, 0.15, 1), auto_dismiss=False)
        макет = BoxLayout(orientation="vertical", padding=15, spacing=8)
        заг = Label(text=f"ЭТАЖ {босс['этаж']}: {босс['имя']}", font_size="18sp", bold=True, size_hint=(1, 0.09), color=(0.95, 0.55, 0.66, 1))
        инфо = Label(text=f"HP: {сост['hp']} / {сост['max_hp']}  |  Время: {сост['время']}с", font_size="16sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.89, 0.69, 1))
        лог = Label(text="Тапай по боссу, чтобы атаковать!", font_size="14sp", size_hint=(1, 0.12), color=(0.65, 0.89, 0.63, 1))
        кн_босс = КликабельнаяКартинка(source=self.путь_к_файлу(босс.get("фото", "egor.jpg")), size_hint=(0.75, 0.52), pos_hint={"center_x": 0.5}, allow_stretch=True)
        def завершить(победа):
            if сост["конец"]:
                return
            сост["конец"] = True
            Clock.unschedule(тик_боя)
            if победа:
                награда = int(босс["награда"] * (1.0 + ст["награда_бонус"]))
                self.игрок["монеты"] += награда
                if босс["этаж"] == self.игрок.get("этаж", 1):
                    self.игрок["этаж"] = босс["этаж"] + 1
                выпало = random.choice(босс.get("лут", ["w1"]))
                вещь = settings.СНАРЯЖЕНИЕ.get(выпало, {})
                if выпало not in self.игрок["инвентарь"]:
                    self.игрок["инвентарь"].append(выпало)
                    лут_т = f"ВЫПАЛ ШМОТ: {вещь.get('имя', выпало)} ({вещь.get('редкость', '')})!"
                else:
                    компенсация = int(награда * 0.4)
                    self.игрок["монеты"] += компенсация
                    лут_т = f"Дубликат {вещь.get('имя', '')} -> +{компенсация} монет!"
                лог.text = f"ПОБЕДА! +{награда} монет!\n{лут_т}"
                лог.color = (0.98, 0.89, 0.69, 1)
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
            else:
                лог.text = "ВРЕМЯ ВЫШЛО! Босс сбежал. Прокачайся!"
                лог.color = (0.95, 0.55, 0.66, 1)

        def удар(dmg, крит=False):
            if сост["конец"]:
                return
            сост["hp"] = max(0, сост["hp"] - dmg)
            инфо.text = f"HP: {сост['hp']} / {сост['max_hp']}  |  Время: {сост['время']}с"
            if крит:
                лог.text = f"КРИТИЧЕСКИЙ УДАР! -{dmg} HP!"
            if сост["hp"] <= 0:
                завершить(True)

        def тап_босса(inst):
            крит = random.random() < ст["крит_шанс"]
            dmg = int(урон_клик * (ст["крит_множ"] if крит else 1.0))
            удар(dmg, крит)

        def тик_боя(dt):
            if сост["конец"]:
                return
            сост["время"] -= 1
            if урон_авто > 0:
                удар(урон_авто, False)
            else:
                инфо.text = f"HP: {сост['hp']} / {сост['max_hp']}  |  Время: {сост['время']}с"
            if сост["время"] <= 0 and not сост["конец"]:
                завершить(False)

        кн_босс.bind(on_press=тап_босса)
        Clock.schedule_interval(тик_боя, 1.0)
        def сбежать(inst):
            сост["конец"] = True
            Clock.unschedule(тик_боя)
            окно_данж.dismiss()

        макет.add_widget(заг)
        макет.add_widget(инфо)
        макет.add_widget(кн_босс)
        макет.add_widget(лог)
        макет.add_widget(Button(text="ВЫЙТИ ИЗ БОЯ", size_hint=(1, 0.11), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=сбежать))
        окно_данж.add_widget(макет)
        окно_данж.open()
    def открыть_уровень(self, instance):
        окно_ур = ModalView(size_hint=(0.85, 0.6), background_color=(0.12, 0.12, 0.18, 1))
        макет = BoxLayout(orientation="vertical", padding=20, spacing=10)
        ранг = "Новичок Кочтапатель"
        for мин_ур, название in sorted(settings.ЗВАНИЯ.items(), key=lambda x: int(x[0])):
            if self.игрок["уровень"] >= int(мин_ур):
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
