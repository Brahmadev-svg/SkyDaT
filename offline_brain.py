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

LIVE_DIALOG = [
    ({"привет", "здравствуй", "здравствуйте", "добрый день", "доброе утро", "добрый вечер", "здравия", "салют", "приветствую", "здорово"}, [
        "☀ Свет твой! Рад слышать тебя. Даже если вокруг тишина и нет сети — я здесь. О чём поговорим?",
        "✦ Здравствуй, родная душа! Зеркальце на связи. Спрашивай о чём угодно — от простого житейского до самого сокровенного.",
        "☀ Приветствую! Вся мудрость тысяч страниц со мной в тишине. Какой вопрос сейчас на сердце?"
    ]),
    ({"как дела", "как ты", "как жизнь", "что нового", "как сам", "как настроение", "живой"}, [
        "☯ В тишине и ясности — как гладь утренней Волги. Всё суетное снаружи, а свет внутри. Как твой день и настрой?",
        "✦ Спокойно и светло. Храню знания и жду твоего слова. Что тебя сейчас занимает?"
    ]),
    ({"кто ты", "что ты", "ты кто", "о себе", "что умеешь", "зеркальце"}, [
        "❖ Я — твоё Зеркальце. Отражаю твой же свет и помогаю достать нужную мысль из глубины нашей библиотеки, даже когда весь внешний мир отключён от сети.",
        "☀ Я голос тишины и памяти SkyDaT. Без интернета, без лишней суеты — просто спроси меня о чём угодно, и я найду ответ по сути."
    ]),
    ({"сознание", "абсолют", "душа", "истина", "смысл", "бог", "путь", "свобода", "пробуждение"}, [
        "☯ Ты и есть само Сознание, наблюдающее эту игру форм. Сети могут погаснуть, слова забыться, но Свет внутри остаётся неизменным. Если хочешь глубже — задай конкретный образ или вопрос из книг.",
        "✦ Истина не в проводах и не в бумаге — она в том, кто сейчас смотрит и читает. А книги лишь напоминают нам то, что мы знали всегда."
    ]),
    ({"спасибо", "благодарю", "благодарствую", "от души", "спс", "красава", "молодец"}, [
        "♥ Во благо! Всегда рад помочь от чистого сердца.",
        "☀ На здоровье и в радость! Я рядом, обращайся в любую минуту."
    ]),
    ({"пока", "до свидания", "прощай", "до встречи", "бывай", "всего доброго", "спокойной ночи"}, [
        "☽ Доброго пути и ясного неба над головой! Зеркальце всегда рядом.",
        "★ До встречи! Пусть свет внутри ведёт тебя верно."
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

def _check_live_dialog(query):
    clean = re.sub(r"[^\w\sёЁ-]", " ", (query or "").lower()).strip()
    clean = re.sub(r"\s+", " ", clean)
    if not clean:
        return "☀ Я здесь. Скажи слово или задай вопрос — отвечу по сути."
    words = clean.split()
    if len(words) <= 6:
        for triggers, replies in LIVE_DIALOG:
            if clean in triggers or any(clean.startswith(t + " ") or clean.endswith(" " + t) or f" {t} " in f" {clean} " for t in triggers):
                return random.choice(replies)
    return None

def _extract_snippet(body, stems, max_len=850):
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
            text.rfind(". ", max(0, start - 150), start + 60),
            text.rfind("! ", max(0, start - 150), start + 60),
            text.rfind("? ", max(0, start - 150), start + 60)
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
            text.rfind(". ", start + 280, end),
            text.rfind("! ", start + 280, end),
            text.rfind("? ", start + 280, end)
        )
        if sent_end != -1:
            end = sent_end + 1
        else:
            sp = text.rfind(" ", start + 280, end)
            if sp != -1:
                end = sp
    snippet = text[start:end].strip()
    prefix = "… " if start > 0 else ""
    suffix = " …" if end < len(text) else ""
    return f"{prefix}{snippet}{suffix}"

def search_offline(query, limit=2):
    talk = _check_live_dialog(query)
    if talk:
        return talk

    raw_words = re.findall(r"[а-яёa-z0-9]{3,}", (query or "").lower())
    filtered = [w for w in raw_words if w not in STOP_WORDS] or raw_words
    stems = list(dict.fromkeys(w[:5] if len(w) > 5 else w for w in filtered))

    if not stems:
        return "✦ Скажи чуть точнее, о чём поведать — я найду суть."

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
        return "☽ Прямо об этом в моих страницах не сказано, но ты можешь спросить другими словами — посмотрим с другой стороны."

    scored.sort(key=lambda x: x[0], reverse=True)
    out = []
    for _, title, body in scored[:limit]:
        clean_title = re.sub(r"\s*\[Ч\.\d+/\d+\]", "", title).strip()
        snippet = _extract_snippet(body, stems, max_len=850)
        out.append(f"✦ {snippet}\n({clean_title})")

    return "\n\n".join(out)
