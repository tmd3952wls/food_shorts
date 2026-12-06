"""스토리보드 시트(컷 수 자동): python sheet.py <src_dir> <out.jpg> <제목>"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
f = ImageFont.truetype(str(ROOT / "assets/fonts/Jua-Regular.ttf"), 40)
ft = ImageFont.truetype(str(ROOT / "assets/fonts/Jua-Regular.ttf"), 60)
src, out, title = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
files = sorted(src.glob("scene-*.jpeg"))
n = int(files[-1].stem.split("-")[1]) if files else 10
cw, ch, cols = 384, 688, 5
rows = (n + cols - 1) // cols
sheet = Image.new("RGB", (cols * (cw + 10) + 10, 100 + rows * (ch + 60)), (25, 25, 25))
d = ImageDraw.Draw(sheet)
d.text((sheet.width // 2, 50), title, font=ft, fill=(255, 230, 120), anchor="mm")
for i in range(n):
    p = src / f"scene-{i+1:02d}.jpeg"
    x, y = 10 + (i % cols) * (cw + 10), 100 + (i // cols) * (ch + 60)
    d.text((x + 8, y + 28), f"#{i+1}", font=f, fill=(255, 255, 255), anchor="lm")
    if p.exists():
        sheet.paste(Image.open(p).convert("RGB").resize((cw, ch)), (x, y + 55))
sheet.save(out, quality=88)
