from kivy.graphics import Color, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.metrics import dp

NAV_ITEMS = [
    ("dashboard", "Home"),
    ("routine", "Routine"),
    ("study", "Study"),
    ("analytics", "Analytics"),
    ("profile", "Profile"),
]


class BottomNavBar(BoxLayout):
    def __init__(self, active_screen: str, on_select, palette, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(58),
            padding=[dp(6), dp(6)],
            spacing=dp(6),
            **kwargs,
        )
        with self.canvas.before:
            Color(*palette.bg_secondary)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

        for screen_name, label in NAV_ITEMS:
            selected = screen_name == active_screen
            btn = Button(
                text=label,
                background_normal="",
                background_down="",
                background_color=palette.primary if selected else palette.card_bg,
                color=(1, 1, 1, 1) if selected else palette.text_secondary,
                bold=selected,
                font_size="12sp",
            )
            btn.bind(on_press=lambda _, target=screen_name: on_select(target))
            self.add_widget(btn)

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
