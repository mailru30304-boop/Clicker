# ui_kit.py — кастомные виджеты
import os
from kivy.uix.button import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.graphics import Color, RoundedRectangle, Line, Rectangle, Ellipse, Triangle, Mesh
from kivy.metrics import dp

def _файл_есть(имя):
    return bool(имя) and os.path.exists(имя)

def _цвет_по_имени(имя):
    if not имя: имя = "?"
    х = sum(ord(c) for c in имя)
    return ((х * 37 % 200 + 30) / 255.0, (х * 57 % 200 + 30) / 255.0, (х * 97 % 200 + 30) / 255.0, 1)


class КликабельнаяКартинка(ButtonBehavior, Widget):
    def __init__(self, source="", fit_mode="contain", **kwargs):
        kwargs.pop("fit_mode", None)
        super().__init__(**kwargs)
        self.fit_mode = fit_mode
        self._source = ""
        self._img = None
        self._lbl = None
        self.bind(pos=self._перерисовать, size=self._перерисовать)
        self.source = source

    @property
    def source(self): return self._source
    @source.setter
    def source(self, val):
        self._source = val or ""
        self._перерисовать()

    def _перерисовать(self, *a):
        self.canvas.before.clear()
        self.canvas.after.clear()
        if _файл_есть(self._source):
            if self._img is None:
                self._img = Image(source=self._source, pos=self.pos, size=self.size, allow_stretch=True, keep_ratio=True)
                self.add_widget(self._img)
            else:
                self._img.source = self._source
                self._img.pos = self.pos
                self._img.size = self.size
            if self._lbl and self._lbl.parent: self.remove_widget(self._lbl)
            return
        if self._img and self._img.parent: self.remove_widget(self._img)
        with self.canvas.before:
            Color(*_цвет_по_имени(self._source or "?"))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            Color(0, 0, 0, 0.25)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)), width=1.2)
            Color(1, 1, 1, 0.9)
            cx, cy = self.center
            r = min(self.width, self.height) * 0.18
            Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
        if self._lbl is None:
            self._lbl = Label(text="", font_size="13sp", bold=True, color=(0.08, 0.08, 0.1, 1))
        имя = os.path.basename(self._source or "?").split(".")[0][:8]
        self._lbl.text = имя
        self._lbl.pos = (self.x, self.y + self.height * 0.15)
        self._lbl.size = (self.width, self.height * 0.2)
        if self._lbl.parent is None: self.add_widget(self._lbl)


class ИгроваяКнопка(ButtonBehavior, BoxLayout):
    def __init__(self, text="", font_size="12sp", цвет_фона=(0.3, 0.5, 0.9, 1), color=(1, 1, 1, 1), on_release=None, markup=True, **kwargs):
        kwargs.pop("markup", None)
        super().__init__(**kwargs)
        self.цвет_фона = list(цвет_фона)
        self.color = tuple(color)
        self._нажат = False
        self._lbl = Label(text=text, font_size=font_size, bold=True, color=self.color, halign="center", valign="middle", markup=markup)
        self._lbl.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(self._lbl)
        if on_release: self.bind(on_release=on_release)
        self.bind(pos=self.обновить_канвас, size=self.обновить_канвас, state=self._на_состояние)
        self.обновить_канвас()

    @property
    def text(self): return self._lbl.text
    @text.setter
    def text(self, val): self._lbl.text = val or ""

    def _на_состояние(self, inst, val):
        self._нажат = (val == "down")
        self.обновить_канвас()

    def обновить_канвас(self, *a):
        self._lbl.color = self.color
        self.canvas.before.clear()
        self.canvas.after.clear()
        тень = dp(4) if not self._нажат else dp(1)
        y = self.y - тень
        with self.canvas.before:
            Color(0, 0, 0, 0.35)
            RoundedRectangle(pos=(self.x, y), size=self.size, radius=[dp(12)])
            Color(*self.цвет_фона)
            RoundedRectangle(pos=(self.x, self.y), size=self.size, radius=[dp(12)])
            Color(1, 1, 1, 0.18)
            RoundedRectangle(pos=(self.x + dp(4), self.y + self.height * 0.55), size=(self.width - dp(8), self.height * 0.35), radius=[dp(9)])
            Color(1, 1, 1, 0.25)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(12)), width=1.1)


class ИгроваяШкала(Widget):
    def __init__(self, цвет_заполнения=(0.98, 0.68, 0.2, 1), **kwargs):
        super().__init__(**kwargs)
        self.цвет_заполнения = цвет_заполнения
        self._доля = 0.0
        self.bind(pos=self._рисовать, size=self._рисовать)
        self._рисовать()

    def задать(self, доля, цвет=None):
        self._доля = max(0.0, min(1.0, float(доля)))
        if цвет is not None: self.цвет_заполнения = цвет
        self._рисовать()

    def _рисовать(self, *a):
        self.canvas.before.clear()
        self.canvas.after.clear()
        with self.canvas.before:
            Color(0, 0, 0, 0.45)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[self.height / 2])
        if self._доля > 0:
            with self.canvas.after:
                Color(*self.цвет_заполнения)
                RoundedRectangle(pos=(self.x + 1, self.y + 1), size=((self.width - 2) * self._доля, self.height - 2), radius=[(self.height - 2) / 2])


