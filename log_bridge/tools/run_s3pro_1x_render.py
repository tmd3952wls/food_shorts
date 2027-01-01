"""S3 Pro 1.0배속(16.81s, 1009f) 실사 Cycles OptiX 병렬 렌더링 + 오디오·자막 합성 + 30컷 QA 시트 생성기."""
import subprocess
import sys
import time
from pathlib import Path

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
EP = ROOT_LOG / "preview_s3pro_1x"
BUILDER = ROOT_LOG / "tools" / "build_preview_s3pro_1x_cycles.py"
BLEND = EP / "renders_cycles" / "photoreal_s3pro_1x.blend"
FRAMES_DIR = EP / "renders_cycles" / "frames_fast"
AUDIT_DIR = EP / "renders_cycles" / "audit8"
OUT_MP4 = EP / "외나무다리_S3Pro감정_1.0배속_실사Cycles프리뷰.mp4"

TOT = 1009
F_STEP = 3


def main():
    t0 = time.time()
    # 1) 씬 빌드 & 안전성 검증 & .blend 저장
    subprocess.check_call([
        BLENDER, "-b", "--factory-startup", "-P", str(BUILDER), "--",
        "--mode", "build_and_audit", "--blend", str(BLEND), "--out", str(AUDIT_DIR),
        "--samples", "20", "--res-pct", "50"
    ])

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for old in FRAMES_DIR.glob("f_*.jpg"):
        old.unlink()

    # 2) 2개 병렬 RTX 4060 OptiX 프로세스로 1..1009 (step=3, 총 337장) 고속 분담 렌더링
    mid = 505  # 1 + 168 * 3 = 505, 다음 프레임 = 508
    w2_start = 508
    f1 = open(FRAMES_DIR / "w1.log", "w", encoding="utf-8")
    f2 = open(FRAMES_DIR / "w2.log", "w", encoding="utf-8")

    t_r = time.time()
    p1 = subprocess.Popen([
        BLENDER, "-b", "--factory-startup", "-P", str(BUILDER), "--",
        "--mode", "render_range", "--blend", str(BLEND), "--out", str(FRAMES_DIR),
        "--samples", "20", "--res-pct", "50", "--f-start", "1", "--f-end", str(mid), "--f-step", str(F_STEP)
    ], stdout=f1, stderr=subprocess.STDOUT)
    p2 = subprocess.Popen([
        BLENDER, "-b", "--factory-startup", "-P", str(BUILDER), "--",
        "--mode", "render_range", "--blend", str(BLEND), "--out", str(FRAMES_DIR),
        "--samples", "20", "--res-pct", "50", "--f-start", str(w2_start), "--f-end", str(TOT), "--f-step", str(F_STEP)
    ], stdout=f2, stderr=subprocess.STDOUT)

    p1.wait()
    p2.wait()
    f1.close()
    f2.close()
    assert p1.returncode == 0 and p2.returncode == 0, f"Workers failed: {p1.returncode}, {p2.returncode}"

    jpgs = sorted(FRAMES_DIR.glob("f_*.jpg"))
    print(f"[PARALLEL CYCLES OK] Rendered {len(jpgs)} frames in {time.time()-t_r:.1f}s", flush=True)
    assert len(jpgs) >= 336, f"Expected 337 frames, got {len(jpgs)}"

    # 3) 540x960 60fps MP4 합성 (고유 시네마 프레임 선명도 보존 + 60fps 자막/HUD + S3 Pro 1.0x 감정 오디오)
    src_fps = 60.0 / F_STEP
    dt = 1.0 / src_fps
    concat_txt = FRAMES_DIR / "frames_concat.txt"
    lines = []
    for jp in jpgs:
        lines.append(f"file '{jp.as_posix()}'")
        lines.append(f"duration {dt:.6f}")
    lines.append(f"file '{jpgs[-1].as_posix()}'")
    concat_txt.write_text("\n".join(lines), encoding="utf-8")

    overlay_mov = EP / "renders" / "overlay.mov"
    audio_wav = EP / "audio" / "master_mix.wav"

    fc = (
        "[0:v]fps=60,scale=540:960:flags=lanczos[bg];"
        "[1:v]fps=60,scale=540:960:flags=lanczos[ov];"
        "[bg][ov]overlay=0:0:shortest=1,format=yuv420p[vout]"
    )
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(overlay_mov),
        "-i", str(audio_wav),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "2:a",
        "-t", "16.81",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ])
    print(f"[MP4 READY] {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.2f} MB) | total={time.time()-t0:.1f}s", flush=True)

    # 4) 30컷 최종 합성 시각 검수 시트 2장 추출
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-ss", "0.05", "-t", "8.4", "-i", str(OUT_MP4),
        "-vf", "fps=1.8,scale=270:480,tile=5x3", "-frames:v", "1", str(EP / "qa_s3pro_01_15.jpg")
    ])
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-ss", "8.45", "-t", "8.35", "-i", str(OUT_MP4),
        "-vf", "fps=1.8,scale=270:480,tile=5x3", "-frames:v", "1", str(EP / "qa_s3pro_16_30.jpg")
    ])
    print("[QA SHEETS READY]", flush=True)


if __name__ == "__main__":
    main()
