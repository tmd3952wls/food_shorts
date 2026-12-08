"""타이포 자막 스타일 프레임 비교 시트.

python tools/typo_board.py <joined.mkv> <still_dir> <out.jpg> --frames 32,446,776,1148 --styles A,B
python tools/typo_board.py <joined.mkv> <still_dir> <out.jpg> --style A --rows "734=캡션;770=캡션|..." --row-labels "윗줄|아랫줄"
  (--rows: 줄은 '|', 칸은 ';', 칸마다 '프레임=캡션')
- joined.mkv(자막 없는 컷 영상)의 그 프레임 위에 typo_<스타일>_<프레임>.png 를 얹어 4장씩 한 줄로 붙임
"""
import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
LABEL = {"A": "1안  Clean Editorial — 하단 그라데이션 + 명조 강조 박스",
         "B": "2안  Bold Magazine Card — 매트 카드 + Black 솔리드 박스"}
CAP = ["도입부 (y 강조)", "일반 설명", "y 강조 (발견·해결)", "r 강조 + 투게더 통"]


def frame(video, f, dst):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf", f"select=eq(n\\,{f})",
                    "-frames:v", "1", str(dst)], check=True)
    return Image.open(dst).convert("RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("still_dir"); ap.add_argument("out")
    ap.add_argument("--frames"); ap.add_argument("--styles", default="A,B")
    ap.add_argument("--style", default="A"); ap.add_argument("--rows"); ap.add_argument("--row-labels")
    a = ap.parse_args()
    if a.rows:
        return board_rows(a)
    sd = Path(a.still_dir)
    frames = [int(x) for x in a.frames.split(",")]
    styles = a.styles.split(",")
    tw, th = 540, 960
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Jua-Regular.ttf"), 34)
    small = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Jua-Regular.ttf"), 26)
    head = 70
    board = Image.new("RGB", (tw * len(frames), (th + head) * len(styles)), (24, 24, 28))
    d = ImageDraw.Draw(board)
    bases = {f: frame(a.video, f, sd / f"_base_{f:05d}.png") for f in frames}
    for r, s in enumerate(styles):
        y0 = r * (th + head)
        d.text((18, y0 + 16), LABEL.get(s, s), font=font, fill=(255, 255, 255))
        for c, f in enumerate(frames):
            im = bases[f].copy()
            im.alpha_composite(Image.open(sd / f"typo_{s}_{f:05d}.png").convert("RGBA"))
            im.convert("RGB").save(sd / f"full_{s}_{f:05d}.jpg", quality=92)   # 원본 크기 확인용
            board.paste(im.convert("RGB").resize((tw, th), Image.LANCZOS), (c * tw, y0 + head))
            d.text((c * tw + 14, y0 + head + 10), f"{CAP[c] if c < len(CAP) else ''}  {f / 30:.2f}s",
                   font=small, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    board.save(a.out, quality=90)
    print("시트:", a.out)


def board_rows(a):
    sd = Path(a.still_dir)
    rows = [[(int(c.split("=", 1)[0]), c.split("=", 1)[1]) for c in r.split(";")] for r in a.rows.split("|")]
    labels = a.row_labels.split("|") if a.row_labels else [""] * len(rows)
    tw, th, head = 540, 960, 70
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Jua-Regular.ttf"), 34)
    small = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Jua-Regular.ttf"), 26)
    ncol = max(len(r) for r in rows)
    board = Image.new("RGB", (tw * ncol, (th + head) * len(rows)), (24, 24, 28))
    d = ImageDraw.Draw(board)
    for r, row in enumerate(rows):
        y0 = r * (th + head)
        d.text((18, y0 + 16), labels[r], font=font, fill=(255, 255, 255))
        for c, (f, cap) in enumerate(row):
            im = frame(a.video, f, sd / f"_base_{f:05d}.png")
            im.alpha_composite(Image.open(sd / f"typo_{a.style}_{f:05d}.png").convert("RGBA"))
            im.convert("RGB").save(sd / f"full_{a.style}_{f:05d}.jpg", quality=92)
            board.paste(im.convert("RGB").resize((tw, th), Image.LANCZOS), (c * tw, y0 + head))
            d.text((c * tw + 14, y0 + head + 10), f"{cap}  {f / 30:.2f}s", font=small, fill=(255, 255, 255),
                   stroke_width=3, stroke_fill=(0, 0, 0))
    board.save(a.out, quality=90)
    print("시트:", a.out)


if __name__ == "__main__":
    main()
