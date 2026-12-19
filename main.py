import os, json, threading, base64, time
from datetime import datetime
from kivy.config import Config
Config.set("kivy", "keyboard_mode", "system")

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.image import Image
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle, Rectangle, Line
from kivy.metrics import dp
from kivy.utils import platform
import requests
import certifi

from ui_cards import (
    FONT_FILE,
    FONT_RUNIC,
    FONT_DEVA,
    make_card,
    build_symbol_drawer,
    pick_font_for_entry,
    clean_text,
)

Window.softinput_mode = "below_target"

BG_PAGE = (0.961, 0.941, 0.894, 1)
BG_HEADER = (0.490, 0.165, 0.125, 1)
BG_BAR = (0.985, 0.975, 0.945, 1)
INK_DARK = (0.145, 0.105, 0.085, 1)
INK_LIGHT = (0.985, 0.968, 0.925, 1)
GOLD = (0.78, 0.56, 0.18, 1)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
WORK_DIR = "/storage/emulated/0/Documents/interdat" if platform == "android" else os.path.join(os.path.expanduser("~"), "interdat")
CONFIG_PATH = os.path.join(WORK_DIR, "config.json")
CACHE_DIR = os.path.join(APP_DIR, "picked_cache")
BORDER_PATH = os.path.join(APP_DIR, "border.png")
SEND_BTN_PATH = os.path.join(APP_DIR, "Zvezdasendbuton.png")

# Список открытых шлюзов, работающих БЕЗ ключей и регистрации по всему миру
FREE_GATEWAYS = [
    {
        "name": "Pollinations-Free",
        "url": "https://text.pollinations.ai/openai",
        "key": "dummy",
        "model": "openai",
        "vision": True,
        "timeout": 45,
    },
    {
        "name": "Kilo-Auto",
        "url": "https://ai-gateway.kilo.ai/api/v1/chat/completions",
        "key": "",
        "model": "kilo-auto/free",
        "vision": False,
        "timeout": 45,
    },
    {
        "name": "LLM7-Fast",
        "url": "https://api.llm7.io/v1/chat/completions",
        "key": "unused",
        "model": "fast",
        "vision": False,
        "timeout": 45,
    },
    {
        "name": "LLM7-Default",
        "url": "https://api.llm7.io/v1/chat/completions",
        "key": "unused",
        "model": "default",
        "vision": False,
        "timeout": 45,
    },
    {
        "name": "OVH-Qwen",
        "url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",
        "key": "",
        "model": "Qwen2.5-Coder-32B-Instruct",
        "vision": False,
        "timeout": 45,
    },
    {
        "name": "OVH-Llama",
        "url": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",
        "key": "",
        "model": "Meta-Llama-3_3-70B-Instruct",
        "vision": False,
        "timeout": 45,
    },
]

