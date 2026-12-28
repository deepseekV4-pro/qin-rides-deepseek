#!/usr/bin/env python3
"""秦始皇骑 DeepSeek 鲸鱼 —— 1080x1920 海报。"""
import math, random, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "qin_ride.png")
W, H = 1080, 1920
random.seed(8)

# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def flatten_path(d, steps=26):
    toks = re.findall(r"[A-Za-z]|-?\d*\.?\d+", d)
    i = 0; cmd = None; x = y = sx = sy = 0.0
    subs = []; cur = None
    def nxt():
        nonlocal i
        v = float(toks[i]); i += 1
        return v
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in "Zz" and cur:
                cur.append((sx, sy)); subs.append(cur); cur = None
                continue
        c = cmd.upper(); rel = cmd.islower()
        if c == "M":
            nx, ny = nxt(), nxt()
            if rel: nx += sx; ny += sy
            if cur: subs.append(cur)
            x = sx = nx; y = sy = ny
            cur = [(x, y)]
            cmd = "l" if rel else "L"
        elif c == "L":
            nx, ny = nxt(), nxt()
            if rel: nx += sx; ny += sy
            cur.append((nx, ny)); x, y = nx, ny
        elif c == "C":
            v = [nxt() for _ in range(6)]
            if rel:
                v = [v[0]+sx, v[1]+sy, v[2]+sx, v[3]+sy, v[4]+sx, v[5]+sy]
            p0 = (x, y); p1 = (v[0], v[1]); p2 = (v[2], v[3]); p3 = (v[4], v[5])
            for k in range(1, steps + 1):
                t = k / steps; mt = 1 - t
                bx = mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0]
                by = mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1]
                cur.append((bx, by))
            x, y = p3
        elif c == "Z":
            if cur: cur.append((sx, sy)); subs.append(cur); cur = None
        else:
            raise ValueError(cmd)
    if cur: subs.append(cur)
    return subs

def area2(pts):
    return sum(pts[k][0]*pts[(k+1) % len(pts)][1] - pts[(k+1) % len(pts)][0]*pts[k][1]
               for k in range(len(pts))) / 2

# ---------------------------------------------------------------- background
top, mid, bot = (12, 20, 48), (28, 52, 100), (52, 84, 140)
arr = np.zeros((H, W, 3), dtype=np.float32)
for y in range(H):
    t = y / (H - 1)
    c = lerp(top, mid, t/0.55) if t < 0.55 else lerp(mid, bot, (t-0.55)/0.45)
    arr[y, :, :] = c
img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")

# stars
stars = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(stars)
for _ in range(240):
    x, y = random.randrange(W), random.randrange(0, int(H*0.62))
    s = random.choice([1, 1, 2, 2, 3])
    sd.ellipse([x, y, x+s, y+s], fill=(255, 255, 240, random.randint(90, 220)))
img = Image.alpha_composite(img, stars)

# moon
moon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
md = ImageDraw.Draw(moon)
cx, cy, r = 880, 240, 78
md.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255, 244, 200, 255))
md.ellipse([cx-r*0.5, cy-r*0.55, cx-r*0.1, cy-r*0.12], fill=(246, 232, 188, 255))
md.ellipse([cx+r*0.1, cy+r*0.2, cx+r*0.5, cy+r*0.55], fill=(246, 232, 188, 255))
img = Image.alpha_composite(img, moon.filter(ImageFilter.GaussianBlur(1.5)))

# distant mountains + ground
g = ImageDraw.Draw(img)
def ridge(y0, amp, seed):
    rnd = random.Random(seed); pts = [(0, H)]; x = 0
    while x <= W:
        pts.append((x, y0 - rnd.uniform(0, amp))); x += rnd.randint(60, 120)
    pts += [(W, H)]
    return pts
g.polygon(ridge(H*0.78, 130, 5), fill=(26, 42, 78, 255))
g.polygon(ridge(H*0.84, 80, 9), fill=(18, 30, 60, 255))
g.rectangle([0, int(H*0.90), W, H], fill=(20, 30, 56, 255))
# subtle snow/ground rim
g.polygon(ridge(H*0.905, 22, 13)[:-2] + [(W, H), (0, H)], fill=(38, 56, 92, 255))

# ---------------------------------------------------------------- whale
logo = open(os.path.join(BASE, "_logo.txt")).read().strip()
subs = flatten_path(logo, 26)
allv = [p for sp in subs for p in sp]
xs = [v[0] for v in allv]; ys = [v[1] for v in allv]
lw, lh = max(xs)-min(xs), max(ys)-min(ys)
target_w = 760
sc = target_w / lw
ax = (W - target_w)/2 - min(xs)*sc
ay = 900 - min(ys)*sc
def to_xy(p):
    return (ax + (p[0]-min(xs))*sc, ay + (p[1]-min(ys))*sc)

