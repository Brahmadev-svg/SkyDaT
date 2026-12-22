import os
from PIL import Image, ImageDraw

apk_dir = "/storage/emulated/0/Documents/work/SkyDaT_APK"
border_path = os.path.join(apk_dir, "border.png")

# Создаём фирменную иконку приложения icon.png (512x512) из верхнего левого угла рамки (синяя Звезда)
if os.path.exists(border_path):
    b = Image.open(border_path).convert("RGBA")
    bw = int(b.width * 0.068)
    star_crop = b.crop((6, 6, bw - 6, bw - 6)).resize((512, 512), Image.LANCZOS)
    # Добавляем аккуратную золотисто-терракотовую окантовку иконки
    draw = ImageDraw.Draw(star_crop)
    draw.rectangle([0, 0, 511, 511], outline=(242, 198, 84, 255), width=14)
    star_crop.save(os.path.join(apk_dir, "icon.png"))
    print("✅ Фирменная иконка SkyDaT (icon.png) создана!")

# Подключаем иконку в buildozer.spec
spec_p = os.path.join(apk_dir, "buildozer.spec")
spec = open(spec_p, encoding="utf-8").read()
if "icon.filename" not in spec:
    spec = spec.replace("version = 1.0", "version = 1.0\nicon.filename = %(source.dir)s/icon.png")
    open(spec_p, "w", encoding="utf-8").write(spec)
    print("✅ Иконка прописана в buildozer.spec!")
