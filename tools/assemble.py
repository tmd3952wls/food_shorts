"""생성된 컷들을 이어 붙여 9:16 쇼츠로 조립.

- 각 컷: 1080x1920 꽉 채움, 30fps, 48kHz 스테레오 (소리 없으면 무음)
- 오버레이: 위아래 그림자 + 상단 제목(전체) + 컷별 STEP 라벨 (등장 시 0.25초 페이드)
- 오디오: 컷 원음(옹알이·효과음) → -14 LUFS

python tools/assemble.py cuts.json out.mp4
cuts.json = {"title": "...", "cuts": [{"file": "...mp4", "num": "STEP 01", "step": "충전", "desc": "..."}]}
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from label_overlay import shade_layer, step_layer, title_layer  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-2500:])
    return p.stdout


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", path]).strip())


def has_audio(path):
    return bool(run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                     "stream=index", "-of", "csv=p=0", path]).strip())


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = Path(sys.argv[2]).resolve()
    work = out.parent / "_build"
    work.mkdir(parents=True, exist_ok=True)

    # 1) 컷 정규화
    norm, durs = [], []
    for i, c in enumerate(spec["cuts"]):
        src = Path(c["file"])
        d = c.get("dur") or duration(src)
        d = int(d * FPS + 1e-6) / FPS        # 실제 30fps 프레임 수에 맞춘 길이 (라벨 싱크용)
        dst = work / f"cut{i}.mkv"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src]
        if not has_audio(src):
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = "0:a" if has_audio(src) else "1:a"
        cmd += ["-filter_complex",
                f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"fps={FPS},setsar=1,format=yuv420p[v]",
                "-map", "[v]", "-map", amap, "-frames:v", round(d * FPS), "-t", f"{d:.4f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", dst]
        run(cmd)
        norm.append(dst)
        durs.append(d)

    # 2) 이어 붙이기
    lst = work / "list.txt"
    lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in norm), encoding="utf-8")
    joined = work / "joined.mkv"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])

    # 3) 오버레이 PNG
    base = shade_layer()
    base.alpha_composite(title_layer(spec["title"]))
    base.save(work / "ov_title.png")
    for i, c in enumerate(spec["cuts"]):
        step_layer(c["num"], c["step"], c["desc"]).save(work / f"ov_step{i}.png")

    # 4) 합성 + 음량
    inputs = ["-i", joined, "-loop", "1", "-i", work / "ov_title.png"]
    for i in range(len(norm)):
        inputs += ["-loop", "1", "-i", work / f"ov_step{i}.png"]
    total = sum(durs)
    fc = [f"[0:v][1:v]overlay=0:0:shortest=1[v0]"]
    t = 0.0
    for i, d in enumerate(durs):
        fc.append(f"[{i + 2}:v]format=rgba,fade=t=in:st={t + 0.15:.3f}:d=0.25:alpha=1,"
                  f"fade=t=out:st={t + d - 0.12:.3f}:d=0.12:alpha=1[s{i}]")
        fc.append(f"[v{i}][s{i}]overlay=0:0:enable='between(t,{t:.3f},{t + d:.3f})'[v{i + 1}]")
        t += d
    fc.append(f"[v{len(durs)}]format=yuv420p[vout]")
    fc.append("[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
         "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", FPS,
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    print(f"완료: {out} ({total:.2f}s)")


if __name__ == "__main__":
    main()
