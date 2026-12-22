import os
import json
import urllib.request
import urllib.error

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

messages = [{"role": "system", "content": SYSTEM_PROMPT}]

def ask_vasuki(chat_history):
    payload = {
        "model": "openai",
        "messages": chat_history,
        "temperature": 0.4
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Termux-Brahmadev/1.0"
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"]

print("🔱 ПитоНмник Васуки на связи (чистый Python, без библиотек и ключей)!")
print("Введите 'выход' для завершения.\n")

while True:
    try:
        user_input = input("Брахмадев > ").strip()
        if not user_input:
            continue
        if user_input.lower() in ["выход", "exit", "quit"]:
            print("Ом Шанти! 🙏🏼")
            break

        messages.append({"role": "user", "content": user_input})
        reply = ask_vasuki(messages)
        messages.append({"role": "assistant", "content": reply})

        print(f"\nВасуки >\n{reply}\n" + "-" * 50 + "\n")

    except KeyboardInterrupt:
        print("\nСессия завершена.")
        break
    except urllib.error.HTTPError as e:
        print(f"\nОшибка сервера ({e.code}): {e.read().decode('utf-8', errors='ignore')}\n")
    except Exception as e:
        print(f"\nОшибка связи: {e}\n")
