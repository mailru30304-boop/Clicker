import os, sys, json, uuid, random, time, datetime, ssl, threading, urllib.request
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
from kivy.uix.scrollview import ScrollView
from kivy.uix.modalview import ModalView
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.utils import platform
import settings, storage

Window.clearcolor = (0.11, 0.11, 0.16, 1)

TABRICA_URL = "https://api.tabrica.ru/public/v2/databases/1/tables/2/records"
TABRICA_TOKEN = "tab_2k95iW_6EgfzJ83C0ie4vCyhlnxThqOVBapzjfJBzTna5lntnR9h5BM_5iaGgHPR"
GITHUB_RAW_URL = "https://raw.githubusercontent.com/mailru30304-boop/Clicker/main/"

class КликабельнаяКартинка(ButtonBehavior, Image):
    pass
class КочКликер(App):
    def путь_к_файлу(self, имя):
        if os.path.exists(имя):
            return имя
        путь = os.path.join(self.user_data_dir, имя)
        return путь if os.path.exists(путь) else "vova.jpg"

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

    def вибрировать(self, сек=0.03):
        ...

    def проверка_античит(self, pos=None):
        if getattr(self, "пранк_открыт", False):
            return False, ""
        сейчас = time.monotonic()
        if сейчас - getattr(self, "последний_клик_время", 0.0) > 4.0:
            self.старт_серии_кликов = сейчас
        self.последний_клик_время = сейчас

        if getattr(self, "старт_серии_кликов", 0.0) and (сейчас - self.старт_серии_кликов) >=600:
            self.показать_ночной_пранк()
            return False, ""

        self.история_кликов = [t for t in self.история_кликов if (сейчас - t) < 1.0]
        if len(self.история_кликов) >= 20:
            return False, ""
        self.история_кликов.append(сейчас)
        return True, ""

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
        м.add_widget(Label(text="Ты тыкаешь без паузы уже 10 минут!\nЗа упорство тебе выдан титул:\n[МАМКИН АВТОКЛИКЕР]", font_size="13sp", halign="center", color=(0.9, 0.92, 0.98, 1)))
        def закрыть_пранк(inst):
            self.пранк_открыт = False
            self.старт_серии_кликов = time.monotonic()
            окно.dismiss()
        м.add_widget(Button(text="Я НЕ РОБОТ, ПРОДОЛЖИТЬ", font_size="12sp", size_hint=(1, 0.25), bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1), on_release=закрыть_пранк))
        окно.add_widget(м)
        окно.open()


    def сделать_карточку(self, текст, высота, фон, цвет_текста, шрифт="11sp"):
        кн = Button(
            text=текст, font_size=шрифт, size_hint_y=None, height=высота,
            halign="center", valign="middle", bold=True,
            background_normal="", background_color=фон, color=цвет_текста
        )
        кн.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 24, None)))
        return кн
    def build(self):
        self.title = "КочКликер"
        self.история_кликов = []
        self.бан_кликов_до = 0.0
        os.makedirs(self.user_data_dir, exist_ok=True)
        storage.обновить_из_сети(self.user_data_dir)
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

        правки = getattr(settings, "АДМИН_ПРАВКИ", {}).get(str(self.игрок["id"]))
        if isinstance(правки, dict):
            код_правки = str(правки.get("cmd_id", "1"))
            if self.игрок.get("посл_админ_cmd") != код_правки:
                self.игрок["посл_админ_cmd"] = код_правки
                if правки.get("сброс"):
                    id_сохр = self.игрок["id"]
                    self.игрок = storage.загрузить_сейв("__пусто__")
                    self.игрок["id"] = id_сохр
                    self.игрок["посл_админ_cmd"] = код_правки
                for ключ in ("ник", "монеты", "клик", "авто", "уровень", "этаж", "престиж", "активный_титул", "читер_штраф"):
                    if ключ in правки:
                        self.игрок[ключ] = правки[ключ]
                if "дать_титул" in правки and правки["дать_титул"] not in self.игрок["титулы"]:
                    self.игрок["титулы"].append(правки["дать_титул"])
                if "дать_шмот" in правки and правки["дать_шмот"] not in self.игрок["инвентарь"]:
                    self.игрок["инвентарь"].append(правки["дать_шмот"])
                storage.сохранить_сейв(self.файл_сейва, self.игрок)

        self.звуки = [SoundLoader.load(ф) for ф in ("slap1.mp3", "slap2.mp3", "slap3.mp3") if os.path.exists(ф)]
        self.музыка = SoundLoader.load("music.mp3") if os.path.exists("music.mp3") else None
        if self.музыка:
            self.музыка.loop = True
            self.музыка.volume = 0.35
            if self.игрок["музыка"]:
                self.музыка.play()

        корневой = BoxLayout(orientation="vertical", padding=[12, 20, 12, 12], spacing=7)

        топ_бар = BoxLayout(size_hint=(1, 0.065), spacing=6)
        self.кн_топ = Button(text="ТОП", font_size="11sp", bold=True, background_normal="", background_color=(0.24, 0.25, 0.34, 1), color=(0.98, 0.89, 0.69, 1))
        self.кн_топ.bind(on_release=self.открыть_лидерборд)
        self.кн_дейли = Button(text="БОНУС ДНЯ", font_size="11sp", bold=True, background_normal="", background_color=(0.28, 0.24, 0.18, 1), color=(0.98, 0.89, 0.69, 1))
        self.кн_дейли.bind(on_release=self.открыть_бонус_дня)
        кн_настр = Button(text="НАСТРОЙКИ", font_size="11sp", bold=True, background_normal="", background_color=(0.2, 0.21, 0.28, 1), color=(0.8, 0.84, 0.96, 1))
        кн_настр.bind(on_release=self.открыть_настройки)
        топ_бар.add_widget(self.кн_топ)
        топ_бар.add_widget(self.кн_дейли)
        топ_бар.add_widget(кн_настр)
        корневой.add_widget(топ_бар)

        шапка = BoxLayout(orientation="vertical", size_hint=(1, 0.12), spacing=2)
        self.счетчик_текст = Label(text="0 Кочкоинов", font_size="22sp", bold=True, color=(0.98, 0.89, 0.69, 1))
        self.доход_текст = Label(text="Клик: +1 | Авто: +0/сек", font_size="12sp", color=(0.65, 0.89, 0.63, 1))
        шапка.add_widget(self.счетчик_текст)
        шапка.add_widget(self.доход_текст)
        корневой.add_widget(шапка)

        self.инфо_уровня = Button(text="Уровень 1", markup=True, font_size="11sp", bold=True, size_hint=(1, 0.06), background_normal="", background_color=(0.18, 0.19, 0.26, 1), color=(0.8, 0.84, 0.96, 1))
        self.инфо_уровня.bind(on_release=self.открыть_уровень)
        корневой.add_widget(self.инфо_уровня)

        панель_целей = BoxLayout(size_hint=(1, 0.062), spacing=6)
        self.кн_престиж = Button(text="", font_size="11sp", bold=True, background_normal="", background_color=(0.24, 0.18, 0.34, 1), color=(0.98, 0.89, 0.69, 1))
        self.кн_престиж.bind(on_release=self.открыть_перерождение)
        self.кн_квесты = Button(text="КВЕСТЫ / АЧИВКИ / ТИТУЛЫ", font_size="10sp", bold=True, background_normal="", background_color=(0.18, 0.28, 0.34, 1), color=(0.65, 0.89, 0.63, 1))
        self.кн_квесты.bind(on_release=self.открыть_квесты_титулы)
        панель_целей.add_widget(self.кн_престиж)
        панель_целей.add_widget(self.кн_квесты)
        корневой.add_widget(панель_целей)

        центр = BoxLayout(size_hint=(1, 0.46), padding=6)
        self.картинка_героя = КликабельнаяКартинка(source=self.путь_к_файлу(self.текущий_скин()["фото1"]), allow_stretch=True, keep_ratio=True)
        self.картинка_героя.bind(on_press=self.нажать_кнопку)
        центр.add_widget(self.картинка_героя)
        корневой.add_widget(центр)

        ряд_рпг = BoxLayout(size_hint=(1, 0.075), spacing=8)
        кн_данж = Button(text="ПОДЗЕМЕЛЬЕ", font_size="12sp", bold=True, background_normal="", background_color=(0.85, 0.35, 0.42, 1), color=(1, 1, 1, 1))
        кн_данж.bind(on_release=self.открыть_подземелье)
        кн_шмот = Button(text="СНАРЯЖЕНИЕ", font_size="12sp", bold=True, background_normal="", background_color=(0.98, 0.70, 0.53, 1), color=(0.07, 0.07, 0.1, 1))
        кн_шмот.bind(on_release=self.открыть_снаряжение)
        ряд_рпг.add_widget(кн_данж)
        ряд_рпг.add_widget(кн_шмот)
        корневой.add_widget(ряд_рпг)

        низ = BoxLayout(size_hint=(1, 0.08), spacing=8)
        кн_скины = Button(text="ПЕРСОНАЖИ", font_size="12sp", bold=True, background_normal="", background_color=(0.8, 0.65, 0.97, 1), color=(0.07, 0.07, 0.1, 1))
        кн_скины.bind(on_release=self.открыть_скины)
        кн_магазин = Button(text="УЛУЧШЕНИЯ", font_size="12sp", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.1, 1))
        кн_магазин.bind(on_release=self.открыть_магазин)
        низ.add_widget(кн_скины)
        низ.add_widget(кн_магазин)
        корневой.add_widget(низ)

        self.обновить_экран()
        Clock.schedule_interval(self.авто_доход, 1.0)
        Clock.schedule_interval(lambda dt: storage.сохранить_сейв(self.файл_сейва, self.игрок), 5.0)
        if старый_вход:
            Clock.schedule_once(lambda dt: self.проверить_офлайн_доход(старый_вход), 0.6)
        Clock.schedule_once(lambda dt: self.проверить_наличие_обновы(авто=True), 1.2)
        return корневой

    def текущий_титул_текст(self, цветной=False):
        т = self.игрок.get("активный_титул", "")
        if not т:
            return ""
        if цветной:
            hex_ц = getattr(settings, "ЦВЕТА_ТИТУЛОВ", {}).get(т, "ffd54f")
            return f"[color=#{hex_ц}][b][{т}][/b][/color]"
        return f"[{т}]"

    def открыть_настройки(self, instance):
        окно = ModalView(size_hint=(0.92, 0.72), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        тек_в = self.игрок.get("уст_версия", settings.ВЕРСИЯ)
        макет.add_widget(Label(text=f"НАСТРОЙКИ (Версия {тек_в})", font_size="16sp", bold=True, size_hint=(1, 0.12), color=(0.98, 0.89, 0.69, 1)))

        кн_зв = Button(text=f"ЗВУК УДАРОВ: {'ВКЛЮЧЕН' if self.игрок.get('звук', True) else 'ВЫКЛЮЧЕН'}", font_size="12sp", bold=True, background_normal="", background_color=(0.22, 0.24, 0.32, 1), color=(0.85, 0.88, 0.96, 1))
        def перекл_зв(inst):
            self.игрок["звук"] = not self.игрок.get("звук", True)
            inst.text = f"ЗВУК УДАРОВ: {'ВКЛЮЧЕН' if self.игрок['звук'] else 'ВЫКЛЮЧЕН'}"
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
        кн_зв.bind(on_release=перекл_зв)

        кн_мз = Button(text=f"ФОНОВАЯ МУЗЫКА: {'ВКЛЮЧЕНА' if self.игрок.get('музыка', True) else 'ВЫКЛЮЧЕНА'}", font_size="12sp", bold=True, background_normal="", background_color=(0.22, 0.24, 0.32, 1), color=(0.85, 0.88, 0.96, 1))
        def перекл_мз(inst):
            self.игрок["музыка"] = not self.игрок.get("музыка", True)
            inst.text = f"ФОНОВАЯ МУЗЫКА: {'ВКЛЮЧЕНА' if self.игрок['музыка'] else 'ВЫКЛЮЧЕНА'}"
            if self.музыка:
                self.музыка.play() if self.игрок["музыка"] else self.музыка.stop()
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
        кн_мз.bind(on_release=перекл_мз)

        кн_вб = Button(text=f"ВИБРАЦИЯ: {'ВКЛЮЧЕНА' if self.игрок.get('вибро', True) else 'ВЫКЛЮЧЕНА'}", font_size="12sp", bold=True, background_normal="", background_color=(0.22, 0.24, 0.32, 1), color=(0.85, 0.88, 0.96, 1))
        def перекл_вб(inst):
            self.игрок["вибро"] = not self.игрок.get("вибро", True)
            inst.text = f"ВИБРАЦИЯ: {'ВКЛЮЧЕНА' if self.игрок['вибро'] else 'ВЫКЛЮЧЕНА'}"
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
        кн_вб.bind(on_release=перекл_вб)

        кн_обн = Button(text="ПРОВЕРИТЬ ОБНОВЛЕНИЯ", font_size="12sp", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.1, 1))
        def ручн_обн(inst):
            окно.dismiss()
            storage.обновить_из_сети(self.user_data_dir)
            self.проверить_наличие_обновы(авто=False)
        кн_обн.bind(on_release=ручн_обн)

        кн_сбр = Button(text="СБРОСИТЬ ПРОГРЕСС (НАЧАТЬ ЗАНОВО)", font_size="12sp", bold=True, background_normal="", background_color=(0.65, 0.22, 0.26, 1), color=(1, 1, 1, 1))
        подтв = {"шаг": 0}
        def сброс_сейва(inst):
            if подтв["шаг"] == 0:
                подтв["шаг"] = 1
                inst.text = "ТОЧНО СБРОСИТЬ? НАЖМИ ЕЩЁ РАЗ!"
            else:
                if os.path.exists(self.файл_сейва):
                    os.remove(self.файл_сейва)
                self.игрок = storage.загрузить_сейв(self.файл_сейва)
                self.игрок["id"] = str(uuid.uuid4())[:12]
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
        кн_сбр.bind(on_release=сброс_сейва)

        макет.add_widget(кн_зв)
        макет.add_widget(кн_мз)
        макет.add_widget(кн_вб)
        макет.add_widget(кн_обн)
        макет.add_widget(кн_сбр)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="13sp", bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()
    def проверить_наличие_обновы(self, авто=True):
        нов_версия = getattr(settings, "ВЕРСИЯ_СЕРВЕРА", settings.ВЕРСИЯ)
        тек_версия = self.игрок.get("уст_версия", settings.ВЕРСИЯ)
        if авто and нов_версия == тек_версия:
            return

        окно = ModalView(size_hint=(0.9, 0.48), background_color=(0.13, 0.13, 0.19, 1))
        м = BoxLayout(orientation="vertical", padding=15, spacing=10)
        есть_новая = (нов_версия != тек_версия)
        заг = Label(text=f"ВЫШЛА ОБНОВА {нов_версия}!" if есть_новая else "ОБНОВЛЕНИЯ", font_size="17sp", bold=True, size_hint=(1, 0.22), color=(0.98, 0.89, 0.69, 1))
        инфо = Label(
            text=f"Доступна новая версия ({нов_версия}).\nОбновить прямо сейчас без переустановки?" if есть_новая else f"Установлена актуальная версия ({тек_версия}).\nМожно перекачать файлы принудительно.",
            font_size="13sp", halign="center", size_hint=(1, 0.46), color=(0.85, 0.88, 0.96, 1)
        )
        кнопки = BoxLayout(size_hint=(1, 0.26), spacing=8)
        кн_да = Button(text="ОБНОВИТЬ СЕЙЧАС" if есть_новая else "ПЕРЕКАЧАТЬ", font_size="12sp", bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1))
        кн_нет = Button(text="ПОЗЖЕ", font_size="12sp", bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss)
        кнопки.add_widget(кн_да)
        кнопки.add_widget(кн_нет)
        м.add_widget(заг)
        м.add_widget(инфо)
        м.add_widget(кнопки)
        окно.add_widget(м)
        окно.open()

        def начать_скачивание(inst):
            кн_да.disabled = True
            инфо.text = "Скачиваю обновление с GitHub..."
            def задача():
                ctx = ssl._create_unverified_context()
                папка_цель = os.path.join(self.user_data_dir, "ota_update")
                try:
                    os.makedirs(папка_цель, exist_ok=True)
                    for имя_ф in ("settings.py", "storage.py", "main.py"):
                        req = urllib.request.Request(GITHUB_RAW_URL + имя_ф + f"?t={int(time.time())}", method="GET")
                        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                            код = resp.read().decode("utf-8")
                        if len(код) > 200:
                            with open(os.path.join(папка_цель, имя_ф), "w", encoding="utf-8") as f:
                                f.write(код)
                    self.игрок["уст_версия"] = нов_версия
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    def готово(dt):
                        заг.text = "ОБНОВА УСТАНОВЛЕНА!"
                        инфо.text = "Закрой игру и зайди заново,\nчтобы изменения вступили в силу."
                        кнопки.clear_widgets()
                        кнопки.add_widget(Button(text="ВЫЙТИ ДЛЯ ПЕРЕЗАПУСКА", font_size="12sp", bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1), on_release=lambda x: App.get_running_app().stop()))
                    Clock.schedule_once(готово, 0)
                except Exception as e:
                    def ошибка(dt):
                        кн_да.disabled = False
                        инфо.text = f"Ошибка сети: {str(e)[:50]}"
                    Clock.schedule_once(ошибка, 0)
            threading.Thread(target=задача, daemon=True).start()

        кн_да.bind(on_release=начать_скачивание)
    def проверить_офлайн_доход(self, старый_вход):
        прошло = min(8 * 3600, max(0, int(time.time() - старый_вход)))
        множ = 1 + self.игрок.get("престиж", 0)
        _, б_авто = self.бонус_скина()
        ст = self.статы_снаряжения()
        авто_сек = (self.игрок["авто"] + б_авто + ст["авто_урон"]) * множ
        if прошло >= 60 and авто_сек > 0:
            заработок = int(прошло * авто_сек * 0.5)
            if заработок > 0:
                self.игрок["монеты"] += заработок
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно = ModalView(size_hint=(0.88, 0.45), background_color=(0.13, 0.13, 0.19, 1))
                м = BoxLayout(orientation="vertical", padding=15, spacing=10)
                м.add_widget(Label(text="ОФЛАЙН-ТРЕНИРОВКА!", font_size="17sp", bold=True, color=(0.98, 0.89, 0.69, 1)))
                м.add_widget(Label(text=f"Пока тебя не было ({прошло // 60} мин),\nтвои качки заработали:\n+{заработок} Кочкоинов!", font_size="13sp", halign="center", color=(0.65, 0.89, 0.63, 1)))
                м.add_widget(Button(text="ОТЛИЧНО!", font_size="13sp", size_hint=(1, 0.25), bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1), on_release=окно.dismiss))
                окно.add_widget(м)
                окно.open()

    def открыть_бонус_дня(self, instance):
        сегодня = datetime.date.today().isoformat()
        вчера = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        посл_дата = self.игрок.get("дейли_дата", "")
        день = self.игрок.get("дейли_день", 0)
        уже_забрал = (посл_дата == сегодня)
        след_день = 1 if (посл_дата not in (сегодня, вчера) or день >= 7) else (день + 1)
        if уже_забрал:
            след_день = день

        множ = 1 + self.игрок.get("престиж", 0)
        награды_дней = {1: 500, 2: 1200, 3: 3000, 4: 7500, 5: 18000, 6: 45000, 7: 100000}
        приз_монет = награды_дней.get(след_день, 500) * множ

        окно = ModalView(size_hint=(0.9, 0.6), background_color=(0.13, 0.13, 0.19, 1))
        м = BoxLayout(orientation="vertical", padding=15, spacing=10)
        м.add_widget(Label(text=f"ЕЖЕДНЕВНЫЙ ПОДАРОК (ДЕНЬ {след_день}/7)", font_size="16sp", bold=True, size_hint=(1, 0.16), color=(0.98, 0.89, 0.69, 1)))
        описание = f"Награда сегодня: +{приз_монет} Кочкоинов" + ("\n+ Случайное Редкое снаряжение!" if след_день == 7 else "\n(Заходи 7 дней подряд для редкой вещи!)")
        м.add_widget(Label(text=описание, font_size="13sp", halign="center", size_hint=(1, 0.48), color=(0.85, 0.88, 0.96, 1)))

        кн = Button(
            text="УЖЕ ЗАБРАНО СЕГОДНЯ" if уже_забрал else "ЗАБРАТЬ ПОДАРОК",
            font_size="12sp", size_hint=(1, 0.18), bold=True, background_normal="",
            background_color=(0.22, 0.23, 0.3, 1) if уже_забрал else (0.65, 0.89, 0.63, 1),
            color=(0.6, 0.62, 0.7, 1) if уже_забрал else (0.07, 0.07, 0.1, 1)
        )
        if not уже_забрал:
            def забрать_дейли(inst):
                self.игрок["дейли_дата"] = сегодня
                self.игрок["дейли_день"] = след_день
                self.игрок["монеты"] += приз_монет
                if след_день == 7:
                    редкие = [k for k, v in settings.СНАРЯЖЕНИЕ.items() if v.get("редкость") == "Редкое" and k not in self.игрок["инвентарь"]]
                    if редкие:
                        self.игрок["инвентарь"].append(random.choice(редкие))
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
            кн.bind(on_release=забрать_дейли)
        м.add_widget(кн)
        м.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.16), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(м)
        окно.open()
    def текущий_скин(self):
        return settings.СКИНЫ.get(self.игрок["скин"], list(settings.СКИНЫ.values())[0])

    def бонус_скина(self):
        с = self.текущий_скин()
        return с.get("бонус_клик", 0), с.get("бонус_авто", 0)

    def статы_снаряжения(self):
        итог = {"урон": 0, "авто_урон": 0, "время": 0, "крит_шанс": 0.05, "крит_множ": 2.0, "награда_бонус": 0.0}
        for слот in ("оружие", "броня", "артефакт"):
            item_id = self.игрок.get("надето", {}).get(слот)
            if item_id and item_id in settings.СНАРЯЖЕНИЕ:
                it = settings.СНАРЯЖЕНИЕ[item_id]
                for k in итог:
                    итог[k] += it.get(k, 0)
        return итог

    def текущее_звание(self):
        звание = "Новичок"
        for ур in sorted(settings.ЗВАНИЯ.keys()):
            if self.игрок["уровень"] >= ур:
                звание = settings.ЗВАНИЯ[ур]
        return звание

    def обновить_экран(self):
        пр = self.игрок.get("престиж", 0)
        множ = 1 + пр
        б_клик, б_авто = self.бонус_скина()
        ст = self.статы_снаряжения()
        клик_итого = (self.игрок["клик"] + б_клик + ст["урон"]) * множ
        авто_итого = (self.игрок["авто"] + б_авто + ст["авто_урон"]) * множ
        self.счетчик_текст.text = f"{int(self.игрок['монеты'])} Кочкоинов"
        self.доход_текст.text = f"Клик: +{клик_итого} | Авто: +{авто_итого}/сек | Крит: {int(ст['крит_шанс']*100)}%"
        титул = self.текущий_титул_текст(цветной=True)
        self.инфо_уровня.text = f"{титул} Ур.{self.игрок['уровень']} ({self.игрок['опыт']}/{self.игрок['нужно_опыта']}) | Этаж: {self.игрок.get('этаж', 1)}".strip()
        self.кн_престиж.text = f"ПЕРЕРОЖДЕНИЕ: {пр} (x{множ})"

    def нажать_кнопку(self, instance):
        поз = instance.last_touch.pos if getattr(instance, "last_touch", None) else None
        ок, сообщ = self.проверка_античит(поз)
        if not ок:
            self.доход_текст.color = (1, 0.35, 0.35, 1)
            self.доход_текст.text = сообщ
            return
        if self.игрок.get("звук", True) and self.звуки:
            зв = random.choice(self.звуки)
            if зв:
                зв.stop()
                зв.play()
        self.вибрировать(0.02)
        множ = 1 + self.игрок.get("престиж", 0)
        б_клик, _ = self.бонус_скина()
        ст = self.статы_снаряжения()
        крит = random.random() < ст["крит_шанс"]
        доход = int((self.игрок["клик"] + б_клик + ст["урон"]) * множ * (ст["крит_множ"] if крит else 1.0))
        self.игрок["монеты"] += доход
        self.игрок["опыт"] += 1
        self.игрок["всего_кликов"] = self.игрок.get("всего_кликов", 0) + 1
        if крит:
            self.вибрировать(0.05)
            self.игрок["всего_критов"] = self.игрок.get("всего_критов", 0) + 1
            self.доход_текст.text = f"КРИТ! +{доход} Кочкоинов!"
        if self.игрок["опыт"] >= self.игрок["нужно_опыта"]:
            self.игрок["уровень"] += 1
            self.игрок["опыт"] = 0
            self.игрок["нужно_опыта"] = int(self.игрок["нужно_опыта"] * 1.6)
        self.картинка_героя.source = self.путь_к_файлу(self.текущий_скин()["фото2"])
        Clock.unschedule(self.вернуть_картинку)
        Clock.schedule_once(self.вернуть_картинку, 0.12)
        self.обновить_экран()

    def вернуть_картинку(self, dt):
        self.картинка_героя.source = self.путь_к_файлу(self.текущий_скин()["фото1"])

    def авто_доход(self, dt):
        множ = 1 + self.игрок.get("престиж", 0)
        _, б_авто = self.бонус_скина()
        ст = self.статы_снаряжения()
        доход = (self.игрок["авто"] + б_авто + ст["авто_урон"]) * множ
        if доход > 0:
            self.игрок["монеты"] += доход
            self.обновить_экран()
    def открыть_уровень(self, instance):
        окно = ModalView(size_hint=(0.88, 0.55), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="СТАТИСТИКА ПРОФИЛЯ", font_size="16sp", bold=True, color=(0.98, 0.89, 0.69, 1)))
        инфо = (
            f"Уровень: {self.игрок['уровень']}  |  Звание: {self.текущее_звание()}\n"
            f"Перерождений: {self.игрок.get('престиж', 0)} (Бонус x{1 + self.игрок.get('престиж', 0)})\n"
            f"Макс. этаж подземелья: {self.игрок.get('этаж', 1)}\n\n"
            f"Всего кликов: {self.игрок.get('всего_кликов', 0)}\n"
            f"Критических ударов: {self.игрок.get('всего_критов', 0)}\n"
            f"Побеждено боссов: {self.игрок.get('побед_боссов', 0)}"
        )
        макет.add_widget(Label(text=инфо, font_size="13sp", halign="center", color=(0.85, 0.88, 0.96, 1)))
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.22), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()

    def открыть_перерождение(self, instance):
        пр = self.игрок.get("престиж", 0)
        всего_эт = len(settings.БОССЫ)
        пройдено_эт = min(всего_эт, max(0, self.игрок.get("этаж", 1) - 1))
        можно = пройдено_эт >= всего_эт
        титулы_сл = getattr(settings, "ТИТУЛЫ_ПЕРЕРОЖДЕНИЯ", {})
        нов_титул = титулы_сл.get(пр + 1, f"АБСОЛЮТ {пр + 1}")

        окно = ModalView(size_hint=(0.94, 0.78), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="ЗАЛ ПЕРЕРОЖДЕНИЙ", font_size="16sp", bold=True, size_hint=(1, 0.12), color=(0.98, 0.89, 0.69, 1)))
        инфо = (
            f"Перерождений: {пр} (Бонус дохода: x{1 + пр})\n"
            f"Пройдено этажей: {пройдено_эт} / {всего_эт}\n\n"
            f"Награда за следующее Перерождение:\n"
            f"• Множитель дохода навсегда станет x{2 + пр}\n"
            f"• Откроется титул: [{нов_титул}]\n"
            f"• Весь шмот и скины ОСТАЮТСЯ!\n"
            f"• Монеты, улучшения и этажи начнутся заново."
        )
        макет.add_widget(Label(text=инфо, font_size="13sp", halign="center", size_hint=(1, 0.62), color=(0.85, 0.88, 0.96, 1)))
        кн = Button(
            text=f"ПЕРЕРОДИТЬСЯ -> x{2 + пр} + [{нов_титул}]" if можно else f"ПРОЙДИ ВСЕ {всего_эт} ЭТАЖЕЙ ДЛЯ ПЕРЕРОЖДЕНИЯ",
            font_size="11sp", size_hint=(1, 0.14), bold=True, background_normal="",
            background_color=(0.65, 0.89, 0.63, 1) if можно else (0.22, 0.23, 0.3, 1),
            color=(0.07, 0.07, 0.1, 1) if можно else (0.6, 0.62, 0.7, 1)
        )
        if можно:
            def сброс(inst):
                self.игрок["престиж"] = пр + 1
                if нов_титул not in self.игрок["титулы"]:
                    self.игрок["титулы"].append(нов_титул)
                self.игрок["активный_титул"] = нов_титул
                self.игрок.update({"монеты": 0, "клик": 1, "авто": 0, "уровень": 1, "опыт": 0, "нужно_опыта": 25, "цены": {}, "этаж": 1})
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
            кн.bind(on_release=сброс)
        макет.add_widget(кн)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()
    def открыть_квесты_титулы(self, instance):
        окно = ModalView(size_hint=(0.95, 0.92), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=12, spacing=8)
        макет.add_widget(Label(text="КВЕСТЫ, АЧИВКИ И ТИТУЛЫ", font_size="16sp", bold=True, size_hint=(1, 0.06), color=(0.98, 0.89, 0.69, 1)))

        промо_бар = BoxLayout(size_hint=(1, 0.07), spacing=6)
        поле_промо = TextInput(hint_text="Введи промокод...", multiline=False, font_size="13sp")
        кн_промо = Button(text="ВВОД", size_hint=(0.35, 1), font_size="12sp", bold=True, background_normal="", background_color=(0.98, 0.7, 0.53, 1), color=(0.07, 0.07, 0.1, 1))
        def активировать_промо(inst):
            код = поле_промо.text.strip().upper()
            промо_база = getattr(settings, "ПРОМОКОДЫ", {})
            if код in промо_база and код not in self.игрок.get("промо_готовы", []):
                приз = промо_база[код]
                self.игрок["промо_готовы"].append(код)
                self.игрок["монеты"] += приз.get("монеты", 0)
                self.игрок["клик"] += приз.get("бонус_клик", 0)
                nt = приз.get("титул", "")
                if nt and nt not in self.игрок["титулы"]:
                    self.игрок["титулы"].append(nt)
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_квесты_титулы(None)
            else:
                поле_промо.text = ""
                поле_промо.hint_text = "Неверный или уже введён!"
        кн_промо.bind(on_release=активировать_промо)
        промо_бар.add_widget(поле_промо)
        промо_бар.add_widget(кн_промо)
        макет.add_widget(промо_бар)

        скролл = ScrollView(size_hint=(1, 0.78), do_scroll_x=False)
        список = GridLayout(cols=1, spacing=10, size_hint_y=None, padding=[0, 5])
        список.bind(minimum_height=список.setter("height"))

        список.add_widget(Label(text="--- МОИ ТИТУЛЫ (НАЖМИ, ЧТОБЫ НАДЕТЬ) ---", font_size="12sp", bold=True, size_hint_y=None, height=30, color=(0.54, 0.71, 0.98, 1)))
        открытые = ["Без титула"] + self.игрок.get("титулы", [])
        активный = self.игрок.get("активный_титул", "")
        for т in открытые:
            знач = "" if т == "Без титула" else т
            выбран = (активный == знач)
            кн_т = self.сделать_карточку(
                f"{'[НАДЕТ] ' if выбран else ''}{т}", 44,
                (0.65, 0.89, 0.63, 1) if выбран else (0.2, 0.21, 0.28, 1),
                (0.07, 0.07, 0.1, 1) if выбран else (0.9, 0.92, 0.98, 1),
                шрифт="12sp"
            )
            def выбрать_т(inst, z=знач):
                self.игрок["активный_титул"] = z
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_квесты_титулы(None)
            кн_т.bind(on_release=выбрать_т)
            список.add_widget(кн_т)
        список.add_widget(Label(text="--- ЗАДАНИЯ (КВЕСТЫ) ---", font_size="12sp", bold=True, size_hint_y=None, height=34, color=(0.98, 0.7, 0.53, 1)))
        карты_прогресса = {
            "монеты": int(self.игрок["монеты"]),
            "этаж": int(self.игрок.get("этаж", 1)),
            "шмот": len(self.игрок.get("инвентарь", [])),
            "уровень": int(self.игрок["уровень"]),
            "престиж": int(self.игрок.get("престиж", 0))
        }
        готовые = self.игрок.get("квесты_готовы", [])
        for кв in getattr(settings, "КВЕСТЫ", []):
            qid = кв["id"]
            тек_зн = карты_прогресса.get(кв.get("тип", ""), 0)
            цель_зн = кв.get("цель", 1)
            сдано = qid in готовые
            выполнено = тек_зн >= цель_зн
            нагр_т = кв.get("титул", "")
            бонус_стр = f"+{кв.get('награда', 0)} монет" + (f" | Титул [{нагр_т}]" if нагр_т else "")
            if сдано:
                текст_кн, цвет_кн, цвет_т = f"[ВЫПОЛНЕНО] {кв['название']}", (0.18, 0.19, 0.24, 1), (0.55, 0.58, 0.65, 1)
            elif выполнено:
                текст_кн, цвет_кн, цвет_т = f"ЗАБРАТЬ: {кв['название']}\n({бонус_стр})", (0.65, 0.89, 0.63, 1), (0.07, 0.07, 0.1, 1)
            else:
                текст_кн, цвет_кн, цвет_т = f"{кв['название']} ({min(тек_зн, цель_зн)}/{цель_зн})\nНаграда: {бонус_стр}", (0.22, 0.23, 0.3, 1), (0.9, 0.92, 0.98, 1)

            кн_кв = self.сделать_карточку(текст_кн, 78, цвет_кн, цвет_т)
            if выполнено and not сдано:
                def забрать_кв(inst, q=кв):
                    self.игрок["квесты_готовы"].append(q["id"])
                    self.игрок["монеты"] += q.get("награда", 0)
                    nt = q.get("титул", "")
                    if nt and nt not in self.игрок["титулы"]:
                        self.игрок["титулы"].append(nt)
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    окно.dismiss()
                    self.открыть_квесты_титулы(None)
                кн_кв.bind(on_release=забрать_кв)
            список.add_widget(кн_кв)

        список.add_widget(Label(text="--- АЧИВКИ (ДОСТИЖЕНИЯ) ---", font_size="12sp", bold=True, size_hint_y=None, height=34, color=(0.8, 0.65, 0.97, 1)))
        карта_ачивок = {
            "кликов": int(self.игрок.get("всего_кликов", 0)),
            "критов": int(self.игрок.get("всего_критов", 0)),
            "побед_боссов": int(self.игрок.get("побед_боссов", 0)),
            "скинов": len(self.игрок.get("купленные_скины", []))
        }
        гот_ач = self.игрок.get("ачивки_готовы", [])
        for ач in getattr(settings, "АЧИВКИ", []):
            aid = ач["id"]
            тек_зн = карта_ачивок.get(ач.get("тип", ""), 0)
            цель_зн = ач.get("цель", 1)
            сдано = aid in гот_ач
            выполнено = тек_зн >= цель_зн
            части = []
            if ач.get("награда", 0) > 0:
                части.append(f"+{ач['награда']} монет")
            if ач.get("бонус_клик", 0) > 0:
                части.append(f"+{ач['бонус_клик']} клик")
            if ач.get("титул"):
                части.append(f"[{ач['титул']}]")
            if ач.get("шмот") in settings.СНАРЯЖЕНИЕ:
                части.append(f"«{settings.СНАРЯЖЕНИЕ[ач['шмот']]['имя']}»")
            бонус_стр = ", ".join(части)

            if сдано:
                текст_кн, цвет_кн, цвет_т = f"[ПОЛУЧЕНО] {ач['название']}", (0.18, 0.19, 0.24, 1), (0.55, 0.58, 0.65, 1)
            elif выполнено:
                текст_кн, цвет_кн, цвет_т = f"ЗАБРАТЬ: {ач['название']}\n({бонус_стр})", (0.8, 0.65, 0.97, 1), (0.07, 0.07, 0.1, 1)
            else:
                текст_кн, цвет_кн, цвет_т = f"{ач['название']} ({min(тек_зн, цель_зн)}/{цель_зн})\nНаграда: {бонус_стр}", (0.22, 0.23, 0.3, 1), (0.9, 0.92, 0.98, 1)

            кн_ач = self.сделать_карточку(текст_кн, 84, цвет_кн, цвет_т)
            if выполнено and not сдано:
                def забрать_ач(inst, a=ач):
                    self.игрок["ачивки_готовы"].append(a["id"])
                    self.игрок["монеты"] += a.get("награда", 0)
                    self.игрок["клик"] += a.get("бонус_клик", 0)
                    nt = a.get("титул", "")
                    if nt and nt not in self.игрок["титулы"]:
                        self.игрок["титулы"].append(nt)
                    nsh = a.get("шмот", "")
                    if nsh and nsh in settings.СНАРЯЖЕНИЕ and nsh not in self.игрок["инвентарь"]:
                        self.игрок["инвентарь"].append(nsh)
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
                    окно.dismiss()
                    self.открыть_квесты_титулы(None)
                кн_ач.bind(on_release=забрать_ач)
            список.add_widget(кн_ач)

        скролл.add_widget(список)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.08), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()
    def открыть_подземелье(self, instance):
        макс_эт = self.игрок.get("этаж", 1)
        окно = ModalView(size_hint=(0.94, 0.88), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="ВЫБОР ЭТАЖА ПОДЗЕМЕЛЬЯ", font_size="16sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.89, 0.69, 1)))
        скролл = ScrollView(size_hint=(1, 0.8), do_scroll_x=False)
        список = GridLayout(cols=1, spacing=10, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))
        for б in settings.БОССЫ:
            эт = б["этаж"]
            открыт = эт <= макс_эт
            пройден = эт < макс_эт
            статус = "[ПРОЙДЕН]" if пройден else ("[ДОСТУПЕН]" if открыт else "[ЗАКРЫТ]")
            лут_имена = ", ".join([settings.СНАРЯЖЕНИЕ[x]["имя"] for x in б.get("лут", []) if x in settings.СНАРЯЖЕНИЕ])
            кн = self.сделать_карточку(
                f"Этаж {эт}: {б['имя']} {статус}\nHP: {б['hp']} | Награда: {б['награда']} монет\nЛут: {лут_имена}",
                102,
                (0.85, 0.35, 0.42, 1) if (открыт and not пройден) else ((0.24, 0.32, 0.28, 1) if пройден else (0.18, 0.19, 0.24, 1)),
                (1, 1, 1, 1) if открыт else (0.5, 0.52, 0.6, 1)
            )
            if открыт:
                def идти_в_бой(inst, босс_данные=б):
                    окно.dismiss()
                    self.запустить_бой(босс_данные)
                кн.bind(on_release=идти_в_бой)
            список.add_widget(кн)
        скролл.add_widget(список)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.1), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()

    def запустить_бой(self, босс):
        ст = self.статы_снаряжения()
        множ = 1 + self.игрок.get("престиж", 0)
        б_клик, б_авто = self.бонус_скина()
        урон_клик = (self.игрок["клик"] + б_клик + ст["урон"]) * множ
        урон_авто = (self.игрок["авто"] + б_авто + ст["авто_урон"]) * множ
        сост = {"hp": босс["hp"], "макс_hp": босс["hp"], "время": босс["время"] + ст["время"], "активен": True}

        окно = ModalView(size_hint=(0.95, 0.88), background_color=(0.14, 0.11, 0.15, 1), auto_dismiss=False)
        макет = BoxLayout(orientation="vertical", padding=15, spacing=8)
        заг = Label(text=f"ЭТАЖ {босс['этаж']}: {босс['имя']}", font_size="16sp", bold=True, size_hint=(1, 0.1), color=(0.98, 0.5, 0.55, 1))
        таймер_л = Label(text=f"Осталось: {сост['время']:.1f} сек | HP: {сост['hp']}/{сост['макс_hp']}", font_size="13sp", bold=True, size_hint=(1, 0.1), color=(0.98, 0.89, 0.69, 1))
        лог_л = Label(text="Жми на босса как можно быстрее!", font_size="12sp", size_hint=(1, 0.08), color=(0.65, 0.89, 0.63, 1))

        карт_босса = КликабельнаяКартинка(source=self.путь_к_файлу(босс["фото"]), size_hint=(1, 0.58), allow_stretch=True, keep_ratio=True)

        def ударить_босса(inst):
            if not сост["активен"]:
                return
            ок, сообщ = self.проверка_античит()
            if not ок:
                лог_л.text = сообщ
                return
            if self.игрок.get("звук", True) and self.звуки:
                зв = random.choice(self.звуки)
                if зв:
                    зв.stop()
                    зв.play()
            self.вибрировать(0.025)
            крит = random.random() < ст["крит_шанс"]
            урон = int(урон_клик * (ст["крит_множ"] if крит else 1.0))
            сост["hp"] = max(0, сост["hp"] - урон)
            лог_л.text = f"{'КРИТ УДАР!' if крит else 'Удар!'} -{урон} HP"

        карт_босса.bind(on_press=ударить_босса)

        def закрыть_бой(inst=None):
            сост["активен"] = False
            Clock.unschedule(тик_боя)
            окно.dismiss()

        def тик_боя(dt):
            if not сост["активен"]:
                return
            сост["время"] -= dt
            сост["hp"] = max(0, сост["hp"] - урон_авто * dt)
            таймер_л.text = f"Осталось: {max(0, сост['время']):.1f} сек | HP: {int(сост['hp'])}/{сост['макс_hp']}"
            if сост["hp"] <= 0:
                сост["активен"] = False
                Clock.unschedule(тик_боя)
                self.вибрировать(0.15)
                приз = int(босс["награда"] * (1.0 + ст["награда_бонус"]) * множ)
                self.игрок["монеты"] += приз
                self.игрок["побед_боссов"] = self.игрок.get("побед_боссов", 0) + 1
                if босс["этаж"] == self.игрок.get("этаж", 1) and self.игрок["этаж"] < len(settings.БОССЫ) + 1:
                    self.игрок["этаж"] += 1
                дроп_текст = ""
                if босс.get("лут") and random.random() < 0.35:
                    выпало = random.choice(босс["лут"])
                    имя_вещи = settings.СНАРЯЖЕНИЕ[выпало]["имя"]
                    if выпало not in self.игрок["инвентарь"]:
                        self.игрок["инвентарь"].append(выпало)
                        дроп_текст = f"\nВЫПАЛ ТРОФЕЙ: {имя_вещи}!"
                    else:
                        компенсация = int(приз * 0.5)
                        self.игрок["монеты"] += компенсация
                        дроп_текст = f"\nДубликат «{имя_вещи}» -> +{компенсация} монет!"
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                заг.text = "ПОБЕДА НАД БОССОМ!"
                лог_л.text = f"Награда: +{приз} Кочкоинов!{дроп_текст}"
            elif сост["время"] <= 0:
                сост["активен"] = False
                Clock.unschedule(тик_боя)
                заг.text = "ВРЕМЯ ВЫШЛО! БОСС СБЕЖАЛ"
                лог_л.text = "Прокачай урон или надень снаряжение и попробуй снова!"

        Clock.schedule_interval(тик_боя, 0.1)
        макет.add_widget(заг)
        макет.add_widget(таймер_л)
        макет.add_widget(лог_л)
        макет.add_widget(карт_босса)
        макет.add_widget(Button(text="УЙТИ ИЗ БОЯ", font_size="12sp", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=закрыть_бой))
        окно.add_widget(макет)
        окно.open()
    def открыть_снаряжение(self, instance):
        окно = ModalView(size_hint=(0.95, 0.9), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=8)
        макет.add_widget(Label(text="СНАРЯЖЕНИЕ И КУЗНИЦА", font_size="16sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.70, 0.53, 1)))

        надето_бар = BoxLayout(size_hint=(1, 0.12), spacing=5)
        назв_слотов = {"оружие": "Оружие", "броня": "Броня", "артефакт": "Артефакт"}
        for слот in ("оружие", "броня", "артефакт"):
            iid = self.игрок.get("надето", {}).get(слот)
            имя_ит = settings.СНАРЯЖЕНИЕ[iid]["имя"] if (iid and iid in settings.СНАРЯЖЕНИЕ) else "Пусто"
            надето_бар.add_widget(Label(text=f"{назв_слотов[слот]}:\n{имя_ит}", font_size="10sp", halign="center", color=(0.8, 0.84, 0.96, 1)))
        макет.add_widget(надето_бар)

        скролл = ScrollView(size_hint=(1, 0.68), do_scroll_x=False)
        список = GridLayout(cols=1, spacing=8, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))

        for iid, it in settings.СНАРЯЖЕНИЕ.items():
            в_сумке = iid in self.игрок.get("инвентарь", [])
            надето_сейчас = self.игрок.get("надето", {}).get(it["слот"]) == iid
            статы = []
            if it["урон"]: статы.append(f"+{it['урон']} урон")
            if it["авто_урон"]: статы.append(f"+{it['авто_урон']} авто")
            if it["время"]: статы.append(f"+{it['время']}с")
            if it["крит_шанс"]: статы.append(f"+{int(it['крит_шанс']*100)}% крит")
            if it["награда_бонус"]: статы.append(f"+{int(it['награда_бонус']*100)}% лут")
            опис = ", ".join(статы)

            if надето_сейчас:
                текст_кн, цвет = f"[НАДЕТО] {it['имя']} ({it['редкость']})\n{опис} — Нажми, чтобы снять", (0.65, 0.89, 0.63, 1)
            elif в_сумке:
                текст_кн, цвет = f"[В СУМКЕ] {it['имя']} ({it['редкость']})\n{опис} — Нажми, чтобы надеть", (0.54, 0.71, 0.98, 1)
            elif it["цена"] > 0:
                текст_кн, цвет = f"КУПИТЬ: {it['имя']} ({it['редкость']}) — {it['цена']} монет\n{опис}", (0.98, 0.89, 0.69, 1)
            else:
                текст_кн, цвет = f"[ТОЛЬКО С БОССОВ] {it['имя']} ({it['редкость']})\n{опис}", (0.28, 0.25, 0.35, 1)

            кн = self.сделать_карточку(текст_кн, 82, цвет, (0.07, 0.07, 0.1, 1) if (в_сумке or it["цена"] > 0) else (0.8, 0.8, 0.9, 1))
            def клик_вещь(inst, item_id=iid, item_data=it):
                if self.игрок["надето"].get(item_data["слот"]) == item_id:
                    self.игрок["надето"][item_data["слот"]] = None
                elif item_id in self.игрок["инвентарь"]:
                    self.игрок["надето"][item_data["слот"]] = item_id
                elif item_data["цена"] > 0 and self.игрок["монеты"] >= item_data["цена"]:
                    self.игрок["монеты"] -= item_data["цена"]
                    self.игрок["инвентарь"].append(item_id)
                    self.игрок["надето"][item_data["слот"]] = item_id
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
                self.открыть_снаряжение(None)
            кн.bind(on_release=клик_вещь)
            список.add_widget(кн)

        скролл.add_widget(список)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()
    def открыть_скины(self, instance):
        окно = ModalView(size_hint=(0.92, 0.82), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="ПЕРСОНАЖИ", font_size="16sp", bold=True, size_hint=(1, 0.1), color=(0.98, 0.89, 0.69, 1)))
        скролл = ScrollView(size_hint=(1, 0.78), do_scroll_x=False)
        список = GridLayout(cols=1, spacing=10, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))
        for имя, данные in settings.СКИНЫ.items():
            if not данные.get("включен", True):
                continue
            куплен = имя in self.игрок["купленные_скины"]
            выбран = self.игрок["скин"] == имя
            бонус_текст = f"(+{данные.get('бонус_клик', 0)} клик, +{данные.get('бонус_авто', 0)}/с)"
            статус = "ВЫБРАН" if выбран else ("ВЫБРАТЬ" if куплен else f"КУПИТЬ ({данные['цена']})")
            строка = BoxLayout(size_hint_y=None, height=78, spacing=10)
            строка.add_widget(Image(source=self.путь_к_файлу(данные["фото1"]), size_hint=(0.25, 1)))
            кн = Button(text=f"{имя} {бонус_текст}\n{статус}", font_size="11sp", bold=True, halign="center", valign="middle", background_normal="", background_color=(0.65, 0.89, 0.63, 1) if выбран else (0.8, 0.65, 0.97, 1), color=(0.07, 0.07, 0.1, 1))
            кн.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 16, None)))
            def выбор(inst, n=имя, p=данные["цена"]):
                if n in self.игрок["купленные_скины"]:
                    self.игрок["скин"] = n
                elif self.игрок["монеты"] >= p:
                    self.игрок["монеты"] -= p
                    self.игрок["купленные_скины"].append(n)
                    self.игрок["скин"] = n
                self.картинка_героя.source = self.путь_к_файлу(self.текущий_скин()["фото1"])
                storage.сохранить_сейв(self.файл_сейва, self.игрок)
                self.обновить_экран()
                окно.dismiss()
            кн.bind(on_release=выбор)
            строка.add_widget(кн)
            список.add_widget(строка)
        скролл.add_widget(список)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()

    def открыть_магазин(self, instance):
        окно = ModalView(size_hint=(0.92, 0.84), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="УЛУЧШЕНИЯ", font_size="16sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.89, 0.69, 1)))
        скролл = ScrollView(size_hint=(1, 0.8), do_scroll_x=False)
        список = GridLayout(cols=1, spacing=10, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))
        for товар in settings.УЛУЧШЕНИЯ:
            uid = товар["id"]
            цена = self.игрок["цены"].get(uid, товар["цена"])
            опис = f"+{товар['бонус']} к клику" if товар["тип"] == "клик" else f"+{товар['бонус']} в сек"
            кн = self.сделать_карточку(f"{товар['имя']} ({опис})\nЦена: {цена}", 76, товар["цвет"], (0.07, 0.07, 0.1, 1), шрифт="12sp")
            def купить(inst, t=товар, b=кн):
                c = self.игрок["цены"].get(t["id"], t["цена"])
                if self.игрок["монеты"] >= c:
                    self.игрок["монеты"] -= c
                    if t["тип"] == "клик":
                        self.игрок["клик"] += t["бонус"]
                    else:
                        self.игрок["авто"] += t["бонус"]
                    новая = int(c * t["рост"])
                    self.игрок["цены"][t["id"]] = новая
                    опис_нов = f"+{t['бонус']} к клику" if t["тип"] == "клик" else f"+{t['бонус']} в сек"
                    b.text = f"{t['имя']} ({опис_нов})\nЦена: {новая}"
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    self.обновить_экран()
            кн.bind(on_release=купить)
            список.add_widget(кн)
        скролл.add_widget(список)
        макет.add_widget(скролл)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()
    def синхронизировать_топ(self, новый_ник=None):
        титул = self.текущий_титул_текст(цветной=False)
        сырой_ввод = (новый_ник or self.игрок.get("ник", "Игрок")).replace("[", "").replace("]", "").strip()
        баз_ник = (сырой_ввод or "Игрок")[:16]
        ник_топ = f"{титул} {баз_ник}".strip()[:28]
        мой = {"nickname": ник_топ, "coins": int(self.игрок["монеты"]), "level": int(self.игрок["уровень"])}
        if not TABRICA_TOKEN:
            return [мой], "Токен Tabrica не вписан"
        headers = {"Authorization": f"Bearer {TABRICA_TOKEN}", "Content-Type": "application/json"}
        ctx = ssl._create_unverified_context()
        try:
            url_таблицы = TABRICA_URL.rsplit("/records", 1)[0]
            with urllib.request.urlopen(urllib.request.Request(url_таблицы, headers=headers, method="GET"), timeout=6, context=ctx) as r_meta:
                meta = json.loads(r_meta.read().decode("utf-8"))
            колонки = meta.get("data", {}).get("columns", [])
            карта_id = {str(c.get("name", "")).strip(): str(c.get("id", "")) for c in колонки}

            with urllib.request.urlopen(urllib.request.Request(f"{TABRICA_URL}?limit=100&response_format=names", headers=headers, method="GET"), timeout=6, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rows = data.get("data", {}).get("records", []) if isinstance(data, dict) else []
            мой_номер = None
            игроки = []
            for r in rows:
                dev = str(r.get("device_id", ""))
                чуж_ник = str(r.get("nickname", "")).strip()
                чуж_баз = чуж_ник.split("] ", 1)[-1].lower()
                if dev != str(self.игрок["id"]) and новый_ник and чуж_баз == баз_ник.lower():
                    return [мой], f"Ник «{баз_ник}» уже занят другим игроком!"
                if dev == str(self.игрок["id"]):
                    мой_номер = r.get("number")
                    игроки.append(мой)
                elif чуж_ник:
                    игроки.append({"nickname": чуж_ник, "coins": int(r.get("coins") or 0), "level": int(r.get("level") or 1)})

            if новый_ник:
                self.игрок["ник"] = баз_ник
                storage.сохранить_сейв(self.файл_сейва, self.игрок)

            тело = {}
            значения = {"device_id": str(self.игрок["id"]), "nickname": ник_топ, "coins": мой["coins"], "level": мой["level"]}
            for имя_кол, знач in значения.items():
                cid = карта_id.get(имя_кол)
                if cid:
                    тело[cid] = знач

            запись = json.dumps({"data": тело}).encode("utf-8")
            if мой_номер is not None:
                urllib.request.urlopen(urllib.request.Request(f"{TABRICA_URL}/{мой_номер}", data=запись, headers=headers, method="PATCH"), timeout=6, context=ctx).close()
            else:
                urllib.request.urlopen(urllib.request.Request(TABRICA_URL, data=запись, headers=headers, method="POST"), timeout=6, context=ctx).close()
                игроки.append(мой)

            игроки.sort(key=lambda x: x["coins"], reverse=True)
            return (игроки[:10] if игроки else [мой]), "Топ-10 игроков онлайн"
        except Exception as e:
            детали = e.read().decode("utf-8", errors="ignore")[:120] if hasattr(e, "read") else str(e)[:60]
            return [мой], f"Офлайн: {детали}"




    def открыть_лидерборд(self, instance):
        окно = ModalView(size_hint=(0.94, 0.86), background_color=(0.13, 0.13, 0.19, 1))
        макет = BoxLayout(orientation="vertical", padding=15, spacing=10)
        макет.add_widget(Label(text="ТАБЛИЦА ЛИДЕРОВ", font_size="16sp", bold=True, size_hint=(1, 0.08), color=(0.98, 0.89, 0.69, 1)))

        ник_бар = BoxLayout(size_hint=(1, 0.09), spacing=8)
        поле_ника = TextInput(text=self.игрок.get("ник", "Игрок"), multiline=False, font_size="14sp")
        кн_сохр = Button(text="ОБНОВИТЬ", font_size="11sp", size_hint=(0.35, 1), bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1))
        ник_бар.add_widget(поле_ника)
        ник_бар.add_widget(кн_сохр)
        макет.add_widget(ник_бар)

        статус = Label(text="Синхронизация...", font_size="12sp", size_hint=(1, 0.06), color=(0.54, 0.71, 0.98, 1))
        макет.add_widget(статус)

        скролл = ScrollView(size_hint=(1, 0.65), do_scroll_x=False)
        список = GridLayout(cols=1, spacing=6, size_hint_y=None)
        список.bind(minimum_height=список.setter("height"))
        скролл.add_widget(список)
        макет.add_widget(скролл)

        def обновить_список(новый_ник=None):
            статус.text = "Загрузка рекордов..."
            def задача():
                игроки, инфо = self.синхронизировать_топ(новый_ник)
                def отрисовать(dt):
                    статус.text = инфо
                    список.clear_widgets()
                    for idx, p in enumerate(игроки, 1):
                        сырой_ник = str(p.get("nickname", "Игрок"))
                        if сырой_ник.startswith("[") and "] " in сырой_ник:
                            т_имя, чист_ник = сырой_ник[1:].split("] ", 1)
                            hex_ц = getattr(settings, "ЦВЕТА_ТИТУЛОВ", {}).get(т_имя, "ffd54f")
                            оформ_ник = f"[color=#{hex_ц}][b][{т_имя}][/b][/color] {чист_ник}"
                        else:
                            оформ_ник = сырой_ник
                        строка = Label(text=f"#{idx}  {оформ_ник} (Ур.{p.get('level', 1)}) — {p.get('coins', 0)}", markup=True, size_hint_y=None, height=48, halign="center", valign="middle", font_size="12sp", bold=(idx <= 3), color=(0.98, 0.89, 0.69, 1) if idx == 1 else (0.85, 0.88, 0.96, 1))
                        строка.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - 10, None)))
                        список.add_widget(строка)
                Clock.schedule_once(отрисовать, 0)
            threading.Thread(target=задача, daemon=True).start()

        def сохранить_ник(inst):
            имя = поле_ника.text.replace("[", "").replace("]", "").strip()[:16] or "Игрок"
            обновить_список(имя)

        кн_сохр.bind(on_release=сохранить_ник)
        макет.add_widget(Button(text="ЗАКРЫТЬ", font_size="12sp", size_hint=(1, 0.12), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(макет)
        окно.open()
        обновить_список()

    def on_pause(self):
        storage.сохранить_сейв(self.файл_сейва, self.игрок)
        return True

    def on_stop(self):
        storage.сохранить_сейв(self.файл_сейва, self.игрок)

if __name__ == "__main__":
    КочКликер().run()
