import os, glob, math
from PIL import Image, ImageDraw

WORK_DIR = "/storage/emulated/0/Documents/work"
BG_COLOR = (124, 62, 58, 255)
FILL_LIGHT = (245, 232, 230, 255)
OUTLINE_DARK = (86, 36, 34, 255)

def find_corner_assets():
    moon_left, moon_right, star_img = None, None, None
    exclude = {"skydat_border.png", "border.png"}
    files = sorted(glob.glob(os.path.join(WORK_DIR, "*.png")) + glob.glob(os.path.join(WORK_DIR, "*.jpg")), key=os.path.getmtime, reverse=True)
    for f in files:
        bn = os.path.basename(f)
        if bn in exclude:
            continue
        try:
            im = Image.open(f).convert("RGBA")
            w, h = im.size
            # Проверяем прозрачность/белый фон по углам (у месяцев углы прозрачные или белые, у звезды — тёмно-синий космос)
            c0 = im.getpixel((2, 2))
            is_cutout = (c0[3] < 50) or (c0[0] > 235 and c0[1] > 235 and c0[2] > 235)
            if is_cutout and h > w * 1.05:
                # Убираем белый фон, если он не прозрачный
                if c0[3] > 200:
                    px = im.load()
                    for y in range(h):
                        for x in range(w):
                            r, g, b, a = px[x, y]
                            if r > 240 and g > 240 and b > 240:
                                px[x, y] = (255, 255, 255, 0)
                # Определяем, куда смотрит месяц (где больше непрозрачных пикселей — слева или справа)
                left_mass = sum(1 for y in range(0, h, 4) for x in range(0, w // 2, 4) if im.getpixel((x, y))[3] > 100)
                right_mass = sum(1 for y in range(0, h, 4) for x in range(w // 2, w, 4) if im.getpixel((x, y))[3] > 100)
                if left_mass >= right_mass and moon_left is None:
                    moon_left = im  # Дуга слева, лик смотрит вправо -> в левый нижний угол
                elif right_mass > left_mass and moon_right is None:
                    moon_right = im  # Дуга справа, лик смотрит влево -> в правый нижний угол
            elif not is_cutout and abs(w - h) < w * 0.25 and star_img is None:
                # Проверяем преобладание синего цвета космоса
                cx, cy = w // 2, h // 2
                center = im.getpixel((cx, cy))
                if center[2] > 180:
                    star_img = im
        except Exception:
            pass

    if moon_left and not moon_right:
        moon_right = moon_left.transpose(Image.FLIP_LEFT_RIGHT)
    elif moon_right and not moon_left:
        moon_left = moon_right.transpose(Image.FLIP_LEFT_RIGHT)
    return moon_left, moon_right, star_img

def draw_h_diamond(draw, cx, cy, rx, ry, vertical=False):
    if vertical:
        rx, ry = ry, rx
    pts = [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]
    draw.polygon(pts, fill=FILL_LIGHT, outline=OUTLINE_DARK)
    draw.line(pts + [pts[0]], fill=OUTLINE_DARK, width=2)

def draw_exact_star(draw, cx, cy, scale, vertical=False):
    for ang_deg in ([35, 145, 215, 325] if not vertical else [55, 125, 235, 305]):
        a = math.radians(ang_deg)
        a1, a2 = a - 0.14, a + 0.14
        r_in, r_out = scale * 0.42, scale * 1.15
        pts = [
            (cx + math.cos(a1) * r_in, cy + math.sin(a1) * r_in),
            (cx + math.cos(a) * r_out, cy + math.sin(a) * r_out),
            (cx + math.cos(a2) * r_in, cy + math.sin(a2) * r_in),
        ]
        draw.polygon(pts, fill=FILL_LIGHT, outline=OUTLINE_DARK)
        draw.line(pts + [pts[0]], fill=OUTLINE_DARK, width=2)

    for ang_deg in ([62, 118, 242, 298] if not vertical else [28, 152, 208, 332]):
        a = math.radians(ang_deg)
        r1, r2, r3 = scale * 0.45, scale * 0.72, scale * 0.98
        da = 0.19
        pts = [
            (cx + math.cos(a) * r1, cy + math.sin(a) * r1),
            (cx + math.cos(a + da) * r2, cy + math.sin(a + da) * r2),
            (cx + math.cos(a) * r3, cy + math.sin(a) * r3),
            (cx + math.cos(a - da) * r2, cy + math.sin(a - da) * r2),
        ]
        draw.polygon(pts, fill=FILL_LIGHT, outline=OUTLINE_DARK)
        draw.line(pts + [pts[0]], fill=OUTLINE_DARK, width=2)

    if not vertical:
        for sign in [-1, 1]:
            pts_v = [(cx - scale * 0.14, cy + sign * scale * 0.42), (cx, cy + sign * scale * 1.25), (cx + scale * 0.14, cy + sign * scale * 0.42)]
            draw.polygon(pts_v, fill=FILL_LIGHT, outline=OUTLINE_DARK)
            draw.line(pts_v + [pts_v[0]], fill=OUTLINE_DARK, width=2)
            pts_h = [
                (cx + sign * scale * 0.42, cy),
                (cx + sign * scale * 0.72, cy - scale * 0.22),
                (cx + sign * scale * 1.05, cy),
                (cx + sign * scale * 0.72, cy + scale * 0.22),
            ]
            draw.polygon(pts_h, fill=FILL_LIGHT, outline=OUTLINE_DARK)
            draw.line(pts_h + [pts_h[0]], fill=OUTLINE_DARK, width=2)
    else:
        for sign in [-1, 1]:
            pts_h = [(cx + sign * scale * 0.42, cy - scale * 0.14), (cx + sign * scale * 1.25, cy), (cx + sign * scale * 0.42, cy + scale * 0.14)]
            draw.polygon(pts_h, fill=FILL_LIGHT, outline=OUTLINE_DARK)
            draw.line(pts_h + [pts_h[0]], fill=OUTLINE_DARK, width=2)
            pts_v = [
                (cx, cy + sign * scale * 0.42),
                (cx - scale * 0.22, cy + sign * scale * 0.72),
                (cx, cy + sign * scale * 1.05),
                (cx + scale * 0.22, cy + sign * scale * 0.72),
            ]
            draw.polygon(pts_v, fill=FILL_LIGHT, outline=OUTLINE_DARK)
            draw.line(pts_v + [pts_v[0]], fill=OUTLINE_DARK, width=2)

    r_outer = scale * 0.42
    r_inner = scale * 0.21
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=FILL_LIGHT, outline=OUTLINE_DARK, width=2)
    draw.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], fill=(255, 255, 255, 255), outline=OUTLINE_DARK, width=2)

def paste_centered(base, item, box):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    ratio = min(bw / item.width, bh / item.height)
    nw, nh = max(1, int(item.width * ratio)), max(1, int(item.height * ratio))
    resized = item.resize((nw, nh), Image.LANCZOS)
    px = x1 + (bw - nw) // 2
    py = y1 + (bh - nh) // 2
    base.paste(resized, (px, py), resized)

def build_border(w=1080, h=1400):
    img = Image.new("RGBA", (w, h), BG_COLOR)
    draw = ImageDraw.Draw(img)
    bw = int(w * 0.068)

    for y in range(0, h, 8):
        draw.line([(0, y), (w, y)], fill=(108, 50, 47, 255), width=1)
    for x in range(0, w, 18):
        draw.line([(x, 0), (x, h)], fill=(112, 53, 50, 255), width=1)

    draw.rectangle([4, 4, w - 5, h - 5], outline=FILL_LIGHT, width=2)
    draw.rectangle([bw - 4, bw - 4, w - bw + 3, h - bw + 3], fill=(244, 239, 230, 255), outline=FILL_LIGHT, width=2)
    draw.rectangle([bw, bw, w - bw - 1, h - bw - 1], outline=(35, 25, 20, 255), width=4)

    # Угловые квадраты
    corners = {
        "tl": (4, 4, bw - 4, bw - 4),
        "tr": (w - bw + 4, 4, w - 5, bw - 4),
        "bl": (4, h - bw + 4, bw - 4, h - 5),
        "br": (w - bw + 4, h - bw + 4, w - 5, h - 5),
    }
    for box in corners.values():
        draw.rectangle(box, outline=FILL_LIGHT, width=1)

    moon_left, moon_right, star_img = find_corner_assets()
    print("Найдены элементы:", bool(moon_left), bool(moon_right), bool(star_img))

    # Звезда вверху по углам
    if star_img:
        for k in ["tl", "tr"]:
            x1, y1, x2, y2 = corners[k]
            s_fit = star_img.resize((x2 - x1 - 4, y2 - y1 - 4), Image.LANCZOS)
            img.paste(s_fit, (x1 + 2, y1 + 2))

    # Месяцы внизу по углам друг к дружке
    if moon_left:
        x1, y1, x2, y2 = corners["bl"]
        paste_centered(img, moon_left, (x1 + 2, y1 + 2, x2 - 2, y2 - 2))
    if moon_right:
        x1, y1, x2, y2 = corners["br"]
        paste_centered(img, moon_right, (x1 + 2, y1 + 2, x2 - 2, y2 - 2))

    # Равномерный орнамент без пропусков
    star_scale = bw * 0.34
    rx, ry = bw * 0.20, bw * 0.10

    span_x = w - 2 * bw
    n_x = max(1, round(span_x / (bw * 2.55)))
    step_x = span_x / n_x
    for i in range(n_x):
        x = bw + step_x * (i + 0.5)
        for y in [bw // 2, h - bw // 2]:
            draw_exact_star(draw, x, y, star_scale, vertical=False)
            for dx in [-step_x * 0.35, -step_x * 0.21, step_x * 0.21, step_x * 0.35]:
                if bw + 12 < x + dx < w - bw - 12:
                    draw_h_diamond(draw, x + dx, y, rx, ry, vertical=False)

    span_y = h - 2 * bw
    n_y = max(1, round(span_y / (bw * 2.55)))
    step_y = span_y / n_y
    for i in range(n_y):
        y = bw + step_y * (i + 0.5)
        for x in [bw // 2, w - bw // 2]:
            draw_exact_star(draw, x, y, star_scale, vertical=True)
            for dy in [-step_y * 0.35, -step_y * 0.21, step_y * 0.21, step_y * 0.35]:
                if bw + 12 < y + dy < h - bw - 12:
                    draw_h_diamond(draw, x, y + dy, rx, ry, vertical=True)

    img.save(os.path.join(WORK_DIR, "skydat_border.png"))
    img.save(os.path.join(WORK_DIR, "SkyDaT_APK/border.png"))
    print("✅ Рамка SkyDaT собрана с вашими месяцами снизу и Звёздами сверху!")

if __name__ == "__main__":
    build_border()
