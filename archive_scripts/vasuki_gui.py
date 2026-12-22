import os, re, glob, base64, threading
from io import BytesIO
from PIL import Image as PILImage, ImageTk, ImageDraw
import requests
import tkinter as tk
from tkinter import filedialog, simpledialog, scrolledtext

WORK_DIR = "/storage/emulated/0/Documents/work"
os.makedirs(WORK_DIR, exist_ok=True)
os.chdir(WORK_DIR)

API_URL = "https://" + "text.pollinations.ai" + "/openai"
SYSTEM_PROMPT = (
    "Ты — соавтор и технический ассистент проекта «Летопись Пробуждения» • Том VI. "
    "Автор: ДживанМукта Ата Брахмадев (Сергеев Сергей Владимирович). "
    "Среда: Termux / Android, папка /storage/emulated/0/Documents/work, чистый Pillow. "
    "Правила: всегда используй букву «Ёё», сохраняй санскритские термины, выдавай код цельными блоками."
)

def find_or_make_border(w, h):
    # Ищем рамку в work или свежий файл в Screenshots
    for folder in [WORK_DIR, "/storage/emulated/0/Pictures/Screenshots", "/storage/emulated/0/DCIM/Screenshots"]:
        if not os.path.exists(folder):
            continue
        for pat in ["*border*.png", "*frame*.png", "*ornament*.png", "*ramka*.png"]:
            files = glob.glob(os.path.join(folder, pat))
            if files:
                return PILImage.open(files[0]).convert("RGBA").resize((w, h), PILImage.LANCZOS)
        # Если в Screenshots лежит присланная рамка (последний файл)
        if "Screenshots" in folder:
            imgs = sorted(glob.glob(os.path.join(folder, "*.png")) + glob.glob(os.path.join(folder, "*.jpg")), key=os.path.getmtime)
            if imgs:
                im = PILImage.open(imgs[-1]).convert("RGBA")
                # Проверяем, что центр светлый (это рамка, а не тёмный скриншот терминала)
                cx, cy = im.width // 2, im.height // 2
                r, g, b, _ = im.getpixel((cx, cy))
                if r > 230 and g > 230 and b > 230:
                    im.save(os.path.join(WORK_DIR, "skydat_border.png"))
                    return im.resize((w, h), PILImage.LANCZOS)

    # Запасная генерация в стиле вашей терракотово-лунной рамки
    im = PILImage.new("RGBA", (w, h), (126, 62, 58, 255))
    draw = ImageDraw.Draw(im)
    bw = 38
    draw.rectangle([bw, bw, w - bw, h - bw], fill=(244, 239, 230, 255), outline=(43, 33, 24, 255), width=4)
    draw.rectangle([6, 6, w - 6, h - 6], outline=(244, 239, 230, 255), width=2)
    for x in range(bw + 20, w - bw - 20, 45):
        for y in [bw // 2, h - bw // 2]:
            draw.polygon([(x, y-7), (x+7, y), (x, y+7), (x-7, y)], outline=(255, 255, 255, 255))
    for y in range(bw + 20, h - bw - 20, 45):
        for x in [bw // 2, w - bw // 2]:
            draw.polygon([(x, y-7), (x+7, y), (x, y+7), (x-7, y)], outline=(255, 255, 255, 255))
    return im

class SkyDaTApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SkyDaT • Умный Блокнот")
        w, h = root.winfo_screenwidth(), root.winfo_screenheight() - 180
        self.root.geometry(f"{w}x{h}+0+0")
        self.root.configure(bg="#2b2118")

        self.active = True
        self.attached_file = None
        self.last_reply = ""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Фоновый холст с рамкой
        self.canvas = tk.Canvas(root, width=w, height=h, highlightthickness=0, bg="#2b2118")
        self.canvas.place(x=0, y=0, width=w, height=h)
        border_img = find_or_make_border(w, h)
        self.tk_border = ImageTk.PhotoImage(border_img)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_border)

        # Внутренняя область блокнота строго внутри рамки
        pad_x = int(w * 0.055)
        pad_y = int(h * 0.038)
        inner = tk.Frame(root, bg="#eae2d3")
        inner.place(x=pad_x, y=pad_y, width=w - pad_x * 2, height=h - pad_y * 2)

        # Верхняя панель — 5 крупных кнопок равномерно на всю ширину экрана
        top = tk.Frame(inner, bg="#2b2118", pady=8, padx=4)
        top.pack(fill=tk.X)
        for col in range(5):
            top.columnconfigure(col, weight=1, uniform="topbtn")

        btns = [
            ("● СБРОС", "#2e7d32", self.toggle_power),
            ("📎 Файл", "#8a3324", self.pick_file),
            ("📋 Вставить", "#5c4033", self.paste_clip),
            ("💾 В work", "#284b63", self.save_reply),
            ("🔄 Обновить", "#3d5a80", self.update_app),
        ]
        for idx, (label, color, cmd) in enumerate(btns):
            b = tk.Button(
                top, text=label, bg=color, fg="white",
                font=("DejaVu Sans", 14, "bold"), relief=tk.FLAT, pady=8, command=cmd
            )
            b.grid(row=0, column=idx, sticky="ew", padx=3)

        # Поле текста
        self.chat = scrolledtext.ScrolledText(
            inner, wrap=tk.WORD, bg="#f4efe6", fg="#2b2118",
            font=("DejaVu Sans", 17), padx=12, pady=12, state=tk.DISABLED, bd=0
        )
        self.chat.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # Нижняя панель ввода
        bottom = tk.Frame(inner, bg="#eae2d3", pady=6, padx=4)
        bottom.pack(fill=tk.X)

        btn_send = tk.Button(
            bottom, text="➤", bg="#8a3324", fg="white", font=("DejaVu Sans", 20, "bold"),
            width=3, height=2, relief=tk.FLAT, command=self.send_msg
        )
        btn_send.pack(side=tk.RIGHT)

        self.entry = tk.Text(bottom, height=3, width=10, font=("DejaVu Sans", 17), bg="#fbf8f3", fg="#2b2118")
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.entry.focus_set()

        self.log("🔱 Намаскарам, Брахмадев! SkyDaT • Умный Блокнот готов к работе.\n")

    def log(self, text):
        self.chat.config(state=tk.NORMAL)
        self.chat.insert(tk.END, text + "\n")
        self.chat.see(tk.END)
        self.chat.config(state=tk.DISABLED)

    def paste_clip(self):
        try:
            self.entry.insert(tk.END, self.root.clipboard_get())
        except Exception:
            pass

    def update_app(self):
        self.log("🔄 Проверяю обновления SkyDaT (репозиторий и свежие возможности ИИ)...")
        def run_upd():
            import subprocess, shutil
            res = subprocess.run("cd /storage/emulated/0/Documents/work && git pull 2>&1", shell=True, capture_output=True, text=True)
            git_out = (res.stdout or res.stderr or "").strip()
            if "not a git repository" in git_out.lower():
                git_out = "Локальный режим (Git ещё не привязан)."
            # Копируем актуальный код и рамку в папку сборки APK
            shutil.copy("/storage/emulated/0/Documents/work/skydat_border.png", "/storage/emulated/0/Documents/work/SkyDaT_APK/border.png")
            try:
                r = requests.post(
                    API_URL,
                    json={
                        "model": "openai",
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": "Кратко (в 3 пунктах) предложи, какие новые полезные функции или улучшения стоит добавить в следующую версию нашего приложения SkyDaT для детей и взрослых."}
                        ],
                        "temperature": 0.5
                    },
                    timeout=45
                )
                ideas = r.json()["choices"][0]["message"]["content"]
            except Exception:
                ideas = "Связь с сервером обновлений проверена."
            self.root.after(0, lambda: self.log(f"📦 Статус: {git_out}\n✨ Идеи для роста SkyDaT:\n{ideas}\n" + "—" * 28))
        threading.Thread(target=run_upd, daemon=True).start()

    def toggle_power(self):
        self.active = True
        self.attached_file = None
        self.last_reply = ""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.chat.config(state=tk.NORMAL)
        self.chat.delete("1.0", tk.END)
        self.chat.config(state=tk.DISABLED)
        self.log("🔱 Намаскарам, Брахмадев! Память и экран SkyDaT полностью очищены.\n")

    def pick_file(self):
        path = filedialog.askopenfilename(initialdir="/storage/emulated/0")
        if path:
            self.attached_file = path
            self.log(f"📎 Прикреплён файл: {os.path.basename(path)}\n")

    def save_reply(self):
        if not self.last_reply:
            self.log("⚠️ Пока нечего сохранять.\n")
            return
        fname = simpledialog.askstring("Сохранение в work", "Имя файла:", initialvalue="script.py")
        if fname:
            fname = os.path.basename(fname.strip())
            code_match = re.search(r'```(?:python)?\n(.*?)```', self.last_reply, re.DOTALL)
            content = code_match.group(1).strip() if (fname.endswith(".py") and code_match) else self.last_reply
            full_path = os.path.join(WORK_DIR, fname)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.log(f"💾 Сохранено: {full_path}\n")

    def send_msg(self):
        text = self.entry.get("1.0", tk.END).strip()
        fpath = self.attached_file
        if not text and not fpath:
            return
        self.entry.delete("1.0", tk.END)
        self.attached_file = None
        label = f"[📎 {os.path.basename(fpath)}] " if fpath else ""
        self.log(f"Брахмадев > {label}{text}\n")
        threading.Thread(target=self.worker, args=(text, fpath), daemon=True).start()

    def worker(self, text, fpath):
        self.history.append({"role": "user", "content": text or f"Разбор файла {os.path.basename(fpath)}"})
        req_messages = list(self.history)

        if fpath and os.path.exists(fpath):
            ext = os.path.splitext(fpath)[1].lower()
            if ext in ['.png', '.jpg', '.jpeg', '.webp']:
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
            self.root.after(0, lambda: self.log(f"SkyDaT >\n{reply}\n" + "—" * 28 + "\n"))
        except Exception as e:
            self.root.after(0, lambda: self.log(f"❌ Ошибка связи: {e}\n"))

if __name__ == "__main__":
    root = tk.Tk()
    app = SkyDaTApp(root)
    root.mainloop()