class КарточкаСКартинкой(ButtonBehavior, BoxLayout):
    def __init__(self, текст="", путь_фото="X.jpg", цвет_фона=(0.13, 0.15, 0.22, 1), цвет_рамки=(1, 1, 1, 0.2), цвет_текста=(1, 0.9, 0.65, 1), **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(72), padding=dp(6), spacing=dp(8), **kwargs)
        self.цвет_фона = list(цвет_фона)
        self.цвет_рамки = tuple(цвет_рамки)
        self.bind(pos=self._рисовать, size=self._рисовать)
        self._превью = КликабельнаяКартинка(source=путь_фото, size_hint=(None, 1), width=dp(56))
        self._текст = Label(text=текст, font_size="11sp", halign="left", valign="middle", color=tuple(цвет_текста), markup=True)
        self._текст.bind(size=lambda i, v: setattr(i, "text_size", v))
        self.add_widget(self._превью)
        self.add_widget(self._текст)
        self._рисовать()

    def _рисовать(self, *a):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.цвет_фона)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])
            Color(*self.цвет_рамки)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(12)), width=1.2)


class ЗданиеДеревни(ButtonBehavior, Widget):
    def __init__(self, здание_id="mine", размер=1, ур=1, цвет=(0.9, 0.6, 0.2, 1), фото="X.jpg", **kwargs):
        super().__init__(**kwargs)
        self.здание_id = здание_id
        self.размер = размер
        self.ур = ур
        self.цвет = tuple(цвет)
        self.фото = фото or "X.jpg"
        self.выделено = False
        self._img = None
        self._lbl = None
        self.bind(pos=self._рисовать, size=self._рисовать, state=self._на_состояние)
        self._рисовать()

    def _на_состояние(self, inst, val):
        self._рисовать()

    def выделить(self, да=True):
        self.выделено = да
        self._рисовать()

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.выделить(True)
            return super().on_touch_down(touch)
        return False

    def _рисовать(self, *a):
        self.canvas.before.clear()
        self.canvas.after.clear()
        w, h = self.size
        
        if _файл_есть(self.фото):
            if self._img is None:
                self._img = Image(source=self.фото, pos=self.pos, size=self.size, allow_stretch=True, keep_ratio=True)
                self.add_widget(self._img)
            else:
                self._img.pos = self.pos
                self._img.size = self.size
        else:
            if self._img and self._img.parent: self.remove_widget(self._img)
            with self.canvas.before:
                c = self.цвет
                Color(c[0]*0.8, c[1]*0.8, c[2]*0.8, 1)
                Triangle(points=[self.x + w*0.5, self.y + h*0.7, self.x + w, self.y + h*0.5, self.x + w*0.5, self.y + h*0.3])
                Triangle(points=[self.x + w*0.5, self.y + h*0.7, self.x + w*0.5, self.y + h*0.3, self.x, self.y + h*0.5])
                Color(c[0]*0.6, c[1]*0.6, c[2]*0.6, 1)
                wall_h = h * 0.4
                Triangle(points=[self.x, self.y + h*0.5, self.x + w*0.5, self.y + h*0.3, self.x + w*0.5, self.y + h*0.3 + wall_h])
                Triangle(points=[self.x, self.y + h*0.5, self.x + w*0.5, self.y + h*0.3 + wall_h, self.x, self.y + h*0.5 + wall_h])
                Color(c[0], c[1], c[2], 1)
                Triangle(points=[self.x + w, self.y + h*0.5, self.x + w*0.5, self.y + h*0.3, self.x + w*0.5, self.y + h*0.3 + wall_h])
                Triangle(points=[self.x + w, self.y + h*0.5, self.x + w*0.5, self.y + h*0.3 + wall_h, self.x + w, self.y + h*0.5 + wall_h])
                Color(min(1, c[0]*1.2), min(1, c[1]*1.2), min(1, c[2]*1.2), 1)
                Triangle(points=[self.x + w*0.5, self.y + h*0.7 + wall_h, self.x + w, self.y + h*0.5 + wall_h, self.x + w*0.5, self.y + h*0.3 + wall_h])
                Triangle(points=[self.x + w*0.5, self.y + h*0.7 + wall_h, self.x + w*0.5, self.y + h*0.3 + wall_h, self.x, self.y + h*0.5 + wall_h])

        if self.выделено:
            with self.canvas.after:
                Color(1, 0.9, 0.3, 0.8)
                Line(points=[self.x + w*0.5, self.y + h*0.7, self.x + w, self.y + h*0.5, self.x + w*0.5, self.y + h*0.3, self.x, self.y + h*0.5, self.x + w*0.5, self.y + h*0.7], width=2)

        if self._lbl is None:
            self._lbl = Label(text="", font_size="10sp", bold=True, color=(1, 1, 1, 1))
            self.add_widget(self._lbl)
        self._lbl.text = f"Ур.{self.ур}"
        self._lbl.pos = (self.x, self.y + h*0.1)
        self._lbl.size = (w, h * 0.2)


class ЮнитДеревни(Widget):
    """Визуальный юнит для рейда. Показывает картинку (voin.png) или цветной кружок."""
    def __init__(self, воин_id, фото="X.jpg", цвет=(1, 1, 1, 1), **kwargs):
        super().__init__(**kwargs)
        self.воин_id = воин_id
        self.фото = фото or "X.jpg"
        self.цвет = tuple(цвет)
        self.size_hint = (None, None)
        self._img = None
        self.bind(pos=self._рисовать, size=self._рисовать)
        self._рисовать()

    def _рисовать(self, *a):
        self.canvas.before.clear()
        self.canvas.after.clear()
        w, h = self.size
        
        if _файл_есть(self.фото):
            if self._img is None:
                self._img = Image(source=self.фото, pos=self.pos, size=self.size, allow_stretch=True, keep_ratio=True)
                self.add_widget(self._img)
            else:
                self._img.pos = self.pos
                self._img.size = self.size
        else:
            if self._img and self._img.parent: self.remove_widget(self._img)
            with self.canvas.before:
                Color(*self.цвет)
                Ellipse(pos=self.pos, size=self.size)
                Color(0, 0, 0, 0.5)
                Line(circle=(self.center_x, self.center_y, self.width/2), width=1.5)