"""Barakah Homes: 'Fakta vs Pendapat' talking-head edit.

Takes the raw phone clip (portrait, 1280x720 rotated) and renders a 1080x1920 edit with
brand-coloured animated graphics, captions, punch-in zooms, vignette, progress bar and a logo end card.

Run:  python3 make_video.py /path/to/IMG_1583.mp4 [out.mp4] [--preview START END]
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
NAVY = (27, 42, 63)
NAVY_D = (16, 26, 40)
GOLD = (164, 122, 60)
GOLD_L = (214, 172, 104)
CREAM = (246, 241, 232)
WHITE = (255, 255, 255)
MUTED = (170, 178, 190)

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_IT = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
SANS_B = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
SANS_X = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
SANS_K = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
LOGO = os.path.join(HERE, "..", "recruitment-carousel", "photos", "barakah-logo.png")
HANDLE = "@nonakirana"

_fc = {}
def F(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, dur): return clamp((t - t0) / dur)
def ease_out(x): return 1 - (1 - x) ** 3
def ease_io(x): return 3 * x * x - 2 * x * x * x
def back_out(x, s=1.7):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1
def env(t, t0, t1, fin=0.35, fout=0.35):
    """0..1 visibility envelope for an element living from t0 to t1."""
    if t < t0 or t > t1: return 0.0
    return min(ease_out(prog(t, t0, fin)), ease_out(clamp((t1 - t) / fout)))

# ---------------------------------------------------------------- drawing helpers
def text_w(f, s):
    return f.getlength(s)

def ctext(d, cx, y, s, f, fill, anchor="mt"):
    d.text((cx, y), s, font=f, fill=fill, anchor=anchor)

def put(base, layer, alpha=1.0, xy=(0, 0)):
    """Alpha-composite `layer` onto `base` at xy, scaling its alpha by `alpha`."""
    if alpha <= 0.003: return
    if alpha < 0.997:
        a = np.asarray(layer.getchannel("A"), dtype=np.float32) * alpha
        layer = layer.copy(); layer.putalpha(Image.fromarray(a.astype(np.uint8)))
    base.alpha_composite(layer, dest=(int(xy[0]), int(xy[1])))

def panel(w, h, r=34, fill=NAVY + (232,), border=True):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill)
    if border:
        d.rounded_rectangle((6, 6, w - 7, h - 7), r - 6, outline=GOLD + (200,), width=2)
    return im

def shadowed(im, blur=18, off=10, strength=150):
    pad = blur * 2
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = im.getchannel("A").point(lambda v: v * strength // 255)
    sh.paste((0, 0, 0, 255), (pad, pad + off), a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(sh); out.alpha_composite(im, (pad, pad))
    return out, pad

def kicker(d, x, y, s, f=None, color=GOLD_L):
    f = f or F(SANS_X, 30)
    d.text((x, y), " ".join(s), font=f, fill=color)  # letter-spaced caps
    return y + f.size

def scaled(im, s):
    if abs(s - 1) < 0.01: return im
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def place_center(base, im, cx, cy, alpha=1.0, scale=1.0):
    im = scaled(im, scale)
    put(base, im, alpha, (cx - im.width / 2, cy - im.height / 2))

# ---------------------------------------------------------------- icons (vector, drawn in brand colours)
def icon_moon(sz, col=CREAM):
    im = Image.new("RGBA", (sz * 4, sz * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); S = sz * 4
    d.ellipse((S * .1, S * .1, S * .9, S * .9), fill=col + (255,))
    d.ellipse((S * .32, S * .02, S * 1.08, S * .78), fill=(0, 0, 0, 0))
    return im.resize((sz, sz), Image.LANCZOS)

def icon_sun(sz, col=GOLD_L):
    S = sz * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = S / 2
    d.ellipse((c - S * .22, c - S * .22, c + S * .22, c + S * .22), fill=col + (255,))
    for i in range(8):
        a = i * math.pi / 4
        d.line((c + math.cos(a) * S * .32, c + math.sin(a) * S * .32,
                c + math.cos(a) * S * .46, c + math.sin(a) * S * .46), fill=col + (255,), width=int(S * .07))
    return im.resize((sz, sz), Image.LANCZOS)

def icon_pulse(w, h, col, flat=False, width=6):
    S = 3
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    m = h * S / 2
    if flat:
        pts = [(0, m), (w * S, m)]
    else:
        X = w * S
        pts = [(0, m), (X * .3, m), (X * .38, m - h * S * .15), (X * .46, m + h * S * .1),
               (X * .54, m - h * S * .45), (X * .62, m + h * S * .38), (X * .7, m), (X, m)]
    d.line(pts, fill=col + (255,), width=width * S, joint="curve")
    return im.resize((w, h), Image.LANCZOS)

def white_logo(width):
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.crop(lg.getbbox())
    a = np.asarray(lg).astype(np.int16)
    rgb = a[..., :3]
    is_navy = (rgb[..., 2] > rgb[..., 0] + 10)
    out = np.zeros_like(a)
    out[is_navy, 0], out[is_navy, 1], out[is_navy, 2] = CREAM
    gold_px = ~is_navy
    out[gold_px, 0], out[gold_px, 1], out[gold_px, 2] = GOLD_L
    out[..., 3] = a[..., 3]
    im = Image.fromarray(out.astype(np.uint8), "RGBA")
    im = im.crop(im.getbbox())
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)

def logo_icon_only(width):
    lg = white_logo(1000)
    a = np.asarray(lg.getchannel("A"))
    rows = np.where(a.max(axis=1) > 20)[0]
    # icon is the top block, separated from wordmark by an empty band
    gaps = np.where(np.diff(rows) > 5)[0]
    cut = rows[gaps[0]] + 1 if len(gaps) else lg.height
    icon = lg.crop((0, 0, lg.width, cut)); icon = icon.crop(icon.getbbox())
    return icon.resize((width, round(icon.height * width / icon.width)), Image.LANCZOS)

# ---------------------------------------------------------------- scene graphics
CARD_W = 940
CX = W // 2
CARD_TOP = 1010  # top of graphics zone (face lives in the top third)

def label_chip(text, f=None, fg=NAVY, bg=GOLD_L, padx=22, pady=10):
    f = f or F(SANS_X, 28)
    tw = text_w(f, text)
    im = Image.new("RGBA", (int(tw + padx * 2), f.size + pady * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), im.height // 2, fill=bg + (255,))
    d.text((padx, pady + f.size * 0.47), text, font=f, fill=fg, anchor="lm")
    return im

def scene_hook(base, t):
    """0.0 - 7.6  'Positif atau negatif ... semua pendapat'"""
    t0, t1 = 0.0, 7.4
    a = env(t, t0, t1, 0.25, 0.4)
    if a <= 0: return
    pw, ph = CARD_W, 470
    card = panel(pw, ph)
    d = ImageDraw.Draw(card)
    kicker(d, 56, 50, "POSITIF  ATAU  NEGATIF", F(SANS_X, 28))
    # words pop in with the speech
    f = F(SERIF, 92)
    l1 = "Semuanya"
    l2 = "cuma "
    l3 = "PENDAPAT."
    p1 = ease_out(prog(t, 1.65, .35)); p2 = ease_out(prog(t, 1.95, .35)); p3 = back_out(prog(t, 2.25, .45))
    if p1 > 0: d.text((56, 110 + (1 - p1) * 30), l1, font=f, fill=CREAM + (int(255 * p1),))
    if p2 > 0: d.text((56, 215 + (1 - p2) * 30), l2, font=f, fill=CREAM + (int(255 * p2),))
    if p3 > 0:
        x3 = 56 + text_w(f, l2)
        g = F(SERIF, int(92 * (0.6 + 0.4 * p3)))
        d.text((x3, 215 + 92 - g.size), l3, font=g, fill=GOLD_L + (int(255 * min(1, p3)),))
        # underline draws in
        ul = ease_io(prog(t, 2.7, .6))
        d.rectangle((x3, 322, x3 + (text_w(f, l3) - 10) * ul, 330), fill=GOLD + (255,))
    # sub-line arrives later, sets up the lesson
    p4 = ease_out(prog(t, 3.4, .5))
    if p4 > 0:
        d.text((56, 372 + (1 - p4) * 16), "Jadi, apa yang benar-benar FAKTA?", font=F(SANS_B, 38), fill=MUTED + (int(255 * p4),))
    sc, pad = shadowed(card)
    slide = (1 - ease_out(prog(t, t0, .5))) * 80
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 40 - pad + slide))

def scene_two_facts(base, t):
    """7.8 - 14.3  'Hanya dua benda saja yang faktual: malam siang, hidup atau mati'"""
    t0, t1 = 7.75, 14.3
    a = env(t, t0, t1, .3, .35)
    if a <= 0: return
    pw, ph = CARD_W, 560
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    kicker(d, 56, 46, "HANYA  ADA")
    # big "2" counts up
    pn = back_out(prog(t, 8.3, .5))
    if pn > 0:
        g = F(SERIF, int(210 * clamp(pn, 0, 1.2)))
        d.text((56, 245), "2", font=g, fill=GOLD_L, anchor="ls")
    pf = ease_out(prog(t, 9.75, .4))
    if pf > 0:
        d.text((205, 160 + (1 - pf) * 20), "FAKTA", font=F(SANS_K, 92), fill=CREAM + (int(255 * pf),))
        d.text((210, 262), "dalam hidup ini", font=F(SANS_B, 34), fill=MUTED + (int(255 * pf),))
    # two tiles
    tiles = [(10.88, "MALAM", "SIANG", "moon"), (12.68, "HIDUP", "MATI", "pulse")]
    for i, (ts, w1, w2, kind) in enumerate(tiles):
        p = ease_out(prog(t, ts, .45))
        if p <= 0: continue
        tw_, th_ = 400, 200
        tile = Image.new("RGBA", (tw_, th_), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
        td.rounded_rectangle((0, 0, tw_ - 1, th_ - 1), 26, fill=NAVY_D + (255,), outline=GOLD + (255,), width=3)
        if kind == "moon":
            tile.alpha_composite(icon_moon(66), (56, 26)); tile.alpha_composite(icon_sun(84), (262, 18))
        else:
            tile.alpha_composite(icon_pulse(150, 70, GOLD_L), (30, 30))
            tile.alpha_composite(icon_pulse(150, 70, MUTED, flat=True), (222, 30))
        td.text((tw_ * .25, 150), w1, font=F(SANS_X, 38), fill=CREAM, anchor="mm")
        td.ellipse((tw_ * .5 - 5, 145, tw_ * .5 + 5, 155), fill=GOLD_L)
        td.text((tw_ * .75, 150), w2, font=F(SANS_X, 38), fill=CREAM, anchor="mm")
        x = 56 + i * (tw_ + 28)
        put(card, tile, p, (x, 318 + (1 - p) * 40))
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 10 - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

def city_scene(w, h, lights, night_stamp):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=NAVY_D + (255,))
    # stars
    rng = np.random.default_rng(3)
    for _ in range(40):
        x, y = rng.integers(10, w - 10), rng.integers(10, int(h * .45))
        r = rng.choice([1, 1, 2])
        d.ellipse((x - r, y - r, x + r, y + r), fill=CREAM + (160,))
    im.alpha_composite(icon_moon(88), (w - 150, 30))
    # mall: wide low building + tower, windows light up progressively
    gy = h - 30
    blds = [(40, gy - 150, 300, gy), (300, gy - 260, 420, gy), (420, gy - 120, 720, gy), (60, gy - 210, 160, gy - 150)]
    for (x0, y0, x1, y1) in blds:
        d.rectangle((x0, y0, x1, y1), fill=(34, 52, 78, 255))
    k = 0
    for (x0, y0, x1, y1) in blds:
        for yy in range(y0 + 16, y1 - 20, 30):
            for xx in range(x0 + 14, x1 - 20, 30):
                k += 1
                on = ((k * 37) % 100) / 100 < lights
                d.rectangle((xx, yy, xx + 14, yy + 14), fill=(GOLD_L + (255,)) if on else (48, 66, 92, 255))
    d.line((20, gy, w - 20, gy), fill=GOLD + (255,), width=3)
    if lights > 0.05:
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.ellipse((60, gy - 300, 700, gy + 80), fill=GOLD_L + (int(70 * lights),))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
    return im

def scene_night(base, t):
    """14.4 - 23.3  Dubai mall lights vs night outside"""
    t0, t1 = 14.4, 23.3
    a = env(t, t0, t1, .3, .35)
    if a <= 0: return
    pw, ph = CARD_W, 560
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    chip = label_chip("FAKTA #1")
    card.alpha_composite(chip, (56, 40))
    d.text((56 + chip.width + 22, 40 + chip.height / 2), "MALAM & SIANG", font=F(SANS_X, 30), fill=CREAM, anchor="lm")
    lights = ease_io(prog(t, 18.6, 1.4))
    city = city_scene(pw - 112, 300, lights, False)
    card.alpha_composite(city, (56, 110))
    if t < 20.2:
        p = ease_out(prog(t, 16.4, .5))
        d.text((56, 440), "Sebesar mall di Dubai pun,", font=F(SANS_B, 40), fill=CREAM + (int(255 * p),))
        p2 = ease_out(prog(t, 18.7, .4))
        d.text((56, 492), "lampu dinyalakan...", font=F(SANS_B, 40), fill=GOLD_L + (int(255 * p2),))
    else:
        p = back_out(prog(t, 20.3, .45))
        g = F(SERIF, int(66 * clamp(0.7 + 0.3 * p, 0, 1.1)))
        d.text((pw / 2, 488), "Di luar, malam tetap malam.", font=g, fill=CREAM + (int(255 * clamp(p)),), anchor="mm")
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 10 - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

def scene_elephant(base, t):
    """24.0 - 38.9  Gajah vs semut: bila mati, tiada siapa boleh hidupkan kembali"""
    t0, t1 = 23.9, 38.9
    a = env(t, t0, t1, .3, .4)
    if a <= 0: return
    pw, ph = CARD_W, 560
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    chip = label_chip("FAKTA #2")
    card.alpha_composite(chip, (56, 40))
    d.text((56 + chip.width + 22, 40 + chip.height / 2), "HIDUP & MATI", font=F(SANS_X, 30), fill=CREAM, anchor="lm")
    dim = 1 - 0.55 * ease_io(prog(t, 26.0, .6))
    # GAJAH huge vs semut tiny
    pg = back_out(prog(t, 24.0, .55))
    if pg > 0:
        g = F(SANS_K, max(8, int(190 * clamp(pg, 0, 1.1))))
        d.text((56, 312), "GAJAH", font=g, fill=tuple(int(c * dim) for c in CREAM), anchor="ls")
    ps = ease_out(prog(t, 25.0, .4))
    if ps > 0:
        d.text((pw - 70, 312), "semut", font=F(SANS_B, 30), fill=tuple(int(c * dim) for c in GOLD_L) + (int(255 * ps),), anchor="rs")
    # life-line goes flat
    pl = prog(t, 26.0, 2.6)
    if pl > 0:
        line = icon_pulse(pw - 112, 80, GOLD_L if pl < .55 else MUTED, flat=pl >= .55, width=5)
        put(card, line, min(1, pl * 4), (56, 330))
    if t < 34.5:
        p = ease_out(prog(t, 26.2, .5))
        d.text((56, 440), "Bila sudah mati, tiada siapa", font=F(SANS_B, 40), fill=CREAM + (int(255 * p),))
        p2 = ease_out(prog(t, 28.9, .5))
        d.text((56, 492), "boleh hidupkan kembali.", font=F(SANS_B, 40), fill=GOLD_L + (int(255 * p2),))
    else:
        p = back_out(prog(t, 34.7, .45))
        g = F(SERIF, int(60 * clamp(0.7 + 0.3 * p, 0, 1.1)))
        d.text((pw / 2, 480), "Besar atau kecil, mati tetap mati.", font=g, fill=CREAM + (int(255 * clamp(p)),), anchor="mm")
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 10 - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

CHIPS = [(41.6, "What others say"), (44.8, "Even from us"), (47.2, "Guidance"), (48.1, "Teaching")]
def scene_opinion(base, t):
    """39.3 - 53.4  'The rest is perspective ... all opinions'"""
    t0, t1 = 39.3, 53.4
    a = env(t, t0, t1, .3, .4)
    if a <= 0: return
    pw, ph = CARD_W, 580
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    kicker(d, 56, 46, "THE  REST?")
    p = ease_out(prog(t, 40.3, .5))
    d.text((56, 92 + (1 - p) * 20), "Perspective.", font=F(SERIF, 96), fill=CREAM + (int(255 * p),))
    x, y = 56, 238
    for ts, s in CHIPS:
        c = label_chip(s, F(SANS_B, 36), fg=CREAM, bg=(46, 64, 92), padx=28, pady=15)
        if x + c.width > pw - 56: x, y = 56, y + c.height + 18
        pc = back_out(prog(t, ts, .4))
        if pc > 0:
            put(card, scaled(c, clamp(pc, .2, 1.2)), clamp(pc), (x, y))
        x += c.width + 16
    pst = prog(t, 50.75, .35)
    if pst > 0:
        sw, shh = 600, 130
        st = Image.new("RGBA", (sw, shh), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((0, 0, sw - 1, shh - 1), 20, fill=GOLD + (245,))
        sd.text((sw / 2, shh / 2), "ALL OPINIONS", font=F(SANS_K, 70), fill=WHITE, anchor="mm")
        st = st.rotate(-6, resample=Image.BICUBIC, expand=True)
        place_center(card, st, pw / 2, 470, clamp(pst * 2), 1.8 - 0.8 * ease_out(pst))
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

def scene_filter(base, t):
    """53.6 - 60.6  'If you have decided who to listen to, who to be mentored by: follow.'"""
    t0, t1 = 53.6, 60.7
    a = env(t, t0, t1, .3, .4)
    if a <= 0: return
    pw, ph = CARD_W, 560
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    kicker(d, 56, 46, "ONCE  YOU'VE  DECIDED")
    p = ease_out(prog(t, 55.3, .45)); p2 = ease_out(prog(t, 56.7, .45))
    d.text((56, 96 + (1 - p) * 20), "Who to listen to.", font=F(SERIF, 66), fill=CREAM + (int(255 * p),))
    d.text((56, 170 + (1 - p2) * 20), "Who to be mentored by.", font=F(SERIF, 66), fill=GOLD_L + (int(255 * p2),))
    fx, fy, fw, fh = pw / 2, 300, 420, 190
    d.polygon([(fx - fw / 2, fy), (fx + fw / 2, fy), (fx + 40, fy + fh * .7), (fx + 40, fy + fh), (fx - 40, fy + fh), (fx - 40, fy + fh * .7)],
              outline=GOLD_L, width=4)
    rng = np.random.default_rng(7)
    for i in range(26):
        ph0 = rng.random(); sx = rng.uniform(-fw / 2 + 20, fw / 2 - 20)
        keep = i % 6 == 0
        if t < 53.8: continue
        tt = ((t - 53.8) * 0.45 + ph0) % 1.0
        if keep:
            yy = fy - 40 + tt * (fh + 120); xx = fx + sx * max(0, 1 - max(0, yy - fy) / (fh * .7)); col = GOLD_L
        else:
            if tt >= .45: continue
            yy = fy - 40 + tt * (fh + 120); xx = fx + sx * max(.15, 1 - max(0, yy - fy) / (fh * .7)); col = MUTED
        r = 9 if keep else 7
        d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=col + (230,))
    pst = prog(t, 59.0, .35)
    if pst > 0:
        sw, shh = 380, 120
        st = Image.new("RGBA", (sw, shh), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((0, 0, sw - 1, shh - 1), 20, fill=GOLD + (245,))
        sd.text((sw / 2, shh / 2), "FOLLOW.", font=F(SANS_K, 70), fill=WHITE, anchor="mm")
        st = st.rotate(-5, resample=Image.BICUBIC, expand=True)
        place_center(card, st, pw / 2, 400, clamp(pst * 2), 1.8 - 0.8 * ease_out(pst))
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 10 - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

STEPS = [(63.4, "Opinions from everyone"), (66.4, "Clouds your mind"), (69.5, "Becomes NOISE"), (73.0, "Hits your esteem")]
def scene_steps(base, t):
    """63.3 - 73.9  the downward spiral of listening to everyone"""
    t0, t1 = 63.3, 74.0
    a = env(t, t0, t1, .3, .3)
    if a <= 0: return
    pw, ph = CARD_W, 600
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    kicker(d, 56, 46, "LISTEN  TO  EVERYONE,  AND...")
    y = 118
    for i, (ts, s) in enumerate(STEPS):
        p = ease_out(prog(t, ts, .45))
        active = t >= ts and (i + 1 >= len(STEPS) or t < STEPS[i + 1][0])
        if p > 0:
            r = 34; cy = y + r
            d.ellipse((56, cy - r, 56 + 2 * r, cy + r), fill=(GOLD + (255,)) if active else (46, 64, 92, int(255 * p)),
                      outline=GOLD_L + (int(255 * p),), width=3)
            d.text((56 + r, cy), "↓" if i else "!", font=F(SANS_K, 36), fill=WHITE, anchor="mm")
            big = active and s.endswith("NOISE")
            f = F(SANS_K, 58) if big else F(SANS_X if active else SANS_B, 44)
            jitter = (math.sin(t * 60) * 4) if big else 0
            d.text((56 + 2 * r + 28 + (1 - p) * 30 + jitter, cy), s, font=f,
                   fill=(GOLD_L if active else MUTED) + (int(255 * p),), anchor="lm")
            if i < len(STEPS) - 1:
                pn = ease_io(prog(t, STEPS[i + 1][0] - .4, .4))
                if pn > 0:
                    d.line((56 + r, cy + r + 6, 56 + r, cy + r + 6 + (120 - 2 * r - 12) * pn), fill=GOLD_L, width=4)
        y += 120
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

FWD = [(74.2, "Move forward"), (75.9, "Wake up tomorrow morning"), (77.5, "Do what's right")]
def scene_forward(base, t):
    """74.0 - 80.4  what protecting your esteem gives you"""
    t0, t1 = 74.0, 80.5
    a = env(t, t0, t1, .3, .4)
    if a <= 0: return
    pw, ph = CARD_W, 520
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    kicker(d, 56, 46, "PROTECT  YOUR  ESTEEM")
    p = ease_out(prog(t, 74.1, .45))
    d.text((56, 92 + (1 - p) * 20), "So you can:", font=F(SERIF, 72), fill=CREAM + (int(255 * p),))
    y = 210
    for ts, s in FWD:
        pc = ease_out(prog(t, ts, .4))
        if pc > 0:
            r = 30; cy = y + r
            d.ellipse((56, cy - r, 56 + 2 * r, cy + r), fill=GOLD + (int(255 * pc),))
            ck = back_out(prog(t, ts + .1, .35))
            if ck > 0:
                d.line([(56 + r * .55, cy), (56 + r * .9, cy + r * .35 * clamp(ck)), (56 + r * 1.5, cy - r * .4 * clamp(ck))], fill=WHITE, width=6)
            d.text((56 + 2 * r + 28 + (1 - pc) * 30, cy), s, font=F(SANS_X, 48), fill=CREAM + (int(255 * pc),), anchor="lm")
        y += 96
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 20 - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

def scene_close(base, t, dur):
    """80.9 - end  'remind especially those who just joined: don't question your life choices'"""
    t0, t1 = 80.9, dur - 0.1
    a = env(t, t0, t1, .35, .3)
    if a <= 0: return
    pw, ph = CARD_W, 450
    card = panel(pw, ph); d = ImageDraw.Draw(card)
    d.text((50, 30), "“", font=F(SERIF, 150), fill=GOLD_L)
    pk = ease_out(prog(t, 84.4, .5))
    kicker(d, 140, 70, "FOR  THOSE  WHO  JUST  JOINED", color=GOLD_L + (int(255 * pk),))
    p1 = ease_out(prog(t, 81.2, .5)); p2 = ease_out(prog(t, 86.2, .5)); p3 = back_out(prog(t, 87.6, .5))
    d.text((56, 140 + (1 - p1) * 20), "A reminder:", font=F(SERIF_IT, 60), fill=MUTED + (int(255 * p1),))
    d.text((56, 220 + (1 - p2) * 20), "Don't question", font=F(SERIF, 84), fill=CREAM + (int(255 * p2),))
    if p3 > 0:
        d.text((56, 318), "your life choices.", font=F(SERIF, int(84 * clamp(.8 + .2 * p3, 0, 1.05))), fill=GOLD_L + (int(255 * clamp(p3)),))
    sc, pad = shadowed(card)
    put(base, sc, a, (CX - pw / 2 - pad, CARD_TOP + 40 - pad + (1 - ease_out(prog(t, t0, .5))) * 80))

