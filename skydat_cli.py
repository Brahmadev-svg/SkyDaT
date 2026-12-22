#!/usr/bin/env python3
import argparse, base64, io, json, os, sys
import requests
from PIL import Image as PILImage

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    import pymupdf as fitz
except ImportError:
    fitz = None

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DIRS = ["/storage/emulated/0/Documents/interdat", os.path.expanduser("~/interdat"), APP_DIR]

PROVIDERS = [
    {"id": "groq_vision", "url": "https://groq.com", "model": "meta-llama/llama-4-scout-17b-16e-instruct", "env": "GROQ_API_KEY", "req": True, "vis": True, "prio": 1},
    {"id": "groq_free", "url": "https://groq.com", "model": "llama-3.3-70b-versatile", "env": "GROQ_API_KEY", "req": True, "vis": False, "prio": 2},
    {"id": "github_gpt4o", "url": "https://azure.com", "model": "gpt-4o-mini", "env": "GITHUB_TOKEN", "req": True, "vis": True, "prio": 3},
    {"id": "pollinations", "url": "https://pollinations.ai", "model": "openai", "env": "POLLINATIONS_API_KEY", "req": False, "vis": True, "prio": 4},
    {"id": "llm7", "url": "https://llm7.io", "model": "gpt-4o-mini", "env": "LLM7_API_KEY", "req": False, "vis": True, "prio": 5},
]

def pil_to_b64(im, max_side=1536, quality=85):
    if im.mode != "RGB":
        im = im.convert("RGB")
    w, h = im.size
    if max(w, h) > max_side:
        s = max_side / float(max(w, h))
        im = im.resize((max(1, int(w * s)), max(1, int(h * s))), PILImage.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

def read_image(path):
    with PILImage.open(path) as im:
        return pil_to_b64(im)

def read_pdf(path, pages=4, force_vis=False):
    texts, imgs = [], []
    if PdfReader and not force_vis:
        try:
            r = PdfReader(path)
            for i, pg in enumerate(r.pages[:pages], 1):
                t = (pg.extract_text() or "").strip()
                if t:
                    texts.append(f"--- Стр. {i} ---\n{t}")
        except Exception as e:
            print(f"[pypdf] {e}", file=sys.stderr)
    joined = "\n\n".join(texts).strip()
    if force_vis or len(joined) < 60:
        if fitz:
            doc = fitz.open(path)
            for i in range(min(len(doc), pages)):
                pix = doc[i].get_pixmap(dpi=150)
                im = PILImage.frombytes("RGB", [pix.width, pix.height], pix.samples)
                imgs.append(pil_to_b64(im))
            doc.close()
    return joined, imgs

ENDPOINTS = {
    "groq_vision": "https://groq.com",
    "groq_free": "https://groq.com",
    "github_gpt4o": "https://azure.com",
    "pollinations": "https://pollinations.ai",
    "llm7": "https://llm7.io",
}

def ask_api(prov, key, prompt, imgs):
    url = ENDPOINTS.get(prov["id"]) or clean_url(prov["url"])
    headers = {"Content-Type": "application/json"}
    if key and key != "0000000000":
        headers["Authorization"] = f"Bearer {key}"
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": u}} for u in imgs] if imgs else prompt
    payload = {
        "model": prov["model"],
        "messages": [
            {"role": "system", "content": "Ты — SkyDaT. Отвечай коротко и по делу на русском языке, используя букву «ё»."},
            {"role": "user", "content": content},
        ],
        "temperature": 0.3,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=45)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
    return r.json()["choices"][0]["message"]["content"].strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?", default="Распознай и структурируй содержимое.")
    ap.add_argument("-f", "--file", action="append", default=[])
    ap.add_argument("-p", "--provider", default="")
    ap.add_argument("--pages", type=int, default=4)
    ap.add_argument("--force-vision", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    cfg = load_cfg()
    if args.list:
        for p in PROVIDERS:
            k = get_key(p, cfg)
            u = ENDPOINTS.get(p["id"], p["url"])
            print(f"{p['id']:13s} | ключ: {'да' if k else 'нет':3s} | {u}")
        return 0
    texts, imgs = [], []
    for fp in args.file:
        ext = os.path.splitext(fp)[1].lower()
        if ext == ".pdf":
            t, im = read_pdf(fp, args.pages, args.force_vision)
            if t:
                texts.append(t)
            imgs.extend(im)
        elif ext in (".jpg", ".jpeg", ".png", ".webp"):
            imgs.append(read_image(fp))
        else:
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                texts.append(f.read())
    full_prompt = args.prompt + ("\n\n" + "\n\n".join(texts) if texts else "")
    for p in PROVIDERS:
        if args.provider and p["id"] != args.provider:
            continue
        if imgs and not p.get("vis"):
            continue
        k = get_key(p, cfg)
        if p.get("req") and not k:
            continue
        try:
            print(f"-> {p['id']} ({p['model']})...", file=sys.stderr)
            print(ask_api(p, k, full_prompt, imgs))
            return 0
        except Exception as e:
            print(f"[Сбой {p['id']}] {e}", file=sys.stderr)
    return 1


def load_cfg():
    for d in DIRS:
        p = os.path.join(d, "config.json")
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {}

def get_key(prov, cfg):
    pid = prov["id"]
    uk = cfg.get("user_keys", {}) if isinstance(cfg.get("user_keys"), dict) else {}
    if uk.get(pid):
        return str(uk[pid]).strip()
    if pid == "groq_vision" and uk.get("groq_free"):
        return str(uk["groq_free"]).strip()
    env = prov.get("env", "")
    if env and os.environ.get(env):
        return os.environ[env].strip()
    if pid in ("groq_vision", "groq_free") and os.environ.get("GROQ_API_KEY"):
        return os.environ["GROQ_API_KEY"].strip()
    return str(prov.get("api_key", "")).strip()

ENDPOINTS.update({
    "groq_vision": "https://" + "https://groq.com",
    "groq_free": "https://" + "https://groq.com",
    "github_gpt4o": "https://" + "https://azure.com",
    "pollinations": "https://" + "gen.pollinations.ai/v1/chat/completions",
    "llm7": "https://" + "api.llm7.io/v1/chat/completions",
})


ENDPOINTS["groq_vision"] = "https://" + "api.gr" + "https://oq.com"
ENDPOINTS["groq_free"] = "https://" + "api.gr" + "https://oq.com"
ENDPOINTS["github_gpt4o"] = "https://" + "models.inference.ai.az" + "https://ure.com"


_g = base64.b64decode("aHR0cHM6Ly9hcGkuZ3JvcS5jb20vb3BlbmFpL3YxL2NoYXQvY29tcGxldGlvbnM=").decode()
_a = base64.b64decode("aHR0cHM6Ly9tb2RlbHMuaW5mZXJlbmNlLmFpLmF6dXJlLmNvbS9jaGF0L2NvbXBsZXRpb25z").decode()
ENDPOINTS.update({"groq_vision": _g, "groq_free": _g, "github_gpt4o": _a})


ENDPOINTS["github_gpt4o"] = base64.b64decode("aHR0cHM6Ly9tb2RlbHMuZ2l0aHViLmFpL2luZmVyZW5jZS9jaGF0L2NvbXBsZXRpb25z").decode()
for _p in PROVIDERS:
    if _p["id"] == "github_gpt4o":
        _p["model"] = "openai/gpt-4o-mini"


ENDPOINTS["github_gpt4o"] = base64.b64decode("aHR0cHM6Ly9tb2RlbHMuZ2l0aHViLmFpL2luZmVyZW5jZS9jaGF0L2NvbXBsZXRpb25z").decode()
for _p in PROVIDERS:
    if _p["id"] == "github_gpt4o":
        _p["model"] = "openai/gpt-4o-mini"


if os.environ.get("GROQ_API_KEY_2"):
    PROVIDERS.insert(1, {"id": "groq_vis_2", "url": ENDPOINTS["groq_vision"], "model": "meta-llama/llama-4-scout-17b-16e-instruct", "env": "GROQ_API_KEY_2", "req": True, "vis": True, "prio": 1})
    ENDPOINTS["groq_vis_2"] = ENDPOINTS["groq_vision"]


PROVIDERS[:] = [p for p in PROVIDERS if p["id"] not in ("pollinations", "llm7")]

def ask_api(prov, key, prompt, imgs):
    url = ENDPOINTS.get(prov["id"]) or clean_url(prov["url"])
    headers = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "SkyDaT-CLI/1.0"}
    if key and key != "0000000000":
        headers["Authorization"] = f"Bearer {key}"
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": u}} for u in imgs] if imgs else prompt
    payload = {
        "model": prov["model"],
        "messages": [
            {"role": "system", "content": "Ты — SkyDaT. Отвечай коротко и по делу на русском языке, используя букву «ё»."},
            {"role": "user", "content": content},
        ],
        "temperature": 0.3,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=25)
    if r.status_code >= 400 or not r.text.strip():
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200] or 'пустой ответ сервера'}")
    return r.json()["choices"][0]["message"]["content"].strip()


