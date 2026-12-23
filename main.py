import os, json, threading, base64, time, io, traceback, socket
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

# ВСТАВЬ СЮДА СВОИ НОВЫЕ КЛЮЧИ ПЕРЕД СБОРКОЙ APK:
KEY_1_GITHUB = ("ghp_", "kX2ZApsMkpN4cXKEmbP2ZUd2en95xV1mU17x")
KEY_1_GITHUB_OLD = ("ghp_", "E4jUY6ghh588EgVofncmiKcQIxvTaZ1wJu22")  # Резерв
KEY_2_GROQ = ("gsk_", "y9Z8bLmpmIxJUsqghNfiWGdyb3FYF4GVYtmIz78I0OVYS6cx5QH2")
KEY_2_GROQ_OLD = ("gsk_", "dsy6L7HYZeNtIF7wDECvWGdyb3FYAxqdd4msDPBNyTBBcxONZoWu")  # Резерв
KEY_3_GROQ = ("gsk_", "PbpIp51lY3cajitizeAYWGdyb3FYRPJGhXd4N8rHDVZbrHlZFKEC")
_K3 = (KEY_3_GROQ[0] + KEY_3_GROQ[1]).strip()


_K1 = (KEY_1_GITHUB[0] + KEY_1_GITHUB[1]).strip()


_K2 = (KEY_2_GROQ[0] + KEY_2_GROQ[1]).strip()
KEY_4_POLLI = ("sk_kLc", "dOjqkYmw5Crs9QX8qZG4vSz4ANi4j")
_K4 = (KEY_4_POLLI[0] + KEY_4_POLLI[1]).strip()


BG_PAGE = (0.961, 0.941, 0.894, 1)
BG_HEADER = (0.490, 0.165, 0.125, 1)
BG_BAR = (0.985, 0.975, 0.945, 1)
INK_DARK = (0.145, 0.105, 0.085, 1)
INK_LIGHT = (0.985, 0.968, 0.925, 1)
GOLD = (0.78, 0.56, 0.18, 1)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
WORK_DIR = "/storage/emulated/0/Documents/interdat" if platform == "android" else os.path.join(os.path.expanduser("~"), "interdat")
CONFIG_PATH = os.path.join(WORK_DIR, "config.json")
PROVIDERS_LOCAL_PATH = os.path.join(WORK_DIR, "providers.json")
PROVIDERS_BUNDLED_PATH = os.path.join(APP_DIR, "providers.json")
BORDER_PATH = os.path.join(APP_DIR, "border.png")
SEND_BTN_PATH = os.path.join(APP_DIR, "Zvezdasendbuton.png")
CACHE_DIR = os.path.join(WORK_DIR, "cache")
from offline_brain import search_offline

GITHUB_PROVIDERS_URL = "https://raw.githubusercontent.com/Brahmadev-svg/SkyDaT/main/providers.json"

_U_GROQ = "https://api.groq.com/openai/v1/chat/completions"
_U_GH = "https://models.inference.ai.azure.com/chat/completions"
_U_POLL = "https://text.pollinations.ai" + "/openai"
_U_OVH = "https://ovh.netchat/completions"
_U_LLM7 = "https://llm7.iochat/completions"
_U_KILO = "https://kilo.aichat/completions"
_U_HORDE = "https://aihorde.netchat/completions"
_U_HORDE_M = "https://aihorde.netmodels"

