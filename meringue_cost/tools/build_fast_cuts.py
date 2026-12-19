"""머랭롤 원가 편 고속 컷 전환 전용 조립기 (build_preview_typo.py 확장판).
- 각 컷이 ss(시작 오프셋)와 zoom(펀치줌 배율)을 지원 → 3초 클립을 0.9~1.5초로 정속 칼컷팅!
- 자막 + 3D 경고 배지 + 실시간 +₩ 팝업 오버레이 합성 + -14 LUFS 마스터링.

사용:
  python meringue_cost/tools/build_fast_cuts.py spec.json out.mp4 --cuts-only
  python meringue_cost/tools/build_fast_cuts.py spec.json out.mp4 --overlay _build_typo/typo_overlay.mov
"""
import json
import subprocess
import sys
from pathlib import Path

W, H, FPS = 1080, 1920, 30


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-3000:])
    return p.stdout


def dur(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip())


def main():
    spec_path = Path(sys.argv[1]).resolve()
    base = spec_path.parent
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out = Path(sys.argv[2]).resolve()
    overlay = Path(sys.argv[sys.argv.index("--overlay") + 1]).resolve() if "--overlay" in sys.argv else None
    work = out.parent / "_build_typo"
    work.mkdir(parents=True, exist_ok=True)

    t0, segs = 0.0, []
    for i, c in enumerate(spec["cuts"]):
        target = round(c["end"] * FPS) / FPS - t0
        src = Path(c["file"])
        src_dur = dur(src)
        ss = float(c.get("ss", 0.0))
        avail = max(0.3, src_dur - ss)
        # 가급적 정속(1.0x) 유지: 남는 길이가 target보다 크면 그대로 잘라 쓰고, 모자라면 살짝만 느리게
        if avail >= target:
            speed_f = 1.0
            atempo = 1.0
        else:
            speed_f = target / avail
            atempo = max(0.5, min(2.0, 1.0 / speed_f))

        zoom = float(c.get("zoom", 1.0))
        sw, sh = round(W * zoom), round(H * zoom)
        gain = float(c.get("sfx", 1.0))
        dst = work / f"cut{i:02d}.mkv"

        vf = (f"[0:v]setpts={speed_f:.5f}*PTS,"
              f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.3,setsar=1,format=yuv420p[v];"
              f"[0:a]atempo={atempo:.5f},volume={gain:.4f},aresample=48000,apad[a]")

        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", src,
             "-filter_complex", vf,
             "-map", "[v]", "-map", "[a]",
             "-frames:v", round(target * FPS), "-t", f"{target:.4f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
             "-c:a", "pcm_s16le", "-ac", "2", dst])
        segs.append((t0, target, c, dst))
        t0 += target
    total = t0

    lst = work / "list.txt"
    lst.write_text("\n".join(f"file '{s[3].as_posix()}'" for s in segs), encoding="utf-8")
    joined = work / "joined.mkv"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    if "--cuts-only" in sys.argv:
        print(f"고속 컷 이어붙이기 완료: {joined} ({len(segs)}컷, {total:.2f}s, {round(total * FPS)}프레임)")
        return

    if overlay is None:
        sys.exit("--overlay overlay.mov 필요")

    inputs = ["-i", joined.name, "-i", base / spec["narration"],
              "-stream_loop", "-1", "-ss", f"{spec.get('bgm_start', 0)}", "-i", spec["bgm"], "-i", overlay]
    fc = [
        "[0:v][3:v]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[vout]",
        f"[0:a]volume={spec.get('sfx_vol', 0.55)}[sfx]",
        "[1:a]aresample=48000,apad[nar]",
        f"[2:a]aresample=48000,volume={spec.get('bgm_vol', 0.16)},afade=t=out:st={total - 0.6:.3f}:d=0.6[bgm]",
        "[nar][sfx][bgm]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]",
    ]
    p = subprocess.run([str(c) for c in ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
                        "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", FPS,
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]],
                       cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-3000:])
    print(f"완료: {out} ({total:.2f}s, {len(segs)}컷)")


if __name__ == "__main__":
    main()
