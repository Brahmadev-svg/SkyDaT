import os
import re
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.core.clipboard import Clipboard

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_local_font = os.path.join(BASE_DIR, "DejaVuSans.ttf")
FONT_FILE = _local_font if os.path.exists(_local_font) else "DejaVuSans.ttf"

def _pick_sys_font(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    return FONT_FILE

FONT_RUNIC = _pick_sys_font([
    os.path.join(BASE_DIR, "NotoSansRunic-Regular.ttf"),
    "/system/fonts/NotoSansRunic-Regular.ttf",
])
FONT_DEVA = _pick_sys_font([
    os.path.join(BASE_DIR, "NotoSansDevanagari-VF.ttf"),
    "/system/fonts/NotoSansDevanagari-VF.ttf",
    "/system/fonts/NotoSansDevanagari-Regular.ttf",
])

# DejaVuSans.ttf уже содержит кириллицу, Буквицу, Руны (вшитые через fontTools), ✡, Ψ, ♥, ☸ и др.
TAB_BUKVITSA = [
    ("Ѣ", FONT_FILE), ("ѣ", FONT_FILE), ("Ꙁ", FONT_FILE), ("ꙋ", FONT_FILE),
    ("ɣ", FONT_FILE), ("Ѧ", FONT_FILE), ("Ѫ", FONT_FILE), ("Ѿ", FONT_FILE),
    ("ѿ", FONT_FILE), ("Ѳ", FONT_FILE), ("Ѵ", FONT_FILE), ("Ѡ", FONT_FILE),
    ("ѡ", FONT_FILE), ("Ѥ", FONT_FILE), ("ѥ", FONT_FILE), ("Ѭ", FONT_FILE),
    ("ѭ", FONT_FILE), ("Ѩ", FONT_FILE), ("ѩ", FONT_FILE), ("Ї", FONT_FILE),
    ("Ѯ", FONT_FILE), ("Ѱ", FONT_FILE), ("✡", FONT_FILE), ("Ψ", FONT_FILE),
]

TAB_RUNIC = [
    ("ᚠ", FONT_RUNIC), ("ᚢ", FONT_RUNIC), ("ᚦ", FONT_RUNIC), ("ᚨ", FONT_RUNIC),
    ("ᚱ", FONT_RUNIC), ("ᚲ", FONT_RUNIC), ("ᚷ", FONT_RUNIC), ("ᚹ", FONT_RUNIC),
    ("ᚺ", FONT_RUNIC), ("ᚾ", FONT_RUNIC), ("ᛁ", FONT_RUNIC), ("ᛃ", FONT_RUNIC),
    ("ᛇ", FONT_RUNIC), ("ᛈ", FONT_RUNIC), ("ᛉ", FONT_RUNIC), ("ᛊ", FONT_RUNIC),
    ("ᛏ", FONT_RUNIC), ("ᛒ", FONT_RUNIC), ("ᛖ", FONT_RUNIC), ("ᛗ", FONT_RUNIC),
    ("ᛚ", FONT_RUNIC), ("ᛜ", FONT_RUNIC), ("ᛞ", FONT_RUNIC), ("ᛟ", FONT_RUNIC),
]

TAB_SACRED = [
    ("✡", FONT_FILE), ("Ψ", FONT_FILE), ("♥", FONT_FILE), ("ॐ", FONT_DEVA),
    ("☸", FONT_FILE), ("☯", FONT_FILE), ("⚛", FONT_FILE), ("☀", FONT_FILE),
    ("☽", FONT_FILE), ("★", FONT_FILE), ("✦", FONT_FILE), ("❖", FONT_FILE),
    ("❀", FONT_FILE), ("✿", FONT_FILE), ("⚡", FONT_FILE), ("∞", FONT_FILE),
    ("⚜", FONT_FILE), ("⚔", FONT_FILE), ("♫", FONT_FILE), ("✓", FONT_FILE),
    ("☮", FONT_FILE), ("✺", FONT_FILE), ("✥", FONT_FILE), ("✦", FONT_FILE),
]

EMOJI_FALLBACK = {
    "✨": "✦", "🌟": "★", "💫": "✧", "⭐": "★",
    "🌞": "☀", "🔥": "⚡", "🌊": "≈", "💧": "❖",
    "🌿": "✿", "🌸": "❀", "🌺": "✿", "💎": "❖",
    "🐍": "∿", "🐉": "✦", "🧭": "☸", "📜": "≡",
    "🙏": "☸", "🙏🏼": "☸", "❤️": "♥", "💖": "♥",
    "💙": "♥", "🕊": "☮", "👋": "✦", "😊": "☺",
    "😄": "☺", "😉": "☺", "🤔": "?", "👍": "✓",
    "✅": "✓", "❌": "✕", "⚠": "!", "🚀": "▲",
    "❤️‍🔥": "♥", "♥️": "♥", "🤍": "♥",
    "🔱": "Ψ", "🕉": "ॐ", "🔯": "✡",
}


def clean_text(t):
    s = str(t)
    for em, repl in EMOJI_FALLBACK.items():
        s = s.replace(em, repl)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufe00-\ufe0f]", "", s)
    return s


