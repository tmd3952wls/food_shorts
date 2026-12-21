"""47개 영상 클립 사전 검수: 파일 존재·MD5 고유성·효과음 피크 dB·저울/계산기/계량기 후반 프레임 시각 시트."""
import hashlib
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\yangzhiganlu")
VID = ROOT / "vid"
CHK = ROOT / "_chk" / "vid_pre"
CHK.mkdir(parents=True, exist_ok=True)

hashes = {}
loud = []
for sid in range(1, 48):
    p = VID / f"scene-{sid:02d}.mp4"
    assert p.exists() and p.stat().st_size > 100000, f"Missing/small clip: {p}"
    h = hashlib.md5(p.read_bytes()).hexdigest()
    assert h not in hashes, f"Duplicate binary detected: scene-{sid:02d} == scene-{hashes[h]:02d}"
    hashes[h] = sid

    r = subprocess.run(
        ["ffmpeg", "-i", str(p), "-af", "volumedetect", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    ).stderr
    m_max = re.search(r"max_volume:\s+(-?[\d.]+) dB", r)
    m_mean = re.search(r"mean_volume:\s+(-?[\d.]+) dB", r)
    mx = float(m_max.group(1)) if m_max else -99.0
    mn = float(m_mean.group(1)) if m_mean else -99.0
    if mx > -4.0 or mn > -15.0:
        loud.append((sid, mn, mx))

print(f"OK: All 47 clips verified unique by MD5! Loud clips (mean>-15 or max>-4): {loud}")

# Check end frames (t=1.5s and t=2.6s) of scale/calculator/receipt/meter clips for any hallucinated numbers
watch_ids = [2, 5, 6, 7, 8, 19, 22, 27, 34, 35, 45, 47]
W, H = 220, 390
sh = Image.new("RGB", (W * 6, H * 4), (20, 20, 20))
d = ImageDraw.Draw(sh)
k = 0
for sid in watch_ids:
    p = VID / f"scene-{sid:02d}.mp4"
    for t in (1.4, 2.5):
        fp = CHK / f"sc{sid:02d}_{t:.1f}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(p), "-frames:v", "1", str(fp)], check=True)
        im = Image.open(fp).convert("RGB").resize((W, H))
        x, y = (k % 6) * W, (k // 6) * H
        sh.paste(im, (x, y))
        d.rectangle([x, y, x + 98, y + 26], fill=(0, 0, 0))
        d.text((x + 5, y + 5), f"sc-{sid:02d}@{t:.1f}s", fill=(255, 225, 77))
        k += 1
out_sh = ROOT / "_chk" / "vid_watch_sheet.jpg"
sh.save(out_sh, quality=88)
print("Saved watch sheet:", out_sh)
