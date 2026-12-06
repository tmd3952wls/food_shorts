"""병맛 공장 쇼츠 오버레이 PNG (1080x1920, 투명).

- 제목: 상단 2줄 (흰색 / 연두), 검은 테두리
- 자막: 하단 중앙, 검은 둥근 박스 + 흰 굵은 글씨 (참고 영상 방식)
- STEP 라벨: 제목 아래 왼쪽, 작은 노란 태그
"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
NOTO = "C:/Windows/Fonts/NotoSansKR-VF.ttf"


def font(size, weight=900):
    f = ImageFont.truetype(NOTO, size)
    f.set_variation_by_axes([weight])
    return f


def _shadow(img, draw_fn):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sh), (0, 0, 0, 150), 6)
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))


def title_layer(line1, line2):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # 위쪽 살짝 어둡게
    grad = Image.new("L", (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(255 * max(0.0, 1 - y / 520) * 0.55))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    dark.putalpha(grad.resize((W, H)))
    img.alpha_composite(dark)
    f = font(112)
    for text, y, col in ((line1, 175, (255, 255, 255)), (line2, 310, (190, 255, 60))):
        def fn(d, fill, off, text=text, y=y):
            d.text((W // 2 + off, y + off), text, font=f, fill=fill, anchor="mm",
                   stroke_width=12, stroke_fill=fill)
        _shadow(img, fn)
        ImageDraw.Draw(img).text((W // 2, y), text, font=f, fill=col, anchor="mm",
                                 stroke_width=12, stroke_fill=(15, 15, 15))
    return img


def sub_layer(text, y=1420):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = font(70, 800)
    d = ImageDraw.Draw(img)
    l, t, r, b = d.textbbox((W // 2, y), text, font=f, anchor="mm")
    pad_x, pad_y = 30, 18
    d.rounded_rectangle((l - pad_x, t - pad_y, r + pad_x, b + pad_y), radius=14, fill=(0, 0, 0, 225))
    d.text((W // 2, y), text, font=f, fill=(255, 255, 255), anchor="mm")
    return img


def step_layer(num, name, x=60, y=430):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn, fs = font(36, 900), font(48, 900)
    tw1 = d.textlength(num, font=fn)
    tw2 = d.textlength(name, font=fs)
    h = 74
    # 노란 번호칸 + 흰 이름칸
    d.rounded_rectangle((x, y, x + tw1 + 36, y + h), radius=12, fill=(255, 214, 0, 245))
    d.text((x + 18, y + h / 2), num, font=fn, fill=(20, 20, 20), anchor="lm")
    x2 = x + tw1 + 46
    d.rounded_rectangle((x2, y, x2 + tw2 + 40, y + h), radius=12, fill=(255, 255, 255, 240))
    d.text((x2 + 20, y + h / 2), name, font=fs, fill=(20, 20, 20), anchor="lm")
    return img


if __name__ == "__main__":
    import sys
    base = Image.open(sys.argv[1]).convert("RGB").resize((W, H)).convert("RGBA")
    for lay in (title_layer("투게더", "만드는 법"), step_layer("STEP 01", "배합"),
                sub_layer("우유에 설탕이랑 바닐라를 넣고")):
        base.alpha_composite(lay)
    base.convert("RGB").save(sys.argv[2], quality=92)