def pick_font_for_entry(text):
    """Переключает шрифт поля ввода: для всего, кроме чистого деванагари (ॐ), держим единый DejaVuSans.ttf (в который вшиты руны)."""
    if not text:
        return FONT_FILE
    for ch in reversed(text):
        if ch in (" ", "\n", "\t", "᛬", "᛫"):
            continue
        cp = ord(ch)
        if 0x0900 <= cp <= 0x097F:
            return FONT_DEVA
        return FONT_FILE
    return FONT_FILE


def split_mixed_segments(text):
    """Разбивает текст на сегменты: деванагари (ॐ) отдельно, всё остальное (кириллица, Буквица, Руны, символы) — в DejaVuSans.ttf."""
    if not text:
        return [("", FONT_FILE)]
    segments = []
    curr_chars = []
    curr_font = None

    for ch in text:
        cp = ord(ch)
        if 0x0900 <= cp <= 0x097F:
            f = FONT_DEVA
        elif ch.isspace() or ch in ".,!?;:-—()«»\"'/•·*":
            f = curr_font or FONT_FILE
        else:
            f = FONT_FILE

        if curr_font is None:
            curr_font = f
            curr_chars.append(ch)
        elif f == curr_font:
            curr_chars.append(ch)
        else:
            segments.append(("".join(curr_chars), curr_font))
            curr_chars = [ch]
            curr_font = f

    if curr_chars:
        segments.append(("".join(curr_chars), curr_font or FONT_FILE))
    return segments


