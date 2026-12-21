"""Build the application icon (.ico) and the PyInstaller splash image (.png).

Uses only Pillow and fonts already present in Windows.  Run from any directory:
    python packaging/make_assets.py
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)
FONTS = Path("C:/Windows/Fonts")


def rounded_mask(size: int, radius: int) -> Image.Image:
    scale = 4
    m = Image.new("L", (size * scale, size * scale), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        (0, 0, size * scale - 1, size * scale - 1), radius=radius * scale, fill=255
    )
    return m.resize((size, size), Image.Resampling.LANCZOS)


def gradient(size: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    g = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1)
        # Ease the highlight slightly toward the top-left, like the web buttons.
        g.putpixel((0, y), tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    return g.resize((size, size), Image.Resampling.BICUBIC)


def app_icon(size: int = 1024) -> Image.Image:
    bg = gradient(size, (83, 163, 255), (29, 101, 236)).convert("RGBA")
    bg.putalpha(rounded_mask(size, 226))
    # Soft white specular band across the very top for depth.
    shine = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(shine)
    d.ellipse((-200, -650, size + 200, int(size * 0.30)), fill=(255, 255, 255, 28))
    bg = Image.alpha_composite(bg, Image.composite(shine, Image.new("RGBA", (size, size), (0, 0, 0, 0)), bg.getchannel("A")))
    draw = ImageDraw.Draw(bg)
    s = size / 1024
    # Magnifying glass, centred optically rather than geometrically (handle on lower right).
    cx, cy, r, lw = int(432 * s), int(430 * s), int(190 * s), int(92 * s)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 255), width=lw)
    p1 = (int(572 * s), int(570 * s))
    p2 = (int(726 * s), int(724 * s))
    draw.line((p1, p2), fill=(255, 255, 255, 255), width=lw)
    for p in (p1, p2):
        rr = lw // 2
        draw.ellipse((p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr), fill=(255, 255, 255, 255))
    return bg


def make_splash(icon: Image.Image) -> Image.Image:
    w, h = 660, 356
    # Soft blue-white paper, echoing the clean dictionary home.
    bg = Image.new("RGBA", (w, h), "#F8FBFF")
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((w // 2 - 270, -230, w // 2 + 270, 130), fill=(47, 125, 246, 24))
    gd.ellipse((-150, h - 90, 190, h + 200), fill=(47, 125, 246, 13))
    bg = Image.alpha_composite(bg, glow)
    d = ImageDraw.Draw(bg)
    d.ellipse((1, 1, w - 2, h - 2), outline=(225, 235, 249, 255), width=1)
    # Icon mark centred above title.
    mark = icon.resize((92, 92), Image.Resampling.LANCZOS)
    bg.alpha_composite(mark, ((w - 92) // 2, 44))
    try:
        bold = lambda n: ImageFont.truetype(str(FONTS / "msyhbd.ttc"), n)
        regular = lambda n: ImageFont.truetype(str(FONTS / "msyh.ttc"), n)
    except OSError:
        bold = regular = lambda n: ImageFont.load_default(size=n)
    title = "韩语语法检索器"
    size = 35
    font = bold(size)
    # Draw per-character so the word 检索器 can carry the brand blue accent.
    widths = [d.textlength(ch, font=font) for ch in title]
    x = (w - sum(widths)) / 2
    for i, (ch, cw) in enumerate(zip(title, widths)):
        d.text((x, 158), ch, font=font, fill="#2072EC" if i >= 5 else "#202B3A", anchor="la")
        x += cw
    sub = "正在启动本地三书检索…"
    f2 = regular(15)
    sw = d.textlength(sub, font=f2)
    d.text(((w - sw) / 2, 225), sub, font=f2, fill="#73859B", anchor="la")
    # Thin progress accent under the subtitle.
    bar_w, bar_h = 154, 4
    bx = (w - bar_w) // 2
    d.rounded_rectangle((bx, 278, bx + bar_w, 278 + bar_h), radius=2, fill="#DDEAFF")
    d.rounded_rectangle((bx, 278, bx + 102, 278 + bar_h), radius=2, fill="#2F7DF6")
    d.text((w / 2, 320), "离线运行 · 原书页面均在本机", font=regular(11), fill="#9AA9BC", anchor="mm")
    return bg


if __name__ == "__main__":
    icon = app_icon()
    icon.save(ASSETS / "app.ico", format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    icon.resize((256, 256), Image.Resampling.LANCZOS).save(ASSETS / "app_icon.png", optimize=True)
    make_splash(icon).convert("RGB").save(ASSETS / "splash.png", optimize=True)
    print("Wrote assets/app.ico, assets/app_icon.png, assets/splash.png")
