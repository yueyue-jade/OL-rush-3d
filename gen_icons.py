# -*- coding: utf-8 -*-
"""
gen_icons.py — 產生 PWA 所需的所有圖示（需要 Pillow：pip install pillow）
用法：在本資料夾執行  python gen_icons.py
輸出：icons/ 資料夾內的 PNG 與 favicon.ico
圖案：薄荷綠底 + 奶油色鬧鐘（指針停在 08:59），呼應「趕 09:00 打卡」的主題
"""
import math
import os
from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
os.makedirs(OUT_DIR, exist_ok=True)

# 配色（與 index.html 的設計 Token 一致）
TEAL_TOP = (56, 163, 165)
TEAL_BOTTOM = (34, 113, 111)
CREAM = (255, 250, 240)
CORAL = (217, 115, 91)
INK = (45, 49, 56)
SHADOW = (20, 60, 60, 70)

BASE = 1024  # 先用大圖繪製再縮小，邊緣才會平滑


def vertical_gradient(size, top, bottom):
    """建立由上到下的漸層底圖"""
    img = Image.new("RGB", (size, size), top)
    px = img.load()
    for y in range(size):
        t = y / (size - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(size):
            px[x, y] = color
    return img


def draw_clock(canvas, scale):
    """在 canvas 上畫鬧鐘；scale 控制圖案大小（maskable 版本用較小的值留安全邊界）"""
    d = ImageDraw.Draw(canvas, "RGBA")
    cx, cy = BASE / 2, BASE / 2 + 30 * scale
    r = 300 * scale

    # 腳架
    for sign in (-1, 1):
        x = cx + sign * r * 0.62
        y = cy + r * 0.86
        d.line([(x, y), (cx + sign * r * 0.9, cy + r * 1.12)], fill=INK, width=int(34 * scale))

    # 雙鈴鐺
    for sign in (-1, 1):
        bx = cx + sign * r * 0.78
        by = cy - r * 0.86
        br = r * 0.36
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=CORAL)
        d.ellipse([bx - br * 0.55, by - br * 0.55, bx + br * 0.2, by + br * 0.2], fill=(255, 255, 255, 70))

    # 錶殼陰影、錶殼、錶面
    d.ellipse([cx - r - 6, cy - r + 22, cx + r + 6, cy + r + 34], fill=SHADOW)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CORAL)
    rf = r * 0.84
    d.ellipse([cx - rf, cy - rf, cx + rf, cy + rf], fill=CREAM)

    # 12 個刻度
    for i in range(12):
        a = math.radians(i * 30 - 90)
        long_tick = i % 3 == 0
        r1 = rf * (0.80 if long_tick else 0.86)
        r2 = rf * 0.94
        d.line(
            [(cx + math.cos(a) * r1, cy + math.sin(a) * r1), (cx + math.cos(a) * r2, cy + math.sin(a) * r2)],
            fill=INK,
            width=int((20 if long_tick else 11) * scale),
        )

    # 指針：時針指向約 08:59（接近 9 點）、分針接近 12 點
    def hand(angle_deg, length, width, color):
        a = math.radians(angle_deg - 90)
        d.line([(cx, cy), (cx + math.cos(a) * length, cy + math.sin(a) * length)], fill=color, width=int(width * scale))

    hour_angle = (8 + 59 / 60) * 30  # 8:59
    minute_angle = 59 * 6
    hand(hour_angle, rf * 0.5, 36, INK)
    hand(minute_angle, rf * 0.74, 24, INK)
    d.ellipse([cx - 28 * scale, cy - 28 * scale, cx + 28 * scale, cy + 28 * scale], fill=CORAL)


def make_icon(size, maskable=False, rounded=True):
    """產生單張圖示。maskable：滿版底色 + 圖案縮小，讓系統任意裁切成圓形也不會切到主體"""
    bg = vertical_gradient(BASE, TEAL_TOP, TEAL_BOTTOM).convert("RGBA")
    draw_clock(bg, 0.78 if maskable else 1.0)
    if rounded and not maskable:
        mask = Image.new("L", (BASE, BASE), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, BASE - 1, BASE - 1], radius=int(BASE * 0.22), fill=255)
        out = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
        out.paste(bg, (0, 0), mask)
        bg = out
    return bg.resize((size, size), Image.LANCZOS)


def main():
    # 一般圖示（manifest 的 any 用途）
    for s in (72, 96, 128, 144, 152, 192, 384, 512):
        make_icon(s).save(os.path.join(OUT_DIR, f"icon-{s}.png"))
    # 可遮罩圖示（Android 自適應圖示）
    for s in (192, 512):
        make_icon(s, maskable=True).save(os.path.join(OUT_DIR, f"maskable-{s}.png"))
    # iOS 主畫面圖示：Apple 會自己裁圓角，所以必須是不透明、滿版方形
    make_icon(180, maskable=True).convert("RGB").save(os.path.join(OUT_DIR, "apple-touch-icon.png"))
    # 瀏覽器分頁小圖示
    make_icon(32).save(os.path.join(OUT_DIR, "favicon-32.png"))
    make_icon(256).save(os.path.join(OUT_DIR, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print("完成：已輸出到", OUT_DIR)
    for name in sorted(os.listdir(OUT_DIR)):
        print(" -", name)


if __name__ == "__main__":
    main()