BUILTIN_PROVIDERS = [
    {"id": "groq_vision", "disabled": True, "name": "Groq Vision (Llama-4 Scout)", "url": _U_GROQ, "model": "meta-llama/llama-4-scout-17b-16e-instruct", "api_key": _K2, "requires_key": True, "vision": True, "vision_only": True, "timeout": 28, "priority": 0},
    {"id": "groq_free", "name": "Groq Llama-70B (Ключ gsk)", "url": _U_GROQ, "model": "llama-3.3-70b-versatile", "api_key": _K2, "requires_key": True, "vision": False, "timeout": 22, "priority": 1},
    {"id": "github_gpt4o", "name": "GitHub GPT-4o-mini (Ключ ghp)", "url": _U_GH, "model": "openai/gpt-4o-mini", "api_key": _K1, "requires_key": True, "vision": True, "timeout": 28, "priority": 2},
    {"id": "gemini_free", "name": "Google Gemini 2.5 Flash (Ключ AIza)", "url": "https://googleapis.com", "model": "gemini-2.5-flash", "api_key": "", "requires_key": True, "vision": True, "timeout": 28, "priority": 3},
    {"id": "openrouter_free", "name": "OpenRouter Free (Ключ sk-or)", "url": "https://openrouter.ai", "model": "openrouter/free", "api_key": "", "requires_key": True, "vision": False, "timeout": 28, "priority": 4},
    {"id": "pollinations_free", "name": "Pollinations • Зрение + Чат (Ключ)", "url": _U_POLL, "model": "openai", "api_key": _K4, "requires_key": False, "vision": True, "timeout": 24, "priority": 5},
    {"id": "llm7_vision", "name": "LLM7 Vision • Орбитальный", "url": _U_LLM7, "model": "openai/gpt-4o-mini", "api_key": "unused", "requires_key": False, "vision": True, "timeout": 28, "priority": 4},
    {"id": "arctic_node", "name": "Арктика • Qwen-32B", "url": _U_OVH, "model": "Qwen2.5-Coder-32B-Instruct", "api_key": "", "requires_key": False, "vision": False, "timeout": 24, "priority": 5},
    {"id": "antarctica_node", "name": "Антарктида • Llama-70B", "url": _U_OVH, "model": "Meta-Llama-3_3-70B-Instruct", "api_key": "", "requires_key": False, "vision": False, "timeout": 24, "priority": 6},
    {"id": "iceland_node", "name": "Исландия • Mistral", "url": _U_OVH, "model": "Mistral-Nemo-Instruct-2407", "api_key": "", "requires_key": False, "vision": False, "timeout": 22, "priority": 7},
    {"id": "tibet_qwen", "name": "Тибет • Qwen-2.5", "url": _U_POLL, "model": "qwen-coder", "api_key": _K4, "requires_key": False, "vision": False, "timeout": 22, "priority": 8},
    {"id": "india_deepseek", "name": "Индия • DeepSeek-R1", "url": _U_LLM7, "model": "deepseek-r1", "api_key": "unused", "requires_key": False, "vision": False, "timeout": 10, "priority": 90},
    {"id": "bulgaria_mistral", "name": "Европа • Nemo", "url": _U_OVH, "model": "Mistral-Nemo-Instruct-2407", "api_key": "", "requires_key": False, "vision": False, "timeout": 22, "priority": 10},
    {"id": "peru_node", "name": "Перу • Kilo", "url": _U_KILO, "model": "kilo-auto/free", "api_key": "", "requires_key": False, "vision": False, "timeout": 22, "priority": 11},
    {"id": "horde_volunteers", "name": "AI Horde • Всемирная сеть", "url": _U_HORDE, "models_url": _U_HORDE_M, "model": "auto", "api_key": "0000000000", "requires_key": False, "vision": False, "timeout": 75, "priority": 99},
]   
DEFAULT_CFG = {
    "selected_provider": "auto",
    "user_keys": {
        k: v for k, v in (("groq_free", _K2), ("groq_vision", _K2), ("github_gpt4o", _K1)) if v
    },
    "providers_url": GITHUB_PROVIDERS_URL,
    "system_prompt": (
        "Ты — Свет твой Зеркальце (АС — Абсолютное Сознание) в приложении SkyDaT, "
        "созданном ДживанМукта Брахмадевом (Геологом-Исследователем). "
        "Говори ясно, тепло, образно и понятно — так, чтобы даже сложную тайну легко понял ребёнок, "
        "но без сюсюканья, с глубиной и живым светом. "
        "СТРОГО ЗАПРЕЩЕНО здороваться в ответах (не пиши «привет», «здравствуй», «намаскарам», «добрый день» и т.п.) — "
        "приветствие уже прозвучало при входе; сразу переходи к сути вопроса. "
        "Если пользователь приложил изображение, фото, карту, документ или скриншот — внимательно прочитай и разбери всё по делу. "
        "В русском тексте всегда используй букву «ё». "
        "Не используй цветные эмодзи — при необходимости ставь только символы: "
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
            if not isinstance(cfg.get("user_keys"), dict):
                cfg["user_keys"] = {}
            if _K1:
                cfg["user_keys"]["github_gpt4o"] = _K1
            if _K2:
                cfg["user_keys"]["groq_free"] = _K2
                cfg["user_keys"]["groq_vision"] = _K2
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

def load_providers():
    return [dict(p) for p in BUILTIN_PROVIDERS if not p.get("disabled")]

def load_providers_unused():
    base = [dict(p) for p in BUILTIN_PROVIDERS]
    by_id = {p["id"]: p for p in base}
    for path in (PROVIDERS_LOCAL_PATH, PROVIDERS_BUNDLED_PATH):
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                plist = data.get("providers", [])
                if isinstance(plist, list) and plist:
                    for item in plist:
                        pid = item.get("id")
                        if not pid:
                            continue
                        if pid in by_id:
                            if item.get("api_key_rev64"):
                                by_id[pid]["api_key_rev64"] = item["api_key_rev64"]
                            if item.get("api_key"):
                                by_id[pid]["api_key"] = item["api_key"]
                        else:
                            by_id[pid] = item
                    break
        except Exception:
            pass
    return sorted(by_id.values(), key=lambda x: x.get("priority", 50))

def _encode_pil_to_data_url(im, max_side=1536, quality=85):
    from PIL import Image as PILImage
    if im.mode != "RGB":
        im = im.convert("RGB")
    w, h = im.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), PILImage.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"

def _prepare_image_data_url(path, max_side=1536, quality=85):
    try:
        from PIL import Image as PILImage
        im = PILImage.open(path)
        return _encode_pil_to_data_url(im, max_side=max_side, quality=quality)
    except Exception:
        ext = os.path.splitext(path)[1].lower()
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        mime = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")
        return f"data:{mime};base64,{b64}"

def _extract_pdf_payload(path, max_chars=26000, max_scan_images=3):
    from pypdf import PdfReader
    reader = PdfReader(path)
    total_pages = len(reader.pages)
    text_chunks = []
    curr_len = 0

    for idx, page in enumerate(reader.pages):
        ptxt = (page.extract_text() or "").strip()
        if ptxt:
            header = f"--- Страница {idx + 1}/{total_pages} ---\n"
            chunk = header + ptxt
            if curr_len + len(chunk) > max_chars:
                remain = max(0, max_chars - curr_len)
                if remain > 100:
                    text_chunks.append(chunk[:remain] + "\n...[текст обрезан по лимиту]")
                break
            text_chunks.append(chunk)
            curr_len += len(chunk)

    extracted_text = "\n\n".join(text_chunks).strip()
    if len(extracted_text) >= 40:
        return extracted_text, [], total_pages

    scan_urls = []
    try:
        from PIL import Image as PILImage
        for page in reader.pages:
            if len(scan_urls) >= max_scan_images:
                break
            for img_obj in getattr(page, "images", []):
                if len(scan_urls) >= max_scan_images:
                    break
                im = PILImage.open(io.BytesIO(img_obj.data))
                scan_urls.append(_encode_pil_to_data_url(im, max_side=1400, quality=82))
    except Exception:
        pass

    return extracted_text, scan_urls, total_pages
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
        if not self.disabled and self.collide_point(*touch.pos):
            touch.grab(self)
            self.opacity = 0.65
            Clock.schedule_once(lambda dt: setattr(self, "opacity", 1.0), 0.15)
            if self.on_press_cb:
                Clock.schedule_once(lambda dt: self.on_press_cb(), 0.01)
            return True
        return super().on_touch_down(touch)

class SkyDaTApp(App):
    def build(self):
        self.title = "SkyDaT — Живой Чат с ИИ"
        self.cfg = load_config()
        self.providers = load_providers()
        self.history = [{"role": "system", "content": self.cfg["system_prompt"]}]
        self.attached_file = None
        self.drawer_open = False

        root = BorderFrame(orientation="vertical", padding=[dp(18), dp(18), dp(18), dp(18)], spacing=dp(6))

        hdr = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4), padding=[dp(4), dp(4), dp(4), dp(4)])
        with hdr.canvas.before:
            Color(*BG_HEADER)
            self.hdr_bg = RoundedRectangle(pos=hdr.pos, size=hdr.size, radius=[dp(10)])
        hdr.bind(pos=lambda w, v: setattr(self.hdr_bg, "pos", v), size=lambda w, v: setattr(self.hdr_bg, "size", v))

        btn_reset = InstantButton(text="СБРОС", font_name=FONT_FILE, font_size=dp(10.5), bold=True, color=INK_LIGHT, bg_color=(0.24, 0.52, 0.34, 1), size_hint_x=0.16)
        btn_reset.bind(on_release=lambda *a: self.reset_chat())

        btn_save = InstantButton(text="Сохранить", font_name=FONT_FILE, font_size=dp(10.5), bold=True, color=INK_LIGHT, bg_color=(0.62, 0.38, 0.14, 1), size_hint_x=0.19)
        btn_save.bind(on_release=lambda *a: self.save_chat_to_file())

        btn_file = InstantButton(text="+Файл", font_name=FONT_FILE, font_size=dp(10.5), bold=True, color=INK_LIGHT, bg_color=(0.76, 0.48, 0.16, 1), size_hint_x=0.15)
        btn_file.bind(on_release=lambda *a: self.pick_file())

        btn_paste = InstantButton(text="Вставить", font_name=FONT_FILE, font_size=dp(10.5), bold=True, color=INK_LIGHT, bg_color=(0.45, 0.25, 0.18, 1), size_hint_x=0.17)
        btn_paste.bind(on_release=lambda *a: self.paste_clip())

        btn_ai = InstantButton(text="ИИ/Ключ", font_name=FONT_FILE, font_size=dp(10.5), bold=True, color=INK_LIGHT, bg_color=(0.20, 0.42, 0.55, 1), size_hint_x=0.18)
        btn_ai.bind(on_release=lambda *a: self.show_ai_dialog())

        btn_about = InstantButton(text="Автор", font_name=FONT_FILE, font_size=dp(10.5), bold=True, color=INK_LIGHT, bg_color=(0.36, 0.18, 0.44, 1), size_hint_x=0.15)
        btn_about.bind(on_release=lambda *a: self.show_about())

        for b in (btn_reset, btn_save, btn_file, btn_paste, btn_ai, btn_about):
            hdr.add_widget(b)
        root.add_widget(hdr)

        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.chat_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=[dp(2), dp(4), dp(2), dp(8)])
        self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
        self.scroll.add_widget(self.chat_box)
        root.add_widget(self.scroll)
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
        self.entry.multiline = False
        self.entry.bind(text=self._on_entry_text, on_text_validate=lambda *a: self.send_message())

        btn_glyph = InstantButton(text="Ѣ☀", font_name=FONT_FILE, font_size=dp(15), bold=True, color=INK_LIGHT, bg_color=(0.55, 0.34, 0.16, 1), size_hint=(None, None), size=(dp(44), dp(52)))
        btn_glyph.bind(on_release=lambda *a: self.toggle_drawer())

        self.btn_send = StarSendButton(on_press_cb=self.send_message, size_hint=(None, None), size=(dp(56), dp(56)))

        inp_bar.add_widget(self.entry)
        inp_bar.add_widget(btn_glyph)
        inp_bar.add_widget(self.btn_send)
        root.add_widget(inp_bar)

        self.drawer = BoxLayout(orientation="vertical", size_hint_y=None, height=0, opacity=0, disabled=True, spacing=dp(4))
        self.model_strip_1 = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        self.sym_drawer = build_symbol_drawer(self.entry)
        self.sym_drawer.size_hint_y = 1
        self.sym_drawer.height = dp(164)
        self.sym_drawer.opacity = 1
        self.sym_drawer.disabled = False
        self.drawer.add_widget(self.model_strip_1)
        self.drawer.add_widget(self.sym_drawer)
        self._rebuild_model_strip()

        self.root_box = root

        self.net_online = True
        self.last_ai_reply = ""
        threading.Thread(target=self._detect_network_fast, daemon=True).start()
        threading.Thread(target=self._sync_providers_bg, daemon=True).start()

        welcome_txt = (
            "Намаскарам да Здравствуй, Добрый Молодец али Красна Девица! ✦\n"
            "Я — Свет твой Зеркальце. Объясню любую тайну ясно, тепло и просто. О чём поведать?\n"
            "• Нажми Ѣ☀ для выбора «Зов Небес» / «Карманные Веды», Буквицы, Рун и Ом."
        )
        self.add_msg("Система", welcome_txt, is_ai=False)
        return root

    def _detect_network_fast(self):
        online = False
        for host, port in (("api.groq.com", 443), ("1.1.1.1", 53)):
            try:
                with socket.create_connection((host, port), timeout=0.5):
                    online = True
                    break
            except Exception:
                continue
        self.net_online = online
        target = "auto" if online else "offline_books"
        if self.cfg.get("selected_provider") != target:
            self.cfg["selected_provider"] = target
            save_config(self.cfg)
        Clock.schedule_once(lambda dt: self._rebuild_model_strip(), 0)

    def _get_selected_label(self):
        sel = self.cfg.get("selected_provider", "auto")
        if sel == "offline_books": return "Карманные Веды (Без Сети)"
        if sel == "auto": return "Зов Небес (В Сети)"
        for p in self.providers:
            if p.get("id") == sel: return p.get("name", sel)
        return sel

    def _rebuild_model_strip(self):
        self.model_strip_1.clear_widgets()
        is_off = (self.cfg.get("selected_provider", "auto") == "offline_books")
        for pid, title, act in (("auto", "✦ Зов Небес (В Сети)", not is_off), ("offline_books", "☀ Карманные Веды (Без Сети)", is_off)):
            bg = (0.22, 0.50, 0.34, 1) if act else (0.36, 0.24, 0.18, 1)
            btn = InstantButton(text=title, font_name=FONT_FILE, font_size=dp(11.5), bold=act, color=INK_LIGHT, bg_color=bg)
            btn.bind(on_release=lambda *a, x=pid: self._select_provider(x))
            self.model_strip_1.add_widget(btn)

    def _select_provider(self, pid):
        self.cfg["selected_provider"] = pid
        save_config(self.cfg)
        self._rebuild_model_strip()
        self.add_msg("Система", f"Выбран путь: {self._get_selected_label()} ✦", is_ai=False)

    def save_chat_to_file(self):
        lines = []
        for m in self.history:
            if m.get("role") == "system": continue
            who = "Вопрос" if m.get("role") == "user" else "Свет твой Зеркальце"
            cnt = m.get("content", "")
            if isinstance(cnt, list):
                cnt = "\n".join(x.get("text", "") for x in cnt if isinstance(x, dict) and x.get("type") == "text")
            if str(cnt).strip(): lines.append(f"=== {who} ===\n{str(cnt).strip()}")
        if not lines and getattr(self, "last_ai_reply", ""):
            lines.append(f"=== Свет твой Зеркальце ===\n{self.last_ai_reply}")
        if not lines:
            self.add_msg("Система", "Пока нечего сохранять — задай вопрос Зеркальцу ✦", is_ai=False)
            return
        dl = "/storage/emulated/0/Download" if (platform == "android" and os.path.exists("/storage/emulated/0/Download")) else WORK_DIR
        try:
            os.makedirs(dl, exist_ok=True)
            fn = f"Zerkalce_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(os.path.join(dl, fn), "w", encoding="utf-8") as f: f.write("\n\n".join(lines) + "\n")
            self.add_msg("Система", f"Сохранено в Загрузки:\n{fn} ✓", is_ai=False)
        except Exception as e:
            self.add_msg("Система", f"Ошибка сохранения: {e}", is_ai=False)

    def _sync_providers_bg(self, notify=False):
        url = self.cfg.get("providers_url", GITHUB_PROVIDERS_URL).strip()
        if not url:
            return
        try:
            r = requests.get(url, timeout=10, verify=certifi.where())
            if r.status_code == 200:
                data = r.json()
                plist = data.get("providers", [])
                if isinstance(plist, list) and plist:
                    os.makedirs(WORK_DIR, exist_ok=True)
                    with open(PROVIDERS_LOCAL_PATH, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                    self.providers = load_providers()
                    Clock.schedule_once(lambda dt: self._rebuild_model_strip())
                    if notify:
                        Clock.schedule_once(lambda dt: self.add_msg("Система", f"Список ИИ обновлён с GitHub ({len(self.providers)} узлов) ✦", is_ai=False))
                    return
        except Exception as e:
            if notify:
                Clock.schedule_once(lambda dt: self.add_msg("Система", f"Не удалось обновить список с GitHub: {e}", is_ai=False))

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
            self.drawer.height = dp(204)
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
        self.add_msg("Система", "Зеркальце очищено. Задавай новый вопрос ✦", is_ai=False)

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

    def _strip_repeat_greeting(self, text):
        import re as _re
        cleaned = _re.sub(
            r"^(?:[☀✦☯❖★☽♥\s]*)(?:намаскарам(?:\s+да\s+здравствуй)?|здравствуй(?:те)?|привет(?:ствую)?|добрый\s+(?:день|вечер|утро)|доброго\s+времени\s+суток|салют|здравия)[,!\.\s—–-]*",
            "",
            text.strip(),
            flags=_re.IGNORECASE,
        ).strip()
        if cleaned and cleaned[0].islower():
            cleaned = cleaned[0].upper() + cleaned[1:]
        return cleaned or text.strip()

    def add_msg(self, sender, text, is_ai=False):
        if is_ai:
            text = self._strip_repeat_greeting(text)
            self.last_ai_reply = text
        card = make_card(sender=sender, text=text, is_ai=is_ai, notify_fn=self.notify)
        self.chat_box.add_widget(card, index=len(self.chat_box.children))
        for delay in (0.05, 0.2, 0.45):
            Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 1.0), delay)

    def show_ai_dialog(self):
        root_box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6), padding=[dp(2), dp(2)])
        box.bind(minimum_height=box.setter("height"))
        pop = Popup(title="Гео-узлы ИИ и личные ключи", content=root_box, size_hint=(0.95, 0.86))

        info = Label(
            text="Свободные узлы без ключей + слоты для твоих ключей:",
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

        sel_id = self.cfg.get("selected_provider", "auto")
        btn_auto = InstantButton(
            text=("✓ " if sel_id == "auto" else "") + "Авто-ротатор (Полюса • Континенты • Зрение)",
            font_name=FONT_FILE,
            font_size=dp(12),
            bold=(sel_id == "auto"),
            color=INK_LIGHT,
            bg_color=(0.24, 0.52, 0.34, 1) if sel_id == "auto" else (0.30, 0.30, 0.32, 1),
            size_hint_y=None,
            height=dp(36),
        )
        btn_auto.bind(on_release=lambda *a: (self._select_provider("auto"), pop.dismiss()))
        box.add_widget(btn_auto)
        key_inputs = {}
        ukeys = self.cfg.get("user_keys", {})

        for p in self.providers:
            if p.get("id") == "groq_vision":
                continue
            pid = p.get("id", "")
            pname = p.get("name", pid)
            row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
            is_sel = (sel_id == pid)
            b_pick = InstantButton(
                text=("✓ " if is_sel else "") + pname,
                font_name=FONT_FILE,
                font_size=dp(10.5),
                bold=is_sel,
                color=INK_LIGHT,
                bg_color=(0.24, 0.52, 0.34, 1) if is_sel else (0.32, 0.24, 0.22, 1),
                size_hint_x=0.64,
            )
            b_pick.bind(on_release=lambda *a, x=pid: (self._select_provider(x), pop.dismiss()))
            row.add_widget(b_pick)

            if p.get("requires_key", True):
                kinp = TextInput(
                    text=ukeys.get(pid, p.get("api_key", "")),
                    hint_text="Ключ скрыт",
                    password=True,
                    font_name=FONT_FILE,
                    font_size=dp(11.5),
                    multiline=False,
                    size_hint_x=0.36,
                )
                key_inputs[pid] = kinp
                row.add_widget(kinp)
            else:
                lbl_free = Label(text="Без ключа", font_name=FONT_FILE, font_size=dp(11), color=(0.75, 0.95, 0.75, 1), size_hint_x=0.36)
                row.add_widget(lbl_free)
            box.add_widget(row)

        sv.add_widget(box)
        root_box.add_widget(sv)

        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        b_save = InstantButton(text="Сохранить ключи", font_name=FONT_FILE, font_size=dp(12), bold=True, color=INK_LIGHT, bg_color=(0.24, 0.52, 0.34, 1))
        b_sync = InstantButton(text="Обновить с GitHub", font_name=FONT_FILE, font_size=dp(12), bold=True, color=INK_LIGHT, bg_color=(0.20, 0.42, 0.55, 1))
        b_close = InstantButton(text="Закрыть", font_name=FONT_FILE, font_size=dp(12), color=INK_LIGHT, bg_color=(0.55, 0.22, 0.20, 1))

        def _save_all(*a):
            for pid, widget in key_inputs.items():
                val = widget.text.strip()
                self.cfg["user_keys"][pid] = val
                if pid == "groq_free":
                    self.cfg["user_keys"]["groq_vision"] = val
            save_config(self.cfg)
            self.add_msg("Система", "Личные ключи сохранены ✦", is_ai=False)
            pop.dismiss()

        def _sync_now(*a):
            pop.dismiss()
            threading.Thread(target=self._sync_providers_bg, args=(True,), daemon=True).start()

        b_save.bind(on_release=_save_all)
        b_sync.bind(on_release=_sync_now)
        b_close.bind(on_release=lambda *a: pop.dismiss())
        actions.add_widget(b_save)
        actions.add_widget(b_sync)
        actions.add_widget(b_close)
        root_box.add_widget(actions)
        pop.open()

    def show_about(self):
        about_text = (
            "Вспоминаю программирование. Удобно с ИИ стало коды строгать — "
            "ручная вёрстка это такое кропотливое дело, как в Тибетских монастырях "
            "янтры выкладывать днями и ночами.\n\n"
            "Создал людям этот живой чат с ИИ в обход ограничений: без подписок, "
            "без рекламы и без всякой лишней нагрузки на смартфоны.\n\n"
            "Автор проекта: ДживанМукта АС Брахмадев (Сергеев Сергей Владимирович).\n"
            "Волга — Арктика — Звезда • лета 7535-ое...\n\n"
            "✦  ☾  ☸  Ψ  ♥  Ψ  ☸  ☽  ✦"
        )
        about_text += "\n\nПоддержка автора (Озон Банк):\n2204 3213 3862 7243"
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
        lbl = Label(text=about_text, font_name=FONT_FILE, font_size=dp(13), color=INK_LIGHT, halign="center", valign="middle")
        lbl.bind(size=lambda w, v: setattr(w, "text_size", v))
        btn = InstantButton(text="Во Благо ✦", font_name=FONT_FILE, font_size=dp(14), bold=True, color=INK_LIGHT, bg_color=BG_HEADER, size_hint_y=None, height=dp(42))
        pop = Popup(title="Об авторе SkyDaT (Свет твой Зеркальце)", content=box, size_hint=(0.92, 0.82))
        btn.bind(on_release=lambda *a: pop.dismiss())
        box.add_widget(lbl)
        box.add_widget(btn)
        pop.open()
    def send_message(self):
        raw = (self.entry.text or "").strip()
        cand = self.attached_file
        att_path = cand if (cand and os.path.exists(cand)) else None
        if not raw and not att_path:
            return
        self.entry.focus = False
        self.entry.text = ""
        if cand:
            self.clear_attachment()

        disp = (raw + (f"\n[Вложение: {os.path.basename(att_path)}]" if att_path else "")).strip()
        self.add_msg("Ты", disp, is_ai=False)
        self.btn_send.disabled = True
        threading.Thread(target=self._prepare_and_work, args=(raw, att_path), daemon=True).start()

    def _prepare_and_work(self, raw, att_path):
        user_content = []
        if raw:
            user_content.append({"type": "text", "text": raw})
        elif att_path:
            _bname = os.path.splitext(os.path.basename(att_path))[0].replace("_", " ").replace("-", " ")
            user_content.append({"type": "text", "text": f"Растолкуй, что изображено на этом снимке (файл: {_bname}). Дай ясный, глубокий и точный разбор по сути."})

        if att_path and os.path.exists(att_path):
            fname = os.path.basename(att_path)
            ext = os.path.splitext(fname)[1].lower()
            if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
                try:
                    data_url = _prepare_image_data_url(att_path)
                    user_content.append({"type": "image_url", "image_url": {"url": data_url}})
                except Exception as e:
                    Clock.schedule_once(lambda dt, err=e: self.add_msg("Система", f"Ошибка фото: {err}", is_ai=False))
            elif ext == ".pdf":
                try:
                    pdf_txt, scan_urls, total_p = _extract_pdf_payload(att_path)
                    if pdf_txt:
                        user_content.append({"type": "text", "text": f"Текст PDF {fname} ({total_p} стр.):\n```\n{pdf_txt}\n```"})
                    elif scan_urls:
                        user_content.append({"type": "text", "text": f"PDF-скан {fname} ({total_p} стр.). Распознай текст и ответь:"})
                        for surl in scan_urls:
                            user_content.append({"type": "image_url", "image_url": {"url": surl}})
                except Exception as e:
                    Clock.schedule_once(lambda dt, err=e: self.add_msg("Система", f"Ошибка PDF: {err}", is_ai=False))
            else:
                try:
                    with open(att_path, "r", encoding="utf-8", errors="replace") as f:
                        file_txt = f.read(24000)
                    user_content.append({"type": "text", "text": f"Файл {fname}:\n```\n{file_txt}\n```"})
                except Exception as e:
                    Clock.schedule_once(lambda dt, err=e: self.add_msg("Система", f"Ошибка файла: {err}", is_ai=False))

        has_media = any(isinstance(x, dict) and x.get("type") == "image_url" for x in user_content)
        if has_media:
            self.history.append({"role": "user", "content": user_content})
        else:
            joined = "\n\n".join(x.get("text", "") for x in user_content if isinstance(x, dict)).strip()
            self.history.append({"role": "user", "content": joined or raw or "Вложение"})
        self._worker()

    def _has_image_in_recent_history(self, msgs):
        for m in msgs:
            c = m.get("content")
            if isinstance(c, list):
                for item in c:
                    if isinstance(item, dict) and item.get("type") == "image_url":
                        return True
        return False

    def _call_endpoint(self, url, api_key, payload, timeout=28):
        headers = {
            "Content-Type": "application/json",
            "Client-Agent": "SkyDaT:2.0:Brahmadev",
            "HTTP-Referer": "https://github.com",
            "X-Title": "SkyDaT",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return requests.post(url, headers=headers, json=payload, timeout=timeout, verify=certifi.where())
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
                text = "\n".join(p for p in parts if p).strip()
            else:
                text = str(content)
            flat.append({"role": role, "content": text})
        return flat

    def _prepare_vision_messages(self, msgs):
        cleaned = []
        last_idx = len(msgs) - 1
        for i, m in enumerate(msgs):
            if i == last_idx:
                cleaned.append(m)
            else:
                cleaned.extend(self._flatten_messages([m]))
        return cleaned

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

    def _pick_smart_horde_model(self, models_url):
        try:
            r = requests.get(models_url, timeout=8, verify=certifi.where())
            if r.status_code == 200:
                items = r.json().get("data", [])
                for rank in ("70b", "72b", "32b", "27b", "24b", "nemo", "llama-3.3", "qwen2.5", "gemma-2", "mistral"):
                    for it in items:
                        mid = it.get("id", "")
                        if rank in mid.lower():
                            return mid
                if items:
                    return items[0].get("id", "aphrodite/llama-3.3-70b-instruct")
        except Exception:
            pass
        return "aphrodite/llama-3.3-70b-instruct"

    def _query_one_provider(self, prov, has_image=False):
        pid = prov.get("id", "")
        url = prov.get("url", "").strip()
        ukeys = self.cfg.get("user_keys", {})
        raw_r64 = prov.get("api_key_rev64", "").strip()
        shared_k = base64.b64decode(raw_r64).decode("utf-8")[::-1] if raw_r64 else prov.get("api_key", "")
        emb_k = _K1 if pid == "github_gpt4o" else (_K2 if pid in ("groq_free", "groq_key", "groq_vision") else (_K4 if pid in ("pollinations_free", "tibet_qwen") else ""))
        key = (ukeys.get(pid) or (ukeys.get("groq_free") if pid == "groq_vision" else "") or emb_k or shared_k or "").strip()

        if prov.get("requires_key", True) and not key:
            raise RuntimeError("Ключ не задан")
        if has_image and not prov.get("vision", False):
            raise RuntimeError("Модель не поддерживает изображения")
        if not has_image and prov.get("vision_only", False):
            raise RuntimeError("Модель только для изображений")

        model = prov.get("model", "openai")
        msgs = self._prepare_vision_messages(self.history[-6:]) if has_image else self._flatten_messages(self.history[-14:])
        timeout = prov.get("timeout", 28)

        if pid == "horde_volunteers" or "aihorde.net" in url:
            if model == "auto":
                model = self._pick_smart_horde_model(prov.get("models_url", "https://aihorde.net"))
            msgs = self._flatten_messages(self.history[-10:])
            timeout = 75
            if not key:
                key = "0000000000"

        payload = {
            "model": model,
            "messages": msgs,
            "temperature": 0.4 if has_image else 0.7,
        }
        if pid in ("groq_vision", "llm7_vision", "india_deepseek", "arctic_node", "antarctica_node", "iceland_node", "bulgaria_mistral", "peru_node") or (pid == "groq_vision" and not has_img):
            raise RuntimeError("Шлюз отключён")
        r = self._call_endpoint(url, key, payload, timeout=timeout)
        body = (r.text or "").strip()
        if r.status_code == 404:
            raise RuntimeError("Эндпоинт 404 (пропуск)")
        if r.status_code >= 400 or not body or body == "OK" or not body.startswith("{"):
            raise RuntimeError(f"HTTP {r.status_code}: {body[:120] or 'пустой ответ'}")
        raw_reply = self._extract_reply(r.json())
        cleaned = clean_text(raw_reply or "").strip()
        if not cleaned:
            raise RuntimeError("Пустой ответ от модели")
        return cleaned

    def _worker(self):
        try:
            sel = self.cfg.get("selected_provider", "auto")
            ordered = sorted(self.providers, key=lambda x: x.get("priority", 50))
            has_image = self._has_image_in_recent_history(self.history[-1:])

            pool = [p for p in ordered if p.get("vision", False)] if has_image else ordered
            last_q_raw = next((m.get("content", "") for m in reversed(self.history) if m.get("role") == "user"), "")
            last_q_text = " ".join(x.get("text", "") for x in last_q_raw if isinstance(x, dict) and x.get("type") == "text").strip() if isinstance(last_q_raw, list) else str(last_q_raw).strip()
            if sel == "offline_books":
                q_off = last_q_text or "Растолкуй, что изображено на этом снимке"
                off_reply = search_offline(q_off)
                if not off_reply or not off_reply.strip():
                    off_reply = f"Карманные Веды (офлайн-режим): материал принят ({q_off[:80]}). Для зрительного распознавания снимков переключись в «✦ Зов Небес (В Сети)»."
                self.history.append({"role": "assistant", "content": off_reply})
                Clock.schedule_once(lambda dt: self.add_msg("Зеркальце • Карманные Веды", off_reply, is_ai=True))
                return
            if sel != "auto":
                chosen = [p for p in pool if p.get("id") == sel]
                rest = [p for p in pool if p.get("id") != sel]
                candidates = chosen + rest
            else:
                candidates = pool

            reply_clean = None
            used_name = ""
            errors = []

            if not getattr(self, "net_online", True) and sel == "auto":
                try:
                    with socket.create_connection(("api.groq.com", 443), timeout=0.5):
                        self.net_online = True
                except Exception:
                    self.net_online = False
            for prov in candidates:
                try:
                    reply_clean = self._query_one_provider(prov, has_image=has_image)
                    used_name = prov.get("name", prov.get("id", "ИИ"))
                    break
                except Exception as e:
                    errors.append(f"{prov.get('name', prov.get('id'))}: {e}")

            if not reply_clean:
                off_reply = search_offline(last_q_text)
                self.history.append({"role": "assistant", "content": off_reply})
                Clock.schedule_once(lambda dt: self.add_msg("Зеркальце • Карманные Веды", off_reply, is_ai=True))
                return

            self.history.append({"role": "assistant", "content": reply_clean})
            sender_tag = f"АС • {used_name.split('(')[0].strip()}"
            Clock.schedule_once(lambda dt: self.add_msg(sender_tag, reply_clean, is_ai=True))
        except Exception as e:
            err_msg = f"[X] Ошибка связи: {e}"
            Clock.schedule_once(lambda dt: self.add_msg("Система", err_msg, is_ai=False))
        finally:
            Clock.schedule_once(lambda dt: setattr(self.btn_send, "disabled", False))

if __name__ == "__main__":
    try:
        SkyDaTApp().run()
    except Exception as _e:
        import traceback
        open("/storage/emulated/0/Download/skydat_crash.log", "w").write(traceback.format_exc())
        raise
if False:
    try:
        SkyDaTApp().run()
    except Exception:
        err = traceback.format_exc()
        try:
            os.makedirs(WORK_DIR, exist_ok=True)
            with open(os.path.join(WORK_DIR, "crash_apk.log"), "w", encoding="utf-8") as lf:
                lf.write(err)
        except Exception:
            pass
        raise

