import os, re, base64, threading
from io import BytesIO
from PIL import Image as PILImage
import requests

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.core.clipboard import Clipboard

WORK_DIR = "/storage/emulated/0/Documents/work"
os.makedirs(WORK_DIR, exist_ok=True)

API_URL = "https://" + "text.pollinations.ai" + "/openai"
SYSTEM_PROMPT = (
    "Ты — соавтор и технический ассистент проекта «Летопись Пробуждения» • Том VI. "
    "Автор: ДживанМукта Ата Брахмадев (Сергеев Сергей Владимирович). "
    "Среда: Android / Termux, папка /storage/emulated/0/Documents/work, чистый Pillow. "
    "Правила: всегда используй букву «Ёё», сохраняй санскритские термины, выдавай код цельными блоками."
)

Window.softinput_mode = "below_target"

class SkyDaTAndroid(App):
    def build(self):
        self.title = "SkyDaT"
        self.attached_file = None
        self.last_reply = ""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

        root = FloatLayout()

        # Фоновая рамка
        if os.path.exists("border.png"):
            bg = Image(source="border.png", allow_stretch=True, keep_ratio=False, size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
            root.add_widget(bg)

        # Рабочий контейнер внутри рамки
        inner = BoxLayout(
            orientation="vertical",
            size_hint=(0.89, 0.92),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            spacing=6
        )

        # Верхняя панель
        top = BoxLayout(size_hint_y=None, height="46dp", spacing=4)
        btn_reset = Button(text="● СБРОС", background_normal="", background_color=(0.18, 0.49, 0.20, 1), bold=True)
        btn_reset.bind(on_release=self.reset_chat)

        btn_file = Button(text="📎 Файл", background_normal="", background_color=(0.54, 0.20, 0.14, 1), bold=True)
        btn_file.bind(on_release=self.pick_file)

        btn_paste = Button(text="📋 Вставить", background_normal="", background_color=(0.36, 0.25, 0.20, 1), bold=True)
        btn_paste.bind(on_release=lambda x: self.entry.insert_text(Clipboard.paste() or ""))

        btn_save = Button(text="💾 В work", background_normal="", background_color=(0.16, 0.29, 0.39, 1), bold=True)
        btn_save.bind(on_release=self.save_dialog)

        top.add_widget(btn_reset)
        top.add_widget(btn_file)
        top.add_widget(btn_paste)
        top.add_widget(btn_save)
        inner.add_widget(top)

        # Пергаментный лист диалога
        self.chat = TextInput(
            text="🔱 Намаскарам, Брахмадев! SkyDaT готов к работе.\n\n",
            readonly=True,
            background_normal="",
            background_color=(0.957, 0.937, 0.902, 1),
            foreground_color=(0.169, 0.129, 0.094, 1),
            font_size="16sp",
            padding=[12, 12]
        )
        inner.add_widget(self.chat)

        # Нижняя панель ввода
        bottom = BoxLayout(size_hint_y=None, height="64dp", spacing=6)
        self.entry = TextInput(
            hint_text="Напиши задачу или команду...",
            multiline=True,
            background_normal="",
            background_color=(0.984, 0.973, 0.953, 1),
            foreground_color=(0.169, 0.129, 0.094, 1),
            font_size="16sp"
        )
        btn_send = Button(
            text="➤",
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

    def log(self, text):
        self.chat.text += text + "\n\n"
        self.chat.cursor = (0, len(self.chat.text))

    def reset_chat(self, instance):
        self.attached_file = None
        self.last_reply = ""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.chat.text = "🔱 Намаскарам, Брахмадев! Память и экран SkyDaT очищены.\n\n"

    def pick_file(self, instance):
        chooser = FileChooserListView(path="/storage/emulated/0")
        box = BoxLayout(orientation="vertical")
        box.add_widget(chooser)
        btn = Button(text="Прикрепить выбранный файл", size_hint_y=None, height="48dp")
        box.add_widget(btn)
        popup = Popup(title="Выбор файла", content=box, size_hint=(0.95, 0.9))

        def confirm(inst):
            if chooser.selection:
                self.attached_file = chooser.selection[0]
                self.log(f"📎 Прикреплён: {os.path.basename(self.attached_file)}")
            popup.dismiss()

        btn.bind(on_release=confirm)
        popup.open()

    def save_dialog(self, instance):
        if not self.last_reply:
            self.log("⚠️ Пока нечего сохранять.")
            return
        box = BoxLayout(orientation="vertical", padding=10, spacing=10)
        fname_in = TextInput(text="script.py", multiline=False, size_hint_y=None, height="46dp")
        btn = Button(text="Сохранить в work", size_hint_y=None, height="46dp")
        box.add_widget(fname_in)
        box.add_widget(btn)
        popup = Popup(title="Имя файла в work", content=box, size_hint=(0.85, 0.35))

        def do_save(inst):
            fname = os.path.basename(fname_in.text.strip()) or "output.txt"
            code_match = re.search(r"```(?:python)?\n(.*?)```", self.last_reply, re.DOTALL)
            content = code_match.group(1).strip() if (fname.endswith(".py") and code_match) else self.last_reply
            with open(os.path.join(WORK_DIR, fname), "w", encoding="utf-8") as f:
                f.write(content)
            self.log(f"💾 Сохранено: {WORK_DIR}/{fname}")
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
        label = f"[📎 {os.path.basename(fpath)}] " if fpath else ""
        self.log(f"Брахмадев > {label}{text}")
        threading.Thread(target=self.worker, args=(text, fpath), daemon=True).start()

    def worker(self, text, fpath):
        self.history.append({"role": "user", "content": text or f"Разбор файла {os.path.basename(fpath)}"})
        req_messages = list(self.history)

        if fpath and os.path.exists(fpath):
            ext = os.path.splitext(fpath)[1].lower()
            if ext in [".png", ".jpg", ".jpeg", ".webp"]:
                img = PILImage.open(fpath).convert("RGB")
                img.thumbnail((1280, 1280))
                buf = BytesIO()
                img.save(buf, format="JPEG", quality=80)
                b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
                req_messages[-1] = {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": text or "Посмотри это изображение"},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
                    ]
                }
            else:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    fdata = f.read()[:25000]
                req_messages[-1] = {"role": "user", "content": f"{text}\n\n--- ФАЙЛ ---\n{fdata}"}

        try:
            r = requests.post(API_URL, json={"model": "openai", "messages": req_messages, "temperature": 0.4}, timeout=90)
            reply = r.json()["choices"][0]["message"]["content"]
            self.last_reply = reply
            self.history.append({"role": "assistant", "content": reply})
            Clock.schedule_once(lambda dt: self.log(f"SkyDaT >\n{reply}\n" + "—" * 28))
        except Exception as e:
            Clock.schedule_once(lambda dt: self.log(f"❌ Ошибка связи: {e}"))

if __name__ == "__main__":
    SkyDaTAndroid().run()
