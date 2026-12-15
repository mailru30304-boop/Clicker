# main.py — главный файл приложения «КочКликер 2.0»
import os, sys, json, uuid, random, time, datetime, threading
import urllib.request, urllib.parse
from kivy.config import Config

Config.set("input", "mouse", "mouse,disable_multitouch")

from kivy.app import App
from kivy.utils import platform

ПАПКА_ОБНОВ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ota_update")
if os.path.exists(os.path.join(ПАПКА_ОБНОВ, "main.py")) and ПАПКА_ОБНОВ not in sys.path:
    sys.path.insert(0, ПАПКА_ОБНОВ)
    if __name__ == "__main__":
        with open(os.path.join(ПАПКА_ОБНОВ, "main.py"), "r", encoding="utf-8") as _f:
            exec(compile(_f.read(), os.path.join(ПАПКА_ОБНОВ, "main.py"), "exec"), globals())
        sys.exit(0)

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.metrics import dp
import settings, storage, village
from ui_kit import КликабельнаяКартинка, ИгроваяКнопка, ИгроваяШкала, КарточкаСКартинкой


class ПрозрачныйСлой(FloatLayout):
    """Слой для эффектов, который НЕ перехватывает касания."""
    def on_touch_down(self, touch):
        return False

    def on_touch_move(self, touch):
        return False

    def on_touch_up(self, touch):
        return False


