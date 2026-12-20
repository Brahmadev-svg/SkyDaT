import os, re, sqlite3

WORK_DIR = "/storage/emulated/0/Documents/interdat"
APP_DIR = os.path.dirname(os.path.abspath(__file__))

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

def search_offline(query, limit=3):
    stems = list(dict.fromkeys(w[:5] if len(w) > 5 else w for w in re.findall(r"[а-яёa-z0-9]{3,}", (query or "").lower())))
    con = sqlite3.connect(init_offline_db())
    rows = con.execute("SELECT title, tags, body FROM articles").fetchall()
    con.close()
    scored = []
    for title, tags, body in rows:
        hay = f"{title} {tags} {body}".lower()
        sc = sum(3 for s in stems if s in title.lower()) + sum(2 for s in stems if s in tags.lower()) + sum(1 for s in stems if s in hay)
        if sc > 0: scored.append((sc, title, body))
    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        titles = "\n".join(f"• {r[0]}" for r in rows[:15])
        return f"❖ Автономная база (Офлайн):\nТочного совпадения нет.\n\nРазделы:\n{titles}"
    return "❖ Автономная база SkyDaT:\n" + "\n".join(f"\n★ {t}\n{b}" for _, t, b in scored[:limit])
