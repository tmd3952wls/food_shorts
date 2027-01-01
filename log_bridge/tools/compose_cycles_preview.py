"""Cycles 스텝 렌더링 프레임(f_XXXX.jpg)을 60fps 타임라인에 정확히 매핑해 overlay.mov + master_mix.wav 와 합성하고 30컷 QA 시트를 생성하는 도구."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
PREV15 = ROOT_LOG / "preview15"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", type=Path, required=True)
    ap.add_argument("--f-step", type=int, default=3)
    ap.add_argument("--out-mp4", type=Path, required=True)
    ap.add_argument("--duration", type=float, default=15.18)
    ap.add_argument("--interpolate-60", action="store_true")
    args = ap.parse_args()

    fdir = args.frames_dir.resolve()
    jpgs = sorted(fdir.glob("f_*.jpg"))
    if not jpgs:
        sys.exit(f"No frames found in {fdir}")

    src_fps = 60.0 / args.f_step
    concat_txt = fdir / "frames_concat.txt"
    dt = 1.0 / src_fps
    lines = []
    for jp in jpgs:
        p_posix = jp.as_posix()
        lines.append(f"file '{p_posix}'")
        lines.append(f"duration {dt:.6f}")
    lines.append(f"file '{jpgs[-1].as_posix()}'")
    concat_txt.write_text("\n".join(lines), encoding="utf-8")

    overlay_mov = PREV15 / "renders" / "overlay.mov"
    audio_wav = PREV15 / "audio" / "master_mix.wav"
    out_mp4 = args.out_mp4.resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # 540x960 저화질 요청 유지: overlay.mov(1080x1920)를 540x960으로 다운스케일해 선명하게 합성
    if args.interpolate_60:
        v_chain = "[0:v]minterpolate=fps=60:mi_mode=blend,scale=540:960:flags=lanczos[bg]"
    else:
        v_chain = "[0:v]fps=60,scale=540:960:flags=lanczos[bg]"

    fc = (
        f"{v_chain};"
        f"[1:v]fps=60,scale=540:960:flags=lanczos[ov];"
        f"[bg][ov]overlay=0:0:shortest=1,format=yuv420p[vout]"
    )

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(overlay_mov),
        "-i", str(audio_wav),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "2:a",
        "-t", f"{args.duration:.2f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(f"[COMPOSE OK] {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)")

    # 0.5초 간격 30컷 QA 시트(5x3 x 2장) 자동 추출
    qa_sheet1 = out_mp4.parent / "qa_cycles_01_15.jpg"
    qa_sheet2 = out_mp4.parent / "qa_cycles_16_30.jpg"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-ss", "0.05", "-t", "7.5", "-i", str(out_mp4),
        "-vf", "fps=2,scale=270:480,tile=5x3", "-frames:v", "1", str(qa_sheet1)
    ], check=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-ss", "7.55", "-t", "7.6", "-i", str(out_mp4),
        "-vf", "fps=2,scale=270:480,tile=5x3", "-frames:v", "1", str(qa_sheet2)
    ], check=True)
    print(f"[QA SHEETS] {qa_sheet1} | {qa_sheet2}")


if __name__ == "__main__":
    main()
