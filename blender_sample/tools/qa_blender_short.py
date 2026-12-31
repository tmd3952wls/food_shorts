"""만궁실 스타일 Blender 60fps 쇼츠 마스터 자동 QA 검증 및 최종 합성 시트 생성기."""
import json
import math
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def run_qa(mp4_path: Path):
    assert mp4_path.exists(), f"Missing MP4: {mp4_path}"
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4_path)
    ], text=True))
    vs = next(s for s in probe["streams"] if s["codec_type"] == "video")
    aus = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    w, h = int(vs["width"]), int(vs["height"])
    fps_str = vs["avg_frame_rate"]
    num, den = map(int, fps_str.split("/"))
    fps = num / max(1, den)
    dur = float(probe["format"]["duration"])
    size_mb = int(probe["format"]["size"]) / (1024 * 1024)

    # blackdetect
    bd = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(mp4_path),
        "-vf", "blackdetect=d=0.05:pix_th=0.08", "-an", "-f", "null", "-"
    ], capture_output=True, text=True)
    blacks = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", bd.stderr)

    # ebur128
    eb = subprocess.run([
        "ffmpeg", "-nostats", "-i", str(mp4_path),
        "-filter_complex", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    m_i = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", eb.stderr)
    m_tp = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", eb.stderr)
    lufs = float(m_i[-1]) if m_i else -99.0
    tp = float(m_tp[-1]) if m_tp else 0.0

    # 데드팬 정적 2구간 무음(dBFS) 측정
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(mp4_path),
        "-f", "f32le", "-ac", "1", "-ar", "48000", "pipe:1"
    ])
    mono = np.frombuffer(raw, dtype=np.float32)
    sr = 48000
    sil_db = []
    for s0, s1 in ((8.86, 9.47), (55.60, 56.10)):
        seg = mono[int(s0 * sr):int(s1 * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        db = 20.0 * math.log10(max(rms, 1e-7))
        sil_db.append(round(db, 1))

    # 최종 합성 프레임 20장 컨택트 시트 생성 (자막 + 노란 HUD 포함)
    qa_dir = ROOT / "renders" / "qa_final_frames"
    qa_dir.mkdir(parents=True, exist_ok=True)
    sample_times = [
        0.35, 2.20, 5.60, 8.20,
        9.05, 13.50, 18.80, 21.80, 24.40, 27.30,
        30.45, 33.10, 37.30, 41.60, 44.80, 45.30,
        48.70, 51.80, 54.80, 59.32
    ]
    imgs = []
    for idx, t in enumerate(sample_times, 1):
        out_jpg = qa_dir / f"qa_{idx:02d}.jpg"
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(mp4_path),
            "-frames:v", "1", "-q:v", "2", str(out_jpg)
        ])
        imgs.append((out_jpg, t))

    cw, ch = 360, 640
    cols, rows = 5, 4
    sheet = Image.new("RGB", (cols * cw, rows * ch), (12, 12, 16))
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 20)
    for i, (fp, t) in enumerate(imgs):
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(im, (x, y))
        dr.rectangle([x + 6, y + 6, x + 165, y + 34], fill=(0, 0, 0))
        dr.text((x + 12, y + 8), f"#{i+1:02d} {t:05.2f}s", fill=(255, 212, 59), font=font)
    sheet_p = ROOT / "renders" / "qa_final_composited_sheet.jpg"
    sheet.save(sheet_p, quality=92)

    report = {
        "file": str(mp4_path),
        "resolution": f"{w}x{h}",
        "fps": round(fps, 2),
        "duration_s": round(dur, 2),
        "size_mb": round(size_mb, 2),
        "audio_sr": aus.get("sample_rate"),
        "lufs": lufs,
        "true_peak_db": tp,
        "black_segments": blacks,
        "deadpan_silence_dbfs": sil_db,
        "qa_sheet": str(sheet_p),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    assert w == 1080 and h == 1920, f"Bad resolution: {w}x{h}"
    assert abs(fps - 60.0) < 0.5, f"Expected 60fps, got {fps}"
    assert 58.5 <= dur <= 60.0, f"Unexpected duration: {dur}"
    assert len(blacks) == 0, f"Black frames detected: {blacks}"
    assert -17.5 <= lufs <= -13.5, f"LUFS out of target range: {lufs}"
    assert all(d <= -65.0 for d in sil_db), f"Deadpan silence contaminated: {sil_db}"
    print("ALL BLENDER 60FPS QA CHECKS PASSED!")


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "full" / "치킨3초배달_블렌더샘플_v1_60fps.mp4"
    run_qa(p)
