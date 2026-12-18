import re
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.core.clipboard import Clipboard

def clean_text(t):
    return re.sub(r"[^\x00-\x7Fа-яА-ЯёЁ«»—•\n\r\t ]+", "", str(t))

def make_card(sender, text, is_ai, notify_fn):
    card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=6, padding=[10, 8])
    card.bind(minimum_height=card.setter("height"))

    hdr = Label(
        text=f"[b]{sender}[/b]", markup=True, size_hint_y=None, height="24dp",
        color=(0.54, 0.20, 0.14, 1) if is_ai else (0.16, 0.29, 0.39, 1),
        halign="left", valign="middle", font_size="15sp"
    )
    hdr.bind(size=hdr.setter("text_size"))
    card.add_widget(hdr)

    safe = clean_text(text)
    chunks = [safe[i:i+1200] for i in range(0, len(safe), 1200)] or [""]
    for part in chunks:
        body = Label(
            text=part, size_hint_y=None, color=(0.169, 0.129, 0.094, 1),
            halign="left", valign="top", font_size="15sp"
        )
        body.bind(width=lambda inst, w: setattr(inst, "text_size", (max(w, 50), None)))
        body.bind(texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + 6))
        card.add_widget(body)

    if is_ai:
        bar = BoxLayout(size_hint_y=None, height="36dp", spacing=6)
        b_all = Button(text="Копировать всё", background_normal="", background_color=(0.35, 0.30, 0.25, 1), font_size="12sp")
        b_all.bind(on_release=lambda x, t=text: (Clipboard.copy(t), notify_fn("Весь ответ скопирован")))
        bar.add_widget(b_all)

        codes = re.findall(r"```(?:[a-zA-Z0-9_-]*)\n(.*?)```", text, re.DOTALL)
        if codes:
            pure = "\n\n".join(c.strip() for c in codes)
            b_code = Button(text="Копировать КОД", background_normal="", background_color=(0.18, 0.45, 0.22, 1), bold=True, font_size="12sp")
            b_code.bind(on_release=lambda x, c=pure: (Clipboard.copy(c), notify_fn("Чистый код скопирован!")))
            bar.add_widget(b_code)
        card.add_widget(bar)
    return card