class КочКликер(App):
    def список_настроек(self, данные):
        return list(данные.values()) if isinstance(данные, dict) else данные

    def путь_к_файлу(self, имя):
        if имя and os.path.exists(имя):
            return имя
        путь = os.path.join(self.user_data_dir, имя) if имя else ""
        if путь and os.path.exists(путь):
            return путь
        return "X.jpg"

    def текущая_тема(self):
        код = self.игрок.get("тема_меню", "classic")
        return settings.ТЕМЫ_МЕНЮ.get(код, settings.ТЕМЫ_МЕНЮ["classic"])

    def применить_тему(self):
        тема = self.текущая_тема()
        Window.clearcolor = tuple(тема["фон"])
        if hasattr(self, "инфо_уровня"):
            self.инфо_уровня.цвет_фона = list(тема["панель"])
            self.инфо_уровня.color = tuple(тема["акцент"])
            self.инфо_уровня.обновить_канвас()
        if hasattr(self, "кн_магазин"):
            self.кн_магазин.цвет_фона = list(тема["кнопка_глав"])
            self.кн_магазин.обновить_канвас()

    def вибрировать(self, сек=0.03):
        if not self.игрок.get("вибро", True) or platform != "android":
            return
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            vibrator = PythonActivity.mActivity.getSystemService(Context.VIBRATOR_SERVICE)
            if vibrator:
                vibrator.vibrate(int(сек * 1000))
        except Exception:
            pass

    def эффект_всплывающего_текста(self, текст, pos=None, цвет=(0.98, 0.89, 0.69, 1), крупный=False):
        if not hasattr(self, "слой_эффектов"):
            return
        x = (pos[0] - 80) if pos else (Window.width * 0.5 - 80 + random.randint(-40, 40))
        y = (pos[1] - 20) if pos else (Window.height * 0.45)
        lbl = Label(text=текст, font_size="20sp" if крупный else "15sp", bold=True,
                    color=цвет, size_hint=(None, None), size=(160, 40), pos=(x, y))
        self.слой_эффектов.add_widget(lbl)
        anim = Animation(y=y + 95, opacity=0, duration=0.65, t="out_quad")
        anim.bind(on_complete=lambda a, w: self.слой_эффектов.remove_widget(w) if w.parent else None)
        anim.start(lbl)

    def обновить_комбо(self):
        сейчас = time.monotonic()
        if сейчас - getattr(self, "посл_тап_комбо", 0.0) > 1.8:
            self.комбо_очки = 0
        self.посл_тап_комбо = сейчас
        self.комбо_очки = min(100, getattr(self, "комбо_очки", 0) + 0.3)
        if self.комбо_очки >= 100 and сейчас > getattr(self, "ярость_до", 0.0):
            self.ярость_до = сейчас + 15.0
            self.комбо_очки = 0
            self.вибрировать(0.08)
            self.эффект_всплывающего_текста("ЯРОСТЬ КАЧКА x3!", цвет=(1, 0.35, 0.45, 1), крупный=True)

    def множитель_комбо(self):
        сейчас = time.monotonic()
        if сейчас < getattr(self, "ярость_до", 0.0):
            ост = (self.ярость_до - сейчас) / 15.0
            return 2.0, ост, f"ЯРОСТЬ x3 ({int(self.ярость_до - сейчас)}с)"
        if сейчас - getattr(self, "посл_тап_комбо", 0.0) > 1.8:
            self.комбо_очки = 0
        к = getattr(self, "комбо_очки", 0)
        множ = round(1.0 + (к / 100.0) * 0.3, 2)
        return множ, (к / 100.0), f"Комбо x{множ} ({к}%)"

    def проверка_античит(self):
        if getattr(self, "проверка_открыта", False):
            return False

        сейчас = time.monotonic()

        # Если пауза больше 4 секунд — серия сбрасывается
        if сейчас - getattr(self, "последний_клик_время", 0.0) > 4.0:
            self.старт_серии_кликов = сейчас
            self.предупреждение_показано = False
        self.последний_клик_время = сейчас

        # Если игрок кликает 30 секунд без паузы — показываем проверку
        if getattr(self, "старт_серии_кликов", 0.0) and (сейчас - self.старт_серии_кликов) >= 30.0:
            if not getattr(self, "предупреждение_показано", False):
                self.предупреждение_показано = True
                self.показать_проверку_на_бота()
            return False

        return True
    def показать_проверку_на_бота(self):
        if getattr(self, "проверка_открыта", False):
            return
        self.проверка_открыта = True

        # Простая капча: показываем пример, игрок должен ввести ответ
        a = random.randint(2, 9)
        b = random.randint(2, 9)
        правильный = a + b

        окно = ModalView(size_hint=(0.8, 0.45), background_color=(0.1, 0.1, 0.15, 1), auto_dismiss=False)
        м = BoxLayout(orientation="vertical", padding=15, spacing=10)

        м.add_widget(Label(text="ТЫ БОТ?", font_size="18sp", bold=True, color=(1, 0.5, 0.5, 1)))
        м.add_widget(Label(text=f"Реши пример: {a} + {b} = ?", font_size="14sp", halign="center"))

        поле = TextInput(multiline=False, font_size="14sp", size_hint_y=None, height=40)
        м.add_widget(поле)

        def проверить(inst):
            try:
                ответ = int(поле.text.strip())
            except Exception:
                ответ = -1

            if ответ == правильный:
                self.проверка_открыта = False
                self.старт_серии_кликов = time.monotonic()
                self.предупреждение_показано = False
                окно.dismiss()
                self.эффект_всплывающего_текста("Проверка пройдена!", цвет=(0.4, 1, 0.4, 1))
            else:
                self.эффект_всплывающего_текста("Неверно!", цвет=(1, 0.4, 0.4, 1))

        м.add_widget(ИгроваяКнопка(text="ПРОВЕРИТЬ", size_hint_y=None, height=40, цвет_фона=(0.3, 0.7, 0.4, 1), color=(1, 1, 1, 1), on_release=проверить))
        окно.add_widget(м)
        окно.open()

    def показать_ночной_пранк(self):
        if getattr(self, "пранк_открыт", False):
            return
        self.пранк_открыт = True
        if "МАМКИН АВТОКЛИКЕР" not in self.игрок.get("титулы", []):
            self.игрок.setdefault("титулы", []).append("МАМКИН АВТОКЛИКЕР")
        self.игрок["активный_титул"] = "МАМКИН АВТОКЛИКЕР"
        storage.сохранить_сейв(self.файл_сейва, self.игрок)
        self.обновить_экран()
        окно = ModalView(size_hint=(0.9, 0.5), background_color=(0.15, 0.11, 0.18, 1), auto_dismiss=False)
        м = BoxLayout(orientation="vertical", padding=15, spacing=10)
        м.add_widget(Label(text="СПАЛИЛСЯ НА НОЧНОМ ФАРМЕ!", font_size="16sp", bold=True, color=(1, 0.4, 0.6, 1)))
        м.add_widget(Label(text="Ты тыкаешь без паузы уже 10 минут!\nВыдан титул: [МАМКИН АВТОКЛИКЕР]", font_size="13sp", halign="center", color=(0.9, 0.92, 0.98, 1)))

        def закрыть_пранк(inst):
            self.пранк_открыт = False
            self.старт_серии_кликов = time.monotonic()
            окно.dismiss()

        м.add_widget(ИгроваяКнопка(text="Я НЕ РОБОТ, ПРОДОЛЖИТЬ", font_size="12sp", size_hint=(1, 0.25), цвет_фона=(0.35, 0.75, 0.45, 1), color=(1, 1, 1, 1), on_release=закрыть_пранк))
        окно.add_widget(м)
        окно.open()

    def build(self):
        self.title = "КочКликер 2.3"
        self.история_кликов = []
        self.кликов_за_сессию = 0
        self.смен_темы_за_сессию = 0
        self.пранк_открыт = False
        self.комбо_очки = 0
        self.посл_тап_комбо = 0.0
        self.ярость_до = 0.0
        self.старт_серии_кликов = 0.0
        self.последний_клик_время = 0.0
        self.золотая_гантель = None
        self.проверка_открыта = False
        self.предупреждение_показано = False

        os.makedirs(self.user_data_dir, exist_ok=True)
        try:
            storage.обновить_из_сети(self.user_data_dir)
        except Exception:
            pass

        self.файл_сейва = os.path.join(self.user_data_dir, "vova_save.json")
        старый_вход = None
        if os.path.exists(self.файл_сейва):
            try:
                with open(self.файл_сейва, "r", encoding="utf-8") as f:
                    старый_вход = json.load(f).get("последний_вход")
            except Exception:
                pass

        self.игрок = storage.загрузить_сейв(self.файл_сейва)
        self.игрок.setdefault("id", str(uuid.uuid4())[:12])
        self.игрок.setdefault("ник", "Игрок")
        self.игрок.setdefault("звук", True)
        self.игрок.setdefault("музыка", True)

        бан_инфо = getattr(settings, "ЗАБАНЕНЫ", {}).get(str(self.игрок["id"]))
        if бан_инфо:
            экран_бана = BoxLayout(orientation="vertical", padding=25, spacing=15)
            экран_бана.add_widget(Label(text="АККАУНТ ЗАБЛОКИРОВАН", font_size="20sp", bold=True, color=(1, 0.3, 0.35, 1)))
            экран_бана.add_widget(Label(text=f"Причина: {бан_инфо}\nТвой ID: {self.игрок['id']}", font_size="14sp", halign="center"))
            return экран_бана

        self.звуки = [SoundLoader.load(ф) for ф in ("slap1.mp3", "slap2.mp3", "slap3.mp3") if os.path.exists(ф)]
        self.музыка = SoundLoader.load("fonpesnya.mp3") if os.path.exists("fonpesnya.mp3") else None
        if self.музыка:
            self.музыка.loop = True
            self.музыка.volume = 0.35
            if self.игрок["музыка"]:
                self.музыка.play()

        обёртка = FloatLayout()
        корневой = BoxLayout(orientation="vertical", padding=[10, 14, 10, 10], spacing=6)

        топ_бар = BoxLayout(size_hint=(1, 0.062), spacing=5)
        self.кн_профиль = ИгроваяКнопка(text="ПРОФИЛЬ", font_size="10sp", цвет_фона=(0.38, 0.25, 0.52, 1), color=(1, 0.9, 0.65, 1), on_release=self.открыть_профиль)
        self.кн_топ = ИгроваяКнопка(text="ТОП", font_size="10sp", цвет_фона=(0.24, 0.27, 0.38, 1), color=(1, 0.9, 0.65, 1), on_release=self.открыть_лидерборд)
        self.кн_чат = ИгроваяКнопка(text="ЧАТ", font_size="10sp", цвет_фона=(0.2, 0.36, 0.3, 1), color=(0.65, 0.98, 0.65, 1), on_release=self.открыть_чат)
        кн_настр = ИгроваяКнопка(text="НАСТР.", font_size="10sp", цвет_фона=(0.22, 0.24, 0.32, 1), color=(0.85, 0.9, 1, 1), on_release=self.открыть_настройки)
        топ_бар.add_widget(self.кн_профиль)
        топ_бар.add_widget(self.кн_топ)
        топ_бар.add_widget(self.кн_чат)
        топ_бар.add_widget(кн_настр)
        корневой.add_widget(топ_бар)

        шапка = BoxLayout(orientation="vertical", size_hint=(1, 0.13), padding=[8, 4], spacing=3)

        def фон_шапки(*a):
            шапка.canvas.before.clear()
            with шапка.canvas.before:
                Color(0.08, 0.09, 0.13, 0.75)
                RoundedRectangle(pos=шапка.pos, size=шапка.size, radius=[14])
                Color(1, 0.85, 0.4, 0.25)
                Line(rounded_rectangle=(шапка.x, шапка.y, шапка.width, шапка.height, 14), width=1.1)

        шапка.bind(pos=фон_шапки, size=фон_шапки)
        self.счетчик_текст = Label(text="0 кочкоинов", font_size="20sp", bold=True, color=(1, 0.9, 0.65, 1))
        self.доход_текст = Label(text="Клик: +1 | Авто: +0/с", font_size="11sp", bold=True, color=(0.65, 0.95, 0.65, 1))
        self.шкала_комбо = ИгроваяШкала(size_hint=(1, None), height=12)
        шапка.add_widget(self.счетчик_текст)
        шапка.add_widget(self.доход_текст)
        шапка.add_widget(self.шкала_комбо)
        корневой.add_widget(шапка)

        self.инфо_уровня = ИгроваяКнопка(text="Уровень 1", markup=True, font_size="10sp", size_hint=(1, 0.058), цвет_фона=(0.18, 0.19, 0.26, 1), color=(0.85, 0.9, 1, 1), on_release=self.открыть_профиль)
        корневой.add_widget(self.инфо_уровня)

        панель_целей = BoxLayout(size_hint=(1, 0.064), spacing=5)
        self.кн_деревня = ИгроваяКнопка(text="КОЧКЛЕНС (БАЗА)", font_size="10sp", цвет_фона=(0.88, 0.52, 0.18, 1), color=(0.07, 0.07, 0.1, 1), on_release=lambda inst: village.открыть_базу(self))
        self.кн_петы = ИгроваяКнопка(text="КОЧПЕТЫ", font_size="10sp", цвет_фона=(0.42, 0.24, 0.55, 1), color=(0.95, 0.85, 1, 1), on_release=self.открыть_петов_и_яйца)
        self.кн_квесты = ИгроваяКнопка(text="КВЕСТЫ / ДЕНЬ", font_size="10sp", цвет_фона=(0.2, 0.35, 0.4, 1), color=(0.65, 0.95, 0.65, 1), on_release=self.открыть_квесты_титулы)
        панель_целей.add_widget(self.кн_деревня)
        панель_целей.add_widget(self.кн_петы)
        панель_целей.add_widget(self.кн_квесты)
        корневой.add_widget(панель_целей)

        центр = BoxLayout(size_hint=(1, 0.43), padding=12)

        def фон_героя(*a):
            центр.canvas.before.clear()
            with центр.canvas.before:
                Color(0.07, 0.08, 0.12, 0.65)
                RoundedRectangle(pos=(центр.x + 14, центр.y + 6), size=(центр.width - 28, центр.height - 12), radius=[22])
                Color(0.65, 0.55, 0.98, 0.35)
                Line(rounded_rectangle=(центр.x + 14, центр.y + 6, центр.width - 28, центр.height - 12, 22), width=1.4)

        центр.bind(pos=фон_героя, size=фон_героя)
        self.картинка_героя = КликабельнаяКартинка(source=self.путь_к_файлу(self.текущий_скин()["фото1"]), fit_mode="contain")
        self.картинка_героя.bind(on_press=self.нажать_кнопку)
        центр.add_widget(self.картинка_героя)
        корневой.add_widget(центр)

        ряд_рпг = BoxLayout(size_hint=(1, 0.072), spacing=6)
        ряд_рпг.add_widget(ИгроваяКнопка(text="ПОДЗЕМЕЛЬЕ", font_size="11sp", цвет_фона=(0.82, 0.28, 0.36, 1), color=(1, 1, 1, 1), on_release=self.открыть_подземелье))
        ряд_рпг.add_widget(ИгроваяКнопка(text="СНАРЯЖЕНИЕ", font_size="11sp", цвет_фона=(0.95, 0.65, 0.42, 1), color=(0.07, 0.07, 0.1, 1), on_release=self.открыть_снаряжение))
        ряд_рпг.add_widget(ИгроваяКнопка(text="ПЕРЕРОЖД.", font_size="10sp", цвет_фона=(0.28, 0.22, 0.42, 1), color=(1, 0.9, 0.65, 1), on_release=self.открыть_перерождение))
        корневой.add_widget(ряд_рпг)

        низ = BoxLayout(size_hint=(1, 0.078), spacing=8)
        низ.add_widget(ИгроваяКнопка(text="ПЕРСОНАЖИ", font_size="12sp", цвет_фона=(0.72, 0.52, 0.95, 1), color=(0.07, 0.07, 0.1, 1), on_release=self.открыть_скины))
        self.кн_магазин = ИгроваяКнопка(text="УЛУЧШЕНИЯ", font_size="12sp", цвет_фона=(0.45, 0.68, 0.98, 1), color=(0.07, 0.07, 0.1, 1), on_release=self.открыть_магазин)
        низ.add_widget(self.кн_магазин)
        корневой.add_widget(низ)

        # ПРОЗРАЧНЫЙ слой эффектов — не перехватывает клики
        self.слой_эффектов = ПрозрачныйСлой()

        обёртка.add_widget(корневой)
        обёртка.add_widget(self.слой_эффектов)
        self.применить_тему()
        self.обновить_экран()
        Clock.schedule_interval(self.авто_доход, 1.0)
        Clock.schedule_interval(lambda dt: storage.сохранить_сейв(self.файл_сейва, self.игрок), 5.0)
        Clock.schedule_once(lambda dt: self.проверить_скрытые_квесты(), 1.5)
        if старый_вход:
            Clock.schedule_once(lambda dt: self.проверить_офлайн_доход(старый_вход), 0.6)
        Clock.schedule_once(lambda dt: self.проверить_наличие_обновы(авто=True), 1.2)
        Clock.schedule_once(self._создать_гантель, random.randint(30, 60))
        return обёртка

    def текущий_скин(self):
        выбр = self.игрок.get("выбранный_скин", "vova")
        скины = self.список_настроек(settings.СКИНЫ)
        return next((с for с in скины if с.get("id") == выбр), скины[0])

    def бонусы_петов(self):
        м_клик, м_авто = 1.0, 1.0
        петы_сп = self.список_настроек(settings.ПЕТЫ)
        for uid in self.игрок.get("активные_петы", []):
            пет = next((p for p in self.игрок.get("петы", []) if p.get("uid") == uid), None)
            if пет:
                конф = next((c for c in петы_сп if c.get("id") == пет["id"]), None)
                if конф:
                    зв = пет.get("звезды", 1)
                    м_клик *= (1 + (конф["множ_клик"] - 1) * зв)
                    м_авто *= (1 + (конф["множ_авто"] - 1) * зв)
        return м_клик, м_авто

    def доход_деревни(self):
        итого = 0
        for зд in self.игрок.get("деревня_здания", []):
            if not isinstance(зд, dict):
                continue
            конф = next((b for b in settings.ПОСТРОЙКИ_ДЕРЕВНИ if b["id"] == зд.get("id")), None)
            if конф:
                ур = зд.get("ур", 1)
                итого += int(конф.get("доход_авто", 0) * ур)
        return итого

    def активный_ивент(self):
        ивенты = getattr(settings, "ИВЕНТЫ", [])
        if not ивенты:
            return {"имя": "Обычный день", "множ_клик": 1.0, "множ_авто": 1.0}
        return ивенты[datetime.datetime.now().hour % len(ивенты)]

    def расчет_статов(self):
        скин = self.текущий_скин()
        шмот_сп = self.список_настроек(settings.СНАРЯЖЕНИЕ)
        шмот = next((s for s in шмот_сп if s.get("id") == self.игрок.get("надетое_снаряжение")), None)
        п_клик, п_авто = self.бонусы_петов()
        ивент = self.активный_ивент()
        прест = 1.0 + self.игрок.get("престиж", 0) * 0.25
        клик = int((self.игрок["клик"] + скин["бонус_клик"] + (шмот["клик"] if шмот else 0)) * п_клик * ивент["множ_клик"] * прест * getattr(settings, "ГЛОБАЛ_МНОЖ_КЛИК", 1.0))
        авто = int((self.игрок["авто"] + скин["бонус_авто"] + self.доход_деревни()) * п_авто * ивент["множ_авто"] * прест * getattr(settings, "ГЛОБАЛ_МНОЖ_АВТО", 1.0))
        урон = int((клик * 0.6 + (шмот["урон"] if шмот else 0)) * прест)
        return max(1, клик), max(0, авто), max(1, урон)

    def обновить_экран(self):
        клик, авто, _ = self.расчет_статов()
        множ_к, доля_к, текст_к = self.множитель_комбо()
        self.счетчик_текст.text = f"{storage.формат_числа(self.игрок['монеты'])} кочкоинов  •  {self.игрок['гемы']} гемов"
        self.доход_текст.text = f"Клик: +{storage.формат_числа(int(клик * множ_к))} | Авто: +{storage.формат_числа(авто)}/с | {текст_к}"
        self.шкала_комбо.задать(доля_к, (1, 0.3, 0.4, 1) if множ_к >= 3.0 else (0.98, 0.68, 0.2, 1))
        ивент = self.активный_ивент()
        титул = self.игрок.get("активный_титул", "Новичок")
        self.инфо_уровня.text = f"[b]{self.игрок['ник']}[/b] [{титул}] • Ур.{self.игрок['уровень']} • {титул}"

    def нажать_кнопку(self, inst):
        if not self.проверка_античит():
            return
        self.обновить_комбо()
        клик, _, _ = self.расчет_статов()
        множ_к, _, _ = self.множитель_комбо()
        итог = int(клик * множ_к)
        self.игрок["монеты"] += итог
        self.игрок["стата"]["кликов"] += 1
        self.игрок["стата"]["всего_заработано"] += итог
        self.кликов_за_сессию = getattr(self, "кликов_за_сессию", 0) + 1
        if self.игрок["стата"]["кликов"] >= self.игрок["уровень"] * 50:
            self.игрок["уровень"] += 1
        if self.игрок.get("звук", True) and getattr(self, "звуки", []):
            random.choice(self.звуки).play()
        self.вибрировать(0.02)
        скин = self.текущий_скин()
        self.картинка_героя.source = self.путь_к_файлу(скин["фото2"])
        Animation.cancel_all(self.картинка_героя)
        аним = Animation(size_hint=(0.92, 0.92), duration=0.05) + Animation(size_hint=(1.0, 1.0), duration=0.08)
        аним.bind(on_complete=lambda a, w: setattr(self.картинка_героя, "source", self.путь_к_файлу(скин["фото1"])))
        аним.start(self.картинка_героя)
        self.эффект_всплывающего_текста(f"+{storage.формат_числа(итог)}", pos=inst.last_touch.pos if inst.last_touch else None)
        self.обновить_экран()
        if self.кликов_за_сессию % 25 == 0:
            self.проверить_скрытые_квесты()

    def авто_доход(self, dt):
        _, авто, _ = self.расчет_статов()
        if авто > 0:
            self.игрок["монеты"] += авто
            self.игрок["стата"]["всего_заработано"] += авто
            self.обновить_экран()

    def _создать_гантель(self, dt):
        if getattr(self, "золотая_гантель", None):
            return
        self.золотая_гантель = КликабельнаяКартинка(source="X.jpg", size_hint=(None, None), size=(60, 60))
        self.золотая_гантель.pos = (random.randint(50, int(Window.width - 100)), random.randint(50, int(Window.height - 200)))
        self.золотая_гантель.bind(on_press=self._собрать_гантель)
        self.слой_эффектов.add_widget(self.золотая_гантель)
        Clock.schedule_once(lambda dt: self._убрать_гантель(None), 5.0)

    def _собрать_гантель(self, inst):
        self._убрать_гантель(inst)
        self.ярость_до = time.monotonic() + 15.0
        self.эффект_всплывающего_текста("ЗОЛОТАЯ ГАНТЕЛЬ! x3", цвет=(1, 0.85, 0.2, 1), крупный=True)
        self.вибрировать(0.1)

    def _убрать_гантель(self, inst):
        if getattr(self, "золотая_гантель", None):
            if self.золотая_гантель.parent:
                self.слой_эффектов.remove_widget(self.золотая_гантель)
            self.золотая_гантель = None
        Clock.schedule_once(self._создать_гантель, random.randint(30, 90))
    def проверить_офлайн_доход(self, старый_вход):
        try:
            прошло = (datetime.datetime.now() - datetime.datetime.fromisoformat(старый_вход)).total_seconds()
            _, авто, _ = self.расчет_статов()
            if прошло > 60 and авто > 0:
                награда = int(авто * min(8.0, прошло / 3600.0) * 1800)
                if награда > 0:
                    окно = ModalView(size_hint=(0.8, 0.4), background_color=(0.1, 0.1, 0.15, 1))
                    м = BoxLayout(orientation="vertical", padding=15, spacing=10)
                    м.add_widget(Label(text="С ВОЗВРАЩЕНИЕМ!", font_size="16sp", bold=True, color=(1, 0.85, 0.3, 1)))
                    м.add_widget(Label(text=f"Твои качки заработали:\n{storage.формат_числа(награда)} кочкоинов", font_size="13sp", halign="center"))

                    def забрать(inst):
                        self.игрок["монеты"] += награда
                        self.игрок["стата"]["всего_заработано"] += награда
                        storage.сохранить_сейв(self.файл_сейва, self.игрок)
                        self.обновить_экран()
                        окно.dismiss()

                    м.add_widget(ИгроваяКнопка(text="ЗАБРАТЬ", size_hint_y=None, height=40, цвет_фона=(0.3, 0.7, 0.4, 1), color=(1, 1, 1, 1), on_release=забрать))
                    окно.add_widget(м)
                    окно.open()
        except Exception:
            pass

    def проверить_скрытые_квесты(self):
        вып = self.игрок.setdefault("выполненные_скрытые", [])
        час = datetime.datetime.now().hour
        for квест in getattr(settings, "СКРЫТЫЕ_КВЕСТЫ", []):
            if квест["id"] in вып:
                continue
            тип, цель, готово = квест.get("тип"), квест.get("цель", 1), False
            if тип == "клики_за_сессию" and getattr(self, "кликов_за_сессию", 0) >= цель:
                готово = True
            elif тип == "ночной_вход" and (0 <= час < 5):
                готово = True
            elif тип == "смена_темы" and getattr(self, "смен_темы_за_сессию", 0) >= цель:
                готово = True
            elif тип == "здания" and len(self.игрок.get("деревня_здания", [])) >= цель:
                готово = True
            if готово:
                вып.append(квест["id"])
                self.игрок["монеты"] += квест.get("награда_монеты", 0)
                self.игрок["гемы"] += квест.get("награда_гемы", 0)
                тит = квест.get("титул")
                if тит and тит not in self.игрок["титулы"]:
                    self.игрок["титулы"].append(тит)
                    self.игрок["активный_титул"] = тит
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.эффект_всплывающего_текста(f"СЕКРЕТ: {квест['имя']}!", цвет=(1, 0.85, 0.25, 1), крупный=True)

    def открыть_профиль(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.94, 0.9), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=12, spacing=8)
        корень.add_widget(Label(text="ПРОФИЛЬ КАЧКА", font_size="16sp", bold=True, size_hint_y=None, height=30, color=tuple(тема["акцент"])))
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=8, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))

        ряд_ник = BoxLayout(size_hint_y=None, height=38, spacing=6)
        поле_ник = TextInput(text=self.игрок["ник"], multiline=False, font_size="12sp")

        def сохр_ник(inst):
            новый_ник = поле_ник.text.strip()
            if not новый_ник:
                новый_ник = "Игрок"
            self.игрок["ник"] = новый_ник[:16]
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
            self.обновить_экран()
            окно.dismiss()
            self.открыть_профиль()

        ряд_ник.add_widget(поле_ник)
        ряд_ник.add_widget(ИгроваяКнопка(text="СМЕНИТЬ НИК", size_hint_x=0.45, font_size="10sp", цвет_фона=тема["кнопка_глав"], color=(0.07, 0.07, 0.1, 1), on_release=сохр_ник))
        список.add_widget(ряд_ник)

        ст = self.игрок["стата"]
        список.add_widget(ИгроваяКнопка(
            text=f"ID: {self.игрок['id']} • Кликов: {storage.формат_числа(ст.get('кликов', 0))}\nЗаработано: {storage.формат_числа(ст.get('всего_заработано', 0))} м. • Боссов: {ст.get('боссов_побеждено', 0)}\nКочкубки: {self.игрок.get('кочкубки', 0)}",
            font_size="11sp", size_hint_y=None, height=80, цвет_фона=тема["панель"], color=(0.9, 0.95, 1, 1)))

        сетка_тем = GridLayout(cols=2, spacing=6, size_hint_y=None, height=96)
        for код, т_дан in settings.ТЕМЫ_МЕНЮ.items():
            акт = (self.игрок.get("тема_меню") == код)
            кн_т = ИгроваяКнопка(text=f"{'[★] ' if акт else ''}{т_дан['имя']}", font_size="10sp", цвет_фона=т_дан["панель"], color=tuple(т_дан["акцент"]))
            кн_т.bind(on_release=lambda inst, c=код: (self.игрок.update({"тема_меню": c}), setattr(self, "смен_темы_за_сессию", self.смен_темы_за_сессию + 1), self.применить_тему(), self.проверить_скрытые_квесты(), окно.dismiss(), self.открыть_профиль()))
            сетка_тем.add_widget(кн_т)
        список.add_widget(сетка_тем)

        for тит in self.игрок.get("титулы", ["Новичок"]):
            надет = (self.игрок.get("активный_титул") == тит)
            кн_тит = ИгроваяКнопка(text=f"{'★ ' if надет else ''}[{тит}]", font_size="11sp", size_hint_y=None, height=38, цвет_фона=(0.32, 0.25, 0.45, 1) if надет else тема["панель"], color=tuple(тема["акцент"]))
            кн_тит.bind(on_release=lambda inst, t=тит: (self.игрок.update({"активный_титул": t}), self.обновить_экран(), окно.dismiss(), self.открыть_профиль()))
            список.add_widget(кн_тит)

        скролл.add_widget(список)
        корень.add_widget(скролл)
        корень.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()

    def открыть_скины(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.94, 0.88), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=12, spacing=8)
        корень.add_widget(Label(text="ПЕРСОНАЖИ", font_size="16sp", bold=True, size_hint_y=None, height=30, color=tuple(тема["акцент"])))
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=8, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))

        for с in self.список_настроек(settings.СКИНЫ):
            sid = с.get("id", "vova")
            куплен = sid in self.игрок["купленные_скины"]
            выбран = self.игрок["выбранный_скин"] == sid
            статус = "ВЫБРАН" if выбран else ("НАДЕТЬ" if куплен else f"Купить: {storage.формат_числа(с['цена'])} {с['валюта']}")
            карточка = КарточкаСКартинкой(
                текст=f"{с['имя']}\n+{с['бонус_клик']} клик, +{с['бонус_авто']} авто • [{статус}]",
                путь_фото=self.путь_к_файлу(с["фото1"]),
                цвет_фона=(0.32, 0.25, 0.45, 1) if выбран else тема["панель"],
                цвет_рамки=(1, 0.85, 0.3, 0.8) if выбран else (1, 1, 1, 0.2),
                цвет_текста=tuple(тема["акцент"]))

            def действ(inst, sk=с, s_id=sid, own=куплен):
                if own:
                    self.игрок["выбранный_скин"] = s_id
                else:
                    валюта = sk["валюта"]
                    if валюта == "кочкоины":
                        if self.игрок["монеты"] >= sk["цена"]:
                            self.игрок["монеты"] -= sk["цена"]
                            self.игрок["купленные_скины"].append(s_id)
                            self.игрок["выбранный_скин"] = s_id
                        else:
                            self.эффект_всплывающего_текста("Не хватает кочкоинов!", цвет=(1, 0.4, 0.4, 1))
                            return
                    else:
                        if self.игрок["гемы"] >= sk["цена"]:
                            self.игрок["гемы"] -= sk["цена"]
                            self.игрок["купленные_скины"].append(s_id)
                            self.игрок["выбранный_скин"] = s_id
                        else:
                            self.эффект_всплывающего_текста("Не хватает гемов!", цвет=(1, 0.4, 0.4, 1))
                            return

                self.картинка_героя.source = self.путь_к_файлу(self.текущий_скин()["фото1"])
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_скины()

            карточка.bind(on_release=действ)
            список.add_widget(карточка)

        скролл.add_widget(список)
        корень.add_widget(скролл)
        корень.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()

       def открыть_магазин(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.94, 0.88), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        корень.add_widget(Label(text="МАГАЗИН КАЧАЛКИ", font_size="16sp", bold=True, size_hint_y=None, height=dp(34), color=tuple(тема["акцент"])))
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))

        for у in self.список_настроек(settings.УЛУЧШЕНИЯ):
            uid = у.get("id", "u1")
            ур = self.игрок["уровни_улучшений"].get(uid, 0)
            цена = int(у["цена"] * (у["рост"] ** ур))
            кн = ИгроваяКнопка(
                text=f"{у['имя']} (Ур.{ур}) • +{у['прибавка']} {у['тип']}\nЦена: {storage.формат_числа(цена)} кочкоинов",
                font_size="11sp", size_hint_y=None, height=dp(68), padding=dp(6),
                цвет_фона=тема["панель"], color=(0.92, 0.96, 1, 1)
            )

            def купить(inst, item=у, i_id=uid, cost=цена):
                if self.игрок["монеты"] >= cost:
                    self.игрок["монеты"] -= cost
                    self.игрок["уровни_улучшений"][i_id] = self.игрок["уровни_улучшений"].get(i_id, 0) + 1
                    if item["тип"] == "клик":
                        self.игрок["клик"] += item["прибавка"]
                    else:
                        self.игрок["авто"] += item["прибавка"]
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    окно.dismiss()
                    self.открыть_магазин()

            кн.bind(on_release=купить)
            список.add_widget(кн)

        скролл.add_widget(список)
        корень.add_widget(скролл)
        корень.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=dp(42), цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()
        

    def открыть_снаряжение(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.94, 0.88), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=12, spacing=8)
        корень.add_widget(Label(text="СНАРЯЖЕНИЕ", font_size="16sp", bold=True, size_hint_y=None, height=30, color=tuple(тема["акцент"])))
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=8, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))

        for ш in self.список_настроек(settings.СНАРЯЖЕНИЕ):
            sid = ш.get("id", "s1")
            есть = sid in self.игрок["инвентарь"]
            надет = self.игрок["надетое_снаряжение"] == sid
            статус = "НАДЕТО" if надет else ("НАДЕТЬ" if есть else f"Купить: {storage.формат_числа(ш['цена'])} кочкоинов")
            кн = ИгроваяКнопка(text=f"{ш['имя']} [{ш['редкость']}] • Урон: +{ш['урон']}, Клик: +{ш['клик']}\n[{статус}]", font_size="11sp", size_hint_y=None, height=58, цвет_фона=(0.32, 0.25, 0.42, 1) if надет else тема["панель"], color=tuple(тема["акцент"]))

            def действ(inst, item=ш, s_id=sid, own=есть):
                if own:
                    self.игрок["надетое_снаряжение"] = s_id
                elif self.игрок["монеты"] >= item["цена"]:
                    self.игрок["монеты"] -= item["цена"]
                    self.игрок["инвентарь"].append(s_id)
                    self.игрок["надетое_снаряжение"] = s_id
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_снаряжение()

            кн.bind(on_release=действ)
            список.add_widget(кн)

        скролл.add_widget(список)
        корень.add_widget(скролл)
        корень.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()

    def открыть_подземелье(self, *args):
        тема = self.текущая_тема()
        этаж = self.игрок.get("этаж", 1)
        боссы_сп = self.список_настроек(settings.БОССЫ)
        босс = боссы_сп[(этаж - 1) % len(боссы_сп)]
        множ = 1 + (этаж - 1) // len(боссы_сп)
        макс_хп = int(босс["хп"] * (множ ** 2.2))
        тек_хп = [макс_хп]
        окно = ModalView(size_hint=(0.94, 0.85), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=12, spacing=8)
        корень.add_widget(Label(text=f"ПОДЗЕМЕЛЬЕ • ЭТАЖ {этаж}", font_size="16sp", bold=True, size_hint_y=None, height=28, color=(1, 0.45, 0.5, 1)))
        хп_лейбл = Label(text=f"{босс['имя']} • HP: {storage.формат_числа(тек_хп[0])}/{storage.формат_числа(макс_хп)}", font_size="13sp", bold=True, size_hint_y=None, height=26, color=tuple(тема["акцент"]))
        шкала_хп = ИгроваяШкала(цвет_заполнения=(0.92, 0.25, 0.32, 1), size_hint=(1, None), height=14)
        шкала_хп.задать(1.0)
        корень.add_widget(хп_лейбл)
        корень.add_widget(шкала_хп)
        картинка_босса = КликабельнаяКартинка(source=self.путь_к_файлу(босс.get("фото", "X.jpg")), fit_mode="contain")

        def бить_босса(inst):
            _, _, урон = self.расчет_статов()
            тек_хп[0] = max(0, тек_хп[0] - урон)
            self.вибрировать(0.03)
            хп_лейбл.text = f"{босс['имя']} • HP: {storage.формат_числа(тек_хп[0])}/{storage.формат_числа(макс_хп)}"
            шкала_хп.задать(тек_хп[0] / макс_хп)
            if тек_хп[0] <= 0:
                мон = int(босс["награда_монеты"] * множ)
                эл = int(босс["награда_эликсир"] * множ)
                self.игрок["монеты"] += мон
                self.игрок["эликсир"] += эл
                self.игрок["этаж"] += 1
                self.игрок["стата"]["боссов_побеждено"] = self.игрок["стата"].get("боссов_побеждено", 0) + 1
                self.игрок["стата"]["всего_заработано"] += мон
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_подземелье()

        картинка_босса.bind(on_press=бить_босса)
        корень.add_widget(картинка_босса)
        корень.add_widget(ИгроваяКнопка(text="СБЕЖАТЬ ИЗ ДАНЖА", size_hint_y=None, height=40, цвет_фона=(0.35, 0.25, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()

    def открыть_петов_и_яйца(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.94, 0.9), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=12, spacing=8)
        корень.add_widget(Label(text=f"КОЧПЕТЫ • Эликсир: {self.игрок['эликсир']} | Гемы: {self.игрок['гемы']}", font_size="13sp", bold=True, size_hint_y=None, height=28, color=tuple(тема["акцент"])))
        петы_сп = self.список_настроек(settings.ПЕТЫ)
        ряды_яиц = BoxLayout(size_hint_y=None, height=54, spacing=6)

        for яйцо in self.список_настроек(settings.ЯЙЦА):
            кн_я = ИгроваяКнопка(text=f"{яйцо['имя']}\n{яйцо['цена']} {яйцо['валюта']}", font_size="10sp", цвет_фона=(0.45, 0.25, 0.58, 1), color=(1, 1, 1, 1))

            def вылупить(inst, egg=яйцо):
                вал = egg["валюта"]
                if self.игрок[вал] >= egg["цена"]:
                    self.игрок[вал] -= egg["цена"]
                    редк = random.choices(list(egg["шансы"].keys()), weights=list(egg["шансы"].values()), k=1)[0]
                    кандидаты = [p for p in петы_сп if p["редкость"] == редк] or петы_сп
                    выпал = random.choice(кандидаты)
                    self.игрок.setdefault("петы", []).append({"uid": str(uuid.uuid4())[:8], "id": выпал.get("id", "p1"), "звезды": 1})
                    self.игрок["стата"]["яиц_вылуплено"] = self.игрок["стата"].get("яиц_вылуплено", 0) + 1
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    окно.dismiss()
                    self.открыть_петов_и_яйца()

            кн_я.bind(on_release=вылупить)
            ряды_яиц.add_widget(кн_я)

        корень.add_widget(ряды_яиц)
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))
        все_петы = self.игрок.get("петы", [])

        for пет in все_петы:
            конф = next((p for p in петы_сп if p.get("id") == пет["id"]), петы_сп[0])
            акт = пет["uid"] in self.игрок.get("активные_петы", [])
            зв = пет.get("звезды", 1)
            дубли = [p for p in все_петы if p["id"] == пет["id"] and p.get("звезды", 1) == зв]
            ряд_п = BoxLayout(size_hint_y=None, height=48, spacing=5)
            кн_п = ИгроваяКнопка(text=f"{'★' * зв} {конф['имя']} • {'В КОМАНДЕ' if акт else 'НАДЕТЬ'}", font_size="10sp", цвет_фона=(0.28, 0.52, 0.35, 1) if акт else тема["панель"], color=(1, 1, 1, 1))

            def перекл_пет(inst, u=пет["uid"]):
                акт_сп = self.игрок.setdefault("активные_петы", [])
                if u in акт_сп:
                    акт_сп.remove(u)
                elif len(акт_сп) < 3:
                    акт_сп.append(u)
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_петов_и_яйца()

            кн_п.bind(on_release=перекл_пет)
            ряд_п.add_widget(кн_п)

            if len(дубли) >= 3 and зв < 3:
                кн_сл = ИгроваяКнопка(text=f"СЛИТЬ 3x -> ★{зв+1}", size_hint_x=0.38, font_size="9sp", цвет_фона=(0.92, 0.68, 0.18, 1), color=(0.07, 0.07, 0.1, 1))

                def слить(inst, pid=пет["id"], star=зв):
                    кандид = [p for p in self.игрок["петы"] if p["id"] == pid and p.get("звезды", 1) == star][:3]
                    if len(кандид) == 3:
                        удал = {x["uid"] for x in кандид}
                        self.игрок["петы"] = [p for p in self.игрок["петы"] if p["uid"] not in удал]
                        self.игрок["активные_петы"] = [u for u in self.игрок.get("активные_петы", []) if u not in удал]
                        self.игрок["петы"].append({"uid": str(uuid.uuid4())[:8], "id": pid, "звезды": star + 1})
                        storage.сохранить_сейв(self.файл_сейва, self.игрок)
                        self.обновить_экран()
                        окно.dismiss()
                        self.открыть_петов_и_яйца()

                кн_сл.bind(on_release=слить)
                ряд_п.add_widget(кн_сл)

            список.add_widget(ряд_п)

        скролл.add_widget(список)
        корень.add_widget(скролл)
        корень.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()

    def открыть_квесты_титулы(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.94, 0.9), background_color=tuple(тема["фон"]))
        корень = BoxLayout(orientation="vertical", padding=12, spacing=8)
        всего_секр = len(getattr(settings, "СКРЫТЫЕ_КВЕСТЫ", []))
        откр_секр = len(self.игрок.get("выполненные_скрытые", []))
        корень.add_widget(Label(text=f"ЗАДАНИЯ • Секретных: {откр_секр}/{всего_секр}", font_size="14sp", bold=True, size_hint_y=None, height=28, color=tuple(тема["акцент"])))
        сегодня = datetime.date.today().isoformat()
        можно_бонус = (self.игрок.get("посл_бонус_дата") != сегодня)
        бон_сп = self.список_настроек(settings.БОНУСЫ_ДНЯ)
        день = ((self.игрок.get("бонус_день", 1) - 1) % len(бон_сп)) + 1
        бон = бон_сп[день - 1]
        кн_бон = ИгроваяКнопка(text=f"БОНУС ДНЯ {день}: +{бон['монеты']} м., +{бон['гемы']} г. ({'ЗАБРАТЬ' if можно_бонус else 'ПОЛУЧЕНО'})", size_hint_y=None, height=44, font_size="11sp", цвет_фона=(0.25, 0.58, 0.35, 1) if можно_бонус else тема["панель"], color=(1, 1, 1, 1))

        def забрать_бон(inst):
            if self.игрок.get("посл_бонус_дата") != сегодня:
                self.игрок["посл_бонус_дата"] = сегодня
                self.игрок["монеты"] += бон["монеты"]
                self.игрок["гемы"] += бон["гемы"]
                self.игрок["бонус_день"] = день + 1
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_квесты_титулы()

        кн_бон.bind(on_release=забрать_бон)
        корень.add_widget(кн_бон)
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))

        for q in self.список_настроек(settings.КВЕСТЫ):
            qid = q.get("id", "q1")
            вып = qid in self.игрок.get("выполненные_квесты", [])
            текущ = self.игрок["стата"].get("кликов", 0) if q["тип"] == "клики" else (self.игрок["стата"].get("боссов_побеждено", 0) if q["тип"] == "боссы" else self.игрок["стата"].get("яиц_вылуплено", 0))
            готово = (текущ >= q["цель"]) and not вып
            прогресс = f"{текущ}/{q['цель']}"
            метка = "ПОЛУЧЕНО" if вып else ("ЗАБРАТЬ!" if готово else прогресс)
            кн_q = ИгроваяКнопка(text=f"{q['имя']} (+{q['награда_монеты']} м.) • [{метка}]", font_size="11sp", size_hint_y=None, height=50, цвет_фона=(0.28, 0.55, 0.35, 1) if готово else тема["панель"], color=(1, 1, 1, 1))

            def забрать_q(inst, квест=q, q_id=qid, ok=готово):
                if ok:
                    self.игрок.setdefault("выполненные_квесты", []).append(q_id)
                    self.игрок["монеты"] += квест["награда_монеты"]
                    self.игрок["гемы"] += квест["награда_гемы"]
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    окно.dismiss()
                    self.открыть_квесты_титулы()

            кн_q.bind(on_release=забрать_q)
            список.add_widget(кн_q)

        скролл.add_widget(список)
        корень.add_widget(скролл)
        корень.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(корень)
        окно.open()

    def открыть_перерождение(self, *args):
        тема = self.текущая_тема()
        цена = 100000 * (self.игрок.get("престиж", 0) + 1)
        окно = ModalView(size_hint=(0.9, 0.52), background_color=tuple(тема["фон"]))
        м = BoxLayout(orientation="vertical", padding=15, spacing=10)
        м.add_widget(Label(text=f"ПЕРЕРОЖДЕНИЕ (Ур.{self.игрок.get('престиж', 0)})", font_size="16sp", bold=True, color=tuple(тема["акцент"])))
        м.add_widget(Label(text=f"Сбрасывает кочкоины и улучшения, но даёт\nНАВСЕГДА +25% ко всему доходу и урону!\nНужно: {storage.формат_числа(цена)} кочкоинов", font_size="12sp", halign="center", color=(0.9, 0.94, 1, 1)))

        def сделать_прест(inst):
            if self.игрок["монеты"] >= цена:
                self.игрок["престиж"] = self.игрок.get("престиж", 0) + 1
                self.игрок["монеты"], self.игрок["клик"], self.игрок["авто"], self.игрок["уровни_улучшений"] = 0, 1, 0, {}
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()

        м.add_widget(ИгроваяКнопка(text="ПЕРЕРОДИТЬСЯ", size_hint_y=None, height=42, цвет_фона=(0.35, 0.72, 0.42, 1), color=(1, 1, 1, 1), on_release=сделать_прест))
        м.add_widget(ИгроваяКнопка(text="ОТМЕНА", size_hint_y=None, height=38, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(м)
        окно.open()

    def открыть_лидерборд(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.9, 0.75), background_color=tuple(тема["фон"]))
        м = BoxLayout(orientation="vertical", padding=15, spacing=8)
        м.add_widget(Label(text="ЗАЛ СЛАВЫ (ТОП ПО КОЧКУБКАМ)", font_size="15sp", bold=True, size_hint_y=None, height=30, color=tuple(тема["акцент"])))
        скролл = ScrollView()
        список = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))
        игроки = list(getattr(settings, "ТОП_ИГРОКОВ", []))
        игроки.append({"ник": f"Вы ({self.игрок['ник']})", "кочкубки": self.игрок.get("кочкубки", 0), "это_я": True})
        игроки.sort(key=lambda x: x["кочкубки"], reverse=True)
        for i, p in enumerate(игроки):
            цвет = (0.3, 0.7, 0.4, 1) if p.get("это_я") else тема["панель"]
            текст = f"{i+1}. {p['ник']} — {storage.формат_числа(p['кочкубки'])} Кочкубков"
            список.add_widget(ИгроваяКнопка(text=текст, font_size="12sp", size_hint_y=None, height=44, цвет_фона=цвет, color=(1, 1, 1, 1)))
        скролл.add_widget(список)
        м.add_widget(скролл)
        м.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(м)
        окно.open()

    def открыть_чат(self, *args):
        URL = "https://cbvbshbicewqfqbzaiaw.supabase.co/rest/v1/chat"
        KEY = "sb_publishable_Pp7QtNHLCeMyhAvAc1SfjQ_MVX6t1SV"
        АДМИН_IDS = [
            "f5f7af5c-f62",
            "ID_ДРУГА",
            "ID_ЕЩЁ_ОДНОГО",
        ] 

        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.92, 0.85), background_color=tuple(тема["фон"]))
        м = BoxLayout(orientation="vertical", padding=12, spacing=8)

        м.add_widget(Label(
            text="ГЛОБАЛЬНЫЙ ЧАТ",
            font_size="15sp",
            bold=True,
            size_hint_y=None,
            height=28,
            color=tuple(тема["акцент"])
        ))

        # Закреплённое сообщение (всегда сверху)
        закреп = Label(
            text="",
            font_size="11sp",
            color=(1, 0.9, 0.5, 1),
            size_hint_y=None,
            height=40,
            halign="left",
            valign="middle"
        )
        закреп.bind(size=lambda i, v: setattr(i, "text_size", v))
        м.add_widget(закреп)

        # Лента сообщений
        лента = Label(
            text="Нажми 'ОБНОВИТЬ'",
            halign="left",
            valign="top",
            font_size="12sp",
            color=(0.9, 0.94, 1, 1)
        )
        лента.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        скролл = ScrollView(size_hint=(1, 1))
        скролл.add_widget(лента)
        м.add_widget(скролл)

        # Поле ввода
        ввод = BoxLayout(size_hint_y=None, height=38, spacing=6)
        поле = TextInput(hint_text="Написать в чат...", multiline=False, font_size="12sp")

        def получить_сообщения(inst=None):
            лента.text = "Загрузка..."
            try:
                req = urllib.request.Request(
                    f"{URL}?select=*&order=id.desc&limit=50",
                    headers={"apikey": KEY}
                )
                res = urllib.request.urlopen(req, timeout=5)
                данные = json.loads(res.read().decode("utf-8"))
                текст = ""
                закреп_текст = ""
                for msg in reversed(данные):
                    if msg.get("is_pinned"):
                        закреп_текст = f"📌 {msg.get('nick', 'Игрок')}: {msg.get('text', '')}"
                    else:
                        текст += f"[{msg.get('nick', 'Игрок')}]: {msg.get('text', '')}\n"
                лента.text = текст if текст else "Чат пуст. Напиши первым!"
                закреп.text = закреп_текст
            except Exception as e:
                лента.text = f"Ошибка сети: {e}"

        def отпр(inst):
            if поле.text.strip():
                try:
                    данные = json.dumps({
                        "nick": self.игрок["ник"],
                        "text": поле.text.strip()
                    }).encode("utf-8")
                    req = urllib.request.Request(
                        URL,
                        data=данные,
                        method="POST",
                        headers={
                            "apikey": KEY,
                            "Content-Type": "application/json",
                            "Prefer": "return=minimal"
                        }
                    )
                    urllib.request.urlopen(req, timeout=5)
                    поле.text = ""
                    получить_сообщения()
                except Exception:
                    self.эффект_всплывающего_текста("Ошибка отправки!", цвет=(1, 0.4, 0.4, 1))

        def закрепить_последнее(inst):
            try:
                # Снимаем закреп со всех
                req_clear = urllib.request.Request(
                    f"{URL}?is_pinned=eq.true",
                    data=json.dumps({"is_pinned": False}).encode("utf-8"),
                    method="PATCH",
                    headers={
                        "apikey": KEY,
                        "Content-Type": "application/json",
                        "Prefer": "return=minimal"
                    }
                )
                urllib.request.urlopen(req_clear, timeout=5)

                # Находим последнее сообщение админа
                req_last = urllib.request.Request(
                    f"{URL}?nick=eq.{urllib.parse.quote(self.игрок['ник'])}&order=id.desc&limit=1",
                    headers={"apikey": KEY}
                )
                res = urllib.request.urlopen(req_last, timeout=5)
                данные = json.loads(res.read().decode("utf-8"))
                if данные:
                    last_id = данные[0]["id"]
                    req_pin = urllib.request.Request(
                        f"{URL}?id=eq.{last_id}",
                        data=json.dumps({"is_pinned": True}).encode("utf-8"),
                        method="PATCH",
                        headers={
                            "apikey": KEY,
                            "Content-Type": "application/json",
                            "Prefer": "return=minimal"
                        }
                    )
                    urllib.request.urlopen(req_pin, timeout=5)
                получить_сообщения()
            except Exception:
                self.эффект_всплывающего_текста("Ошибка закрепа", цвет=(1, 0.4, 0.4, 1))

        ввод.add_widget(поле)
        ввод.add_widget(ИгроваяКнопка(
            text="ОТПР.",
            size_hint_x=0.3,
            цвет_фона=(0.35, 0.72, 0.42, 1),
            color=(1, 1, 1, 1),
            on_release=отпр
        ))
        м.add_widget(ввод)

        м.add_widget(ИгроваяКнопка(
            text="ОБНОВИТЬ СООБЩЕНИЯ",
            size_hint_y=None,
            height=38,
            цвет_фона=(0.3, 0.5, 0.8, 1),
            color=(1, 1, 1, 1),
            on_release=получить_сообщения
        ))

        # Кнопка закрепа — только для админа (по ID)
        if self.игрок.get("id") == АДМИН_IDS:
            м.add_widget(ИгроваяКнопка(
                text="ЗАКРЕПИТЬ МОЁ ПОСЛЕДНЕЕ",
                size_hint_y=None,
                height=38,
                цвет_фона=(0.7, 0.5, 0.2, 1),
                color=(1, 1, 1, 1),
                on_release=закрепить_последнее
            ))

        м.add_widget(ИгроваяКнопка(
            text="ЗАКРЫТЬ",
            size_hint_y=None,
            height=38,
            цвет_фона=(0.82, 0.3, 0.38, 1),
            color=(1, 1, 1, 1),
            on_release=окно.dismiss
        ))

        окно.add_widget(м)
        окно.open()
        Clock.schedule_once(lambda dt: получить_сообщения(), 0.5)

    def открыть_настройки(self, *args):
        тема = self.текущая_тема()
        окно = ModalView(size_hint=(0.92, 0.78), background_color=tuple(тема["фон"]))
        м = BoxLayout(orientation="vertical", padding=12, spacing=8)
        м.add_widget(Label(text="НАСТРОЙКИ И ПРОМОКОДЫ", font_size="15sp", bold=True, size_hint_y=None, height=28, color=tuple(тема["акцент"])))
        for ключ, назв in (("звук", "Звуки ударов"), ("музыка", "Фоновая музыка"), ("вибро", "Вибрация")):
            вкл = self.игрок.get(ключ, True)
            кн = ИгроваяКнопка(text=f"{назв}: {'ВКЛ' if вкл else 'ВЫКЛ'}", size_hint_y=None, height=38, цвет_фона=тема["панель"], color=(0.9, 0.95, 1, 1))

            def перекл(inst, k=ключ):
                self.игрок[k] = not self.игрок.get(k, True)
                if k == "музыка" and getattr(self, "музыка", None):
                    self.музыка.play() if self.игрок[k] else self.музыка.stop()
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                окно.dismiss()
                self.открыть_настройки()

            кн.bind(on_release=перекл)
            м.add_widget(кн)

        ряд_пр = BoxLayout(size_hint_y=None, height=38, spacing=6)
        поле_пр = TextInput(hint_text="Введи промокод...", multiline=False, font_size="12sp")

        def акт_промо(inst):
            код = поле_пр.text.strip().upper()
            нагр = getattr(settings, "ПРОМОКОДЫ", {}).get(код)
            if нагр and код not in self.игрок.setdefault("промокоды", []):
                self.игрок["промокоды"].append(код)
                self.игрок["монеты"] += нагр.get("монеты", 0)
                self.игрок["гемы"] += нагр.get("гемы", 0)
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                поле_пр.text = "АКТИВИРОВАН!"

        ряд_пр.add_widget(поле_пр)
        ряд_пр.add_widget(ИгроваяКнопка(text="ВВОД", size_hint_x=0.35, цвет_фона=(0.35, 0.72, 0.42, 1), color=(1, 1, 1, 1), on_release=акт_промо))
        м.add_widget(ряд_пр)
        м.add_widget(ИгроваяКнопка(text="ПРОВЕРИТЬ ОБНОВЛЕНИЯ", size_hint_y=None, height=38, цвет_фона=тема["кнопка_глав"], color=(0.07, 0.07, 0.1, 1), on_release=lambda inst: self.проверить_наличие_обновы(авто=False)))
        м.add_widget(ИгроваяКнопка(text="ЗАКРЫТЬ", size_hint_y=None, height=40, цвет_фона=(0.82, 0.3, 0.38, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(м)
        окно.open()

    def проверить_наличие_обновы(self, авто=True):
        threading.Thread(target=lambda: storage.обновить_из_сети(self.user_data_dir), daemon=True).start()


if __name__ == "__main__":
    КочКликер().run()
