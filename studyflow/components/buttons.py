from kivy.uix.button import Button
from kivy.metrics import dp


class PrimaryButton(Button):
    def __init__(self, text: str, palette, height: float = dp(44), **kwargs):
        super().__init__(
            text=text,
            size_hint_y=None,
            height=height,
            background_normal="",
            background_down="",
            background_color=palette.primary,
            color=(1, 1, 1, 1),
            bold=True,
            font_size="14sp",
            **kwargs,
        )


class AccentButton(Button):
    def __init__(self, text: str, palette, color=None, height: float = dp(42), **kwargs):
        super().__init__(
            text=text,
            size_hint_y=None,
            height=height,
            background_normal="",
            background_down="",
            background_color=color if color is not None else palette.accent,
            color=(1, 1, 1, 1),
            bold=True,
            font_size="13sp",
            **kwargs,
        )


class GhostButton(Button):
    def __init__(self, text: str, palette, height: float = dp(40), **kwargs):
        super().__init__(
            text=text,
            size_hint_y=None,
            height=height,
            background_normal="",
            background_down="",
            background_color=palette.card_border,
            color=palette.text_primary,
            font_size="13sp",
            **kwargs,
        )
