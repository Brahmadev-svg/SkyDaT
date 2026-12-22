import os, re, sqlite3, random

WORK_DIR = "/storage/emulated/0/Documents/interdat"
APP_DIR = os.path.dirname(os.path.abspath(__file__))

STOP_WORDS = {
    "что", "как", "где", "когда", "зачем", "почему", "кто", "какой", "какие",
    "для", "про", "при", "или", "это", "все", "всё", "так", "уже", "тут", "там",
    "еще", "ещё", "мне", "меня", "тебя", "нас", "вас", "они", "она", "тебе",
    "оно", "быть", "есть", "был", "была", "было", "будет", "надо", "блин",
    "можно", "скажи", "расскажи", "найди", "покажи", "дай", "пожалуйста",
    "отвечаешь", "ответил", "пишешь", "написал", "говоришь", "несёшь", "несешь",
    "просто", "вообще", "очень", "давай", "хочу", "нужно", "можешь", "подскажи", "спрашивал", "загрузил", "инфу", "информацию", "приложения"
}

LIVE_DIALOG = [
    ({"базу", "книг", "книги", "библиотека", "загрузил", "найти информацию", "не спрашивал", "просто спросил"}, [
        "☀ Да, вся твоя библиотека из 8237 глав подключена и работает мгновенно даже без сети. Просто напиши 1–2 ключевых слова по нужной теме — и я соберу ответ из книг.",
        "✦ Понял тебя! Когда захочешь достать знания из загруженных книг — просто назови тему своими словами, а на обычные вопросы я отвечу так, без поиска по страницам."
    ]),
    ({"привет", "здравствуй", "здравствуйте", "добрый день", "доброе утро", "добрый вечер", "здравия", "салют", "приветствую", "здорово"}, [
        "☀ Свет твой! Рад слышать тебя. Даже если вокруг тишина и нет сети — я здесь. О чём поговорим?",
        "✦ Здравствуй, родная душа! Зеркальце на связи. Спрашивай о чём угодно — от простого житейского до самого сокровенного.",
        "☀ Приветствую! Вся мудрость тысяч страниц со мной в тишине. Какой вопрос сейчас на сердце?"
    ]),
    ({"каракули", "бред", "чушь", "ерунда", "набор слов", "непонятно", "не понял", "не понимаю", "что за бред", "что ты несешь", "что ты несëшь", "фигня", "чепуха", "белиберда"}, [
        "☯ Прости, зацепился за случайное слово в старых свитках и выдал необработанный текст. Напиши 1–2 главных слова по твоей теме (например: «костёр в тайге», «очищение воды», «сила духа») — отвечу чисто и по делу.",
        "✦ Моя оплошность — вытащил сырой фрагмент из древней книги. Скажи прямо, что именно тебе сейчас нужно, и я найду ясный ответ."
    ]),
    ({"как дела", "как ты", "как жизнь", "что нового", "как сам", "как настроение", "живой", "поговорим", "поговори со мной"}, [
        "☯ В тишине и ясности — как гладь утренней Волги. Всё суетное снаружи, а свет внутри. Какой вопрос или тему разберём?",
        "✦ Спокойно и светло. Храню знания и жду твоего слова. О чём бы ты хотел спросить?"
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

INTROS_HOW = ["☀ Слушай внимательно, вот как это делается по уму и опыту:", "✦ В нашей памяти сохранился верный порядок действий на этот случай:", "☯ Всё решаемо, если действовать спокойно и по порядку:"]
INTROS_DEEP = ["☀ Я заглянул в глубину наших книг — вот что открывается по твоему вопросу:", "✦ Вот что говорят об этом сохранившиеся знания:", "☯ Если собрать воедино суть из разных страниц, картина выстраивается такая:"]
BRIDGES = ["Если посмотреть на это ещё глубже, то важно помнить и другое:", "В дополнение к этому в старинных записях есть ещё одно точное наблюдение:", "А чтобы картина была полной, вот ещё одна важная грань:"]
OUTROS = ["★ Пусть эта мысль послужит тебе доброй опорой. Если нужно раскрыть какую-то деталь подробнее — просто спроси.", "☀ Такова суть. Спрашивай дальше, если захочешь повернуть тему под другим углом."]


BOOK_ALIASES = {
    "руны": ["runznak", "guravlrun", "galdor"],
    "звездочтение": ["zvezdochtenie", "shizaster"],
    "астрология": ["zvezdochtenie", "shizaster"],
    "домовой": ["domovoi"],
    "веды": ["vedycslav", "vedyperyna"],
    "славяне": ["praslav", "mysteryslav", "vedycslav", "yazychestvo"],
    "сказки": ["skazki", "bolgarskaz", "strashskazki", "konopushki", "kalevala"],
    "грибы": ["galyagribs", "mushr"],
    "растения": ["florapaleogene", "opredelitel"],
    "травы": ["florapaleogene", "opredelitel", "pitanie"],
    "шаман": ["shamanic"],
    "перун": ["peryn", "vedyperyna"],
    "велес": ["veles"],
    "волхов": ["volkhov"],
    "магия": ["magislova", "galdor"],
    "питание": ["pitanie"],
    "математика": ["matematika"],
    "гусли": ["gusl"],
    "букварь": ["bykvar", "oldschool"]
}

def _get_db_path():
    p2 = os.path.join(APP_DIR, "taiga_base.db")
    p1 = os.path.join(WORK_DIR, "taiga_base.db")
    if os.path.exists(p2) and os.path.getsize(p2) > 4096: return p2
    if os.path.exists(p1) and os.path.getsize(p1) > 4096: return p1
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
    if not clean: return "☀ Я здесь. Скажи слово или задай вопрос — отвечу по сути."
    for triggers, replies in LIVE_DIALOG:
        for t in triggers:
            if clean == t or f" {t} " in f" {clean} ": return random.choice(replies)
    return None

def _clean_text_noise(text):
    text = re.sub(r"(?:[а-яёa-zйаӯӣ-]+ - [а-яёa-z, ]+;\s*){2,}", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"Б\.Г\.\s*Текст\s*\d+[;,]\d+[^А-ЯЁ]*", " ", text)
    text = re.sub(r"\b[а-яё-]+(?:-[а-яё]+){2,}\b", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\bКОММЕНТАРИЙ:\s*", "", text)
    return re.sub(r"\s+", " ", text).strip()

def _extract_snippet(body, stems, max_len=1150):
    text = _clean_text_noise(body)
    if len(text) <= max_len: return text
    low = text.lower()
    best_pos, best_hits = 0, -1
    for pos in range(0, len(low), 140):
        hits = sum(low[pos:pos + max_len].count(s) for s in stems)
        if hits > best_hits: best_hits, best_pos = hits, pos
    start = best_pos
    if start > 0:
        ss = max(text.rfind(". ", max(0, start - 150), start + 60), text.rfind("! ", max(0, start - 150), start + 60), text.rfind("? ", max(0, start - 150), start + 60))
        start = ss + 2 if ss != -1 else (text.find(" ", start) + 1 if text.find(" ", start) != -1 else start)
    end = min(len(text), start + max_len)
    if end < len(text):
        se = max(text.rfind(". ", start + 240, end), text.rfind("! ", start + 240, end), text.rfind("? ", start + 240, end))
        end = se + 1 if se != -1 else (text.rfind(" ", start + 240, end) if text.rfind(" ", start + 240, end) != -1 else end)
    snippet = text[start:end].strip()
    if snippet and snippet[0].islower(): snippet = snippet[0].upper() + snippet[1:]
    if snippet and snippet[-1] not in ".!?": snippet += "."
    return snippet

def search_offline(query, limit=4):
    talk = _check_live_dialog(query)
    if talk: return talk
    q_low = (query or "").lower().strip()
    raw_words = re.findall(r"[а-яёa-z0-9]{3,}", q_low)
    filtered = [w for w in raw_words if w not in STOP_WORDS]
    stems = list(dict.fromkeys(w[:5] if len(w) > 5 else w for w in filtered))
    for w in filtered:
        for k, vals in BOOK_ALIASES.items():
            if w.startswith(k[:4]): stems.extend(vals)
    stems = list(dict.fromkeys(stems))
    if not stems: return "✦ Напиши 1–2 ключевых слова по теме (например: «костёр в тайге», «очищение воды», «сила духа») — найду точный ответ."
    patterns = [re.compile(r"\b" + re.escape(s), re.IGNORECASE) for s in stems]
    con = sqlite3.connect(init_offline_db())
    rows = con.execute("SELECT title, tags, body FROM articles").fetchall()
    con.close()
    scored = []
    for title, tags, body in rows:
        t_low, tg_low, b_low = title.lower(), tags.lower(), body.lower()
        if not any(p.search(t_low) or p.search(tg_low) or p.search(b_low) for p in patterns): continue
        sc = sum(6 for p in patterns if p.search(t_low)) + sum(3 for p in patterns if p.search(tg_low)) + sum(min(len(p.findall(b_low)), 4) for p in patterns)
        if sc > 0: scored.append((sc, title, body))
    if not scored: return "☽ Прямо об этом в моих страницах не сказано. Попробуй назвать тему 1–2 простыми словами — посмотрим глубже."
    scored.sort(key=lambda x: x[0], reverse=True)
    parts, sources, used = [], [], set()
    for _, title, body in scored[:limit + 4]:
        clean_title = title.split(" [Ч.")[0].strip()
        snippet = _extract_snippet(body, stems, max_len=1200 if not parts else 950)
        sig = snippet[:60].lower()
        if len(snippet) < 40 or sig in used: continue
        used.add(sig)
        parts.append(snippet)
        if clean_title not in sources: sources.append(clean_title)
        if len(parts) >= limit: break
    if not parts: return "☽ Прямо об этом в моих страницах не сказано. Попробуй назвать тему 1–2 простыми словами — посмотрим глубже."
    is_how = any(w in q_low for w in ("как ", "сделать", "развести", "очистить", "построить", "найти", "выжить", "собрать", "лечить"))
    intro = random.choice(INTROS_HOW if is_how else INTROS_DEEP)
    outro = random.choice(OUTROS)
    if len(parts) == 1:
        body_text = parts[0]
    else:
        chunks = [parts[0]]
        for p_item in parts[1:]:
            chunks.append(f"{random.choice(BRIDGES)}\n{p_item}")
        body_text = "\n\n".join(chunks)
    story = f"{intro}\n\n{body_text}\n\n{outro}"
    return f"{story}\n\n— Из памяти: {' ❖ '.join(sources)}"
