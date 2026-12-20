"""38개 컷 속도 + 24개 원본 클립 모션/중복프레임 + 최종본 초당 유효FPS 전수 정밀 진단."""
import json, subprocess
import numpy as np
from pathlib import Path

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\twosome_scosang")
plan = json.loads((ROOT / "full" / "cut_plan.json").read_text(encoding="utf-8"))

def dur_fps(p):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=r_frame_rate,nb_frames",
         "-show_entries", "format=duration", "-of", "json", str(p)],
        capture_output=True, text=True, check=True
    ).stdout
    d = json.loads(out)
    return float(d["format"]["duration"]), d["streams"][0]["r_frame_rate"], int(d["streams"][0].get("nb_frames", 0))

print("=== 1) 38 CUTS SPEED & OFFSET AUDIT ===")
durs = {}
slow_cuts = []
for c in plan:
    sid = c["scene"]
    f = ROOT / "vid" / f"scene-{sid:02d}.mp4"
    if sid not in durs:
        durs[sid] = dur_fps(f)
    sd, fps, nf = durs[sid]
    avail = sd - c["ss"]
    speed_f = c["dur"] / avail if avail < c["dur"] else 1.0
    flag = ""
    if speed_f > 1.02:
        flag = f" <--- SLOWED x{speed_f:.2f} ({1/speed_f:.2f}x speed!)"
        slow_cuts.append((c["cut"], sid, c["start"], c["end"], c["dur"], c["ss"], round(sd, 2), round(speed_f, 2), c["note"]))
    print(f"#{c['cut']:02d} sc-{sid:02d} {c['start']:5.2f}-{c['end']:5.2f} ({c['dur']:4.2f}s) ss={c['ss']:3.1f} src={sd:4.2f}s avail={avail:4.2f}s{flag} | {c['note']}")

print(f"\nSlowed cuts count: {len(slow_cuts)}")

print("\n=== 2) 24 RAW CLIPS UNIQUE-FRAME / MOTION AUDIT ===")
for sid in range(1, 25):
    f = ROOT / "vid" / f"scene-{sid:02d}.mp4"
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(f), "-vf", "scale=160:284", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True
    ).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 284, 160).astype(np.float32)
    diffs = np.mean(np.abs(frames[1:] - frames[:-1]), axis=(1, 2))
    dup_pct = float(np.mean(diffs < 0.8) * 100)
    max_run, cur = 0, 0
    for df in diffs:
        if df < 0.8:
            cur += 1
            if cur > max_run:
                max_run = cur
        else:
            cur = 0
    n = len(diffs)
    b = [round(float(np.mean(diffs[int(i * n / 3):int((i + 1) * n / 3)])), 2) for i in range(3)]
    raw_fps = len(frames) / durs[sid][0]
    eff_fps = round((1.0 - dup_pct / 100.0) * raw_fps, 1)
    flag = " <--- STUTTER/SLOW!" if (eff_fps < 13 or max_run >= 4 or min(b) < 2.2) else ""
    print(f"sc-{sid:02d} ({durs[sid][0]:.2f}s {durs[sid][1]}): effFPS={eff_fps:4.1f} dup={dup_pct:4.1f}% maxFreeze={max_run:2d}f buckets(1s)={b}{flag}")

print("\n=== 3) FINAL VIDEO 1-SECOND EFFECTIVE FPS AUDIT ===")
final_v = ROOT / "full" / "스초생원가_본편_v1.mp4"
raw = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(final_v), "-vf", "scale=120:214", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
    capture_output=True, check=True
).stdout
frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 214, 120).astype(np.float32)
diffs = np.mean(np.abs(frames[1:] - frames[:-1]), axis=(1, 2))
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
        print(f"  t={sec:2d}-{sec+1:2d}s: effFPS={eff:2d}/30 | maxDupRun={max_r:2d}f | avgDiff={avg_d:4.2f} <--- LAGGY!")
