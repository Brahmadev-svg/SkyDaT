import os, re, sqlite3, random

WORK_DIR = "/storage/emulated/0/Documents/interdat"
APP_DIR = os.path.dirname(os.path.abspath(__file__))

STOP_WORDS = {
    "что", "как", "где", "когда", "зачем", "почему", "кто", "какой",
    "для", "про", "при", "или", "это", "все", "всё", "так", "уже",
    "еще", "ещё", "мне", "меня", "тебя", "нас", "вас", "они", "она",
    "оно", "быть", "есть", "был", "была", "было", "будет", "надо",
    "можно", "скажи", "расскажи", "найди", "покажи", "дай", "пожалуйста"
}

SMALL_TALK = [
    ({"привет", "здравствуй", "здравствуйте", "добрый день", "доброе утро", "добрый вечер", "здравия", "салют", "приветствую"}, [
        "☀ Свет твой, Зеркальце на связи! Спрашивай о чём угодно — поищу ответ в автономной библиотеке.",
        "✦ Здравствуй! Зеркальце слушает тебя. Назови тему или вопрос для поиска по знаниям.",
        "☀ Приветствую тебя! Я в автономном режиме, но все 8237 глав библиотеки со мной. О чём поведать?"
    ]),
    ({"как дела", "как ты", "как жизнь", "что нового", "как сам", "как настроение"}, [
        "☯ В ясности и покое, храня свет знаний. Чем могу помочь тебе сегодня?",
        "✦ Всё идёт своим чередом: страницы библиотеки в порядке, ум ясен. Какой вопрос разберём?"
    ]),
    ({"кто ты", "что ты", "ты кто", "о себе", "что умеешь"}, [
        "❖ Я — автономное Зеркальце SkyDaT. Даже без сети я ищу ответы в твоей библиотеке из тысяч глав. Просто задай ключевую тему или вопрос.",
        "✦ Я Зеркальце проекта SkyDaT. Вне сети опираюсь на встроенную базу знаний. Напиши слово или фразу — найду нужный отрывок."
    ]),
    ({"спасибо", "благодарю", "благодарствую", "от души", "спс"}, [
        "♥ Во благо! Если понадобится ещё что-то найти — я рядом.",
        "☀ Рад служить светом и знанием. Обращайся в любой момент!"
    ]),
    ({"пока", "до свидания", "прощай", "до встречи", "бывай", "всего доброго", "спокойной ночи"}, [
        "☽ До встречи! Пусть путь твой будет светлым.",
        "★ Всего доброго! Зеркальце всегда ждёт твоего возвращения."
    ])
]

def _get_db_path():
    p2 = os.path.join(APP_DIR, "taiga_base.db")
    p1 = os.path.join(WORK_DIR, "taiga_base.db")
    if os.path.exists(p2) and os.path.getsize(p2) > 4096:
        return p2
    if os.path.exists(p1) and os.path.getsize(p1) > 4096:
        return p1
    return p2

def init_offline_db(db_path=None):
    db_path = db_path or _get_db_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("CREATE TABLE IF NOT EXISTS articles (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT UNIQUE, tags TEXT, body TEXT)")
    con.commit()
    con.close()
    return db_path

def add_article(title, tags, body, db_path=None):
    db_path = init_offline_db(db_path)
    con = sqlite3.connect(db_path)
    con.execute("INSERT OR REPLACE INTO articles (title, tags, body) VALUES (?, ?, ?)", (title.strip(), tags.strip(), body.strip()))
    con.commit()
    con.close()

def import_folder_texts(folder_path, tags="летопись", db_path=None):
    if not os.path.isdir(folder_path): return 0
    cnt = 0
    for root, _, files in os.walk(folder_path):
        for fn in sorted(files):
            if fn.lower().endswith((".txt", ".md")):
                try:
                    txt = open(os.path.join(root, fn), encoding="utf-8", errors="ignore").read().strip()
                    chunks = [txt[i:i+1800] for i in range(0, len(txt), 1800)]
                    for i, ch in enumerate(chunks, 1):
                        t = f"Летопись: {fn} ({i}/{len(chunks)})" if len(chunks) > 1 else f"Летопись: {fn}"
                        add_article(t, f"{tags} {fn.lower()}", ch, db_path=db_path)
                        cnt += 1
                except Exception: pass
    return cnt

