import os
import re
from PIL import Image, PngImagePlugin

WORK_DIR = os.path.expanduser("~/storage/shared/Documents/work")
INPUT_TEXT = os.path.join(WORK_DIR, "draft.txt")

LINKS_BLOCK = (
    "\n🔗 Живые порталы мастерской «САМ ЦВѢДЫ»:\n"
    "• Сообщество ВК: https://vk.ru"
    "• Пятитомник на ЛитРес: https://litres.ru"
)

def process_images():
    meta_tags = {
        "Author": "САМ ЦВѢДЫ | Летопись Пробуждения",
        "Keywords": "Вольск, Малыковка, Ягры, Северодвинск, Санскрит, Краеведение, Сакральная геометрия",
        "Source": "https://vk.ru"
    }
    count = 0
    for fname in os.listdir(WORK_DIR):
        if fname.lower().endswith((".png", ".jpg", ".jpeg")) and not fname.startswith("seo_"):
            path = os.path.join(WORK_DIR, fname)
            img = Image.open(path)
            out_name = os.path.join(WORK_DIR, f"seo_{os.path.splitext(fname)[0]}.png")
            pnginfo = PngImagePlugin.PngInfo()
            for k, v in meta_tags.items():
                pnginfo.add_text(k, v)
            img.save(out_name, "PNG", pnginfo=pnginfo)
            count += 1
    print(f"🖼️ Обработано картинок со скрытыми SEO-метками: {count}")

def build_posts():
    if not os.path.exists(INPUT_TEXT):
        with open(INPUT_TEXT, "w", encoding="utf-8") as f:
            f.write("Вставь сюда базовый текст поста и запусти скрипт снова.")
        print(f"📝 Создан шаблон {INPUT_TEXT}. Заполни его и запусти скрипт!")
        return

    with open(INPUT_TEXT, "r", encoding="utf-8") as f:
        base_text = f.read().strip()

    # 1. Версия для ВК
    vk_post = (
        f"{base_text}\n\n"
        "```python\n"
        "# 🐍 ПитоНмник | Код Резонанса: Волга <-> Белое море\n"
        "def sync_frequency(source='Абсолютный Исток'):\n"
        "    return f'✨ Частота {source} активна'\n"
        "```\n"
        f"{LINKS_BLOCK}\n"
        "#САМЦВѢДЫ #Вольск #Ягры #Северодвинск #Санскрит #Краеведение #ПитоНмник"
    )

    # 2. Версия для Яндекс.Дзен (чистый текст без лишних эмодзи для поисковика)
    dzen_text = re.sub(r'[^\w\s.,!?;:()\-—«»"\'/\nЁё]', '', base_text)
    dzen_post = (
        f"{dzen_text}\n\n"
        "---\n"
        "Материалы из серии книг «Летопись Пробуждения».\n"
        f"{LINKS_BLOCK}"
    )

    # 3. Версия для YouTube / Reels (короткий магнит в описание)
    short_intro = base_text[:350].rsplit(' ', 1)[0] + "..."
    yt_post = (
        f"{short_intro}\n\n"
        "Полный разбор, архивные фото и книги «ПитоНмника» здесь 👇🏼\n"
        f"{LINKS_BLOCK}\n"
        "#САМЦВѢДЫ #Санскрит #Вольск #Ягры #ТайныИстории"
    )

    # 4. Версия для Boosty (открытый тизер + отсечка)
    split_point = len(base_text) // 3
    teaser = base_text[:split_point].rsplit('.', 1)[0] + "."
    boosty_post = (
        f"{teaser}\n\n"
        "🔒 Продолжение исследования, закрытые главы Шестого Тома и аудио-резонансы доступны по подписке ниже 👇🏼\n"
        f"{LINKS_BLOCK}"
    )

    outputs = {
        "out_vk.txt": vk_post,
        "out_dzen.txt": dzen_post,
        "out_youtube_insta.txt": yt_post,
        "out_boosty.txt": boosty_post,
    }

    for name, content in outputs.items():
        with open(os.path.join(WORK_DIR, name), "w", encoding="utf-8") as f:
            f.write(content)
    print("🚀 Готово! Собраны 4 файла: out_vk.txt, out_dzen.txt, out_youtube_insta.txt, out_boosty.txt")

if __name__ == "__main__":
    process_images()
    build_posts()
