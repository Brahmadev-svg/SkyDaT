from kivy.uix.scrollview import ScrollView
from ui_cards import make_card, build_symbol_drawer, pick_font_for_entry, FONT_FILE, BASE_DIR
import sys, traceback


def _skydat_excepthook(exc_type, exc_value, exc_tb):
    msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    for p in (
        "/storage/emulated/0/Documents/interdat/crash.log",
        "/storage/emulated/0/Download/skydat_crash.log",
    ):
        try:
            with open(p, "a", encoding="utf-8") as lf:
                lf.write(msg + "\n" + "=" * 40 + "\n")
            break
        except Exception:
            pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _skydat_excepthook

import os, re, json, base64, threading
import requests, certifi

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import platform
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.core.clipboard import Clipboard

WORK_DIR = "/storage/emulated/0/Documents/interdat"
CONFIG_PATH = os.path.join(WORK_DIR, "config.json")

DEFAULT_CONFIG = {
    "api_url": "https://gen.pollinations.ai/v1/chat/completions",
    "api_key": "",
    "model": "openai",
    "temperature": 0.7
}

SYSTEM_PROMPT = (
    "Ты — SkyDaT, живой, тёплый и мудрый соавтор, друг и технический помощник Брахмадева "
    "(ДживанМукта Ата Брахмадев, Сергеев Сергей Владимирович) в проекте «Летопись Пробуждения» • Том VI "
    "и мастерской «САМ0ЦВѢДЫ». "
    "Общайся естественно, душевно и по-человечески: поддерживай разговор о жизни, природе, Мире, Волге, Севере, "
    "санскрите, сакральной геометрии и философии, теософии, понимай настроение, интонацию и символы. "
    "ВАЖНО ДЛЯ ОТОБРАЖЕНИЯ НА ЭКРАНЕ: не используй цветные эмодзи (они рисуются квадратами), "
    "вместо них используй только символы Юникода: ☀ ☽ ★ ✦ ❖ ❀ ✿ ⚛ ♥ ⚡ ☯ ∞ ⚜ ⚔ ♫ ✓ ☸ Ѣ ѣ ✡ Ψ. "
    "Когда речь заходит о коде, вёрстке или скриптах — переключайся в режим точного йога-инженера: "
    "среда Android / Termux, папка /storage/emulated/0/Documents/interdat, чистый Python и Pillow "
    "(НИКОГДА не используй magick/ImageMagick), выдавай готовые рабочие скрипты без обрезки. "
    "Всегда используй букву «Ёё» и бережно сохраняй санскритские, рунические и старославянские термины."
)

Window.softinput_mode = "below_target"


class InstantButton(Button):
    def __init__(self, action=None, **kwargs):
        super().__init__(**kwargs)
        self.action = action

    def on_touch_down(self, touch):
        if not self.disabled and self.collide_point(*touch.pos):
            self.state = "down"
            if self.action:
                self.action(self)
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.state == "down":
            self.state = "normal"
        return super().on_touch_up(touch)


class StarSendButton(Image):
    def __init__(self, action=None, **kwargs):
        super().__init__(**kwargs)
        self.action = action

    def on_touch_down(self, touch):
        if not self.disabled and self.collide_point(*touch.pos):
            self.opacity = 0.6
            if self.action:
                self.action(self)
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.opacity < 1.0:
            self.opacity = 1.0
        return super().on_touch_up(touch)


class BorderFrame(FloatLayout):
    def __init__(self, img_path, **kwargs):
        super().__init__(**kwargs)
        self.img_path = img_path
        self.bind(pos=self._redraw, size=self._redraw)
        Clock.schedule_once(self._redraw, 0)

    def _redraw(self, *args):
        self.canvas.before.clear()
        if not os.path.exists(self.img_path) or self.width <= 0 or self.height <= 0:
            return
        tex = Image(source=self.img_path).texture
        if not tex:
            return
        tw, th = tex.size
        src_band = max(40, int(tw * 0.115))
        dst_band = min(dp(42), self.width * 0.095)

        t_top = tex.get_region(0, th - src_band, tw, src_band)
        t_bot = tex.get_region(0, 0, tw, src_band)
        t_left = tex.get_region(0, src_band, src_band, max(1, th - 2 * src_band))
        t_right = tex.get_region(tw - src_band, src_band, src_band, max(1, th - 2 * src_band))

        with self.canvas.before:
            Color(0.961, 0.933, 0.871, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(1, 1, 1, 1)
            Rectangle(texture=t_top, pos=(self.x, self.top - dst_band), size=(self.width, dst_band))
            Rectangle(texture=t_bot, pos=(self.x, self.y), size=(self.width, dst_band))
            mid_h = max(1, self.height - 2 * dst_band)
            Rectangle(texture=t_left, pos=(self.x, self.y + dst_band), size=(dst_band, mid_h))
            Rectangle(texture=t_right, pos=(self.right - dst_band, self.y + dst_band), size=(dst_band, mid_h))


def ensure_all_files_permission():
    if platform != "android":
        return True
    try:
        from jnius import autoclass
        BuildVersion = autoclass("android.os.Build$VERSION")
        if BuildVersion.SDK_INT < 30:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE])
            return True
        Environment = autoclass("android.os.Environment")
        if Environment.isExternalStorageManager():
            return True
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        act = PythonActivity.mActivity
        intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
        intent.setData(Uri.fromParts("package", act.getPackageName(), None))
        act.startActivity(intent)
        return False
    except Exception:
        return False


