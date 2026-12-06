"""자막 띠만 잘라 바뀔 때마다 모아 세로로 쌓기: python subs_strip.py video.mp4 out.png [y0 y1]"""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
vid, out = sys.argv[1], sys.argv[2]
y0, y1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (860, 945)
tmp = Path(tempfile.mkdtemp())
FPS = 5
subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", f"fps={FPS},crop=720:{y1-y0}:0:{y0}", str(tmp / "%05d.png")], check=True)
files = sorted(tmp.glob("*.png"))
keep, prev = [], None
for i, f in enumerate(files):
    g = Image.open(f).convert("L")
    a = np.asarray(g); lo = np.asarray(g.filter(ImageFilter.MinFilter(9)))
    m = ((a > 200) & (lo < 40)).astype(np.float32)  # 검은 박스 안 흰 글자만
    if m.mean() < 0.004:
        continue
    if prev is None or np.abs(m - prev).mean() > 0.03:
        keep.append((i / FPS, f))
        prev = m
H = y1 - y0
sheet = Image.new("RGB", (820, H * len(keep)), (0, 0, 0))
d = ImageDraw.Draw(sheet)
for k, (t, f) in enumerate(keep):
    sheet.paste(Image.open(f), (100, k * H))
    d.text((5, k * H + H // 2 - 6), f"{t:5.1f}s", fill=(255, 255, 0))
# 너무 길면 두 장으로
half = (len(keep) + 1) // 2
for j, (a, b) in enumerate([(0, half), (half, len(keep))]):
    sheet.crop((0, a * H, 820, b * H)).save(out.replace(".png", f"_{j+1}.png"))
print(len(keep), "lines")
