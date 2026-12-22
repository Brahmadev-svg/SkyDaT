import os
import re
import json
import base64
import webbrowser
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler

WORK_DIR = "/storage/emulated/0/Documents/work"
if os.path.exists(WORK_DIR):
    os.chdir(WORK_DIR)

API_URL = "https://pollinations.ai"

SYSTEM_PROMPT = """
Ты — соавтор и технический ассистент проекта «Летопись Пробуждения» • Том VI («Начало пути после Пробуждения и дружба с ПитоНмником Васуки»).
Автор: ДживанМукта Ата Брахмадев (Сергей Владимирович Сергеев).
Среда: Termux / Android, папка /storage/emulated/0/Documents/work, чистый Pillow (фон #eaf1f5, индиго #162b3a, терракота #8a3324), шрифты LinLibertine_R.ttf / LinLibertine_RB.ttf.
Правила:
- Всегда используй букву «Ёё» в русском тексте.
- Сохраняй санскритские термины и ось Вольск (Малыковка) — о. Ягры — Полярная Звезда.
- Выдавай код только едиными цельными блоками без разрывов.
"""

CHAT_HISTORY = [{"role": "system", "content": SYSTEM_PROMPT}]

HTML_PAGE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ПитоНмник Васуки • Том VI</title>
<style>
  body { margin: 0; font-family: Georgia, serif; background: #eaf1f5; color: #162b3a; display: flex; flex-direction: column; height: 100vh; }
  header { background: #162b3a; color: #eaf1f5; padding: 12px 16px; font-size: 16px; font-weight: bold; border-bottom: 3px solid #8a3324; display: flex; justify-content: space-between; align-items: center; }
  #chat { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 88%; padding: 10px 14px; border-radius: 10px; line-height: 1.45; font-size: 15px; white-space: pre-wrap; word-wrap: break-word; }
  .user { align-self: flex-end; background: #162b3a; color: #fff; }
  .bot { align-self: flex-start; background: #fff; border: 1px solid #c5d5e0; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }
  .actions { margin-top: 8px; padding-top: 6px; border-top: 1px dashed #c5d5e0; display: flex; gap: 8px; }
  .btn-save { background: #8a3324; color: #fff; border: none; padding: 5px 10px; border-radius: 5px; font-size: 13px; cursor: pointer; }
  #controls { background: #fff; padding: 10px; border-top: 2px solid #c5d5e0; display: flex; flex-direction: column; gap: 8px; }
  .row { display: flex; gap: 8px; align-items: center; }
  select, input[type="text"] { padding: 8px; border: 1px solid #8a3324; border-radius: 6px; font-size: 14px; background: #f9fbfc; color: #162b3a; }
  textarea { flex: 1; padding: 10px; border: 1px solid #162b3a; border-radius: 8px; font-size: 15px; resize: none; height: 48px; font-family: inherit; }
  button.send { background: #162b3a; color: #fff; border: none; padding: 0 18px; border-radius: 8px; font-size: 15px; font-weight: bold; height: 48px; cursor: pointer; }
</style>
</head>
<body>
<header>
  <span>🔱 ПитоНмник Васуки • Том VI</span>
  <button onclick="refreshFiles()" style="background:none;border:1px solid #eaf1f5;color:#eaf1f5;border-radius:5px;padding:3px 8px;">↻ Файлы</button>
</header>
<div id="chat">
  <div class="msg bot">Намаскарам, Брахмадев! 🙏🏼 Я готов к работе в каталоге <b>work</b>. Выбери файл из списка ниже, если нужно прикрепить его к сообщению, или просто напиши задачу.</div>
</div>
<div id="controls">
  <div class="row">
    <span style="font-size:13px;">📎 Прикрепить:</span>
    <select id="fileSelect" style="flex:1;"><option value="">— без файла —</option></select>
  </div>
  <div class="row">
    <textarea id="prompt" placeholder="Напиши запрос..."></textarea>
    <button class="send" onclick="sendMsg()">➤</button>
  </div>
</div>
<script>
async function refreshFiles() {
  const res = await fetch('/files');
  const files = await res.json();
  const sel = document.getElementById('fileSelect');
  sel.innerHTML = '<option value="">— без файла —</option>';
  files.forEach(f => {
    const opt = document.createElement('option');
    opt.value = f; opt.textContent = f;
    sel.appendChild(opt);
  });
}
refreshFiles();

function addMsg(text, cls, rawReply=null) {
  const chat = document.getElementById('chat');
  const div = document.createElement('div');
  div.className = 'msg ' + cls;
  div.textContent = text;
  if (rawReply) {
    const act = document.createElement('div');
    act.className = 'actions';
    const btn = document.createElement('button');
    btn.className = 'btn-save';
    btn.textContent = '💾 Сохранить код/текст в work';
    btn.onclick = async () => {
      const fname = prompt('Введите имя файла (например: test.py или ch1.txt):', 'script.py');
      if (!fname) return;
      const r = await fetch('/save', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({filename: fname, content: rawReply})
      });
      const ans = await r.json();
      alert(ans.status);
      refreshFiles();
    };
    act.appendChild(btn);
    div.appendChild(act);
  }
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

async function sendMsg() {
  const promptEl = document.getElementById('prompt');
  const fileEl = document.getElementById('fileSelect');
  const text = promptEl.value.trim();
  const file = fileEl.value;
  if (!text && !file) return;

  addMsg((file ? '[📎 ' + file + ']\n' : '') + text, 'user');
  promptEl.value = '';
  const waitDiv = addMsg('⏳ Васуки размышляет...', 'bot');

  try {
    const res = await fetch('/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text: text, file: file})
    });
    const data = await res.json();
    waitDiv.remove();
    addMsg(data.reply, 'bot', data.reply);
  } catch (e) {
    waitDiv.textContent = 'Ошибка соединения: ' + e;
  }
}
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode('utf-8'))
        elif self.path == '/files':
            files = sorted([f for f in os.listdir('.') if os.path.isfile(f)])
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(files).encode('utf-8'))

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(length).decode('utf-8'))

        if self.path == '/save':
            fname = os.path.basename(body['filename'])
            raw = body['content']
            code_match = re.search(r'```(?:python)?\n(.*?)```', raw, re.DOTALL)
            to_save = code_match.group(1).strip() if (fname.endswith('.py') and code_match) else raw
            with open(fname, 'w', encoding='utf-8') as f:
                f.write(to_save)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'status': f'Сохранено в {WORK_DIR}/{fname}'}).encode('utf-8'))

        elif self.path == '/ask':
            user_text = body.get('text', '')
            fname = body.get('file', '')
            content = user_text

            if fname and os.path.exists(fname):
                ext = os.path.splitext(fname)[1].lower()
                if ext in ['.png', '.jpg', '.jpeg', '.webp']:
                    with open(fname, 'rb') as f:
                        b64 = base64.b64encode(f.read()).decode('utf-8')
                    mime = 'image/png' if ext == '.png' else 'image/jpeg'
                    content = [
                        {'type': 'text', 'text': user_text or f'Посмотри изображение {fname}'},
                        {'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,{b64}'}}
                    ]
                else:
                    with open(fname, 'r', encoding='utf-8', errors='ignore') as f:
                        fdata = f.read()
                    content = f"{user_text}\n\n--- ФАЙЛ {fname} ---\n{fdata}\n--- КОНЕЦ ---"

            CHAT_HISTORY.append({'role': 'user', 'content': content})
            try:
                payload = {'model': 'openai', 'messages': CHAT_HISTORY, 'temperature': 0.4}
                req = urllib.request.Request(
                    API_URL,
                    data=json.dumps(payload).encode('utf-8'),
                    headers={'Content-Type': 'application/json', 'User-Agent': 'VasukiWeb/1.0'},
                    method='POST'
                )
                with urllib.request.urlopen(req, timeout=90) as resp:
                    res = json.loads(resp.read().decode('utf-8'))
                    reply = res['choices'][0]['message']['content']
                    CHAT_HISTORY.append({'role': 'assistant', 'content': reply})
            except Exception as e:
                reply = f"Ошибка связи с шлюзом: {e}"

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'reply': reply}).encode('utf-8'))

print("🔱 Веб-интерфейс ПитоНмника Васуки запущен!")
print("👉 Открой в браузере: http://127.0.0.1:8080")
HTTPServer(('127.0.0.1', 8080), Handler).serve_forever()