areas = [area2([to_xy(p) for p in sp]) for sp in subs]
base = 1 if areas[0] > 0 else -1
mask = Image.new("L", (W, H), 0)
md2 = ImageDraw.Draw(mask)
for i, sp in enumerate(subs):
    md2.polygon([to_xy(p) for p in sp], fill=255 if areas[i]*base > 0 else 0)
# body gradient
grad = np.zeros((H, W, 4), dtype=np.uint8)
for y in range(H):
    t = min(1.0, max(0.0, (y - 900) / target_w))
    grad[y, :, :3] = lerp((109, 141, 255), (61, 90, 240), t)
    grad[y, :, 3] = 255
filled = Image.composite(Image.fromarray(grad, "RGBA"), Image.new("RGBA", (W, H), (0, 0, 0, 0)), mask)
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
glow.paste((120, 170, 255, 110), mask=mask)
glow = glow.filter(ImageFilter.GaussianBlur(30))
img = Image.alpha_composite(img, glow)
img = Image.alpha_composite(img, filled)

# ---------------------------------------------------------------- emperor (Q version, mounted on the whale)
# Whale body center for reference
wx0, wy0 = to_xy((25, 25))   # around the whale's back
# Chibi emperor: big head with crown (冕旒), small body, black robe with red trim
d = ImageDraw.Draw(img)

# --- horse-like saddle cloth on the whale's back
sx, sy = to_xy((27, 15))
saddle = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd2 = ImageDraw.Draw(saddle)
sd2.ellipse([sx-150, sy-30, sx+150, sy+55], fill=(120, 30, 30, 255))
sd2.ellipse([sx-150, sy-30, sx+150, sy+55], outline=(230, 190, 90, 255), width=7)
sd2.rectangle([sx-26, sy-40, sx+26, sy+48], fill=(230, 190, 90, 255))
for k in range(-3, 4):
    x = sx + k*40
    sd2.ellipse([x-9, sy+8, x+9, sy+26], fill=(255, 214, 90, 255))
img = Image.alpha_composite(img, saddle)

# --- emperor body (black robe, red/yellow trim)
bx, by = sx, sy - 150          # body center
robe = Image.new("RGBA", (W, H), (0, 0, 0, 0))
rd = ImageDraw.Draw(robe)
# robe (trapezoid)
rd.polygon([(bx-78, by-40), (bx+78, by-40), (bx+100, by+150), (bx-100, by+150)], fill=(26, 26, 34, 255))
# sleeves
rd.polygon([(bx-78, by-36), (bx-150, by+30), (bx-128, by+70), (bx-70, by+26)], fill=(30, 30, 40, 255))
rd.polygon([(bx+78, by-36), (bx+150, by+30), (bx+128, by+70), (bx+70, by+26)], fill=(30, 30, 40, 255))
# trim
rd.line([(bx, by-40), (bx, by+150)], fill=(190, 40, 40, 255), width=12)
rd.line([(bx-78, by-40), (bx+78, by-40)], fill=(214, 170, 60, 255), width=10)
rd.line([(bx-100, by+150), (bx+100, by+150)], fill=(214, 170, 60, 255), width=10)
# belt
rd.rectangle([bx-92, by+40, bx+92, by+58], fill=(214, 170, 60, 255))
rd.rectangle([bx-24, by+36, bx+24, by+62], fill=(200, 50, 50, 255))
# shoes
rd.ellipse([bx-70, by+146, bx-18, by+178], fill=(20, 20, 26, 255))
rd.ellipse([bx+18, by+146, bx+70, by+178], fill=(20, 20, 26, 255))
img = Image.alpha_composite(img, robe)

# --- neck
neck = Image.new("RGBA", (W, H), (0, 0, 0, 0))
nd = ImageDraw.Draw(neck)
nd.rectangle([bx-26, by-84, bx+26, by-28], fill=(240, 198, 160, 255))
img = Image.alpha_composite(img, neck)

