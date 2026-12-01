import os
from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.behaviors import ButtonBehavior
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
import settings
import storage

Window.clearcolor = (0.09, 0.09, 0.14, 1)


class КликабельнаяКартинка(ButtonBehavior, Image):
    pass


class VovaClickerApp(App):
    def build(self):
        self.папка_кода = os.path.dirname(os.path.abspath(__file__))
        self.файл_сейва = os.path.join(self.user_data_dir, "vova_save.json")
        storage.обновить_из_сети(self.user_data_dir)
        self.игрок = storage.загрузить_сейв(self.файл_сейва)

        корень = FloatLayout()
        верх = BoxLayout(orientation="vertical", size_hint=(1, 0.25), pos_hint={"top": 0.97}, spacing=5)
        self.текст_монет = Label(text=f"Кочкоины: {self.игрок['монеты']}", font_size="26sp", bold=True, color=(0.98, 0.89, 0.69, 1))
        self.текст_статов = Label(text=f"Клик: +{self.игрок['клик']}  |  Авто: +{self.игрок['авто']}/сек", font_size="16sp", color=(0.8, 0.84, 0.96, 1))
        self.кн_уровень = Button(
            text=f"Уровень: {self.игрок['уровень']} ({self.игрок['опыт']}/{self.игрок['нужно_опыта']})",
            size_hint=(0.65, 0.7), pos_hint={"center_x": 0.5}, background_normal="",
            background_color=(0.19, 0.2, 0.27, 1), color=(0.65, 0.89, 0.63, 1), bold=True, on_release=self.открыть_уровень
        )
        верх.add_widget(self.текст_монет)
        верх.add_widget(self.текст_статов)
        верх.add_widget(self.кн_уровень)
        корень.add_widget(верх)

        self.кнопка_клик = КликабельнаяКартинка(size_hint=(0.65, 0.4), pos_hint={"center_x": 0.5, "center_y": 0.48}, allow_stretch=True, on_press=self.клик)
        self.поставить_скин(self.игрок["скин"])
        корень.add_widget(self.кнопка_клик)

        кн_маг = Button(
            text="МАГАЗИН", font_size="20sp", bold=True, size_hint=(0.7, 0.1), pos_hint={"center_x": 0.5, "y": 0.05},
            background_normal="", background_color=(0.8, 0.65, 0.97, 1), color=(0.07, 0.07, 0.11, 1), on_release=self.открыть_магазин
        )
        корень.add_widget(кн_маг)
        self.тик = 0
        Clock.schedule_interval(self.таймер, 1.0)
        путь_музыки = settings.МУЗЫКА if os.path.exists(settings.МУЗЫКА) else os.path.join(self.папка_кода, "fonpesnya.mp3")

        if os.path.exists(путь_музыки):
            self.музыка = SoundLoader.load(путь_музыки)
            if self.музыка:
                self.музыка.loop = True
                self.музыка.volume = 0.5
                self.музыка.play()
            else:
                try:
                    import pygame
                    pygame.mixer.init()
                    pygame.mixer.music.load(путь_музыки)
                    pygame.mixer.music.set_volume(0.5)
                    pygame.mixer.music.play(-1)
                except Exception as e:
                    print("Ошибка музыки:", e)
        else:
            print("Файл не найден по пути:", путь_музыки)

        return корень

    def путь_к_файлу(self, имя):
        if os.path.exists(имя):
            return имя
        путь = os.path.join(self.папка_кода, имя)
        return путь if os.path.exists(путь) else os.path.join(self.папка_кода, "vova.jpg")

    def поставить_скин(self, имя):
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
        self.игрок["монеты"] += self.игрок["клик"]
        self.игрок["опыт"] += 1
        if self.игрок["опыт"] >= self.игрок["нужно_опыта"]:
            self.игрок["уровень"] += 1
            self.игрок["опыт"] = 0
            self.игрок["нужно_опыта"] = int(self.игрок["нужно_опыта"] * 1.5)
            self.игрок["клик"] += 1
        self.обновить_экран()

    def обновить_экран(self):
        self.текст_монет.text = f"Кочкоины: {self.игрок['монеты']}"
        self.текст_статов.text = f"Клик: +{self.игрок['клик']}  |  Авто: +{self.игрок['авто']}/сек"
        self.кн_уровень.text = f"Уровень: {self.игрок['уровень']} ({self.игрок['опыт']}/{self.игрок['нужно_опыта']})"

    def таймер(self, dt):
        if self.игрок["авто"] > 0:
            self.игрок["монеты"] += self.игрок["авто"]
            self.обновить_экран()
        self.тик += 1
        if self.тик >= 5:
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
            self.тик = 0

    def открыть_магазин(self, instance):
        окно_маг = ModalView(size_hint=(0.92, 0.85), background_color=(0.12, 0.12, 0.18, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        счет = Label(text=f"Баланс: {self.игрок['монеты']} кочкоинов", font_size="20sp", bold=True, size_hint=(1, 0.1), color=(0.98, 0.89, 0.69, 1))
        вкладки = BoxLayout(size_hint=(1, 0.1), spacing=10)
        список = BoxLayout(orientation="vertical", size_hint=(1, 0.65), spacing=8)

        def показать_улучшения(btn=None):
            список.clear_widgets()
            for т in settings.УЛУЧШЕНИЯ:
                цена = self.игрок["цены"].get(т["id"], т["цена"])
                бонус = f"+{т['бонус']} клик" if т["тип"] == "клик" else f"+{т['бонус']}/сек"
                кн = Button(text=f"{т['имя']} ({бонус}) — Цена: {цена}", font_size="16sp", bold=True, background_normal="", background_color=т["цвет"], color=(0.07, 0.07, 0.11, 1))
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
            for имя, инфо in settings.СКИНЫ.items():
                if self.игрок["скин"] == имя:
                    текст, цвет = f"{имя} [ВЫБРАНО]", (0.65, 0.89, 0.63, 1)
                elif имя in self.игрок["купленные_скины"]:
                    текст, цвет = f"{имя} [НАДЕТЬ]", (0.58, 0.89, 0.84, 1)
                else:
                    текст, цвет = f"Купить: {имя} — Цена: {инфо['цена']}", (0.98, 0.89, 0.69, 1)
                кн = Button(text=текст, font_size="16sp", bold=True, background_normal="", background_color=цвет, color=(0.07, 0.07, 0.11, 1))
                def нажать_скин(inst, с=имя, ц=инфо["цена"]):
                    if с in self.игрок["купленные_скины"]:
                        self.поставить_скин(с)
                    elif self.игрок["монеты"] >= ц:
                        self.игрок["монеты"] -= ц
                        self.игрок["купленные_скины"].append(с)
                        self.поставить_скин(с)
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    счет.text = f"Баланс: {self.игрок['монеты']} кочкоинов"
                    показать_скины()
                кн.bind(on_release=нажать_скин)
                список.add_widget(кн)

        вкладки.add_widget(Button(text="УЛУЧШЕНИЯ", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_улучшения))
        вкладки.add_widget(Button(text="СКИНЫ", bold=True, background_normal="", background_color=(0.98, 0.70, 0.53, 1), color=(0.07, 0.07, 0.11, 1), on_release=показать_скины))
        показать_улучшения()
        макет.add_widget(счет)
        макет.add_widget(вкладки)
        макет.add_widget(список)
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

def добавить_кнопку_звука(dt):
    app = App.get_running_app()
    if not app or not app.root:
        return
    app.звук_вкл = True
    кн = Button(
        text="Звук: ВКЛ", font_size="14sp", bold=True, size_hint=(0.22, 0.040),
        pos_hint={"right": 0.96, "top": 0.985}, background_normal="",
        background_color=(0.19, 0.2, 0.27, 1), color=(0.8, 0.84, 0.96, 1)
    )
    def переключить(inst):
        app.звук_вкл = not app.звук_вкл
        гр = 0.5 if app.звук_вкл else 0.0
        кн.text = "Звук: ВКЛ" if app.звук_вкл else "Звук: ВЫКЛ"
        if getattr(app, "музыка", None):
            app.музыка.volume = гр
        else:
            import pygame
            if pygame.mixer.get_init():
                pygame.mixer.music.set_volume(гр)
    кн.bind(on_release=переключить)
    app.root.add_widget(кн)

Clock.schedule_once(добавить_кнопку_звука, 0.1)
def тест_гитхаба(dt):
    import json, ssl, urllib.request
    app = App.get_running_app()
    if not app or not app.root:
        return
    база = "https://" + "cdn.jsdelivr.net/gh/" + "mailru30304-boop/" + "Clicker@main/"
    кн = Button(
        text="Проверка...", font_size="12sp", size_hint=(0.55, 0.055),
        pos_hint={"x": 0.04, "top": 0.985}, background_normal="",
        background_color=(0.19, 0.2, 0.27, 1), color=(0.98, 0.89, 0.69, 1)
    )
    app.root.add_widget(кн)
    try:
        ctx = ssl._create_unverified_context()
        req = urllib.request.Request(база + "config.json?v=" + str(id(кн)), headers={"User-Agent": "Mozilla/5.0"})

        with urllib.request.urlopen(req, timeout=5, context=ctx) as r:
            данные = json.loads(r.read().decode("utf-8"))
            скины = list(данные.get("скины", {}).keys())
            кн.text = "GitHub ОК: " + (", ".join(скины) if скины else "пусто")
            кн.color = (0.65, 0.89, 0.63, 1)
    except Exception as e:
        кн.text = "Ошибка: " + str(e)[:28]
        кн.color = (0.95, 0.55, 0.66, 1)

Clock.schedule_once(тест_гитхаба, 0.2)

if __name__ == "__main__":
    VovaClickerApp().run()
