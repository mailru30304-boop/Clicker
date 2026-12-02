import os, sys, json, uuid, random, time, datetime, ssl, threading, urllib.request
from kivy.app import App

ПАПКА_ОБНОВ = os.path.join(os.path.expanduser("~"), ".kochclicker_ota")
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

TABRICA_URL = "https://api.tabrica.ru/public/v2/databases/1/tables/1/records"
TABRICA_TOKEN = "ВСТАВЬ_СЮДА_СВОЙ_ТОКЕН_tab_ИЗ_TABRICA"
GITHUB_RAW_URL = "https://githubusercontent.com"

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

    def проверка_античит(self):
        сейчас = time.monotonic()
        if сейчас < self.бан_кликов_до:
            return False, "Античит: подожди 3 сек (автокликер)!"
        self.история_кликов.append(сейчас)
        if len(self.история_кликов) > 16:
            self.история_кликов.pop(0)
        if len(self.история_кликов) == 16 and (сейчас - self.история_кликов[0]) < 1.0:
            self.бан_кликов_до = сейчас + 3.0
            self.история_кликов.clear()
            return False, "Античит: не быстрее 15 кликов/сек!"
        if len(self.история_кликов) >= 9:
            интервалы = [self.история_кликов[i] - self.история_кликов[i - 1] for i in range(-8, 0)]
            if (max(интервалы) - min(интервалы)) < 0.003:
                self.бан_кликов_до = сейчас + 3.0
                self.история_кликов.clear()
                return False, "Античит: обнаружен автокликер!"
        return True, ""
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

        self.звуки = [SoundLoader.load(ф) for ф in ("slap1.mp3", "slap2.mp3", "slap3.mp3") if os.path.exists(ф)]
        self.музыка = SoundLoader.load("music.mp3") if os.path.exists("music.mp3") else None
        if self.музыка:
            self.музыка.loop = True
            self.музыка.volume = 0.35
            if self.игрок["музыка"]:
                self.музыка.play()

        корневой = BoxLayout(orientation="vertical", padding=[15, 25, 15, 15], spacing=8)

        топ_бар = BoxLayout(size_hint=(1, 0.065), spacing=6)
        self.кн_топ = Button(text="ТОП", font_size="12sp", bold=True, background_normal="", background_color=(0.24, 0.25, 0.34, 1), color=(0.98, 0.89, 0.69, 1))
        self.кн_топ.bind(on_release=self.открыть_лидерборд)
        self.кн_дейли = Button(text="БОНУС ДНЯ", font_size="12sp", bold=True, background_normal="", background_color=(0.28, 0.24, 0.18, 1), color=(0.98, 0.89, 0.69, 1))
        self.кн_дейли.bind(on_release=self.открыть_бонус_дня)
        кн_настр = Button(text="НАСТРОЙКИ", font_size="12sp", bold=True, background_normal="", background_color=(0.2, 0.21, 0.28, 1), color=(0.8, 0.84, 0.96, 1))
        кн_настр.bind(on_release=self.открыть_настройки)
        топ_бар.add_widget(self.кн_топ)
        топ_бар.add_widget(self.кн_дейли)
        топ_бар.add_widget(кн_настр)
        корневой.add_widget(топ_бар)

        шапка = BoxLayout(orientation="vertical", size_hint=(1, 0.13), spacing=2)
        self.счетчик_текст = Label(text="0 Кочкоинов", font_size="28sp", bold=True, color=(0.98, 0.89, 0.69, 1))
        self.доход_текст = Label(text="Клик: +1 | Авто: +0/сек", font_size="13sp", color=(0.65, 0.89, 0.63, 1))
        шапка.add_widget(self.счетчик_текст)
        шапка.add_widget(self.доход_текст)
        корневой.add_widget(шапка)

        self.инфо_уровня = Button(text="Уровень 1", markup=True, font_size="13sp", bold=True, size_hint=(1, 0.06), background_normal="", background_color=(0.18, 0.19, 0.26, 1), color=(0.8, 0.84, 0.96, 1))
        self.инфо_уровня.bind(on_release=self.открыть_уровень)
        корневой.add_widget(self.инфо_уровня)

        панель_целей = BoxLayout(size_hint=(1, 0.062), spacing=6)
        self.кн_престиж = Button(text="", font_size="12sp", bold=True, background_normal="", background_color=(0.24, 0.18, 0.34, 1), color=(0.98, 0.89, 0.69, 1))
        self.кн_престиж.bind(on_release=self.открыть_перерождение)
        self.кн_квесты = Button(text="КВЕСТЫ / АЧИВКИ / ТИТУЛЫ", font_size="11sp", bold=True, background_normal="", background_color=(0.18, 0.28, 0.34, 1), color=(0.65, 0.89, 0.63, 1))
        self.кн_квесты.bind(on_release=self.открыть_квесты_титулы)
        панель_целей.add_widget(self.кн_престиж)
        панель_целей.add_widget(self.кн_квесты)
        корневой.add_widget(панель_целей)

        центр = BoxLayout(size_hint=(1, 0.45), padding=8)
        self.картинка_героя = КликабельнаяКартинка(source=self.путь_к_файлу(self.текущий_скин()["фото1"]), allow_stretch=True, keep_ratio=True)
        self.картинка_героя.bind(on_press=self.нажать_кнопку)
        центр.add_widget(self.картинка_героя)
        корневой.add_widget(центр)

        ряд_рпг = BoxLayout(size_hint=(1, 0.075), spacing=8)
        кн_данж = Button(text="ПОДЗЕМЕЛЬЕ", font_size="13sp", bold=True, background_normal="", background_color=(0.85, 0.35, 0.42, 1), color=(1, 1, 1, 1))
        кн_данж.bind(on_release=self.открыть_подземелье)
        кн_шмот = Button(text="СНАРЯЖЕНИЕ", font_size="13sp", bold=True, background_normal="", background_color=(0.98, 0.70, 0.53, 1), color=(0.07, 0.07, 0.1, 1))
        кн_шмот.bind(on_release=self.открыть_снаряжение)
        ряд_рпг.add_widget(кн_данж)
        ряд_рпг.add_widget(кн_шмот)
        корневой.add_widget(ряд_рпг)

        низ = BoxLayout(size_hint=(1, 0.08), spacing=8)
        кн_скины = Button(text="ПЕРСОНАЖИ", font_size="13sp", bold=True, background_normal="", background_color=(0.8, 0.65, 0.97, 1), color=(0.07, 0.07, 0.1, 1))
        кн_скины.bind(on_release=self.открыть_скины)
        кн_магазин = Button(text="УЛУЧШЕНИЯ", font_size="13sp", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.1, 1))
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
        макет.add_widget(Label(text=f"НАСТРОЙКИ (Версия {тек_в})", font_size="19sp", bold=True, size_hint=(1, 0.12), color=(0.98, 0.89, 0.69, 1)))

        кн_зв = Button(text=f"ЗВУК УДАРОВ: {'ВКЛЮЧЕН' if self.игрок.get('звук', True) else 'ВЫКЛЮЧЕН'}", bold=True, background_normal="", background_color=(0.22, 0.24, 0.32, 1), color=(0.85, 0.88, 0.96, 1))
        def перекл_зв(inst):
            self.игрок["звук"] = not self.игрок.get("звук", True)
            inst.text = f"ЗВУК УДАРОВ: {'ВКЛЮЧЕН' if self.игрок['звук'] else 'ВЫКЛЮЧЕН'}"
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
        кн_зв.bind(on_release=перекл_зв)

        кн_мз = Button(text=f"ФОНОВАЯ МУЗЫКА: {'ВКЛЮЧЕНА' if self.игрок.get('музыка', True) else 'ВЫКЛЮЧЕНА'}", bold=True, background_normal="", background_color=(0.22, 0.24, 0.32, 1), color=(0.85, 0.88, 0.96, 1))
        def перекл_мз(inst):
            self.игрок["музыка"] = not self.игрок.get("музыка", True)
            inst.text = f"ФОНОВАЯ МУЗЫКА: {'ВКЛЮЧЕНА' if self.игрок['музыка'] else 'ВЫКЛЮЧЕНА'}"
            if self.музыка:
                self.музыка.play() if self.игрок["музыка"] else self.музыка.stop()
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
        кн_мз.bind(on_release=перекл_мз)

        кн_вб = Button(text=f"ВИБРАЦИЯ: {'ВКЛЮЧЕНА' if self.игрок.get('вибро', True) else 'ВЫКЛЮЧЕНА'}", bold=True, background_normal="", background_color=(0.22, 0.24, 0.32, 1), color=(0.85, 0.88, 0.96, 1))
        def перекл_вб(inst):
            self.игрок["вибро"] = not self.игрок.get("вибро", True)
            inst.text = f"ВИБРАЦИЯ: {'ВКЛЮЧЕНА' if self.игрок['вибро'] else 'ВЫКЛЮЧЕНА'}"
            storage.сохранить_сейв(self.файл_сейва, self.игрок)
        кн_вб.bind(on_release=перекл_вб)

        кн_обн = Button(text="ПРОВЕРИТЬ ОБНОВЛЕНИЯ", bold=True, background_normal="", background_color=(0.54, 0.71, 0.98, 1), color=(0.07, 0.07, 0.1, 1))
        def ручн_обн(inst):
            окно.dismiss()
            storage.обновить_из_сети(self.user_data_dir)
            self.проверить_наличие_обновы(авто=False)
        кн_обн.bind(on_release=ручн_обн)

        кн_сбр = Button(text="СБРОСИТЬ ПРОГРЕСС (НАЧАТЬ ЗАНОВО)", bold=True, background_normal="", background_color=(0.65, 0.22, 0.26, 1), color=(1, 1, 1, 1))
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
        макет.add_widget(Button(text="ЗАКРЫТЬ", bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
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
        заг = Label(text=f"ВЫШЛА ОБНОВА {нов_версия}!" if есть_новая else "ОБНОВЛЕНИЯ", font_size="20sp", bold=True, size_hint=(1, 0.22), color=(0.98, 0.89, 0.69, 1))
        инфо = Label(
            text=f"Доступна новая версия ({нов_версия}).\nОбновить прямо сейчас без переустановки?" if есть_новая else f"Установлена актуальная версия ({тек_версия}).\nМожно перекачать файлы принудительно.",
            font_size="14sp", halign="center", size_hint=(1, 0.46), color=(0.85, 0.88, 0.96, 1)
        )
        кнопки = BoxLayout(size_hint=(1, 0.26), spacing=8)
        кн_да = Button(text="ОБНОВИТЬ СЕЙЧАС" if есть_новая else "ПЕРЕКАЧАТЬ", bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1))
        кн_нет = Button(text="ПОЗЖЕ", bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss)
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
                try:
                    os.makedirs(ПАПКА_ОБНОВ, exist_ok=True)
                    for имя_ф in ("settings.py", "storage.py", "main.py"):
                        req = urllib.request.Request(GITHUB_RAW_URL + имя_ф + f"?t={int(time.time())}", method="GET")
                        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                            код = resp.read().decode("utf-8")
                        if len(код) > 200:
                            with open(os.path.join(ПАПКА_ОБНОВ, имя_ф), "w", encoding="utf-8") as f:
                                f.write(код)
                    self.игрок["уст_версия"] = нов_версия
                    storage.сохранить_сейв(self.файл_сейва, self.игрок)
                    def готово(dt):
                        заг.text = "ОБНОВА УСТАНОВЛЕНА!"
                        инфо.text = "Закрой игру и зайди заново,\nчтобы изменения вступили в силу."
                        кнопки.clear_widgets()
                        кнопки.add_widget(Button(text="ВЫЙТИ ДЛЯ ПЕРЕЗАПУСКА", bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1), on_release=lambda x: App.get_running_app().stop()))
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
                м.add_widget(Label(text="ОФЛАЙН-ТРЕНИРОВКА!", font_size="20sp", bold=True, color=(0.98, 0.89, 0.69, 1)))
                м.add_widget(Label(text=f"Пока тебя не было ({прошло // 60} мин),\nтвои качки заработали:\n+{заработок} Кочкоинов!", font_size="15sp", halign="center", color=(0.65, 0.89, 0.63, 1)))
                м.add_widget(Button(text="ОТЛИЧНО!", size_hint=(1, 0.25), bold=True, background_normal="", background_color=(0.65, 0.89, 0.63, 1), color=(0.07, 0.07, 0.1, 1), on_release=окно.dismiss))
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
        м.add_widget(Label(text=f"ЕЖЕДНЕВНЫЙ ПОДАРОК (ДЕНЬ {след_день}/7)", font_size="18sp", bold=True, size_hint=(1, 0.16), color=(0.98, 0.89, 0.69, 1)))
        описание = f"Награда сегодня: +{приз_монет} Кочкоинов" + ("\n+ Случайное Редкое снаряжение!" if след_день == 7 else "\n(Заходи 7 дней подряд для редкой вещи!)")
        м.add_widget(Label(text=описание, font_size="15sp", halign="center", size_hint=(1, 0.48), color=(0.85, 0.88, 0.96, 1)))

        кн = Button(
            text="УЖЕ ЗАБРАНО СЕГОДНЯ" if уже_забрал else "ЗАБРАТЬ ПОДАРОК",
            size_hint=(1, 0.18), bold=True, background_normal="",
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
        м.add_widget(Button(text="ЗАКРЫТЬ", size_hint=(1, 0.16), bold=True, background_normal="", background_color=(0.3, 0.32, 0.42, 1), color=(1, 1, 1, 1), on_release=окно.dismiss))
        окно.add_widget(м)
        окно.open()
            def текущий_скин(self):
        return settings.СКИНЫ.get(self.игрок["скин"], list(settings.СКИНЫ.values())[0])

    def бонус_скина(self):
        с = self.текущий_скин()
        returical", size_hint_y=None, spacing=6)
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