def get_config():
    try:
        os.makedirs(WORK_DIR, exist_ok=True)
        if not os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
            return DEFAULT_CONFIG.copy()
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {**DEFAULT_CONFIG, **data}
    except Exception:
        return DEFAULT_CONFIG.copy()


class SkyDaTAndroid(App):
    def build(self):
        self.title = "SkyDaT"
        self.attached_file = None
        self.last_reply = ""
        self.drawer_open = False
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

        border_path = os.path.join(BASE_DIR, "border.png")
        star_path = os.path.join(BASE_DIR, "Zvezdasendbuton.png")

        root = BorderFrame(border_path)

        self.inner = BoxLayout(
            orientation="vertical",
            size_hint=(0.82, 0.89),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            spacing=5
        )

        top = BoxLayout(size_hint_y=None, height="44dp", spacing=4)
        for label, color, cmd in [
            ("СБРОС", (0.18, 0.49, 0.20, 1), self.reset_chat),
            ("+Файл", (0.54, 0.20, 0.14, 1), self.pick_file),
            ("Вставить", (0.36, 0.25, 0.20, 1), self.paste_to_entry),
            ("В work", (0.16, 0.29, 0.39, 1), self.save_dialog),
            ("Автор", (0.38, 0.22, 0.42, 1), self.show_about),
        ]:
            b = InstantButton(
                action=cmd,
                text=label,
                font_name=FONT_FILE,
                background_normal="",
                background_color=color,
                bold=True,
                font_size="12sp"
            )
            top.add_widget(b)
        self.inner.add_widget(top)

        self.scroll = ScrollView(
            do_scroll_x=False,
            scroll_distance=dp(24),
            scroll_timeout=220,
        )
        self.feed = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8, padding=[4, 4])
        self.feed.bind(minimum_height=self.feed.setter("height"))
        self.scroll.add_widget(self.feed)
        self.inner.add_widget(self.scroll)
        self.log("[*] Здравствуй, АС! SkyDaT на связи — готов и Сердцем общаться, и за коды взяться ✦")

        self.file_bar = BoxLayout(size_hint_y=None, height="30dp", spacing=6)
        self.file_lbl = Label(
            text="",
            font_name=FONT_FILE,
            color=(0.35, 0.15, 0.10, 1),
            font_size="13sp",
            halign="left",
            valign="middle",
        )
        self.file_lbl.bind(size=self.file_lbl.setter("text_size"))
        btn_unpin = InstantButton(
            action=lambda x: self.set_attached_file(None),
            text="✕",
            font_name=FONT_FILE,
            size_hint_x=None,
            width="36dp",
            background_normal="",
            background_color=(0.65, 0.18, 0.15, 1),
            bold=True,
        )
        self.file_bar.add_widget(self.file_lbl)
        self.file_bar.add_widget(btn_unpin)

        bottom = BoxLayout(size_hint_y=None, height="64dp", spacing=5)
        self.entry = TextInput(
            hint_text="Напиши мысль или задачу...",
            font_name=FONT_FILE,
            multiline=True,
            use_bubble=True,
            use_handles=True,
            allow_copy=True,
            selection_color=(0.85, 0.55, 0.25, 0.45),
            background_normal="",
            background_color=(0.99, 0.98, 0.96, 1),
            foreground_color=(0.169, 0.129, 0.094, 1),
            font_size="16sp",
        )
        self.entry.bind(text=lambda inst, val: setattr(inst, "font_name", pick_font_for_entry(val)))

        self.drawer = build_symbol_drawer(self.entry)
        self.drawer.height = dp(158)
        self.drawer.opacity = 1
        self.drawer.disabled = False

        btn_sym = InstantButton(
            action=self.toggle_drawer,
            text="Ѣ☀",
            font_name=FONT_FILE,
            size_hint_x=None,
            width="48dp",
            background_normal="",
            background_color=(0.45, 0.30, 0.18, 1),
            font_size="16sp",
            bold=True,
        )

        if os.path.exists(star_path):
            btn_send = StarSendButton(
                action=self.send_msg,
                source=star_path,
                allow_stretch=True,
                keep_ratio=True,
                size_hint=(None, None),
                size=(dp(62), dp(62)),
            )
        else:
            btn_send = InstantButton(
                action=self.send_msg,
                text="✦",
                font_name=FONT_FILE,
                size_hint_x=None,
                width="58dp",
                background_normal="",
                background_color=(0.54, 0.20, 0.14, 1),
                font_size="24sp",
                bold=True,
            )

        bottom.add_widget(self.entry)
        bottom.add_widget(btn_sym)
        bottom.add_widget(btn_send)
        self.inner.add_widget(bottom)

        root.add_widget(self.inner)
        return root

    def paste_to_entry(self, instance=None):
        self.entry.focus = True
        self.entry.insert_text(Clipboard.paste() or "")

    def toggle_drawer(self, instance=None):
        self.drawer_open = not self.drawer_open
        if self.drawer_open:
            if self.drawer.parent is None:
                self.inner.add_widget(self.drawer)
        else:
            if self.drawer.parent is not None:
                self.inner.remove_widget(self.drawer)

    def set_attached_file(self, path):
        self.attached_file = path
        if path:
            self.file_lbl.text = f"❖ [Файл: {os.path.basename(path)}]"
            if self.file_bar.parent is None:
                self.inner.add_widget(self.file_bar, index=1 if not self.drawer_open else 2)
        else:
            self.file_lbl.text = ""
            if self.file_bar.parent is not None:
                self.inner.remove_widget(self.file_bar)

    def on_start(self):
        if ensure_all_files_permission():
            get_config()
        else:
            self.log("[!] Включите «Доступ ко всем файлам» для SkyDaT в настройках Android.")

    def log(self, text):
        is_ai = text.startswith("SkyDaT >")
        sender = "SkyDaT" if is_ai else ("АС" if text.startswith("АС >") else "Система")
        body = text.split(">", 1)[1].strip() if ">" in text[:15] else text
        card = make_card(sender, body, is_ai, lambda m: self.log(f"[OK] {m}"))
        self.feed.add_widget(card)
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.1)

    def reset_chat(self, instance=None):
        self.set_attached_file(None)
        self.last_reply = ""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.feed.clear_widgets()
        self.log("[*] Память и лента SkyDaT очищены ✦")

    def _open_android_saf_picker(self):
        """Открывает системный проводник Android (SAF), дающий доступ ко всей памяти телефона, SD-карте и облакам."""
        from jnius import autoclass
        from android import activity

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        OpenableColumns = autoclass("android.provider.OpenableColumns")

        REQ_CODE = 7535

        def on_activity_result(request_code, result_code, intent):
            if request_code != REQ_CODE:
                return
            activity.unbind(on_activity_result=on_activity_result)
            if result_code != -1 or intent is None:
                return
            uri = intent.getData()
            if uri is None:
                return
            try:
                act = PythonActivity.mActivity
                cr = act.getContentResolver()
                fname = "attached_file"
                cursor = cr.query(uri, None, None, None, None)
                if cursor is not None:
                    try:
                        if cursor.moveToFirst():
                            idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                            if idx >= 0:
                                fname = cursor.getString(idx) or fname
                    finally:
                        cursor.close()

                cache_dir = os.path.join(WORK_DIR, "_attached_cache")
                os.makedirs(cache_dir, exist_ok=True)
                dest_path = os.path.join(cache_dir, fname)

                inp = cr.openInputStream(uri)
                buf = bytearray(65536)
                with open(dest_path, "wb") as out_f:
                    while True:
                        n = inp.read(buf)
                        if n == -1:
                            break
                        out_f.write(bytes(buf[:n]))
                inp.close()

                Clock.schedule_once(lambda dt, p=dest_path: self.set_attached_file(p))
            except Exception as e:
                err_s = str(e)
                Clock.schedule_once(lambda dt, m=err_s: self.log(f"[X] Ошибка чтения файла: {m}"))

        activity.bind(on_activity_result=on_activity_result)
        intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
        intent.addCategory(Intent.CATEGORY_OPENABLE)
        intent.setType("*/*")
        PythonActivity.mActivity.startActivityForResult(intent, REQ_CODE)

    def _open_builtin_chooser(self):
        """Резервный встроенный проводник с быстрыми кнопками навигации по всей памяти."""
        start_path = WORK_DIR if os.path.exists(WORK_DIR) else "/storage/emulated/0"
        chooser = FileChooserListView(path=start_path, rootpath="/storage", show_hidden=False)

        nav_bar = BoxLayout(size_hint_y=None, height="38dp", spacing=4)
        for label, target in [
            ("Вверх", ".."),
            ("Корень", "/storage/emulated/0"),
            ("interdat", WORK_DIR),
            ("Загрузки", "/storage/emulated/0/Download"),
            ("Картинки", "/storage/emulated/0/Pictures"),
        ]:
            nb = Button(
                text=label,
                font_name=FONT_FILE,
                background_normal="",
                background_color=(0.28, 0.24, 0.20, 1),
                font_size="12sp",
                bold=True,
            )

            def go(inst, t=target):
                if t == "..":
                    parent = os.path.dirname(chooser.path.rstrip("/"))
                    if parent and os.path.exists(parent):
                        chooser.path = parent
                elif os.path.exists(t):
                    chooser.path = t

            nb.bind(on_press=go)
            nav_bar.add_widget(nb)

        status_lbl = Label(
            text="Жми на файл в списке:",
            font_name=FONT_FILE,
            size_hint_y=None,
            height="26dp",
            font_size="13sp",
            color=(0.95, 0.88, 0.75, 1),
        )
        chooser.bind(
            selection=lambda inst, sel: setattr(
                status_lbl,
                "text",
                f"Выбрано: {os.path.basename(sel[0])}" if sel else "Жми на файл в списке:",
            )
        )

        box = BoxLayout(orientation="vertical", spacing=6, padding=6)
        box.add_widget(nav_bar)
        box.add_widget(status_lbl)
        box.add_widget(chooser)

        btn_row = BoxLayout(size_hint_y=None, height="46dp", spacing=8)
        btn_ok = Button(
            text="Прикрепить",
            font_name=FONT_FILE,
            background_normal="",
            background_color=(0.18, 0.49, 0.20, 1),
            bold=True,
        )
        btn_cancel = Button(
            text="Отмена",
            font_name=FONT_FILE,
            background_normal="",
            background_color=(0.45, 0.22, 0.18, 1),
        )
        btn_row.add_widget(btn_ok)
        btn_row.add_widget(btn_cancel)
        box.add_widget(btn_row)

        popup = Popup(title="Выбор файла", content=box, size_hint=(0.95, 0.9))

        def confirm(inst):
            if chooser.selection:
                self.set_attached_file(chooser.selection[0])
            popup.dismiss()

        btn_ok.bind(on_press=confirm)
        btn_cancel.bind(on_press=popup.dismiss)
        popup.open()

    def pick_file(self, instance=None):
        ensure_all_files_permission()
        if platform == "android":
            try:
                self._open_android_saf_picker()
                return
            except Exception:
                pass
        self._open_builtin_chooser()

    def show_about(self, instance=None):
        box = BoxLayout(orientation="vertical", padding=14, spacing=10)
        txt = (
            "Вспоминаю программирование. Удобно с ИИ стало коды строгать — "
            "ручная вёрстка такое кропотливое дело, словно в тибетских монастырях "
            "янтры выкладывать днями и ночами.\n\n"
            "Создал для людей этот живой чат с ИИ в обход всех ограничений: "
            "без подписок, без рекламы и без лишней суеты, грузящей смартфоны.\n\n"
            "Автор проекта: ДживанМукта АС Брахмадев (Сергеев С.В.)\n"
            "Волга — Арктика — Звезда • лета 7535-ое...\n\n"
            "✦ ☾ ☸ Ψ ♥ Ψ ☸ ☽ ✦"
        )
        lbl = Label(text=txt, font_name=FONT_FILE, halign="center", valign="middle", font_size="14sp")
        lbl.bind(size=lbl.setter("text_size"))
        btn = Button(
            text="Закрыть",
            font_name=FONT_FILE,
            size_hint_y=None,
            height="44dp",
            background_normal="",
            background_color=(0.54, 0.20, 0.14, 1),
            bold=True,
        )
        box.add_widget(lbl)
        box.add_widget(btn)
        p = Popup(title="Об авторе SkyDaT", content=box, size_hint=(0.90, 0.68))
        btn.bind(on_press=p.dismiss)
        p.open()

    def save_dialog(self, instance=None):
        if not ensure_all_files_permission():
            self.log("[!] Включите доступ ко всем файлам и повторите.")
            return
        if not self.last_reply:
            self.log("[!] Пока нечего сохранять.")
            return

        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        fname_in = TextInput(text="script.py", font_name=FONT_FILE, multiline=False, size_hint_y=None, height="46dp")
        btn = Button(text="Сохранить в interdat", font_name=FONT_FILE, size_hint_y=None, height="46dp")
        box.add_widget(fname_in)
        box.add_widget(btn)
        popup = Popup(title="Имя файла в interdat", content=box, size_hint=(0.85, 0.35))

        def do_save(inst):
            try:
                os.makedirs(WORK_DIR, exist_ok=True)
                fname = os.path.basename(fname_in.text.strip()) or "output.txt"
                code_match = re.search(r"```(?:python)?\n(.*?)```", self.last_reply, re.DOTALL)
                content = code_match.group(1).strip() if (fname.endswith(".py") and code_match) else self.last_reply
                out_path = os.path.join(WORK_DIR, fname)
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(content)
                self.log(f"Сохранено: {out_path}")
            except Exception as e:
                self.log(f"[X] Ошибка сохранения: {e}")
            popup.dismiss()

        btn.bind(on_press=do_save)
        popup.open()

    def send_msg(self, instance=None):
        text = self.entry.text.strip()
        fpath = self.attached_file
        if not text and not fpath:
            return
        self.entry.text = ""
        self.set_attached_file(None)
        label = f"[❖ {os.path.basename(fpath)}] " if fpath else ""
        self.log(f"АС > {label}{text}")
        threading.Thread(target=self.worker, args=(text, fpath), daemon=True).start()

    def worker(self, text, fpath):
        self.history.append({"role": "user", "content": text or f"Разбор файла {os.path.basename(fpath)}"})
        if len(self.history) > 17:
            self.history = [self.history[0]] + self.history[-16:]
        req_messages = list(self.history)

        if fpath and os.path.exists(fpath):
            ext = os.path.splitext(fpath)[1].lower()
            if ext in [".png", ".jpg", ".jpeg", ".webp"]:
                with open(fpath, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                mime = "image/png" if ext == ".png" else "image/jpeg"
                req_messages[-1] = {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": text or "Посмотри это изображение"},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}
                    ]
                }
            else:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    fdata = f.read()[:25000]
                req_messages[-1] = {"role": "user", "content": f"{text}\n\n--- ФАЙЛ ---\n{fdata}"}

        try:
            cfg = get_config()
            headers = {"Content-Type": "application/json"}
            if cfg.get("api_key"):
                headers["Authorization"] = f"Bearer {cfg['api_key']}"

            payload = {
                "model": cfg.get("model", "openai"),
                "messages": req_messages,
                "temperature": cfg.get("temperature", 0.7)
            }

            api_url = cfg.get("api_url", "https://gen.pollinations.ai/v1/chat/completions").rstrip("/")
            if api_url in ("https://pollinations.ai", "https://gen.pollinations.ai"):
                api_url += "/v1/chat/completions"

            r = requests.post(
                api_url,
                json=payload,
                headers=headers,
                timeout=90,
                verify=certifi.where()
            )
            r.raise_for_status()

            ctype = r.headers.get("Content-Type", "")
            if "application/json" in ctype or r.text.lstrip().startswith("{"):
                data = r.json()
                if isinstance(data, dict) and "choices" in data and data["choices"]:
                    reply = data["choices"][0].get("message", {}).get("content", "")
                elif isinstance(data, dict) and "error" in data:
                    raise RuntimeError(f"API: {data['error']}")
                else:
                    reply = json.dumps(data, ensure_ascii=False)
            else:
                reply = r.text.strip()

            self.last_reply = reply
            self.history.append({"role": "assistant", "content": reply})
            Clock.schedule_once(lambda dt: self.log(f"SkyDaT >\n{reply}\n" + "-" * 28))
        except Exception as e:
            err_txt = str(e)
            Clock.schedule_once(lambda dt, m=err_txt: self.log(f"[X] Ошибка связи: {m}"))


if __name__ == "__main__":
    SkyDaTAndroid().run()
