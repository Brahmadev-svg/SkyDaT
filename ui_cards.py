import os
import re
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.core.clipboard import Clipboard

# Жёстко берём упакованный в APK DejaVuSans.ttf по абсолютному пути рядом с main.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_local_font = os.path.join(BASE_DIR, "DejaVuSans.ttf")
FONT_FILE = _local_font if os.path.exists(_local_font) else "DejaVuSans.ttf"

# Проверенные глифы из DejaVuSans.ttf (ни одного пустого квадрата!)
QUICK_SYMBOLS = [
    "Ѣ", "ѣ", "Ѧ", "Ѫ", "Ѳ", "Ѵ", "۞", "☸",
    "☀", "☽", "★", "✦", "❖", "❀", "✿", "⚛",
    "♥", "⚡", "☯", "∞", "⚜", "⚔", "♫", "✓"
]

EMOJI_FALLBACK = {
    "✨": "✦", "🌟": "★", "💫": "✧", "⭐": "★",
    "🌞": "☀", "🔥": "⚡", "🌊": "≈", "💧": "❖",
    "🌿": "✿", "🌸": "❀", "🌺": "✿", "💎": "❖",
    "🐍": "∿", "🐉": "۞", "🧭": "☸", "📜": "≡",
    "🙏": "☸", "🙏🏼": "☸", "❤️": "♥", "💖": "♥",
    "💙": "♥", "🕊": "☮", "👋": "✦", "😊": "☺",
    "😄": "☺", "😉": "☺", "🤔": "?", "👍": "✓",
    "✅": "✓", "❌": "✕", "⚠": "!", "🚀": "▲",
}


def clean_text(t):
    s = str(t)
    for em, repl in EMOJI_FALLBACK.items():
        s = s.replace(em, repl)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufe00-\ufe0f]", "", s)
    s = "".join(ch if ord(ch) <= 0xFFFF else "❖" for ch in s)
    return s


class SelectableText(TextInput):
    def __init__(self, **kwargs):
        kwargs.setdefault("readonly", True)
        kwargs.setdefault("allow_copy", True)
        kwargs.setdefault("use_bubble", True)
        kwargs.setdefault("use_handles", True)
        kwargs.setdefault("selection_color", (0.85, 0.55, 0.25, 0.45))
        kwargs.setdefault("cursor_color", (0.54, 0.20, 0.14, 1))
        super().__init__(**kwargs)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.focus = True
        return super().on_touch_down(touch)


def build_symbol_drawer(target_entry):
    drawer = BoxLayout(
        orientation="vertical",
        size_hint_y=None,
        height=0,
        opacity=0,
        disabled=True,
        spacing=4,
        padding=[2, 2],
    )
    rows = [QUICK_SYMBOLS[:8], QUICK_SYMBOLS[8:16], QUICK_SYMBOLS[16:24]]
    for row_syms in rows:
        row = BoxLayout(size_hint_y=None, height="38dp", spacing=3)
        for sym in row_syms:
            btn = Button(
                text=sym,
                font_name=FONT_FILE,
                background_normal="",
                background_color=(0.94, 0.90, 0.84, 1),
                color=(0.17, 0.13, 0.09, 1),
                font_size="18sp",
            )
            btn.bind(on_press=lambda x, s=sym: target_entry.insert_text(s))
            row.add_widget(btn)
        drawer.add_widget(row)
    return drawer


def make_card(sender, text, is_ai, notify_fn):
    card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=6, padding=[10, 8])
    card.bind(minimum_height=card.setter("height"))

    hdr = Label(
        text=f"[b]{sender}[/b]",
        markup=True,
        font_name=FONT_FILE,
        size_hint_y=None,
        height="24dp",
        color=(0.54, 0.20, 0.14, 1) if is_ai else (0.16, 0.29, 0.39, 1),
        halign="left",
        valign="middle",
        font_size="15sp",
    )
    hdr.bind(size=hdr.setter("text_size"))
    card.add_widget(hdr)

    safe = clean_text(text)
    chunks = [safe[i:i + 1500] for i in range(0, len(safe), 1500)] or [""]
    body_widgets = []

    for part in chunks:
        body = SelectableText(
            text=part,
            font_name=FONT_FILE,
            size_hint_y=None,
            background_normal="",
            background_color=(0.98, 0.96, 0.93, 1) if is_ai else (0.93, 0.95, 0.97, 1),
            foreground_color=(0.169, 0.129, 0.094, 1),
            font_size="15sp",
            padding=[8, 6],
        )
        body.bind(minimum_height=body.setter("height"))
        body_widgets.append(body)
        card.add_widget(body)

    def copy_smart(instance):
        selected = "\n".join(w.selection_text for w in body_widgets if w.selection_text).strip()
        if selected:
            Clipboard.copy(selected)
            notify_fn("Выделенный фрагмент скопирован!")
        else:
            Clipboard.copy(text)
            notify_fn("Весь ответ скопирован")

    if is_ai:
        bar = BoxLayout(size_hint_y=None, height="40dp", spacing=6)
        b_copy = Button(
            text="Копировать",
            font_name=FONT_FILE,
            background_normal="",
            background_color=(0.35, 0.30, 0.25, 1),
            font_size="13sp",
        )
        b_copy.bind(on_press=copy_smart)
        bar.add_widget(b_copy)

        codes = re.findall(r"```(?:[a-zA-Z0-9_-]*)\n(.*?)```", text, re.DOTALL)
        if codes:
            pure = "\n\n".join(c.strip() for c in codes)
            b_code = Button(
                text="Копировать КОД",
                font_name=FONT_FILE,
                background_normal="",
                background_color=(0.18, 0.45, 0.22, 1),
                bold=True,
                font_size="13sp",
            )
            b_code.bind(on_press=lambda x, c=pure: (Clipboard.copy(c), notify_fn("Чистый код скопирован!")))
            bar.add_widget(b_code)
        card.add_widget(bar)

    return card