class SelectableText(TextInput):
    def __init__(self, **kwargs):
        kwargs.setdefault("readonly", True)
        kwargs.setdefault("allow_copy", True)
        kwargs.setdefault("use_bubble", True)
        kwargs.setdefault("use_handles", True)
        kwargs.setdefault("selection_color", (0.85, 0.55, 0.25, 0.45))
        kwargs.setdefault("cursor_color", (0.54, 0.20, 0.14, 1))
        if "text" in kwargs and kwargs["text"] in _GLYPH_PATCH: kwargs["text"] = _GLYPH_PATCH[kwargs["text"]]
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
        spacing=3,
        padding=[2, 2],
    )

    tabs_bar = BoxLayout(size_hint_y=None, height="32dp", spacing=3)
    grid_box = BoxLayout(orientation="vertical", size_hint_y=None, height="134dp", spacing=3)

    tabs = [
        ("ѦꙀɣѣ", FONT_FILE, TAB_BUKVITSA),
        ("ᛉᛟᛉ", FONT_RUNIC, TAB_RUNIC),
        ("ॐ  ✡", FONT_FILE, TAB_SACRED),
    ]
    tab_btns = []

    def do_backspace(instance):
        if target_entry.selection_text:
            target_entry.delete_selection()
        else:
            target_entry.do_backspace()

    def render_tab(idx):
        for i, tb in enumerate(tab_btns):
            tb.background_color = (0.54, 0.20, 0.14, 1) if i == idx else (0.35, 0.26, 0.20, 1)
        grid_box.clear_widgets()
        items = tabs[idx][2]
        cols = 8
        rows = [items[r:r + cols] for r in range(0, len(items), cols)]
        for row_items in rows:
            row = BoxLayout(size_hint_y=None, height="31dp", spacing=3)
            for sym, fnt in row_items:
                btn = Button(
                    text=sym,
                    font_name=fnt,
                    background_normal="",
                    background_color=(0.94, 0.90, 0.84, 1),
                    color=(0.17, 0.13, 0.09, 1),
                    font_size="16sp",
                )
                btn.bind(on_press=lambda x, s=sym: target_entry.insert_text(s))
                row.add_widget(btn)
            grid_box.add_widget(row)

        bottom_row = BoxLayout(size_hint_y=None, height="32dp", spacing=3)
        left_keys = [
            ("᛬", FONT_RUNIC, "᛬"),
            ("᛫", FONT_RUNIC, "᛫"),
            ("✡", FONT_FILE, "✡"),
        ]
        for label, fnt, val in left_keys:
            b = Button(
                text=label,
                font_name=fnt,
                size_hint_x=1,
                background_normal="",
                background_color=(0.94, 0.90, 0.84, 1),
                color=(0.17, 0.13, 0.09, 1),
                font_size="16sp",
            )
            b.bind(on_press=lambda x, s=val: target_entry.insert_text(s))
            bottom_row.add_widget(b)

        btn_space = Button(
            text="␣",
            font_name=FONT_FILE,
            size_hint_x=2,
            background_normal="",
            background_color=(0.88, 0.83, 0.75, 1),
            color=(0.17, 0.13, 0.09, 1),
            font_size="17sp",
            bold=True,
        )
        btn_space.bind(on_press=lambda x: target_entry.insert_text(" "))
        bottom_row.add_widget(btn_space)

        right_keys = [
            ("Ψ", FONT_FILE, "Ψ"),
            ("♥", FONT_FILE, "♥"),
        ]
        for label, fnt, val in right_keys:
            b = Button(
                text=label,
                font_name=fnt,
                size_hint_x=1,
                background_normal="",
                background_color=(0.94, 0.90, 0.84, 1),
                color=(0.17, 0.13, 0.09, 1),
                font_size="16sp",
            )
            b.bind(on_press=lambda x, s=val: target_entry.insert_text(s))
            bottom_row.add_widget(b)

        btn_del = Button(
            text="⌫",
            font_name=FONT_FILE,
            size_hint_x=1,
            background_normal="",
            background_color=(0.65, 0.18, 0.15, 1),
            color=(1, 1, 1, 1),
            font_size="17sp",
            bold=True,
        )
        btn_del.bind(on_press=do_backspace)
        bottom_row.add_widget(btn_del)

        grid_box.add_widget(bottom_row)

    for idx, (title, tfont, _) in enumerate(tabs):
        if idx == 2:
            tb = Button(
                text="",
                background_normal="",
                background_color=(0.35, 0.26, 0.20, 1),
            )
            inner_lbl = BoxLayout(orientation="horizontal", padding=[6, 0], spacing=4)
            lbl_om = Label(text="ॐ", font_name=FONT_DEVA, font_size="16sp", bold=True)
            lbl_hex = Label(text="✡", font_name=FONT_FILE, font_size="16sp")
            inner_lbl.add_widget(lbl_om)
            inner_lbl.add_widget(lbl_hex)
            tb.add_widget(inner_lbl)
            tb.bind(size=lambda inst, val, box=inner_lbl: (setattr(box, "size", val), setattr(box, "pos", inst.pos)))
            tb.bind(pos=lambda inst, val, box=inner_lbl: setattr(box, "pos", val))
        else:
            tb = Button(
                text=title,
                font_name=tfont,
                background_normal="",
                background_color=(0.35, 0.26, 0.20, 1),
                font_size="15sp",
                bold=True,
            )
        tb.bind(on_press=lambda x, i=idx: render_tab(i))
        tab_btns.append(tb)
        tabs_bar.add_widget(tb)

    drawer.add_widget(tabs_bar)
    drawer.add_widget(grid_box)
    render_tab(0)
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
    segments = split_mixed_segments(safe)
    body_widgets = []

    for seg_text, seg_font in segments:
        if not seg_text.strip() and len(segments) > 1:
            continue
        chunks = [seg_text[i:i + 1500] for i in range(0, len(seg_text), 1500)] or [""]
        for part in chunks:
            body = SelectableText(
                text=part,
                font_name=seg_font,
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
