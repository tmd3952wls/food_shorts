"""국도 좁은 골목길 8대 배경 전환 저화질 검수본(540x960 @ 30fps) 합성 + 무정적·블랙프레임·음량 자동 QA + 20컷 시각 검수 시트 생성기."""
import json
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\narrow_alley")


def main():
    frames_dir = EP / "renders" / "frames_540p"
    overlay_mov = EP / "renders" / "overlay_540x960_30fps.mov"
    audio_wav = EP / "audio" / "master_mix.wav"
    out_mp4 = EP / "full" / "국도좁은골목길_8대배경전환_저화질프리뷰.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    subprocess.check_call([
        "ffmpeg", "-y", "-v", "warning",
        "-framerate", "30", "-start_number", "1", "-i", str(frames_dir / "frame_%04d.jpg"),
        "-i", str(overlay_mov),
        "-i", str(audio_wav),
        "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto:shortest=1,format=yuv420p[v]",
        "-map", "[v]", "-map", "2:a",
        "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ])

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out_mp4)
    ], text=True))
    vs = next(s for s in probe["streams"] if s["codec_type"] == "video")
    w, h = int(vs["width"]), int(vs["height"])
    dur = float(probe["format"]["duration"])
    mb = int(probe["format"]["size"]) / (1024 * 1024)

    bd = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(out_mp4),
        "-vf", "blackdetect=d=0.05:pix_th=0.05", "-an", "-f", "null", "-"
    ], capture_output=True, text=True)
    blacks = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", bd.stderr)

    sd = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(out_mp4),
        "-af", "silencedetect=noise=-42dB:d=0.28", "-vn", "-f", "null", "-"
    ], capture_output=True, text=True)
    silences = re.findall(r"silence_start:\s*([0-9.]+)", sd.stderr)

    eb = subprocess.run([
        "ffmpeg", "-nostats", "-i", str(out_mp4),
        "-filter_complex", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    m_i = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", eb.stderr)
    lufs = float(m_i[-1]) if m_i else -99.0

    # 20컷(5x4) 전 구간 시각 검수 시트
    qa_dir = EP / "renders" / "qa20"
    qa_dir.mkdir(parents=True, exist_ok=True)
    ts_list = [round(0.3 + i * ((dur - 0.7) / 19.0), 2) for i in range(20)]
    cw, ch = 320, 568
    font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 20)
    sheet = Image.new("RGB", (5 * cw, 4 * ch), (12, 12, 16))
    dr = ImageDraw.Draw(sheet)
    for i, ts in enumerate(ts_list):
        fp = qa_dir / f"q_{i+1:02d}.jpg"
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4),
            "-frames:v", "1", "-q:v", "2", str(fp)
        ])
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        x, y = (i % 5) * cw, (i // 5) * ch
        sheet.paste(im, (x, y))
        dr.rectangle([x + 5, y + 5, x + 170, y + 34], fill=(0, 0, 0))
        dr.text((x + 10, y + 7), f"#{i+1:02d} {ts:05.2f}s", fill=(255, 212, 59), font=font)
    sheet_p = EP / "renders" / "qa_narrow_alley_20.jpg"
    sheet.save(sheet_p, quality=92)

    report = {
        "file": str(out_mp4),
        "res": f"{w}x{h}",
        "dur_s": round(dur, 2),
        "mb": round(mb, 2),
        "lufs": lufs,
        "black_segments": blacks,
        "long_silences_gt_0.28s": silences,
        "qa_sheet": str(sheet_p),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    assert len(blacks) == 0, f"Black frames: {blacks}"
    assert -17.5 <= lufs <= -13.5, f"Bad LUFS: {lufs}"
    print("ALL NARROW ALLEY PREVIEW QA PASSED!", flush=True)


if __name__ == "__main__":
    main()
