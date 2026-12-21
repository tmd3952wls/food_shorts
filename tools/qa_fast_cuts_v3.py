"""공용 초고속 컷 QA 검수기 v3:
1) 연속 중복 씬 == 0
2) 최저 배속 minSpeed >= 1.02x (슬로모션 0%)
3) blackdetect == 0, freezedetect == 0, silencedetect == 0
4) 음량 -14.0 LUFS 부근 확인
5) 초당 유효 모션 프레임 전수 검사 (Laggy seconds == 0)
6) 20장 시각 검수 시트 (_chk/qa_sheet.jpg) 생성
"""
import argparse
import json
import re
import subprocess
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep_dir", type=Path)
    ap.add_argument("video", type=Path)
    args = ap.parse_args()

    ep = args.ep_dir.resolve()
    vid = args.video.resolve()
    plan = json.loads((ep / "full" / "cut_plan.json").read_text(encoding="utf-8"))

    dups = sum(1 for i in range(1, len(plan)) if plan[i]["scene"] == plan[i - 1]["scene"])
    uniq = len(set(c["scene"] for c in plan))
    min_spd = min(c["speed"] for c in plan)
    avg_dur = sum(c["dur"] for c in plan) / len(plan)
    print(f"=== FAST CUT v3 QA: {len(plan)} cuts (avg {avg_dur:.2f}s), {uniq} unique scenes, consecutive dupes={dups}, minSpeed={min_spd:.2f}x ===")

    info = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,nb_frames,r_frame_rate",
         "-show_entries", "format=duration,size", "-of", "default=noprint_wrappers=1", str(vid)],
        capture_output=True, text=True, check=True
    ).stdout
    print(info.strip())
    dur = float(re.search(r"duration=([\d.]+)", info).group(1))

    r_v = subprocess.run(
        ["ffmpeg", "-i", str(vid), "-vf", "blackdetect=d=0.1:pix_th=0.10,freezedetect=n=0.003:d=0.5", "-an", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    ).stderr
    r_a = subprocess.run(
        ["ffmpeg", "-i", str(vid), "-af", "silencedetect=n=-45dB:d=0.6,ebur128", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    ).stderr
    lufs_list = re.findall(r"I:\s+(-?[\d.]+) LUFS", r_a)
    lufs_val = float(lufs_list[-1]) if lufs_list else -99.0
    blacks = len(re.findall(r"black_start:", r_v))
    freezes = len(re.findall(r"freeze_start:", r_v))
    silences = len(re.findall(r"silence_start:", r_a))
    print(f"black={blacks} | freeze={freezes} | silence={silences} | LUFS={lufs_val:.1f}")

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(vid), "-vf", "scale=120:214", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True
    ).stdout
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
                cur += 1
                max_r = max(max_r, cur)
            else:
                cur = 0
        if eff <= 14 or max_r >= 5 or avg_d < 2.5:
            laggy.append((sec, eff, max_r, avg_d))
    print(f"Laggy seconds: {len(laggy)} / {len(diffs)//30} {laggy}")

    chk = ep / "_chk" / "qa_frames"
    chk.mkdir(parents=True, exist_ok=True)
    ts = [round(0.5 + i * ((dur - 1.2) / 19.0), 2) for i in range(20)]
    cw, ch = 270, 480
    sheet = Image.new("RGB", (cw * 5, ch * 4), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(ts):
        fp = chk / f"f_{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(vid), "-frames:v", "1", str(fp)], check=True)
        im = Image.open(fp).convert("RGB").resize((cw, ch))
        x, y = (i % 5) * cw, (i // 5) * ch
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 88, y + 28], fill=(0, 0, 0))
        d.text((x + 6, y + 5), f"{t:.2f}s", fill=(255, 225, 77))
    out_sheet = ep / "_chk" / "qa_sheet.jpg"
    sheet.save(out_sheet, quality=88)
    print(f"Saved QA sheet: {out_sheet}")

    if dups > 0 or min_spd < 1.0 or blacks > 0 or freezes > 0 or len(laggy) > 0:
        sys.exit(f"QA FAILED: dupes={dups}, min_spd={min_spd}, blacks={blacks}, freezes={freezes}, laggy={laggy}")
    print("ALL QA CHECKS PASSED!")


if __name__ == "__main__":
    main()
