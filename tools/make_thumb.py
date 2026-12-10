"""썸네일 합성: 그림 + 제목 글자 → 1080x1920 jpg.
사용: python tools/make_thumb.py <spec.json>
spec = [{"img": 그림경로, "out": 출력경로, "focus_y": 0~1(세로 자를 때 중심),
         "lines": [["글자", 크기px, "#색"], ...], "top": 제목 시작 y,
         "tag": ["글자", 크기, "#글자색", "#바탕색", x, y, 기울기도] (선택)}]
"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets/fonts/BlackHanSans-Regular.ttf")
W, H = 1080, 1920


def fit(img, focus_y=0.5):
    s = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = (img.width - W) // 2
    y = int(min(max(focus_y * img.height - H / 2, 0), img.height - H))
    return img.crop((x, y, x + W, y + H))


def text_line(d, cx, y, txt, size, color, stroke=None):
    f = ImageFont.truetype(FONT, size)
    sw = stroke if stroke is not None else max(8, size // 9)
    w = d.textlength(txt, font=f)
    while w > W - 60 * W // 1080:  # 화면 넘치면 줄임
        size -= 4
        f = ImageFont.truetype(FONT, size)
        sw = max(8, size // 9)
        w = d.textlength(txt, font=f)
    d.text((cx - w / 2, y), txt, font=f, fill=color, stroke_width=sw, stroke_fill="#000000")
    return y + int(size * 1.08)


def make(t):
    global W, H
    k = t.get("scale", 1)  # 2 → 2160x3840 (4K 영상용)
    W, H = 1080 * k, 1920 * k
    if k != 1:
        t = dict(t, top=t.get("top", 120) * k, shade=t.get("shade", 700) * k,
                 lines=[[a, b * k, c] for a, b, c in t["lines"]])
        if t.get("box"):
            t["box"] = [t["box"][0] * k, t["box"][1] * k, t["box"][2]]
    img = Image.open(t["img"]).convert("RGB")
    img = fit(img, t.get("focus_y", 0.5))
    img = ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(1.15)).enhance(1.06)
    # 글자 뒤 위쪽 어둡게 (가독성)
    grad = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(grad)
    top_h = max(t.get("shade", 700), 1)
    for yy in range(top_h):
        gd.line([(0, yy), (W, yy)], fill=int(170 * (1 - yy / top_h) ** 1.4))
    img = Image.composite(Image.new("RGB", (W, H), "black"), img, grad)

    # 글자 그림자 레이어
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    y = t.get("top", 120)
    for txt, size, color in t["lines"]:
        f = ImageFont.truetype(FONT, size)
        w = sd.textlength(txt, font=f)
        sd.text((W / 2 - w / 2 + 10, y + 12), txt, font=f, fill=(0, 0, 0, 200),
                stroke_width=max(8, size // 9), stroke_fill=(0, 0, 0, 200))
        y += int(size * 1.08)
    img = Image.alpha_composite(img.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(10)))

    d = ImageDraw.Draw(img)
    y = t.get("top", 120)
    if t.get("box"):  # 제목 뒤 검정 상자: [좌우여백, 위아래여백, 투명도0~255]
        mx, my, a = t["box"]
        bh = sum(int(sz * 1.08) for _, sz, _ in t["lines"])
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).rounded_rectangle([mx, (y - my) if mx else 0, W - mx, y + bh + my - 10], radius=(28 * W // 1080) if mx else 0, fill=(0, 0, 0, a))
        img.alpha_composite(ov)
        d = ImageDraw.Draw(img)
    for txt, size, color in t["lines"]:
        y = text_line(d, W / 2, y, txt, size, color)

    if t.get("tag"):
        txt, size, fg, bg, x, ty, rot = t["tag"]
        f = ImageFont.truetype(FONT, size)
        tw = d.textlength(txt, font=f)
        pad = size // 3
        tag = Image.new("RGBA", (int(tw + pad * 2 + 12), int(size * 1.35 + 12)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tag)
        td.rounded_rectangle([6, 6, tag.width - 6, tag.height - 6], radius=size // 4, fill=bg,
                             outline="black", width=6)
        td.text((pad + 6, size * 0.12 + 6), txt, font=f, fill=fg)
        tag = tag.rotate(rot, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(tag, (int(x - tag.width / 2), int(ty)))

    img.convert("RGB").save(t["out"], quality=95)
    print("OK", t["out"])


if __name__ == "__main__":
    for t in json.load(open(sys.argv[1], encoding="utf-8")):
        make(t)
