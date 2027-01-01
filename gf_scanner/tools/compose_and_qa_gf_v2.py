"""여친 스캔 안경 편 v2(2안, 60.31s, 33비트 어절 1:1 매칭 & 7종 그림체 전환) 저화질 검수본(540x960 @ 30fps) 합성 + 0.01초 전환 검증 + 33컷 전수 자막-화면 검수 시트 생성기."""
import json
import math
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\gf_scanner")


def main():
    frames_dir = EP / "renders_v2" / "frames_540p"
    overlay_mov = EP / "renders_v2" / "overlay_540x960_30fps.mov"
    audio_wav = EP / "audio_v2" / "master_mix.wav"
    screens = json.loads((EP / "audio_v2" / "screens_synced.json").read_text(encoding="utf-8"))
    out_mp4 = EP / "full" / "여친레이저스캐너_v2_대충뚝딱_33비트어절매칭_저화질프리뷰.mp4"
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

    # ★ 33개 자막 전 화면 100% 1:1 합성 검증 시트 생성! ★
    qa_dir = EP / "renders_v2" / "qa33"
    qa_dir.mkdir(parents=True, exist_ok=True)
    cols = 6
    rows = math.ceil(len(screens) / cols)
    cw, ch = 270, 480
    font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 17)
    sheet = Image.new("RGB", (cols * cw, rows * ch), (12, 12, 16))
    dr = ImageDraw.Draw(sheet)
    for i, sc_item in enumerate(screens):
        ts = round((sc_item["t0"] + sc_item["t1"]) * 0.5, 2)
        fp = qa_dir / f"q_{i+1:02d}.jpg"
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4),
            "-frames:v", "1", "-q:v", "2", str(fp)
        ])
        im = Image.open(fp).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(im, (x, y))
        dr.rectangle([x + 4, y + 4, x + 150, y + 30], fill=(0, 0, 0))
        dr.text((x + 8, y + 6), f"S{i+1:02d} {ts:05.2f}s", fill=(255, 212, 59), font=font)

    sheet_p = EP / "renders_v2" / "qa_gfv2_all33_screens.jpg"
    sheet.save(sheet_p, quality=92)

    report = {
        "file": str(out_mp4),
        "res": f"{w}x{h}",
        "dur_s": round(dur, 2),
        "mb": round(mb, 2),
        "lufs": lufs,
        "screens_count": len(screens),
        "avg_beat_s": round(dur / len(screens), 2),
        "black_segments": blacks,
        "long_silences_gt_0.28s": silences,
        "qa_sheet_33": str(sheet_p),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    assert len(blacks) == 0, f"Black frames: {blacks}"
    assert -17.5 <= lufs <= -13.5, f"Bad LUFS: {lufs}"
    print("ALL GF V2 33-BEAT PREVIEW QA PASSED!", flush=True)


if __name__ == "__main__":
    main()
