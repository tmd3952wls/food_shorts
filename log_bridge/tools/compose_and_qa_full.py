"""외나무다리 300대 본편(1080x1920 @ 60fps) 합성 + 자동 무결성 QA + 30컷 최종 시각 검수 시트 생성기."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=Path, default=ROOT_LOG / "renders" / "frames_full_60fps")
    ap.add_argument("--overlay", type=Path, default=ROOT_LOG / "renders" / "overlay_full.mov")
    ap.add_argument("--audio", type=Path, default=ROOT_LOG / "audio" / "master_mix.wav")
    ap.add_argument("--out", type=Path, default=ROOT_LOG / "full" / "외나무다리300대_본편_v1_60fps.mp4")
    args = ap.parse_args()

    out_mp4 = args.out.resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-framerate", "60", "-start_number", "1", "-i", str(args.frames.resolve() / "frame_%04d.jpg"),
        "-i", str(args.overlay.resolve()),
        "-i", str(args.audio.resolve()),
        "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto:shortest=1,format=yuv420p[v]",
        "-map", "[v]", "-map", "2:a",
        "-r", "60",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    print("[COMPOSITE] Encoding 1080x1920 60fps Master MP4...", flush=True)
    subprocess.check_call(cmd)

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out_mp4)
    ], text=True))
    vs = next(s for s in probe["streams"] if s["codec_type"] == "video")
    aus = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    w, h = int(vs["width"]), int(vs["height"])
    num, den = map(int, vs["avg_frame_rate"].split("/"))
    fps = num / max(1, den)
    dur = float(probe["format"]["duration"])
    size_mb = int(probe["format"]["size"]) / (1024 * 1024)

    bd = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(out_mp4),
        "-vf", "blackdetect=d=0.05:pix_th=0.06", "-an", "-f", "null", "-"
    ], capture_output=True, text=True)
    blacks = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", bd.stderr)

    eb = subprocess.run([
        "ffmpeg", "-nostats", "-i", str(out_mp4),
        "-filter_complex", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    m_i = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", eb.stderr)
    m_tp = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", eb.stderr)
    lufs = float(m_i[-1]) if m_i else -99.0
    tp = float(m_tp[-1]) if m_tp else 0.0

    pauses = json.loads((ROOT_LOG / "audio" / "pauses.json").read_text(encoding="utf-8"))
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(out_mp4),
        "-f", "f32le", "-ac", "1", "-ar", "48000", "pipe:1"
    ])
    mono = np.frombuffer(raw, dtype=np.float32)
    sr = 48000
    sil_db = {}
    for k, (p0, p1) in pauses.items():
        seg = mono[int((p0 + 0.02) * sr):int((p1 - 0.02) * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        sil_db[k] = round(20.0 * math.log10(max(rms, 1e-7)), 1)

    # 30컷(약 1.9초 간격) 최종 합성 프레임 시트 2장 생성
    qa_dir = ROOT_LOG / "renders" / "qa_full_30"
    qa_dir.mkdir(parents=True, exist_ok=True)
    times_30 = [round(0.25 + i * ((dur - 0.65) / 29.0), 2) for i in range(30)]
    extracted = []
    for idx, ts in enumerate(times_30, 1):
        fp = qa_dir / f"qf_{idx:02d}.jpg"
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4),
            "-frames:v", "1", "-q:v", "2", str(fp)
        ])
        extracted.append((fp, ts))

    cw, ch = 360, 640
    font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 22)
    sheet_paths = []
    for part, subset in ((1, extracted[:15]), (2, extracted[15:])):
        sheet = Image.new("RGB", (5 * cw, 3 * ch), (12, 12, 16))
        dr = ImageDraw.Draw(sheet)
        for i, (fp, ts) in enumerate(subset):
            im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            x, y = (i % 5) * cw, (i // 5) * ch
            sheet.paste(im, (x, y))
            g_i = (part - 1) * 15 + i + 1
            dr.rectangle([x + 6, y + 6, x + 185, y + 36], fill=(0, 0, 0))
            dr.text((x + 12, y + 8), f"#{g_i:02d} {ts:05.2f}s", fill=(255, 212, 59), font=font)
        sp = ROOT_LOG / "renders" / f"qa_full_sheet_part{part}.jpg"
        sheet.save(sp, quality=92)
        sheet_paths.append(str(sp))

    report = {
        "file": str(out_mp4),
        "resolution": f"{w}x{h}",
        "fps": round(fps, 2),
        "duration_s": round(dur, 2),
        "size_mb": round(size_mb, 2),
        "audio_sr": aus.get("sample_rate"),
        "lufs": lufs,
        "true_peak_db": tp,
        "black_segments": blacks,
        "deadpan_silence_dbfs": sil_db,
        "qa_sheets": sheet_paths,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)

    assert w == 1080 and h == 1920, f"Bad resolution: {w}x{h}"
    assert abs(fps - 60.0) < 0.5, f"Expected 60fps, got {fps}"
    assert 54.0 <= dur <= 78.0, f"Unexpected duration: {dur}"
    assert len(blacks) == 0, f"Black frames detected: {blacks}"
    assert -17.5 <= lufs <= -13.5, f"LUFS out of target range: {lufs}"
    assert all(v <= -60.0 for v in sil_db.values()), f"Deadpan silence contaminated: {sil_db}"
    print("ALL FULL 60FPS MASTER QA CHECKS PASSED!", flush=True)


if __name__ == "__main__":
    main()
