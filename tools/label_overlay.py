"""9:16 시안 이미지에 쇼츠용 한글 라벨을 얹는다 (참고 영상: 공정명 + 분홍 설명 라벨).

python tools/label_overlay.py <입력.jpg> <출력.png> --step 충전 --desc "투게더 용기에 아이스크림 믹스를 충전" --title "투게더 공장 대공개"
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
JUA = ROOT / "assets" / "fonts" / "Jua-Regular.ttf"
W, H = 1080, 1920


def font(size):
    return ImageFont.truetype(str(JUA), size)


SPACE = 0.26  # 주아체 기본 띄어쓰기가 너무 넓어서 글자 크기의 26%로 직접 띄움


def text_width(text, f):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    words = text.split(" ")
    return sum(d.textlength(w, font=f) for w in words) + f.size * SPACE * (len(words) - 1)


def draw_words(draw, xy, text, f, **kw):
    """좁은 띄어쓰기로 왼쪽 기준(ls) 그리기."""
    x, y = xy
    for w in text.split(" "):
        draw.text((x, y), w, font=f, anchor="ls", **kw)
        x += draw.textlength(w, font=f) + f.size * SPACE


def shadow_text(img, xy, text, f, fill, stroke=8, anchor="la"):
    """anchor: 'la'(왼쪽 위) 또는 'mm'(가운데)."""
    x, y = xy
    if anchor == "mm":
        x -= text_width(text, f) / 2
        y += f.size * 0.35          # 세로 가운데 → 기준선
    else:
        y += f.size * 0.85          # 위쪽 → 기준선
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_words(ImageDraw.Draw(sh), (x + 4, y + 6), text, f, fill=(0, 0, 0, 170),
               stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    draw_words(ImageDraw.Draw(img), (x, y), text, f, fill=fill, stroke_width=stroke,
               stroke_fill=(40, 25, 15))


def fit_cover(im):
    """어떤 비율이 와도 1080x1920으로 꽉 채워 자른다."""
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def shade_layer():
    """위·아래 살짝 어둡게 (글자 가독성)."""
    grad = Image.new("L", (1, H))
    for y in range(H):
        t = max(0.0, 1 - y / 420) * 0.55 + max(0.0, (y - 1380) / 540) * 0.6
        grad.putpixel((0, y), int(255 * min(t, 0.7)))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    dark.putalpha(grad.resize((W, H)))
    return dark


def title_layer(title):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow_text(img, (W // 2, 210), title, font(104), (255, 230, 120), stroke=9, anchor="mm")
    return img


def step_layer(num, step, desc):
    """하단: STEP 번호 + 공정명 + 분홍 설명 라벨 (투명 배경)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = 70, 1530
    shadow_text(img, (x0, y0 - 70), num, font(44), (255, 255, 255), stroke=5)
    shadow_text(img, (x0, y0), step, font(128), (255, 255, 255), stroke=9)
    f = font(46)
    tw = text_width(desc, f)
    box = (x0, y0 + 165, x0 + tw + 52, y0 + 235)
    ImageDraw.Draw(img).rounded_rectangle(box, radius=18, fill=(255, 205, 225, 240))
    draw_words(ImageDraw.Draw(img), (x0 + 26, (box[1] + box[3]) / 2 + f.size * 0.35),
               desc, f, fill=(70, 35, 50))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--step", default="충전")
    ap.add_argument("--desc", default="투게더 용기에 아이스크림 믹스를 충전")
    ap.add_argument("--title", default="투게더 공장 대공개")
    ap.add_argument("--num", default="STEP 02")
    a = ap.parse_args()

    img = fit_cover(Image.open(a.src).convert("RGB")).convert("RGBA")
    for layer in (shade_layer(), title_layer(a.title), step_layer(a.num, a.step, a.desc)):
        img.alpha_composite(layer)
    img.convert("RGB").save(a.dst, quality=95)


if __name__ == "__main__":
    main()
