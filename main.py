from kivy.uix.scrollview import ScrollView
from ui_cards import make_card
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
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.core.clipboard import Clipboard

WORK_DIR = "/storage/emulated/0/Documents/interdat"
CONFIG_PATH = os.path.join(WORK_DIR, "config.json")

DEFAULT_CONFIG = {
    "api_url": "https://pollinations.ai",
    "api_key": "",
    "model": "openai",
    "temperature": 0.4
}

SYSTEM_PROMPT = (
    "Ты — соавтор и технический ассистент проекта «Летопись Пробуждения» • Том VI. "
    "Автор: ДживанМукта Ата Брахмадев (Сергеев Сергей Владимирович). "
    "Среда: Android / Termux, папка /storage/emulated/0/Documents/interdat, чистый Python и Pillow (НИКОГДА не используй magick/ImageMagick). Отвечай кратко, давай чистый рабочий код. "
    "Правила: всегда используй букву «Ё», сохраняй санскритские термины, выдавай код цельными блоками."
)

Window.softinput_mode = "below_target"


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


def ensure_storage_access():
    if platform != "android":
        return True
    try:
        from jnius import autoclass
        BuildVersion = autoclass("android.os.Build$VERSION")
        if BuildVersion.SDK_INT < 30:
            from android.permissions import request_permissions, Permission
            request_permissions([
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE
            ])
            return True

        Environment = autoclass("android.os.Environment")
        if Environment.isExternalStorageManager():
            return True

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")

        activity = PythonActivity.mActivity
        intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION)
        uri = Uri.fromParts("package", activity.getPackageName(), None)
        intent.setData(uri)
        activity.startActivity(intent)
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
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

        root = FloatLayout()

        if os.path.exists("border.png"):
            bg = Image(source="border.png", allow_stretch=True, keep_ratio=False, size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
            root.add_widget(bg)

        inner = BoxLayout(
            orientation="vertical",
            size_hint=(0.88, 0.91),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            spacing=6
        )

        top = BoxLayout(size_hint_y=None, height="46dp", spacing=4)
        for label, color, cmd in [
            ("СБРОС", (0.18, 0.49, 0.20, 1), self.reset_chat),
            ("+Файл", (0.54, 0.20, 0.14, 1), self.pick_file),
            ("Вставить", (0.36, 0.25, 0.20, 1), lambda x: self.entry.insert_text(Clipboard.paste() or "")),
            ("В work", (0.16, 0.29, 0.39, 1), self.save_dialog),
            ("Автор", (0.38, 0.22, 0.42, 1), self.show_about),
        ]:
            b = Button(text=label, background_normal="", background_color=color, bold=True, font_size="14sp")
            b.bind(on_release=cmd)
            top.add_widget(b)
        inner.add_widget(top)

        self.scroll = ScrollView(do_scroll_x=False)
        self.feed = BoxLayout(orientation="vertical", size_hint_y=None, spacing=8, padding=[6, 6])
        self.feed.bind(minimum_height=self.feed.setter("height"))
        self.scroll.add_widget(self.feed)
        inner.add_widget(self.scroll)
        self.log("[*] Намаскарам, Брахмадев! SkyDaT готов к работе.")

        bottom = BoxLayout(size_hint_y=None, height="64dp", spacing=6)
        self.entry = TextInput(
            hint_text="Напиши задачу или команду...",
            multiline=True,
            background_normal="",
            background_color=(0.984, 0.973, 0.953, 1),
            foreground_color=(0.169, 0.129, 0.094, 1),
            font_size="16sp",
        )
        btn_send = Button(
            text=">>",
            size_hint_x=None,
            width="58dp",
            background_normal="",
            background_color=(0.54, 0.20, 0.14, 1),
            font_size="22sp",
            bold=True
        )
        btn_send.bind(on_release=self.send_msg)

        bottom.add_widget(self.entry)
        bottom.add_widget(btn_send)
        inner.add_widget(bottom)

        root.add_widget(inner)
        return root

    def on_start(self):
        ensure_all_files_permission()
        if ensure_storage_access():
            get_config()
        else:
            self.log("[!] Включите «Доступ ко всем файлам» для SkyDaT в открывшихся настройках Android.")

    def log(self, text):
        is_ai = text.startswith("SkyDaT >")
        sender = "SkyDaT" if is_ai else ("Брахмадев" if text.startswith("Брахмадев >") else "Система")
        body = text.split(">", 1)[1].strip() if ">" in text[:15] else text
        card = make_card(sender, body, is_ai, lambda m: self.log(f"[OK] {m}"))
        self.feed.add_widget(card)
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.1)

    def reset_chat(self, instance):
        self.attached_file = None
        self.last_reply = ""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.feed.clear_widgets()
        self.log("[*] Память и экран SkyDaT очищены.")

    def pick_file(self, instance):
        if not ensure_all_files_permission():
            self.log("[!] Включите доступ ко всем файлам и снова нажмите +Файл.")
            return
        if not ensure_storage_access():
            self.log("[!] Разрешите доступ ко всем файлам и снова нажмите «+Файл».")
            return

        start_path = WORK_DIR if os.path.exists(WORK_DIR) else "/storage/emulated/0"
        chooser = FileChooserListView(path=start_path)
        box = BoxLayout(orientation="vertical")
        box.add_widget(chooser)
        btn = Button(text="Прикрепить выбранный файл", size_hint_y=None, height="48dp")
        box.add_widget(btn)
        popup = Popup(title="Выбор файла", content=box, size_hint=(0.95, 0.9))

        def confirm(inst):
            if chooser.selection:
                self.attached_file = chooser.selection[0]
                self.log(f"+Прикреплён: {os.path.basename(self.attached_file)}")
            popup.dismiss()

        btn.bind(on_release=confirm)
        popup.open()

    def show_about(self, instance):
        from kivy.uix.label import Label
        box = BoxLayout(orientation="vertical", padding=14, spacing=12)
        txt = (
            "ДживанМукта Брахмасми\n(Сергеев С.В. Вольск до н.э.)\n\n"
            "Всем Ом Намо Нараянае!\n\n"
            "Помидорами не забрасывайте, это мой первый проект на Питоне."
        )
        lbl = Label(text=txt, halign="center", valign="middle", font_size="16sp")
        lbl.bind(size=lbl.setter("text_size"))
        btn = Button(text="Закрыть", size_hint_y=None, height="46dp", background_normal="", background_color=(0.54, 0.20, 0.14, 1))
        box.add_widget(lbl)
        box.add_widget(btn)
        p = Popup(title="Об авторе SkyDaT", content=box, size_hint=(0.88, 0.5))
        btn.bind(on_release=p.dismiss)
        p.open()

    def save_dialog(self, instance):
        if not ensure_all_files_permission():
            self.log("[!] Включите доступ ко всем файлам и повторите.")
            return
        if not self.last_reply:
            self.log("[!] Пока нечего сохранять.")
            return
        if not ensure_storage_access():
            self.log("[!] Разрешите доступ ко всем файлам и повторите сохранение.")
            return

        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        fname_in = TextInput(text="script.py", multiline=False, size_hint_y=None, height="46dp")
        btn = Button(text="Сохранить в work", size_hint_y=None, height="46dp")
        box.add_widget(fname_in)
        box.add_widget(btn)
        popup = Popup(title="Имя файла в work", content=box, size_hint=(0.85, 0.35))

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

        btn.bind(on_release=do_save)
        popup.open()

    def send_msg(self, instance):
        text = self.entry.text.strip()
        fpath = self.attached_file
        if not text and not fpath:
            return
        self.entry.text = ""
        self.attached_file = None
        label = f"[+{os.path.basename(fpath)}] " if fpath else ""
        self.log(f"Брахмадев > {label}{text}")
        threading.Thread(target=self.worker, args=(text, fpath), daemon=True).start()

    def worker(self, text, fpath):
        self.history.append({"role": "user", "content": text or f"Разбор файла {os.path.basename(fpath)}"})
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
                "model": "openai",
                "messages": req_messages,
                "temperature": cfg.get("temperature", 0.4)
            }

            r = requests.post(
                (cfg["api_url"].rstrip("/") + "/v1/chat/completions" if cfg.get("api_url", "").rstrip("/") in ("https://pollinations.ai", "https://pollinations.ai") else cfg["api_url"]),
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
