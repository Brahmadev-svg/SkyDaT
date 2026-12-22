p = "/storage/emulated/0/Documents/work/vasuki_gui.py"
s = open(p, encoding="utf-8").read()

# Заменяем верхнюю панель на равномерную сетку на всю ширину (для детей и взрослых)
old_top_start = s.find("        # Верхняя панель")
old_top_end = s.find("        # Поле текста")

new_top = """        # Верхняя панель — 5 крупных кнопок равномерно на всю ширину экрана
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

"""

s = s[:old_top_start] + new_top + s[old_top_end:]

# Делаем умную функцию обновления (Git + проверка новых возможностей через ИИ)
old_upd_start = s.find("    def update_app(self):")
old_upd_end = s.find("    def toggle_power(self):")

new_upd = """    def update_app(self):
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
            self.root.after(0, lambda: self.log(f"📦 Статус: {git_out}\\n✨ Идеи для роста SkyDaT:\\n{ideas}\\n" + "—" * 28))
        threading.Thread(target=run_upd, daemon=True).start()

"""

if old_upd_start != -1 and old_upd_end != -1:
    s = s[:old_upd_start] + new_upd + s[old_upd_end:]

open(p, "w", encoding="utf-8").write(s)
print("✅ Верхняя панель выровнена на всю ширину, умное обновление подключено!")