def _check_small_talk(query):
    clean = re.sub(r"[^\w\sёЁ-]", " ", (query or "").lower()).strip()
    clean = re.sub(r"\s+", " ", clean)
    if not clean:
        return "☀ Зеркальце слушает. Напиши свой вопрос или слово для поиска."
    words = clean.split()
    if len(words) <= 5:
        for triggers, replies in SMALL_TALK:
            if clean in triggers or any(clean.startswith(t + " ") or clean.endswith(" " + t) for t in triggers):
                return random.choice(replies)
    return None

def _extract_snippet(body, stems, max_len=780):
    text = re.sub(r"\s+", " ", body).strip()
    if len(text) <= max_len:
        return text
    low = text.lower()
    best_pos = 0
    best_hits = -1
    for pos in range(0, len(low), 150):
        window = low[pos:pos + max_len]
        hits = sum(window.count(s) for s in stems)
        if hits > best_hits:
            best_hits = hits
            best_pos = pos
    start = best_pos
    if start > 0:
        sent_start = max(
            text.rfind(". ", max(0, start - 140), start + 60),
            text.rfind("! ", max(0, start - 140), start + 60),
            text.rfind("? ", max(0, start - 140), start + 60)
        )
        if sent_start != -1:
            start = sent_start + 2
        else:
            sp = text.find(" ", start)
            if sp != -1 and sp - start < 40:
                start = sp + 1
    end = min(len(text), start + max_len)
    if end < len(text):
        sent_end = max(
            text.rfind(". ", start + 250, end),
            text.rfind("! ", start + 250, end),
            text.rfind("? ", start + 250, end)
        )
        if sent_end != -1:
            end = sent_end + 1
        else:
            sp = text.rfind(" ", start + 250, end)
            if sp != -1:
                end = sp
    snippet = text[start:end].strip()
    prefix = "… " if start > 0 else ""
    suffix = " …" if end < len(text) else ""
    return f"{prefix}{snippet}{suffix}"

def search_offline(query, limit=2):
    talk = _check_small_talk(query)
    if talk:
        return talk

    raw_words = re.findall(r"[а-яёa-z0-9]{3,}", (query or "").lower())
    filtered = [w for w in raw_words if w not in STOP_WORDS] or raw_words
    stems = list(dict.fromkeys(w[:5] if len(w) > 5 else w for w in filtered))

    if not stems:
        return "✦ Уточни ключевое слово для поиска по автономной библиотеке."

    con = sqlite3.connect(init_offline_db())
    rows = con.execute("SELECT title, tags, body FROM articles").fetchall()
    con.close()

    scored = []
    for title, tags, body in rows:
        t_low = title.lower()
        tg_low = tags.lower()
        b_low = body.lower()
        if not any(s in t_low or s in tg_low or s in b_low for s in stems):
            continue
        sc = (
            sum(5 for s in stems if s in t_low)
            + sum(3 for s in stems if s in tg_low)
            + sum(min(b_low.count(s), 4) for s in stems)
        )
        if sc > 0:
            scored.append((sc, title, body))

    if not scored:
        titles = "\n".join(f"• {r[0]}" for r in rows[:12])
        return f"❖ Автономная база (Офлайн):\nТочного совпадения нет.\n\nПримеры разделов:\n{titles}"

    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for _, title, body in scored[:limit]:
        snippet = _extract_snippet(body, stems, max_len=780)
        out.append(f"★ Источник: {title}\n{snippet}")

    return "❖ Автономная библиотека SkyDaT:\n\n" + "\n\n".join(out)