# Провайдеры для режима «Свой ключ» (если пользователь ввёл свой токен в кнопке «Ключ»)
CUSTOM_PROVIDERS = [
    ("Pollinations (gen.pollinations.ai)", "https://gen.pollinations.ai/v1/chat/completions", "openai"),
    ("OpenRouter (openrouter.ai)", "https://openrouter.ai/api/v1/chat/completions", "openrouter/auto"),
    ("Groq (api.groq.com)", "https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile"),
    ("Google Gemini (OpenAI-шлюз)", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-2.5-flash"),
    ("Mistral AI (api.mistral.ai)", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest"),
    ("DeepSeek (api.deepseek.com)", "https://api.deepseek.com/v1/chat/completions", "deepseek-chat"),
    ("OpenAI (api.openai.com)", "https://api.openai.com/v1/chat/completions", "gpt-4o-mini"),
    ("Kilo Gateway (ai-gateway.kilo.ai)", "https://ai-gateway.kilo.ai/api/v1/chat/completions", "kilo-auto/efficient"),
]

DEFAULT_CFG = {
    "api_url": "https://gen.pollinations.ai/v1/chat/completions",
    "api_key": "",
    "model": "openai",
    "preferred_gateway": "AUTO",
    "horde_url": "https://oai.aihorde.net/v1/chat/completions",
    "horde_models_url": "https://oai.aihorde.net/v1/models",
    "horde_key": "0000000000",
    "system_prompt": (
        "Ты — живой, мудрый и доброжелательный собеседник по имени АС (Абсолютное Сознание) "
        "в приложении SkyDaT, созданном ДживанМукта Брахмадевом. "
        "Отвечай по делу, глубоко, но простым и ясным человеческим языком. "
        "В русском тексте всегда используй букву «ё». "
        "Не используй цветные эмодзи — вместо них при необходимости ставь символы: "
        "☀ ☽ ★ ✦ ❖ ❀ ✿ ⚛ ♥ ⚡ ☯ ∞ ⚜ ⚔ ♫ ✓ ☸ Ѣ ѣ."
    ),
}


def load_config():
    try:
        os.makedirs(WORK_DIR, exist_ok=True)
    except Exception:
        pass
    if not os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_CFG, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = dict(DEFAULT_CFG)
            cfg.update({k: v for k, v in data.items() if v is not None})
            return cfg
    except Exception:
        pass
    return dict(DEFAULT_CFG)


def save_config(cfg):
    try:
        os.makedirs(WORK_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


class BorderFrame(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*BG_PAGE)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        with self.canvas.after:
            Color(1, 1, 1, 1)
            self.top_rect = Rectangle()
            self.bot_rect = Rectangle()
            self.left_rect = Rectangle()
            self.right_rect = Rectangle()
        self._load_border_textures()
        self.bind(pos=self._update_frame, size=self._update_frame)

    def _load_border_textures(self):
        if not os.path.exists(BORDER_PATH):
            return
        try:
            img = Image(source=BORDER_PATH)
            tex = img.texture
            if not tex:
                return
            w, h = tex.size
            band = max(12, int(min(w, h) * 0.048))
            self.top_rect.texture = tex.get_region(0, h - band, w, band)
            self.bot_rect.texture = tex.get_region(0, 0, w, band)
            self.left_rect.texture = tex.get_region(0, band, band, h - 2 * band)
            self.right_rect.texture = tex.get_region(w - band, band, band, h - 2 * band)
        except Exception:
            pass

    def _update_frame(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
        bw = dp(16)
        x, y, w, h = self.x, self.y, self.width, self.height
        self.top_rect.pos = (x, y + h - bw)
        self.top_rect.size = (w, bw)
        self.bot_rect.pos = (x, y)
        self.bot_rect.size = (w, bw)
        self.left_rect.pos = (x, y + bw)
        self.left_rect.size = (bw, max(0, h - 2 * bw))
        self.right_rect.pos = (x + w - bw, y + bw)
        self.right_rect.size = (bw, max(0, h - 2 * bw))


class InstantButton(Button):
    def __init__(self, bg_color=(0.3, 0.3, 0.3, 1), radius=8, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bg_color = bg_color
        self.radius = dp(radius)
        with self.canvas.before:
            self.c_inst = Color(*self.bg_color)
            self.r_inst = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *args):
        self.r_inst.pos = self.pos
        self.r_inst.size = self.size

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and not self.disabled:
            self.c_inst.rgba = (
                min(1, self.bg_color[0] + 0.14),
                min(1, self.bg_color[1] + 0.14),
                min(1, self.bg_color[2] + 0.14),
                self.bg_color[3],
            )
            Clock.schedule_once(lambda dt: setattr(self.c_inst, "rgba", self.bg_color), 0.12)
            self.dispatch("on_release")
            return True
        return super().on_touch_down(touch)


class StarSendButton(FloatLayout):
    def __init__(self, on_press_cb, **kwargs):
        super().__init__(**kwargs)
        self.on_press_cb = on_press_cb
        self.disabled = False
        if os.path.exists(SEND_BTN_PATH):
            self.img = Image(source=SEND_BTN_PATH, fit_mode="contain", pos_hint={"center_x": 0.5, "center_y": 0.5})
            self.add_widget(self.img)
        else:
            self.lbl = Label(text="✦", font_name=FONT_FILE, font_size=dp(26), color=BG_HEADER, pos_hint={"center_x": 0.5, "center_y": 0.5})
            self.add_widget(self.lbl)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and not self.disabled:
            self.opacity = 0.65
            Clock.schedule_once(lambda dt: setattr(self, "opacity", 1.0), 0.15)
            if self.on_press_cb:
                self.on_press_cb()
            return True
        return super().on_touch_down(touch)


class SkyDaTApp(App):
    def build(self):
        self.title = "SkyDaT — Живой Чат с ИИ"
        self.cfg = load_config()
        self.history = [{"role": "system", "content": self.cfg["system_prompt"]}]
        self.attached_file = None
        self.drawer_open = False

        root = BorderFrame(orientation="vertical", padding=[dp(18), dp(18), dp(18), dp(18)], spacing=dp(6))

        # ВЕРХНЯЯ ПАНЕЛЬ
        hdr = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4), padding=[dp(4), dp(4), dp(4), dp(4)])
        with hdr.canvas.before:
            Color(*BG_HEADER)
            self.hdr_bg = RoundedRectangle(pos=hdr.pos, size=hdr.size, radius=[dp(10)])
        hdr.bind(pos=lambda w, v: setattr(self.hdr_bg, "pos", v), size=lambda w, v: setattr(self.hdr_bg, "size", v))

        btn_reset = InstantButton(text="СБРОС", font_name=FONT_FILE, font_size=dp(11.5), bold=True, color=INK_LIGHT, bg_color=(0.24, 0.52, 0.34, 1), size_hint_x=0.19)
        btn_reset.bind(on_release=lambda *a: self.reset_chat())

        btn_file = InstantButton(text="+Файл", font_name=FONT_FILE, font_size=dp(11.5), bold=True, color=INK_LIGHT, bg_color=(0.76, 0.48, 0.16, 1), size_hint_x=0.19)
        btn_file.bind(on_release=lambda *a: self.pick_file())

        btn_paste = InstantButton(text="Вставить", font_name=FONT_FILE, font_size=dp(11.5), bold=True, color=INK_LIGHT, bg_color=(0.45, 0.25, 0.18, 1), size_hint_x=0.22)
        btn_paste.bind(on_release=lambda *a: self.paste_clip())

        btn_key = InstantButton(text="Ключ", font_name=FONT_FILE, font_size=dp(11.5), bold=True, color=INK_LIGHT, bg_color=(0.20, 0.42, 0.55, 1), size_hint_x=0.19)
        btn_key.bind(on_release=lambda *a: self.show_key_dialog())

        btn_about = InstantButton(text="Автор", font_name=FONT_FILE, font_size=dp(11.5), bold=True, color=INK_LIGHT, bg_color=(0.36, 0.18, 0.44, 1), size_hint_x=0.21)
        btn_about.bind(on_release=lambda *a: self.show_about())

        for b in (btn_reset, btn_file, btn_paste, btn_key, btn_about):
            hdr.add_widget(b)
        root.add_widget(hdr)

        # ЛЕНТА ЧАТА
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=[dp(2), dp(4), dp(2), dp(8)])
        self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
        self.scroll.add_widget(self.chat_box)
        root.add_widget(self.scroll)

        # ПАНЕЛЬ ПРИКРЕПЛЁННОГО ФАЙЛА (скрыта по умолчанию)
        self.file_bar = BoxLayout(size_hint_y=None, height=dp(32), padding=[dp(8), dp(2), dp(8), dp(2)], spacing=dp(6))
        with self.file_bar.canvas.before:
            Color(0.88, 0.82, 0.68, 1)
            self.fb_bg = RoundedRectangle(pos=self.file_bar.pos, size=self.file_bar.size, radius=[dp(6)])
        self.file_bar.bind(pos=lambda w, v: setattr(self.fb_bg, "pos", v), size=lambda w, v: setattr(self.fb_bg, "size", v))
        self.file_lbl = Label(text="", font_name=FONT_FILE, font_size=dp(12), color=INK_DARK, halign="left", valign="middle")
        self.file_lbl.bind(size=lambda w, v: setattr(w, "text_size", v))
        btn_unfile = InstantButton(text="✕", font_name=FONT_FILE, font_size=dp(13), bold=True, color=INK_LIGHT, bg_color=(0.68, 0.20, 0.18, 1), size_hint=(None, None), size=(dp(28), dp(26)))
        btn_unfile.bind(on_release=lambda *a: self.clear_attachment())
        self.file_bar.add_widget(self.file_lbl)
        self.file_bar.add_widget(btn_unfile)

        # ПАНЕЛЬ ВВОДА
        inp_bar = BoxLayout(size_hint_y=None, height=dp(66), spacing=dp(6), padding=[dp(6), dp(5), dp(6), dp(5)])
        with inp_bar.canvas.before:
            Color(*BG_BAR)
            self.ib_bg = RoundedRectangle(pos=inp_bar.pos, size=inp_bar.size, radius=[dp(12)])
            Color(*GOLD)
            self.ib_line = Line(rounded_rectangle=(inp_bar.x, inp_bar.y, inp_bar.width, inp_bar.height, dp(12)), width=1.2)
        inp_bar.bind(pos=self._upd_inp_bar, size=self._upd_inp_bar)

        self.entry = TextInput(
            hint_text="Напиши мысль или задачу...",
            font_name=FONT_FILE,
            font_size=dp(15.5),
            foreground_color=INK_DARK,
            background_color=(0, 0, 0, 0),
            cursor_color=BG_HEADER,
            multiline=True,
            padding=[dp(6), dp(6), dp(6), dp(6)],
        )
        self.entry.bind(text=self._on_entry_text)

        btn_glyph = InstantButton(text="Ѣ☀", font_name=FONT_FILE, font_size=dp(15), bold=True, color=INK_LIGHT, bg_color=(0.55, 0.34, 0.16, 1), size_hint=(None, None), size=(dp(44), dp(52)))
        btn_glyph.bind(on_release=lambda *a: self.toggle_drawer())

        self.btn_send = StarSendButton(on_press_cb=self.send_message, size_hint=(None, None), size=(dp(56), dp(56)))

        inp_bar.add_widget(self.entry)
        inp_bar.add_widget(btn_glyph)
        inp_bar.add_widget(self.btn_send)
        root.add_widget(inp_bar)

        # ВЫДВИЖНАЯ ПАНЕЛЬ СИМВОЛОВ (3 вкладки из ui_cards.py)
        self.drawer = build_symbol_drawer(self.entry)
        self.root_box = root

        has_custom = bool(self.cfg.get("api_key", "").strip())
        gw_count = len(FREE_GATEWAYS) + 1
        mode_note = (
            f"Приоритет: личный ключ ({self.cfg.get('model', 'openai')}); при исчерпании — автопереход на {gw_count} свободных ИИ-шлюзов без ключей."
            if has_custom
            else f"Активен авторотатор из {gw_count} свободных ИИ-шлюзов без ключей и регистраций (свой ключ можно задать кнопкой «Ключ»)."
        )

        self.add_msg(
            "Система",
            "Здравствуй, путник! ✦ SkyDaT готов к живому общению.
"
            "• Нажми Ѣ☀ для вставки Буквицы, Рун и Санскритского Ом.
"
            "• Выдели пальцем любой фрагмент ответа и нажми Копировать.
"
            + mode_note,
            is_ai=False,
        )
        return root

    def _upd_inp_bar(self, w, *args):
        self.ib_bg.pos = w.pos
        self.ib_bg.size = w.size
        self.ib_line.rounded_rectangle = (w.x, w.y, w.width, w.height, dp(12))

    def _on_entry_text(self, inst, val):
        inst.font_name = pick_font_for_entry(val)

    def toggle_drawer(self):
        if self.drawer_open:
            self.drawer.height = 0
            self.drawer.opacity = 0
            self.drawer.disabled = True
            if self.drawer.parent:
                self.root_box.remove_widget(self.drawer)
            self.drawer_open = False
        else:
            self.drawer.height = dp(172)
            self.drawer.opacity = 1
            self.drawer.disabled = False
            if not self.drawer.parent:
                self.root_box.add_widget(self.drawer)
            self.drawer_open = True

    def paste_clip(self):
        try:
            txt = Clipboard.paste()
            if txt:
                self.entry.insert_text(clean_text(txt))
        except Exception:
            pass

    def reset_chat(self):
        self.chat_box.clear_widgets()
        self.history = [{"role": "system", "content": self.cfg["system_prompt"]}]
        self.clear_attachment()
        self.add_msg("Система", "Поток обновлён. Чистый лист готов к творению ✦", is_ai=False)

    def clear_attachment(self):
        self.attached_file = None
        if self.file_bar.parent:
            self.root_box.remove_widget(self.file_bar)

    def set_attachment(self, path):
        if not path or not os.path.exists(path):
            return
        self.attached_file = path
        name = os.path.basename(path)
        size_kb = max(1, os.path.getsize(path) // 1024)
        self.file_lbl.text = f"Прикреплён: {name} ({size_kb} КБ)"
        if not self.file_bar.parent:
            idx = max(0, len(self.root_box.children) - 2)
            self.root_box.add_widget(self.file_bar, index=idx)

    def pick_file(self):
        if platform == "android":
            try:
                from jnius import autoclass
                from android import activity

                Intent = autoclass("android.content.Intent")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
                intent.addCategory(Intent.CATEGORY_OPENABLE)
                intent.setType("*/*")

                def on_act_result(request_code, result_code, data):
                    if request_code != 4242:
                        return
                    activity.unbind(on_activity_result=on_act_result)
                    if result_code == -1 and data is not None:
                        uri = data.getData()
                        if uri is not None:
                            Clock.schedule_once(lambda dt: self._copy_android_uri(uri), 0.05)

                activity.bind(on_activity_result=on_act_result)
                PythonActivity.mActivity.startActivityForResult(intent, 4242)
                return
            except Exception:
                pass
        self._open_fallback_picker()

    def _copy_android_uri(self, uri):
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            ctx = PythonActivity.mActivity
            cr = ctx.getContentResolver()
            OpenableColumns = autoclass("android.provider.OpenableColumns")
            cursor = cr.query(uri, None, None, None, None)
            fname = f"file_{int(time.time())}"
            if cursor is not None:
                if cursor.moveToFirst():
                    idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    if idx >= 0:
                        fname = cursor.getString(idx)
                cursor.close()
            os.makedirs(CACHE_DIR, exist_ok=True)
            dst = os.path.join(CACHE_DIR, fname)
            inp = cr.openInputStream(uri)
            with open(dst, "wb") as out:
                buf = bytearray(8192)
                while True:
                    n = inp.read(buf)
                    if n <= 0:
                        break
                    out.write(buf[:n])
            inp.close()
            self.set_attachment(dst)
        except Exception as e:
            self.add_msg("Система", f"Не удалось прочитать файл: {e}", is_ai=False)

    def _open_fallback_picker(self):
        start_dir = "/storage/emulated/0" if os.path.exists("/storage/emulated/0") else os.path.expanduser("~")
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        nav = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        fc = FileChooserListView(path=start_dir, dirselect=False)

        for label, target in [
            ("Вверх", ".."),
            ("Корень", start_dir),
            ("interdat", WORK_DIR),
            ("Загрузки", os.path.join(start_dir, "Download")),
            ("Картинки", os.path.join(start_dir, "Pictures")),
        ]:
            b = InstantButton(text=label, font_name=FONT_FILE, font_size=dp(11), color=INK_LIGHT, bg_color=BG_HEADER)
            def _go(t=target):
                if t == "..":
                    fc.path = os.path.dirname(fc.path)
                elif os.path.exists(t):
                    fc.path = t
            b.bind(on_release=lambda *a, fn=_go: fn())
            nav.add_widget(b)

        status_lbl = Label(text="Выбери файл в списке ниже", font_name=FONT_FILE, font_size=dp(12), color=INK_LIGHT, size_hint_y=None, height=dp(26))
        fc.bind(selection=lambda inst, sel: setattr(status_lbl, "text", os.path.basename(sel[0]) if sel else "Файл не выбран"))

        btns = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        pop = Popup(title="Выбор файла из памяти", content=box, size_hint=(0.94, 0.85))
        b_ok = InstantButton(text="Прикрепить", font_name=FONT_FILE, font_size=dp(13), bold=True, color=INK_LIGHT, bg_color=(0.24, 0.52, 0.34, 1))
        b_cancel = InstantButton(text="Отмена", font_name=FONT_FILE, font_size=dp(13), color=INK_LIGHT, bg_color=(0.55, 0.22, 0.20, 1))

        def _attach(*a):
            if fc.selection:
                self.set_attachment(fc.selection[0])
            pop.dismiss()

        b_ok.bind(on_release=_attach)
        b_cancel.bind(on_release=lambda *a: pop.dismiss())
        btns.add_widget(b_ok)
        btns.add_widget(b_cancel)

        box.add_widget(nav)
        box.add_widget(fc)
        box.add_widget(status_lbl)
        box.add_widget(btns)
        pop.open()

    def notify(self, msg):
        self.add_msg("Система", msg, is_ai=False)

    def add_msg(self, sender, text, is_ai=False):
        card = make_card(
            sender=sender,
            text=text,
            is_ai=is_ai,
            notify_fn=self.notify,
        )
        self.chat_box.add_widget(card)
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.08)

    def show_key_dialog(self):
        root_box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=[dp(2), dp(2)])
        box.bind(minimum_height=box.setter("height"))

        info = Label(
            text=(
                "SkyDaT работает БЕСПЛАТНО без ключей через каскад из 7 открытых шлюзов.
"
                "Если есть свой ключ (Pollinations, OpenRouter, Groq, Gemini, Mistral, DeepSeek, OpenAI и др.), "
                "введи его ниже — он пойдёт первым, а если баланс кончится, SkyDaT сам переключится на свободные шлюзы:"
            ),
            font_name=FONT_FILE,
            font_size=dp(12),
            color=INK_LIGHT,
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        info.bind(size=lambda w, v: setattr(w, "text_size", (v[0], None)))
        info.bind(texture_size=lambda w, v: setattr(w, "height", v[1] + dp(4)))
        box.add_widget(info)

        lbl_preset = Label(
            text="Быстрый выбор провайдера для своего ключа:",
            font_name=FONT_FILE,
            font_size=dp(12),
            bold=True,
            color=(1.0, 0.86, 0.52, 1),
            size_hint_y=None,
            height=dp(22),
            halign="left",
        )
        lbl_preset.bind(size=lambda w, v: setattr(w, "text_size", v))
        box.add_widget(lbl_preset)

        url_inp = TextInput(
            text=self.cfg.get("api_url", DEFAULT_CFG["api_url"]),
            hint_text="URL шлюза (OpenAI-совместимый)",
            font_name=FONT_FILE,
            font_size=dp(12.5),
            size_hint_y=None,
            height=dp(38),
            multiline=False,
        )
        model_inp = TextInput(
            text=self.cfg.get("model", DEFAULT_CFG["model"]),
            hint_text="Имя модели (например: openai, gpt-4o-mini, gemini-2.5-flash)",
            font_name=FONT_FILE,
            font_size=dp(13),
            size_hint_y=None,
            height=dp(38),
            multiline=False,
        )
        key_inp = TextInput(
            text=self.cfg.get("api_key", ""),
            hint_text="Вставь свой API-ключ (или оставь пустым для свободного режима)",
            font_name=FONT_FILE,
            font_size=dp(13.5),
            size_hint_y=None,
            height=dp(40),
            multiline=False,
        )

        # Кнопки пресетов провайдеров (по 2 в ряд)
        for i in range(0, len(CUSTOM_PROVIDERS), 2):
            pair = BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(4))
            for pname, purl, pmod in CUSTOM_PROVIDERS[i:i + 2]:
                short_name = pname.split(" (")[0]
                pb = InstantButton(
                    text=short_name,
                    font_name=FONT_FILE,
                    font_size=dp(11.5),
                    color=INK_LIGHT,
                    bg_color=(0.24, 0.34, 0.46, 1),
                )
                def _apply_preset(u=purl, m=pmod):
                    url_inp.text = u
                    model_inp.text = m
                pb.bind(on_release=lambda *a, fn=_apply_preset: fn())
                pair.add_widget(pb)
            box.add_widget(pair)

        box.add_widget(Label(text="Адрес API (URL):", font_name=FONT_FILE, font_size=dp(11.5), color=INK_LIGHT, size_hint_y=None, height=dp(20), halign="left"))
        box.add_widget(url_inp)
        box.add_widget(Label(text="Модель:", font_name=FONT_FILE, font_size=dp(11.5), color=INK_LIGHT, size_hint_y=None, height=dp(20), halign="left"))
        box.add_widget(model_inp)
        box.add_widget(Label(text="Свой API-ключ:", font_name=FONT_FILE, font_size=dp(11.5), color=INK_LIGHT, size_hint_y=None, height=dp(20), halign="left"))
        box.add_widget(key_inp)

        sv.add_widget(box)
        root_box.add_widget(sv)

        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        pop = Popup(title="Свой ключ и свободные шлюзы", content=root_box, size_hint=(0.95, 0.82))

        b_save = InstantButton(text="Сохранить", font_name=FONT_FILE, font_size=dp(12.5), bold=True, color=INK_LIGHT, bg_color=(0.24, 0.52, 0.34, 1))
        b_free = InstantButton(text="Только свободные", font_name=FONT_FILE, font_size=dp(12), bold=True, color=INK_LIGHT, bg_color=(0.68, 0.44, 0.16, 1))
        b_cancel = InstantButton(text="Закрыть", font_name=FONT_FILE, font_size=dp(12.5), color=INK_LIGHT, bg_color=(0.55, 0.22, 0.20, 1))

        def _save_k(*a):
            self.cfg["api_url"] = url_inp.text.strip() or DEFAULT_CFG["api_url"]
            self.cfg["model"] = model_inp.text.strip() or "openai"
            self.cfg["api_key"] = key_inp.text.strip()
            save_config(self.cfg)
            if self.cfg["api_key"]:
                self.add_msg(
                    "Система",
                    f"Свой ключ сохранён ({self.cfg['model']}). Если баланс иссякнет, SkyDaT автоматически переключится на 7 свободных шлюзов ✦",
                    is_ai=False,
                )
            else:
                self.add_msg("Система", "Включён каскад из 7 свободных ИИ-шлюзов без ключей ✦", is_ai=False)
            pop.dismiss()

        def _only_free(*a):
            key_inp.text = ""
            self.cfg["api_key"] = ""
            save_config(self.cfg)
            self.add_msg("Система", "Ключ очищен. Активен каскад из 7 свободных ИИ-шлюзов без лимитов ✦", is_ai=False)
            pop.dismiss()

        b_save.bind(on_release=_save_k)
        b_free.bind(on_release=_only_free)
        b_cancel.bind(on_release=lambda *a: pop.dismiss())
        row.add_widget(b_save)
        row.add_widget(b_free)
        row.add_widget(b_cancel)
        root_box.add_widget(row)
        pop.open()

    def show_about(self):
        about_text = (
            "Вспоминаю программирование. Удобно с ИИ стало коды строгать — "
            "ручная вёрстка это такое кропотливое дело, как в Тибетских монастырях "
            "янтры выкладывать днями и ночами.

"
            "Создал людям этот живой чат с ИИ в обход ограничений: без подписок, "
            "без рекламы и без всякой лишней нагрузки на смартфоны.

"
            "Автор проекта: ДживанМукта АС Брахмадев (Сергеев Сергей Владимирович).
"
            "Волга — Арктика — Звезда • лета 7535-ое...

"
            "✦  ☾  ☸  Ψ  ♥  Ψ  ☸  ☽  ✦"
        )
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
        lbl = Label(text=about_text, font_name=FONT_FILE, font_size=dp(14), color=INK_LIGHT, halign="center", valign="middle")
        lbl.bind(size=lambda w, v: setattr(w, "text_size", v))
        btn = InstantButton(text="Во Благо ✦", font_name=FONT_FILE, font_size=dp(14), bold=True, color=INK_LIGHT, bg_color=BG_HEADER, size_hint_y=None, height=dp(42))
        pop = Popup(title="Об авторе SkyDaT", content=box, size_hint=(0.9, 0.62))
        btn.bind(on_release=lambda *a: pop.dismiss())
        box.add_widget(lbl)
        box.add_widget(btn)
        pop.open()

    def send_message(self):
        raw = self.entry.text.strip()
        if not raw and not self.attached_file:
            return
        self.entry.text = ""

        display_msg = raw
        user_content = []
        if raw:
            user_content.append({"type": "text", "text": raw})

        if self.attached_file and os.path.exists(self.attached_file):
            fname = os.path.basename(self.attached_file)
            ext = os.path.splitext(fname)[1].lower()
            if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                try:
                    with open(self.attached_file, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("ascii")
                    mime = "image/png" if ext == ".png" else "image/jpeg"
                    user_content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
                    display_msg = (display_msg + f"
[Изображение: {fname}]").strip()
                except Exception as e:
                    display_msg = (display_msg + f"
[Ошибка фото: {e}]").strip()
            else:
                try:
                    with open(self.attached_file, "r", encoding="utf-8", errors="replace") as f:
                        file_txt = f.read(28000)
                    user_content.append({"type": "text", "text": f"Содержимое файла {fname}:
```
{file_txt}
```"})
                    display_msg = (display_msg + f"
[Файл: {fname}]").strip()
                except Exception as e:
                    display_msg = (display_msg + f"
[Ошибка файла: {e}]").strip()
            self.clear_attachment()

        self.add_msg("Ты", display_msg, is_ai=False)
        self.history.append({"role": "user", "content": user_content if len(user_content) > 1 else (raw or display_msg)})
        self.btn_send.disabled = True
        threading.Thread(target=self._worker, daemon=True).start()

    def _call_endpoint(self, url, api_key, payload, timeout=55):
        headers = {
            "Content-Type": "application/json",
            "Client-Agent": "SkyDaT:1.0:Brahmadev",
            "HTTP-Referer": "https://github.com/brahmadev-svg/skydat",
            "X-Title": "SkyDaT",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        last_err = None
        for attempt in range(2):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=timeout, verify=certifi.where())
                return r
            except requests.exceptions.SSLError as e:
                last_err = e
                time.sleep(0.6)
            except Exception as e:
                last_err = e
                break
        raise last_err

    def _flatten_messages(self, msgs):
        flat = []
        for m in msgs:
            role = m.get("role", "user")
            content = m.get("content", "")
            if isinstance(content, list):
                parts = []
                for item in content:
                    if isinstance(item, dict):
                        if item.get("type") == "text":
                            parts.append(item.get("text", ""))
                        elif item.get("type") == "image_url":
                            parts.append("[Приложено изображение]")
                text = "
".join(p for p in parts if p).strip()
            else:
                text = str(content)
            flat.append({"role": role, "content": text})
        return flat

    def _extract_reply(self, data):
        if isinstance(data, dict):
            choices = data.get("choices")
            if choices and isinstance(choices, list):
                msg = choices[0].get("message") or {}
                txt = msg.get("content") or choices[0].get("text")
                if txt and str(txt).strip():
                    return str(txt).strip()
            for k in ("response", "output", "text", "content"):
                if data.get(k) and isinstance(data[k], str) and data[k].strip():
                    return data[k].strip()
        return None

    def _pick_horde_model(self):
        models_url = self.cfg.get("horde_models_url", DEFAULT_CFG["horde_models_url"]).strip()
        try:
            r = requests.get(models_url, timeout=12, verify=certifi.where())
            if r.status_code == 200:
                items = r.json().get("data", [])
                if items:
                    for it in items:
                        mid = it.get("id", "")
                        low = mid.lower()
                        if any(k in low for k in ("llama", "qwen", "mistral", "gemma", "deepseek", "hermes")):
                            return mid
                    return items[0].get("id", "aphrodite/llama-3.1-8b-instruct")
        except Exception:
            pass
        return "aphrodite/llama-3.1-8b-instruct"

    def _query_horde(self):
        horde_url = self.cfg.get("horde_url", DEFAULT_CFG["horde_url"]).strip()
        horde_key = self.cfg.get("horde_key", "0000000000").strip() or "0000000000"
        model_id = self._pick_horde_model()
        payload = {
            "model": model_id,
            "messages": self._flatten_messages(self.history[-12:]),
            "max_tokens": 900,
            "temperature": 0.7,
        }
        r = self._call_endpoint(horde_url, horde_key, payload, timeout=95)
        r.raise_for_status()
        return self._extract_reply(r.json())

    def _worker(self):
        errors = []
        reply = None
        source_tag = ""

        # 1. Если у пользователя задан свой личный ключ — сначала пробуем его
        api_key = self.cfg.get("api_key", "").strip()
        primary_url = self.cfg.get("api_url", DEFAULT_CFG["api_url"]).strip()
        primary_model = self.cfg.get("model", "openai").strip() or "openai"

        if api_key:
            try:
                payload = {
                    "model": primary_model,
                    "messages": self.history[-16:],
                }
                r = self._call_endpoint(primary_url, api_key, payload, timeout=55)
                if r.status_code == 200:
                    reply = self._extract_reply(r.json())
                    if reply:
                        source_tag = "Личный ключ"
                else:
                    errors.append(f"Личный ключ: HTTP {r.status_code}")
            except Exception as e:
                errors.append(f"Личный ключ: {e}")

        # 2. Каскад открытых шлюзов без ключей (если личный ключ не задан, исчерпан или выдал ошибку)
        if not reply:
            for gw in FREE_GATEWAYS:
                try:
                    msgs = self.history[-14:] if gw.get("vision") else self._flatten_messages(self.history[-14:])
                    payload = {
                        "model": gw["model"],
                        "messages": msgs,
                        "temperature": 0.7,
                    }
                    r = self._call_endpoint(gw["url"], gw.get("key", ""), payload, timeout=gw.get("timeout", 45))
                    if r.status_code == 200:
                        reply = self._extract_reply(r.json())
                        if reply:
                            source_tag = gw["name"]
                            break
                    else:
                        errors.append(f"{gw['name']}: HTTP {r.status_code}")
                except Exception as e:
                    errors.append(f"{gw['name']}: {type(e).__name__}")

        # 3. Последний резерв — децентрализованная сеть волонтёров AI Horde
        if not reply:
            try:
                reply = self._query_horde()
                if reply:
                    source_tag = "AI-Horde"
            except Exception as e:
                errors.append(f"AI-Horde: {type(e).__name__}")

        try:
            if reply:
                reply_clean = clean_text(reply)
                self.history.append({"role": "assistant", "content": reply_clean})
                sender_title = f"АС ({source_tag})" if source_tag else "АС"
                Clock.schedule_once(lambda dt: self.add_msg(sender_title, reply_clean, is_ai=True))
            else:
                detail = "; ".join(errors[-4:]) if errors else "нет ответа от серверов"
                err_msg = f"[X] Все шлюзы временно заняты ({detail}). Попробуй отправить ещё раз."
                Clock.schedule_once(lambda dt: self.add_msg("Система", err_msg, is_ai=False))
        finally:
            Clock.schedule_once(lambda dt: setattr(self.btn_send, "disabled", False))


if __name__ == "__main__":
    SkyDaTApp().run()