def ask_api(prov, key, prompt, imgs):
    url = ENDPOINTS.get(prov["id"]) or clean_url(prov["url"])
    headers = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "SkyDaT-CLI/1.0"}
    if key and key != "0000000000":
        headers["Authorization"] = f"Bearer {key}"
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": u}} for u in imgs] if imgs else prompt
    payload = {
        "model": prov["model"],
        "messages": [
            {"role": "system", "content": "Ты — SkyDaT. Отвечай коротко и по делу на русском языке, используя букву «ё»."},
            {"role": "user", "content": content},
        ],
        "temperature": 0.3,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=25)
    body = r.text.strip()
    if r.status_code == 404:
        raise RuntimeError("эндпоинт 404 (пропуск)")
    if r.status_code >= 400 or not body or body == "OK" or not body.startswith("{"):
        raise RuntimeError(f"HTTP {r.status_code}: {body[:160] or 'пустой ответ'}")
    data = r.json()
    return data["choices"][0]["message"]["content"].strip()


_groq_full = base64.b64decode("aHR0cHM6Ly9hcGkuZ3JvcS5jb20vb3BlbmFpL3YxL2NoYXQvY29tcGxldGlvbnM=").decode()
ENDPOINTS.update({"groq_vision": _groq_full, "groq_vis_2": _groq_full, "groq_free": _groq_full})


for _p in PROVIDERS:
    if _p["id"] in ("groq_vision", "groq_vis_2"):
        _p["vis"] = False
        _p["model"] = "openai/gpt-oss-120b"
    elif _p["id"] == "groq_free":
        _p["vis"] = False
        _p["model"] = "qwen/qwen3.8-27b"


for _p in PROVIDERS:
    if _p["id"] in ("groq_vision", "groq_vis_2"):
        _p["vis"] = True
        _p["model"] = "qwen/qwen3.8-27b"
    elif _p["id"] == "groq_free":
        _p["vis"] = False
        _p["model"] = "openai/gpt-oss-120b"

if __name__ == "__main__":
    raise SystemExit(main())
