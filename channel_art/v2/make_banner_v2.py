"""새 채널 배너 2560x1440 합성 (v2). 모든 기기 안전영역 = 가운데 1546x423.
채널명은 아직 미정 → TITLE 이 비어 있으면 글자 없이(이름 자리 비움) 저장한다.
사용: python make_banner_v2.py                      → banner_noname_2560x1440.png
      python make_banner_v2.py "채널명" ["부제"]     → banner_2560x1440.png
"""
import sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PARTS = "C:/Users/tmd39/flow-mcp-out/CH2_parts/"
FONT = "C:/Users/tmd39/Desktop/factory_shorts/assets/fonts/Jua-Regular.ttf"
W, H = 2560, 1440
SX0, SY0, SX1, SY1 = 507, 508, 2053, 931
TITLE = sys.argv[1] if len(sys.argv) > 1 else ""
SUB = sys.argv[2] if len(sys.argv) > 2 else ("아무도 안 궁금한 제조 과정을 알려드림" if TITLE else "")
BG_IMG = PARTS + "scene-04.jpeg"           # 과자 소품 평면 배치
LEFT = PARTS + "scene-05.jpeg"             # 돋보기 직원 (오른쪽을 봄)
RIGHT = PARTS + "scene-06.jpeg"            # 어깨 으쓱 직원 (왼쪽을 봄)


def bg_color(im):
    a = np.asarray(im).astype(float)
    c = np.concatenate([a[:40, :40].reshape(-1, 3), a[:40, -40:].reshape(-1, 3),
                        a[-40:, :40].reshape(-1, 3), a[-40:, -40:].reshape(-1, 3)])
    return np.median(c, 0)


