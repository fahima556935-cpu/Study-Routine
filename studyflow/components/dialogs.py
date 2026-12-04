from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.metrics import dp
from studyflow.components.buttons import PrimaryButton, GhostButton


def show_alert_popup(title: str, message: str, palette):
    content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
    lbl = Label(
        text=message,
        color=palette.text_primary,
        font_size="14sp",
        halign="center",
        valign="middle",
    )
    lbl.bind(size=lambda w, *_: setattr(w, "text_size", (w.width * 0.92, None)))
    popup = Popup(
        title=title,
        content=content,
        size_hint=(0.88, 0.36),
        background_color=palette.card_bg,
    )
    content.add_widget(lbl)
    content.add_widget(PrimaryButton("OK", palette, height=dp(42), on_press=lambda *_: popup.dismiss()))
    popup.open()


def show_confirm_popup(title: str, message: str, on_confirm, palette):
    content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
    lbl = Label(
        text=message,
        color=palette.text_primary,
        font_size="14sp",
        halign="center",
        valign="middle",
    )
    lbl.bind(size=lambda w, *_: setattr(w, "text_size", (w.width * 0.92, None)))
    popup = Popup(
        title=title,
        content=content,
        size_hint=(0.88, 0.38),
        background_color=palette.card_bg,
    )
    row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(10))

    def _yes(*_):
        popup.dismiss()
        on_confirm()

    row.add_widget(GhostButton("Cancel", palette, height=dp(42), on_press=lambda *_: popup.dismiss()))
    row.add_widget(PrimaryButton("Confirm", palette, height=dp(42), on_press=_yes))
    content.add_widget(lbl)
    content.add_widget(row)
    popup.open()
