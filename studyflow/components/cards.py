from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.textinput import TextInput
from kivy.metrics import dp


class SurfaceCard(BoxLayout):
    def __init__(self, palette, padding=dp(14), spacing=dp(8), **kwargs):
        super().__init__(
            orientation="vertical",
            padding=padding,
            spacing=spacing,
            size_hint_y=None,
            **kwargs,
        )
        self.palette = palette
        self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            self._bg_color = Color(*palette.card_bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
            self._border_color = Color(*palette.card_border)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(14)), width=1)
        self.bind(pos=self._sync_canvas, size=self._sync_canvas)

    def _sync_canvas(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(14))


class SectionTitle(Label):
    def __init__(self, text: str, palette, font_size: str = "17sp", **kwargs):
        super().__init__(
            text=text,
            font_size=font_size,
            bold=True,
            color=palette.text_primary,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(28),
            **kwargs,
        )
        self.bind(size=self._update_text_size)

    def _update_text_size(self, *_):
        self.text_size = (self.width, None)


class StyledInput(TextInput):
    def __init__(self, palette, hint: str = "", text: str = "", multiline: bool = False, height: float = dp(44), **kwargs):
        super().__init__(
            hint_text=hint,
            text=text,
            multiline=multiline,
            size_hint_y=None,
            height=height,
            background_normal="",
            background_active="",
            background_color=palette.input_bg,
            foreground_color=palette.text_primary,
            hint_text_color=palette.text_muted,
            cursor_color=palette.accent,
            padding=[dp(12), dp(10)],
            font_size="14sp",
            **kwargs,
        )


class MetricBar(BoxLayout):
    def __init__(self, label: str, value_text: str, ratio: float, palette, bar_color=None, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(4), size_hint_y=None, height=dp(44), **kwargs)
        top = BoxLayout(size_hint_y=None, height=dp(20))
        top.add_widget(Label(text=label, color=palette.text_secondary, font_size="12sp", halign="left"))
        top.add_widget(Label(text=value_text, color=palette.text_primary, font_size="12sp", bold=True, halign="right"))
        top.children[1].bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))
        top.children[0].bind(size=lambda w, *_: setattr(w, "text_size", (w.width, None)))

        pb = ProgressBar(
            max=100,
            value=max(0.0, min(100.0, ratio * 100.0)),
            size_hint_y=None,
            height=dp(12),
        )
        self.add_widget(top)
        self.add_widget(pb)