def cutout(path, thr=16):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im)
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(float)
    ref = cv2.cvtColor(np.uint8([[bg_color(im)]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)
    d = np.sqrt(((lab - ref) ** 2).sum(-1))
    m = (np.clip((d - thr) / thr, 0, 1) * 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats((m > 128).astype(np.uint8))
    keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    big = (lb == keep).astype(np.uint8) * 255
    # 흰 옷 안쪽 구멍 메우기
    cnts, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(big); cv2.drawContours(filled, cnts, -1, 255, -1)
    m = np.maximum(np.minimum(m, cv2.dilate(filled, np.ones((9, 9), np.uint8))),
                   cv2.erode(filled, np.ones((15, 15), np.uint8)))
    m = cv2.GaussianBlur(m, (5, 5), 0)
    rgba = im.copy(); rgba.putalpha(Image.fromarray(m))
    return rgba


# 1) 배경: 소품을 지운 종이를 가로로 돌려 깔고, 잘라 둔 과자 소품을 겹치지 않게 흩뿌린다
CUT = "C:/Users/tmd39/Desktop/factory_shorts/channel_art/v2/cut/"
paper = Image.open(CUT + "paper.png").convert("RGB").rotate(90, expand=True)
s = max(W / paper.width, H / paper.height)
paper = paper.resize((int(paper.width * s) + 1, int(paper.height * s) + 1), Image.LANCZOS)
canvas = paper.crop(((paper.width - W) // 2, (paper.height - H) // 2, (paper.width - W) // 2 + W, (paper.height - H) // 2 + H))
# (소품, 중심 x, 중심 y, 크기 배율, 회전) — 글자 자리·캐릭터 얼굴은 비움. 그림자는 모두 같은 방향으로 새로 그림
PROPS = [("chocopie", 250, 230, 1.0, -12), ("shrimp", 650, 160, 0.95, 25), ("puff", 1060, 200, 0.95, 0),
         ("gear1", 1460, 150, 0.85, 15), ("icecream", 1880, 210, 1.0, 8), ("noodle", 2330, 240, 0.95, -20),
         ("gear2", 170, 720, 0.85, 30), ("shrimp", 380, 1090, 0.9, -40), ("puff", 180, 1300, 1.0, 10),
         ("chocopie", 2420, 740, 0.95, 18), ("gear1", 2230, 1130, 0.9, -10), ("noodle", 2450, 1320, 0.85, 40),
         ("icecream", 1180, 1250, 0.85, -6), ("gear2", 1430, 1330, 0.75, 5)]
for name, x0, y0, sc, rot in PROPS:
    p0 = Image.open(CUT + f"prop_{name}.png")
    p = Image.new("RGBA", (p0.width + 80, p0.height + 80), (0, 0, 0, 0)); p.paste(p0, (40, 40))   # 그림자 번짐 여백
    p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS).rotate(rot, expand=True, resample=Image.BICUBIC)
    shp = Image.new("RGBA", p.size, (70, 40, 0, 0))
    shp.putalpha(p.getchannel("A").point(lambda v: int(v * 0.35)).filter(ImageFilter.GaussianBlur(10)))
    canvas.paste(shp, (x0 - p.width // 2 + 14, y0 - p.height // 2 + 18), shp)
    canvas.paste(p, (x0 - p.width // 2, y0 - p.height // 2), p)


# 2) 캐릭터: 아래는 배너 끝까지, 머리는 안전영역 안
def place(rgba, cx, head_top):
    al = np.asarray(rgba)[:, :, 3]
    ys = np.where(al.max(1) > 128)[0]
    y_top, y_bot = ys[0], ys[-1]
    body = rgba.crop((0, 0, rgba.width, y_bot + 1))
    s = (H + 330 - head_top) / (y_bot - y_top)               # 무릎 아래는 배너 밖으로 잘림(얼굴 크게)
    r = body.resize((int(body.width * s), int(body.height * s)), Image.LANCZOS)
    xs = np.where(np.asarray(r)[:, :, 3].max(0) > 128)[0]
    mid = (xs[0] + xs[-1]) // 2
    top = head_top - int(y_top * s)
    sh = Image.new("RGBA", r.size, (0, 0, 0, 0))
    sh.putalpha(r.getchannel("A").point(lambda v: v * 0.25).filter(ImageFilter.GaussianBlur(14)))
    canvas.paste(sh, (cx - mid + 16, top + 10), sh)
    canvas.paste(r, (cx - mid, top), r)


place(Image.open(CUT + "worker_05.png"), 690, head_top=545)
place(Image.open(CUT + "worker_06.png"), 1870, head_top=575)

# 3) 글자 (있을 때만). 주아체는 띄어쓰기가 너무 넓어서 단어별로 찍고 간격을 0.28em 으로 줄인다
def spaced(draw, cx, cy, text, font, gap_em=0.28, **kw):
    words = text.split(" ")
    sw = kw.get("stroke_width", 0)
    ws = [draw.textbbox((0, 0), w, font=font, stroke_width=sw)[2] for w in words]
    gap = font.size * gap_em
    total = sum(ws) + gap * (len(words) - 1)
    x = cx - total / 2
    for w, wd in zip(words, ws):
        draw.text((x, cy), w, font=font, anchor="lm", **kw)
        x += wd + gap
    return x - (cx - total / 2) - gap

if TITLE:
    d = ImageDraw.Draw(canvas)
    size = 140
    while True:
        ft = ImageFont.truetype(FONT, size)
        tw = spaced(ImageDraw.Draw(Image.new("RGB", (10, 10))), 0, 0, TITLE, ft, stroke_width=10)
        if tw <= 720 or size <= 70:
            break
        size -= 4
    fs = ImageFont.truetype(FONT, 38)
    cx, ty = W // 2 + 40, 680
    brown = (74, 44, 18)
    shl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(shl)
    spaced(ds, cx + 7, ty + 9, TITLE, ft, fill=(60, 30, 10, 110), stroke_width=10, stroke_fill=(60, 30, 10, 110))
    shl = shl.filter(ImageFilter.GaussianBlur(6)); canvas.paste(shl, (0, 0), shl)
    spaced(d, cx, ty, TITLE, ft, fill="white", stroke_width=10, stroke_fill=brown)
    if SUB:
        spaced(d, cx, ty + 108, SUB, fs, gap_em=0.3, fill=brown)

name = "banner_2560x1440" if TITLE else "banner_noname_2560x1440"
canvas.save(name + ".png")
canvas.convert("RGB").save(name + ".jpg", quality=92)

# 4) 기기별 미리보기
g = canvas.copy(); gd = ImageDraw.Draw(g)
gd.rectangle((0, SY0, W - 1, SY1), outline=(0, 160, 255), width=6)        # 데스크톱
gd.rectangle((SX0, SY0, SX1, SY1), outline=(255, 0, 80), width=6)         # 모든 기기
g.resize((1280, 720), Image.LANCZOS).save(name + "_guides.jpg", quality=90)
canvas.crop((0, SY0, W, SY1)).convert("RGB").save(name + "_desktop.jpg", quality=90)
canvas.crop((SX0, SY0, SX1, SY1)).convert("RGB").save(name + "_mobile.jpg", quality=90)
print("saved", name)
