"""무익한연구소 유튜브 배너 2560x1440 합성. 모든 기기 안전영역 = 가운데 1546x423."""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
UP = "C:/Users/tmd39/flow-mcp-out/CH_parts_up/"
FONT = "C:/Users/tmd39/Desktop/factory_shorts/assets/fonts/Jua-Regular.ttf"
W, H = 2560, 1440
SX0, SY0, SX1, SY1 = 507, 508, 2053, 931
TITLE, SUB = "무익한연구소", "아무도 안 궁금한 제조 과정을 알려드림"

def bg_color(im):
    a = np.asarray(im).astype(float)
    c = np.concatenate([a[:40, :40].reshape(-1, 3), a[:40, -40:].reshape(-1, 3)])
    return np.median(c, 0)

def cutout(path):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im)
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(float)
    ref = cv2.cvtColor(np.uint8([[bg_color(im)]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)
    d = np.sqrt(((lab - ref) ** 2).sum(-1))
    m = np.clip((d - 14) / 14, 0, 1)
    m = (m * 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab_, st, _ = cv2.connectedComponentsWithStats((m > 128).astype(np.uint8))
    keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])           # 가장 큰 덩어리(캐릭터)만
    big = (lab_ == keep).astype(np.uint8) * 255
    big = cv2.dilate(big, np.ones((9, 9), np.uint8))
    m = np.minimum(m, big)
    m = cv2.GaussianBlur(m, (5, 5), 0)
    rgba = im.copy(); rgba.putalpha(Image.fromarray(m))
    return rgba

# 1) 배경: 과자 무늬(가로로 돌려 채움) + 글자 자리 비우기
pat = Image.open(UP + "clip-03.jpeg").convert("RGB").rotate(90, expand=True)
s = max(W / pat.width, H / pat.height)
pat = pat.resize((int(pat.width * s) + 1, int(pat.height * s) + 1), Image.LANCZOS)
pat = pat.crop(((pat.width - W) // 2, (pat.height - H) // 2, (pat.width - W) // 2 + W, (pat.height - H) // 2 + H))
base_col = tuple(int(v) for v in bg_color(pat))
plain = Image.new("RGB", (W, H), base_col)
# 글자·캐릭터 자리에 걸친 과자는 반투명 없이 통째로 지운다
a = np.asarray(pat); lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(float)
ref = cv2.cvtColor(np.uint8([[base_col]]), cv2.COLOR_RGB2LAB)[0, 0].astype(float)
obj = (np.sqrt(((lab - ref) ** 2).sum(-1)) > 22).astype(np.uint8)
obj = cv2.morphologyEx(obj, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
obj = cv2.dilate(obj, np.ones((15, 15), np.uint8))           # 그림자까지 포함
n, lb, st, _ = cv2.connectedComponentsWithStats(obj)
kill = np.zeros_like(obj)
ZX0, ZY0, ZX1, ZY1 = SX0 - 60, SY0 - 60, SX1 + 60, SY1 + 60
for i in range(1, n):
    x, y, w, h = st[i, :4]
    if x < ZX1 and x + w > ZX0 and y < ZY1 and y + h > ZY0:
        kill[cv2.dilate((lb == i).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0] = 255
small = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
ksm = cv2.resize(kill, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST)
fill = cv2.inpaint(small, ksm, 25, cv2.INPAINT_TELEA)
fill = cv2.GaussianBlur(cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 6)
# 빈 자리에 원래 배경의 결(노이즈)을 살짝 되살린다
noise = a.astype(float) - cv2.GaussianBlur(a, (0, 0), 3).astype(float)
fill = np.clip(fill.astype(float) + np.where(kill[..., None] > 0, 0, 0), 0, 255).astype(np.uint8)
km = Image.fromarray(kill).filter(ImageFilter.GaussianBlur(6))
canvas = Image.composite(Image.fromarray(fill), pat, km)

# 2) 캐릭터: 아래쪽은 배너 맨 아래까지 이어지게, 머리는 안전영역 안
def place(rgba, top_frac, cx, head_top=548):
    a = np.asarray(rgba)[:, :, 3]
    ys = np.where(a.max(1) > 128)[0]
    y_top = ys[0]                                             # 머리(모자) 꼭대기
    s = (H - head_top) / (rgba.height - y_top)
    r = rgba.resize((int(rgba.width * s), int(rgba.height * s)), Image.LANCZOS)
    xs = np.where(np.asarray(r)[:, :, 3].max(0) > 128)[0]
    mid = (xs[0] + xs[-1]) // 2
    sh = Image.new("RGBA", r.size, (0, 0, 0, 0))
    sh.putalpha(r.getchannel("A").point(lambda v: v * 0.25).filter(ImageFilter.GaussianBlur(14)))
    canvas.paste(sh, (cx - mid + 14, H - r.height + 10), sh)
    canvas.paste(r, (cx - mid, H - r.height), r)

place(cutout("worker_fixed.jpg"), 0, 745, head_top=650)       # 왼쪽 직원(돋보기, 오른쪽을 봄)
place(cutout(UP + "clip-02.jpeg"), 0, 1870, head_top=640)      # 오른쪽 갈매기 직원(왼쪽을 봄)

# 3) 글자 (안전영역 가운데)
d = ImageDraw.Draw(canvas)
ft = ImageFont.truetype(FONT, 120); fs = ImageFont.truetype(FONT, 34)
cx, ty = (SX0 + SX1) // 2 + 10, 676
brown = (74, 44, 18)
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
ds.text((cx + 7, ty + 9), TITLE, font=ft, anchor="mm", fill=(60, 30, 10, 110), stroke_width=10, stroke_fill=(60, 30, 10, 110))
sh = sh.filter(ImageFilter.GaussianBlur(6)); canvas.paste(sh, (0, 0), sh)
d.text((cx, ty), TITLE, font=ft, anchor="mm", fill="white", stroke_width=10, stroke_fill=brown)
d.text((cx, ty + 96), SUB, font=fs, anchor="mm", fill=brown)
canvas.save("banner_2560x1440.png")
for t, f in (("title", ft), ("sub", fs)):
    b = d.textbbox((cx, ty if t == "title" else ty + 96), TITLE if t == "title" else SUB, font=f, anchor="mm", stroke_width=10 if t == "title" else 0)
    print(t, b, "inside safe:", b[0] >= SX0 and b[2] <= SX1 and b[1] >= SY0 and b[3] <= SY1)

# 4) 기기별 미리보기
g = canvas.copy(); gd = ImageDraw.Draw(g)
gd.rectangle((0, SY0, W - 1, SY1), outline=(0, 160, 255), width=6)        # 데스크톱
gd.rectangle((SX0, SY0, SX1, SY1), outline=(255, 0, 80), width=6)         # 모든 기기(모바일)
g.resize((1280, 720), Image.LANCZOS).save("preview_guides.jpg", quality=90)
canvas.crop((0, SY0, W, SY1)).save("preview_desktop.jpg", quality=90)
canvas.crop((SX0, SY0, SX1, SY1)).save("preview_mobile.jpg", quality=90)