# --- head
hx, hy = bx, by - 92
head = Image.new("RGBA", (W, H), (0, 0, 0, 0))
hd = ImageDraw.Draw(head)
hd.ellipse([hx-98, hy-92, hx+98, hy+100], fill=(245, 205, 170, 255))
# ears
hd.ellipse([hx-112, hy-10, hx-88, hy+34], fill=(240, 198, 160, 255))
hd.ellipse([hx+88, hy-10, hx+112, hy+34], fill=(240, 198, 160, 255))
# eyes
hd.ellipse([hx-52, hy-18, hx-26, hy+10], fill=(30, 24, 20, 255))
hd.ellipse([hx+26, hy-18, hx+52, hy+10], fill=(30, 24, 20, 255))
hd.ellipse([hx-46, hy-12, hx-38, hy-4], fill=(255, 255, 255, 255))
hd.ellipse([hx+32, hy-12, hx+40, hy-4], fill=(255, 255, 255, 255))
# eyebrows (fierce)
hd.line([(hx-58, hy-34), (hx-22, hy-42)], fill=(40, 30, 24, 255), width=7)
hd.line([(hx+58, hy-34), (hx+22, hy-42)], fill=(40, 30, 24, 255), width=7)
# nose + mouth
hd.arc([hx-12, hy+16, hx+12, hy+44], 200, 340, fill=(200, 150, 120, 255), width=5)
hd.arc([hx-34, hy+44, hx+34, hy+74], 20, 160, fill=(120, 50, 40, 255), width=6)
# moustache: two short curls beside the mouth
hd.line([(hx-44, hy+48), (hx-16, hy+56)], fill=(40, 34, 28, 255), width=7)
hd.line([(hx+44, hy+48), (hx+16, hy+56)], fill=(40, 34, 28, 255), width=7)
# beard (long)
hd.polygon([(hx-26, hy+70), (hx+26, hy+70), (hx+10, hy+150)], fill=(40, 34, 28, 255))
# crown base (black cap with gold band)
hd.rounded_rectangle([hx-104, hy-112, hx+104, hy-68], radius=18, fill=(22, 22, 28, 255))
hd.rectangle([hx-104, hy-82, hx+104, hy-64], fill=(214, 170, 60, 255))
# crown board (冕板) tilted slightly
board = [(hx-150, hy-136), (hx+150, hy-136), (hx+158, hy-108), (hx-158, hy-108)]
hd.polygon(board, fill=(20, 20, 26, 255))
hd.line(board + [board[0]], fill=(214, 170, 60, 255), width=5)
# pearls (旒) hanging from both ends of the board
for side in (-1, 1):
    px0 = hx + side * 150
    for k in range(5):
        for j in range(4):
            x = px0 - side * k * 9
            y = hy - 100 + j * 16
            hd.ellipse([x-4, y-4, x+4, y+4], fill=(240, 240, 245, 255))
img = Image.alpha_composite(img, head)

# --- arms holding a horse reins / whip in one hand; other hand raised pointing forward
arms = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ad = ImageDraw.Draw(arms)
# left arm raised pointing forward (to the right of screen = whale's head direction)
ad.polygon([(bx+66, by-30), (bx+150, by-96), (bx+176, by-70), (bx+96, by+10)], fill=(30, 30, 40, 255))
ad.ellipse([bx+150, by-106, bx+188, by-70], fill=(245, 205, 170, 255))       # hand
ad.line([(bx+168, by-128), (bx+230, by-172)], fill=(150, 30, 30, 255), width=8)  # whip
# right arm holding reins
ad.polygon([(bx-66, by-30), (bx-140, by-2), (bx-132, by+38), (bx-58, by+22)], fill=(30, 30, 40, 255))
ad.ellipse([bx-158, by-14, bx-120, by+24], fill=(245, 205, 170, 255))
img = Image.alpha_composite(img, arms)

# --- reins from the emperor's hand to the whale's mouth area
reins = Image.new("RGBA", (W, H), (0, 0, 0, 0))
rid = ImageDraw.Draw(reins)
hand = (bx-139, by+6)
mouth = to_xy((13, 39))
rid.line([hand, (hand[0]-120, hand[1]+120), mouth], fill=(200, 60, 50, 255), width=7, joint="curve")
img = Image.alpha_composite(img, reins)

# ---------------------------------------------------------------- foreground: title
txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
td = ImageDraw.Draw(txt)
f1 = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 132)
f2 = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 58)
f3 = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 40)

# dark band for legibility
band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(band)
for i in range(30):
    a = int(170 * (1 - abs(i-15)/15))
    bd.rectangle([0, H-380+i*9, W, H-380+i*9+9], fill=(10, 18, 44, a))
img = Image.alpha_composite(img, band)

def center(text, y, font, fill):
    bbox = td.textbbox((0, 0), text, font=font)
    tw = bbox[2]-bbox[0]
    x = (W-tw)/2
    td.text((x+4, y+5), text, font=font, fill=(8, 14, 36, 200))
    td.text((x, y), text, font=font, fill=fill)

f0 = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 150)
center("秦始皇", H-420, f0, (255, 214, 90, 255))
center("骑 DeepSeek", H-245, f2, (255, 255, 255, 255))
center("网友想看 · 安排", H-160, f3, (200, 220, 255, 255))
img = Image.alpha_composite(img, txt)

img.convert("RGB").save(OUT, "PNG")
print("saved", OUT, img.size)
