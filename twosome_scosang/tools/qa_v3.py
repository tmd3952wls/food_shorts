import subprocess, re, json
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\twosome_scosang")
vid = ROOT / "full" / "스초생원가_본편_v3.mp4"
plan = json.loads((ROOT / "full" / "cut_plan.json").read_text(encoding="utf-8"))
dups = sum(1 for i in range(1, len(plan)) if plan[i]["scene"] == plan[i - 1]["scene"])
uniq = len(set(c["scene"] for c in plan))
min_spd = min(c["speed"] for c in plan)
print(f"=== v3 QA: {len(plan)} cuts, {uniq} unique scenes, consecutive dupes={dups}, minSpeed={min_spd:.2f}x ===")

info = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-show_entries", "stream=width,height,nb_frames,r_frame_rate",
     "-show_entries", "format=duration,size", "-of", "default=noprint_wrappers=1", str(vid)],
    capture_output=True, text=True, check=True
).stdout
print(info.strip())

r_v = subprocess.run(["ffmpeg", "-i", str(vid), "-vf", "blackdetect=d=0.1:pix_th=0.10,freezedetect=n=0.003:d=0.5", "-an", "-f", "null", "-"],
                     capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
r_a = subprocess.run(["ffmpeg", "-i", str(vid), "-af", "silencedetect=n=-45dB:d=0.6,ebur128", "-vn", "-f", "null", "-"],
                     capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r_a)
print("black:", len(re.findall(r"black_start:", r_v)), "| freeze:", len(re.findall(r"freeze_start:", r_v)),
      "| silence:", len(re.findall(r"silence_start:", r_a)), "| LUFS:", lufs[-1] if lufs else "N/A")

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(vid), "-vf", "scale=120:214", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                     capture_output=True, check=True).stdout
frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 214, 120).astype(np.float32)
diffs = np.mean(np.abs(frames[1:] - frames[:-1]), axis=(1, 2))
laggy = []
for sec in range(0, len(diffs) // 30):
    seg = diffs[sec * 30:(sec + 1) * 30]
    eff = int(np.sum(seg >= 0.9))
    avg_d = round(float(np.mean(seg)), 2)
    max_r, cur = 0, 0
    for df in seg:
        if df < 0.9:
            cur += 1; max_r = max(max_r, cur)
        else:
            cur = 0
    if eff <= 14 or max_r >= 5 or avg_d < 2.5:
        laggy.append((sec, eff, max_r, avg_d))
print(f"Laggy seconds: {len(laggy)} / {len(diffs)//30}", laggy)

chk = ROOT / "_chk" / "v3_qa"
chk.mkdir(parents=True, exist_ok=True)
ts = [4.5, 6.5, 9.2, 13.0, 17.5, 19.6, 20.5, 21.6, 24.0, 26.3, 28.6, 32.0, 34.9, 39.6, 43.1, 46.5, 49.6, 61.5, 64.5, 68.8]
W, H = 270, 480
sheet = Image.new("RGB", (W * 5, H * 4), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, t in enumerate(ts):
    fp = chk / f"f_{i:02d}.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(vid), "-frames:v", "1", str(fp)], check=True)
    im = Image.open(fp).convert("RGB").resize((W, H))
    x, y = (i % 5) * W, (i // 5) * H
    sheet.paste(im, (x, y))
    d.rectangle([x, y, x + 88, y + 28], fill=(0, 0, 0))
    d.text((x + 6, y + 5), f"{t:.2f}s", fill=(255, 225, 77))
sheet.save(ROOT / "_chk" / "v3_qa_sheet.jpg", quality=88)
print("saved v3_qa_sheet.jpg")