SCENES = [scene_hook, scene_two_facts, scene_night, scene_elephant, scene_opinion, scene_filter, scene_steps, scene_forward]

# ---------------------------------------------------------------- captions
def load_captions():
    with open(os.path.join(HERE, "captions.json")) as f:
        return json.load(f)

def draw_caption(base, t, caps, card_on):
    for c in caps:
        if c["s"] <= t < c["e"]:
            break
    else:
        return
    words = c["t"].split()
    keys = set(k.lower() for k in c.get("k", []))
    f = F(SANS_X, 50)
    # wrap into max 2 lines
    lines, cur = [], []
    for w_ in words:
        if text_w(f, " ".join(cur + [w_])) > 900 and cur:
            lines.append(cur); cur = [w_]
        else:
            cur.append(w_)
    lines.append(cur)
    p = back_out(prog(t, c["s"], .22))
    fade = clamp((c["e"] - t) / .12)
    lh = 66
    total_h = lh * len(lines) + 30
    y0 = 1640
    layer = Image.new("RGBA", (W, int(total_h) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for li, ln in enumerate(lines):
        s = " ".join(ln); lw = text_w(f, s)
        x = (W - lw) / 2; y = 20 + li * lh
        d.rounded_rectangle((x - 22, y - 6, x + lw + 22, y + lh - 2), 14, fill=NAVY + (215,))
        for w_ in ln:
            bare = w_.strip(".,?!:;—-“”").lower()
            col = GOLD_L if bare in keys else WHITE
            d.text((x, y + 4), w_, font=f, fill=col)
            x += text_w(f, w_ + " ")
    put(base, scaled(layer, clamp(.9 + .1 * p, .5, 1.05)), min(clamp(p), fade),
        (W / 2 - layer.width * clamp(.9 + .1 * p, .5, 1.05) / 2, y0 - 20))

# ---------------------------------------------------------------- persistent brand furniture
_cache = {}
def brand_furniture(base, t, dur):
    if "icon" not in _cache:
        _cache["icon"] = logo_icon_only(64)
    ic = _cache["icon"]
    # top-left brand bug
    bug = Image.new("RGBA", (420, 96), (0, 0, 0, 0)); bd = ImageDraw.Draw(bug)
    bd.rounded_rectangle((0, 0, 419, 95), 48, fill=NAVY + (200,))
    bug.alpha_composite(ic, (18, (96 - ic.height) // 2))
    bd.text((98, 26), "Barakah Homes", font=F(SERIF, 34), fill=CREAM)
    bd.text((99, 62), "R E A L T Y", font=F(SANS_X, 15), fill=GOLD_L)
    bug = bug.crop((0, 0, int(98 + text_w(F(SERIF, 34), "Barakah Homes") + 34), 96))
    bd = ImageDraw.Draw(bug);
    a = ease_out(prog(t, .2, .6)) * clamp((dur - 3.2 - t) / .4)
    put(base, bug, a * .95, (40, 60))
    # progress bar
    pb = Image.new("RGBA", (W, 10), (0, 0, 0, 0)); pd = ImageDraw.Draw(pb)
    pd.rectangle((0, 0, W, 10), fill=NAVY + (160,))
    pd.rectangle((0, 0, W * clamp(t / dur), 10), fill=GOLD_L + (255,))
    put(base, pb, 1, (0, H - 10))

def end_card(t, t_start, dur):
    """Full-screen brand end card."""
    if "logo" not in _cache:
        _cache["logo"] = white_logo(620)
    lg = _cache["logo"]
    im = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(im)
    # subtle radial glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse((W / 2 - 600, 420, W / 2 + 600, 1500), fill=GOLD + (60,))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    lt = t - t_start
    p = ease_out(prog(lt, .2, .8))
    place_center(im, lg, W / 2, 800 + (1 - p) * 40, p, .92 + .08 * p)
    p2 = ease_out(prog(lt, .9, .6))
    d = ImageDraw.Draw(im)
    y = 800 + lg.height / 2 + 90
    d.line((W / 2 - 160 * p2, y, W / 2 + 160 * p2, y), fill=GOLD_L, width=3)
    ctext(d, W / 2, y + 50, "Facts are few. Choose who you listen to.", F(SERIF_IT, 50), CREAM + (int(255 * p2),))
    p3 = ease_out(prog(lt, 1.4, .6))
    ctext(d, W / 2, y + 140, HANDLE, F(SANS_X, 40), GOLD_L + (int(255 * p3),))
    return im

# ---------------------------------------------------------------- video FX
def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2); ny = (yy - H * .42) / (H / 2)
    r = np.sqrt(nx ** 2 * .9 + ny ** 2 * .75)
    v = 1 - 0.42 * np.clip((r - .55) / .75, 0, 1) ** 1.6
    # extra darkening in the lower graphics zone for legibility
    lower = 1 - 0.18 * np.clip((yy - H * .5) / (H * .5), 0, 1)
    return (v * lower)[..., None].astype(np.float32)

ZOOMS = [(7.8, 1.07), (24.0, 1.09), (39.4, 1.05), (50.75, 1.12), (53.6, 1.0), (69.5, 1.13), (70.3, 1.0), (74.1, 1.06), (81.0, 1.09)]
def zoom_at(t):
    """Slow push + punch-in at emphasis beats."""
    z = 1.0 + 0.03 * (t / 90.0)
    for i, (ts, zz) in enumerate(ZOOMS):
        nxt = ZOOMS[i + 1][0] if i + 1 < len(ZOOMS) else 1e9
        if ts <= t < nxt:
            z *= 1 + (zz - 1) * ease_out(prog(t, ts, .35))
        elif t >= nxt and i + 1 < len(ZOOMS):
            pass
    # release previous punch smoothly
    for i, (ts, zz) in enumerate(ZOOMS[:-1]):
        nxt = ZOOMS[i + 1][0]
        if nxt <= t < nxt + .5:
            z *= 1 + (zz - 1) * (1 - ease_io(prog(t, nxt, .5)))
    return z

def apply_zoom(frame, z, focus=(0.55, 0.25)):
    if z <= 1.001: return frame
    cw, ch = W / z, H / z
    x0 = clamp(focus[0] * W - cw * focus[0], 0, W - cw); y0 = clamp(focus[1] * H - ch * focus[1], 0, H - ch)
    return frame.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

def flash(t):
    """Short gold-tinted light sweep at section changes."""
    for ts in (7.75, 14.4, 23.9, 39.3, 53.6, 63.3, 74.0, 80.9):
        if ts <= t < ts + .25:
            return 1 - prog(t, ts, .25)
    return 0

# ---------------------------------------------------------------- main
def main():
    args = sys.argv[1:]
    src = args[0]
    out = args[1] if len(args) > 1 and not args[1].startswith("--") else os.path.join(HERE, "barakah-fakta-vs-pendapat.mp4")
    pv = None
    if "--preview" in args:
        i = args.index("--preview"); pv = (float(args[i + 1]), float(args[i + 2]))
    stills = "--stills" in args
    dur_src = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
    END_LEN = 3.5
    total = dur_src + END_LEN
    caps = load_captions()
    vig = make_vignette()

    t_start, t_end = (pv if pv else (0, total))
    grade = "eq=contrast=1.08:saturation=1.12:brightness=0.01:gamma=1.02,colorbalance=rs=.02:bs=-.03:rh=.03:bh=-.02"
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t_start), "-i", src, "-t", str(max(0.1, min(t_end, dur_src) - t_start)),
                            "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS},{grade}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = None
    if not stills:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-ss", str(t_start), "-t", str(t_end - t_start), "-i", src,
                                "-filter_complex", f"[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={max(0, min(t_end, dur_src) - t_start - .6):.3f}:d=0.6,apad=whole_dur={t_end - t_start:.3f}[a]",
                                "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    n = int(round((t_end - t_start) * FPS))
    last = None
    for i in range(n):
        t = t_start + i / FPS
        if t < dur_src:
            buf = dec.stdout.read(W * H * 3)
            if len(buf) == W * H * 3:
                last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            fr = last.astype(np.float32) * vig
            fl = flash(t)
            if fl > 0:
                fr = fr + np.array(GOLD_L, np.float32) * 0.22 * fl
            img = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8))
            img = apply_zoom(img, zoom_at(t)).convert("RGBA")
            card_on = False
            for sc in SCENES:
                sc(img, t)
            scene_close(img, t, dur_src)
            draw_caption(img, t, caps, card_on)
            brand_furniture(img, t, total)
            # cross-fade into end card
            if t > dur_src - .5:
                put(img, end_card(t, dur_src - .5, END_LEN), ease_io(prog(t, dur_src - .5, .5)))
        else:
            img = end_card(t, dur_src - .5, END_LEN)
            brand_furniture(img, t, total)
        rgb = img.convert("RGB")
        if stills:
            if i % FPS == 0: rgb.save(os.path.join(out, f"{t:06.2f}.png"))
        else:
            enc.stdin.write(rgb.tobytes())
        if i % 150 == 0:
            print(f"{t:6.1f}s / {t_end:.1f}s", flush=True)
    dec.stdout.close(); dec.wait()
    if enc:
        enc.stdin.close(); enc.wait()
    print("done ->", out)

if __name__ == "__main__":
    main()
