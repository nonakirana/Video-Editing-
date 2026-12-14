"""Generate the 'Challenges of a mentor' Instagram carousel.

Run:  python3 make_carousel.py
Output: slides/01.png ... slides/09.png  (1080x1350, IG portrait)
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

W, H = 1080, 1350
NAVY = (27, 42, 63)
GOLD = (164, 122, 60)
CREAM = (246, 241, 232)
WHITE = (255, 255, 255)
MUTED = (200, 192, 178)
HANDLE = "@nonakirana"
TOTAL = 9

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_IT = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
SANS_B = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(HERE, "photos", n)
# Pre-crop boxes: these photos carry baked-in story text/bands we don't want on a slide.
PRECROP = {"sold.jpg": (0, 66, 1320, 1052),      # drop the grey story bands
           "bus-ad.jpg": (0, 12, 927, 1090)}
def load(n):
    im = Image.open(P(n))
    return im.crop(PRECROP[n]) if n in PRECROP else im
OUT = os.path.join(HERE, "slides")
os.makedirs(OUT, exist_ok=True)

def font(path, size):
    return ImageFont.truetype(path, size)

def cover_crop(img, w, h, focus=(0.5, 0.5)):
    img = img.convert("RGB")
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = round((img.width - w) * focus[0]); y = round((img.height - h) * focus[1])
    return img.crop((x, y, x + w, y + h))

def wrap(draw, text, f, max_w):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if draw.textlength(t, font=f) <= max_w:
            cur = t
        else:
            lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines

def draw_par(draw, text, f, x, y, max_w, fill, lh=1.18, align="left"):
    for line in wrap(draw, text, f, max_w):
        lx = x if align == "left" else x + (max_w - draw.textlength(line, font=f)) / 2
        draw.text((lx, y), line, font=f, fill=fill)
        y += round(f.size * lh)
    return y

def gradient_overlay(base, top_alpha=40, bottom_alpha=235, start=0.25, color=NAVY):
    """Darken photo from `start` (fraction of height) to bottom."""
    ov = Image.new("RGBA", (W, H), color + (0,))
    px = ov.load()
    y0 = int(H * start)
    for y in range(H):
        if y < y0:
            a = top_alpha
        else:
            t = (y - y0) / (H - y0)
            a = int(top_alpha + (bottom_alpha - top_alpha) * (t ** 1.4))
        for x in range(W):
            px[x, y] = color + (a,)
    return Image.alpha_composite(base.convert("RGBA"), ov)

def logo(img, which, x, y, width, white=False):
    lg = Image.open(P(which)).convert("RGBA")
    if which == "barakah-logo.png":
        lg = lg.crop(lg.getbbox())
    s = width / lg.width
    lg = lg.resize((round(lg.width * s), round(lg.height * s)), Image.LANCZOS)
    if white:
        a = lg.split()[3]
        lg = Image.new("RGBA", lg.size, WHITE + (255,)); lg.putalpha(a)
    img.alpha_composite(lg, (x, y))
    return lg.height

def footer(draw, n, dark_bg=True):
    col = MUTED if dark_bg else GOLD
    draw.text((64, H - 70), f"{n:02d} / {TOTAL:02d}", font=font(SANS, 22), fill=col)
    t = HANDLE
    draw.text((W - 64 - draw.textlength(t, font=font(SANS, 22)), H - 70), t, font=font(SANS, 22), fill=col)

def gold_rule(draw, x, y, w=90, t=5):
    draw.rectangle((x, y, x + w, y + t), fill=GOLD)

def save(img, n):
    img.convert("RGB").save(os.path.join(OUT, f"{n:02d}.png"), optimize=True)

# ---------- photo slide: photo bg, text block at bottom ----------
def photo_slide(n, photo, kicker, headline, body=None, focus=(0.5, 0.4), hl_size=74, body_size=32):
    base = cover_crop(load(photo), W, H, focus)
    img = gradient_overlay(base, start=0.22)
    d = ImageDraw.Draw(img)
    fk, fh, fb = font(SANS_B, 26), font(SERIF, hl_size), font(SANS, body_size)
    # measure block from the bottom up
    hl_lines = wrap(d, headline, fh, W - 128)
    body_lines = wrap(d, body, fb, W - 128) if body else []
    block = 30 + 40 + len(hl_lines) * round(hl_size * 1.1) + (24 + len(body_lines) * round(body_size * 1.35) if body else 0)
    y = H - 130 - block
    # solid-ish navy panel behind the text so it stays readable over busy photos
    panel = Image.new("RGBA", (W, H), NAVY + (0,))
    pd = ImageDraw.Draw(panel)
    top = y - 70
    pd.rectangle((0, top, W, H), fill=NAVY + (225,))
    for i in range(140):
        pd.line((0, top - 140 + i, W, top - 140 + i), fill=NAVY + (int(225 * (i / 140) ** 1.5),))
    img = Image.alpha_composite(img, panel)
    d = ImageDraw.Draw(img)
    d.text((64, y), kicker.upper(), font=fk, fill=GOLD, spacing=4); y += 40
    gold_rule(d, 64, y); y += 30
    y = draw_par(d, headline, fh, 64, y, W - 128, WHITE, lh=1.1)
    if body:
        y += 24
        draw_par(d, body, fb, 64, y, W - 128, MUTED, lh=1.35)
    footer(d, n)
    save(img, n)

# ---------- text slide: solid bg, big statement ----------
def text_slide(n, kicker, headline, body=None, bg=NAVY, hl_size=84, photo_strip=None, strip_h=440, focus=(0.5, 0.35)):
    img = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(img)
    dark = bg == NAVY
    fk, fh, fb = font(SANS_B, 26), font(SERIF, hl_size), font(SANS, 32)
    y = 150
    if photo_strip:
        ph = cover_crop(load(photo_strip), W - 128, strip_h, focus)
        img.paste(ph, (64, 110))
        d.rectangle((64, 110, W - 64, 110 + strip_h), outline=GOLD, width=4)
        y = 110 + strip_h + 70
    else:
        block = 76 + len(wrap(d, headline, fh, W - 128)) * round(hl_size * 1.1)
        if body:
            block += 30 + len(wrap(d, body, fb, W - 128)) * round(32 * 1.4)
        y = (H - block) // 2 - 20
    d.text((64, y), kicker.upper(), font=fk, fill=GOLD); y += 40
    gold_rule(d, 64, y); y += 36
    y = draw_par(d, headline, fh, 64, y, W - 128, WHITE if dark else NAVY, lh=1.1)
    if body:
        y += 30
        draw_par(d, body, fb, 64, y, W - 128, MUTED if dark else (90, 90, 90), lh=1.4)
    footer(d, n, dark)
    save(img, n)

# ================= SLIDES =================

# 01 — cover: lecture photo, fading into navy, text below
img = Image.new("RGBA", (W, H), NAVY + (255,))
PH = 760
ph = cover_crop(load("nkd-lecture.jpg"), W, PH, (0.5, 0.33))
img.paste(ph, (0, 0))
fade = Image.new("RGBA", (W, H), NAVY + (0,))
fd = ImageDraw.Draw(fade)
fd.rectangle((0, 0, W, PH), fill=NAVY + (35,))
for i in range(170):
    fd.line((0, PH - 170 + i, W, PH - 170 + i), fill=NAVY + (35 + int(220 * (i / 170) ** 1.3),))
img = Image.alpha_composite(img, fade)
d = ImageDraw.Draw(img)
fk = font(SANS_B, 26)
y = PH - 30
d.text((64, y), "THE PART NOBODY TALKS ABOUT", font=fk, fill=GOLD)
sw = "SWIPE  →"
d.text((W - 64 - d.textlength(sw, font=fk), y), sw, font=fk, fill=GOLD); y += 40
gold_rule(d, 64, y); y += 32
fh = font(SERIF, 84)
for line in ["We give our best.", "It never seems", "enough."]:
    d.text((64, y), line, font=fh, fill=WHITE); y += round(84 * 1.04)
y += 24
draw_par(d, "The honest challenges of being a mentor, and why I'm not stopping.", font(SANS, 30), 64, y, W - 128, MUTED, lh=1.35)
footer(d, 1)
save(img, 1)

# 02 — the weight of it
text_slide(2, "The challenge", "Every session, I want to give them everything.",
    "Every call, every class, every late-night message. And still, some nights I ask myself: was it enough?",
    photo_strip="zoom-smile.jpg", strip_h=600, focus=(0.75, 0.5), bg=CREAM, hl_size=68)

# 03 — rookie days
text_slide(3, "When I was a rookie", "I learned a lot of things the hard way.",
    "No shortcuts. No script for every situation. Just showing up, trying, and figuring it out as I went.",
    photo_strip="studio-desk.jpg", strip_h=560, focus=(0.5, 0.4), hl_size=72)

# 04 — mistakes
text_slide(4, "The honest part", "I had to make mistakes in order to learn.",
    "Lost deals. Wrong calls. Moments I wish I could redo. Every one of them became a lesson I now get to pass on.",
    bg=CREAM, hl_size=96)

# 05 — the mentor
text_slide(5, "Grateful", "I had an inspiring mentor. And I don't fault him for my shortfalls.",
    "He gave me what he could. What I did with it was on me.",
    hl_size=86)

# 06 — heroes (bus ad, full bleed)
photo_slide(6, "bus-ad.jpg", "Because",
    "Heroes don't give themselves excuses.",
    None, focus=(0.5, 0.3), hl_size=92)

# 07 — every associate is different
photo_slide(7, "zoom-explaining.jpg", "Still learning",
    "Each associate has different needs.",
    "Some need a push. Some need a pause. Some need a plan, some just need someone to believe in them. I'm still learning to cater to every single one.",
    focus=(1.0, 0.35), hl_size=72, body_size=31)

# 08 — sold / why I do it
text_slide(8, "But it won't stop me", "Changing lives is the whole point.",
    "Every keys handover, every first deal, every associate who finally believes in themselves. That's why I keep showing up.",
    photo_strip="sold.jpg", strip_h=620, focus=(0.3, 0.85), bg=CREAM, hl_size=72)

# 09 — closing
img = Image.new("RGBA", (W, H), NAVY + (255,))
d = ImageDraw.Draw(img)
ph = cover_crop(load("zoom-team.jpg"), W - 128, 520, (0.5, 0.45))
img.paste(ph, (64, 90))
d.rectangle((64, 90, W - 64, 610), outline=GOLD, width=4)
y = 680
d.text((64, y), "THE MISSION", font=font(SANS_B, 26), fill=GOLD); y += 40
gold_rule(d, 64, y); y += 34
y = draw_par(d, "Grow people. Rise together.", font(SERIF, 80), 64, y, W - 128, WHITE, lh=1.08)
y += 26
y = draw_par(d, "To every mentor who feels it's never enough: keep showing up. To every associate still finding their feet: I'm still learning too. Let's rise together.",
             font(SANS, 31), 64, y, W - 128, MUTED, lh=1.35)
lh = logo(img, "barakah-logo.png", 64, H - 215, 110, white=True)
logo(img, "propnex-logo.png", 64 + 110 + 36, H - 215 + lh // 2 - 20, 190, white=True)
footer(d, 9)
save(img, 9)
print("done")
