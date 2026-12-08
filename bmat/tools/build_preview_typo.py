"""병맛 공장 쇼츠 조립 — 타이포 오버레이판 (build_preview.py 복사본, 자막 단계만 다름).

python tools/build_preview_typo.py spec.json out.mp4 --overlay overlay.mov
python tools/build_preview_typo.py spec.json out.mp4 --cuts-only      (자막 없는 컷 이어붙이기까지만: _build_typo/joined.mkv)
- 컷 조립·속도 조절·소리 믹스(-14 LUFS)는 build_preview.py 와 100% 같음
- 자막: ASS(subtitles 필터) 대신 make_typo_subs.py 가 만든 알파 오버레이(qtrle mov)를 overlay 로 얹음
--- 아래는 원본 설명 ---
spec = {
  "narration": "audio/narration.wav", "timing": "audio/timing.json", "subs": "audio/subs.ass",
  "bgm": ".../RunAmok.mp3", "bgm_vol": 0.13, "sfx_vol": 0.5,
  "cuts": [{"file": "clip.mp4", "end": 4.66}, ...]  # end = 컷이 끝나는 시각(초)
}
- 컷은 end 기준으로 늘리거나 줄여서(setpts) 해설에 맞춘다
- 자막: 하루 쇼츠 스타일(주아체) 2~3단어 덩어리, make_subs.py 가 만든 subs.ass
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parents[2]   # factory_shorts


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-3000:])
    return p.stdout


def dur(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip())


def lufs(p):
    """클립 소리의 통합 음량(LUFS). 무음이면 -70."""
    r = subprocess.run(["ffmpeg", "-i", str(p), "-af", "ebur128", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    import re as _re
    m = _re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else -70.0


def main():
    spec_path = Path(sys.argv[1]).resolve()
    base = spec_path.parent
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out = Path(sys.argv[2]).resolve()
    overlay = Path(sys.argv[sys.argv.index("--overlay") + 1]).resolve() if "--overlay" in sys.argv else None
    work = out.parent / "_build_typo"
    work.mkdir(parents=True, exist_ok=True)
    timing = json.loads((base / spec["timing"]).read_text(encoding="utf-8"))

    # 1) 컷: 목표 길이에 맞춰 속도 조절
    t0, segs = 0.0, []
    for i, c in enumerate(spec["cuts"]):
        target = round(c["end"] * FPS) / FPS - t0
        src = Path(c["file"])
        f = target / dur(src)                     # >1 이면 느리게
        dst = work / f"cut{i}.mkv"
        # sfx_norm(LUFS): 컷마다 효과음 크기를 맞춤(최대 +6dB 까지만 키움). 컷별 "sfx" 배수로 추가 조절
        gain = c.get("sfx", 1.0)
        if "sfx_norm" in spec:
            gain *= 10 ** (min(spec["sfx_norm"] - lufs(src), 6.0) / 20)
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex",
             f"[0:v]setpts={f:.5f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
             f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.3,setsar=1,format=yuv420p[v];"
             f"[0:a]atempo={1 / f:.5f},volume={gain:.4f},aresample=48000,apad[a]",
             "-map", "[v]", "-map", "[a]", "-frames:v", round(target * FPS), "-t", f"{target:.4f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-c:a", "pcm_s16le", "-ac", "2", dst])
        segs.append((t0, target, c, dst))
        t0 += target
    total = t0

    lst = work / "list.txt"
    lst.write_text("\n".join(f"file '{s[3].as_posix()}'" for s in segs), encoding="utf-8")
    joined = work / "joined.mkv"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    if "--cuts-only" in sys.argv:
        print(f"컷 이어붙이기 완료: {joined} ({total:.2f}s, {round(total * FPS)}프레임)")
        return

    # 2) 자막: make_typo_subs.py 의 알파 오버레이 (ASS 안 씀)
    if overlay is None:
        sys.exit("--overlay overlay.mov 필요")

    # 3) 합성 + 소리 (cwd=work 에서 실행해 자막 경로 이스케이프 문제 피함)
    # bgm_start: 음악 파일 앞 무음·작은 도입부를 건너뛰어 영상 첫 프레임부터 음악이 들리게 함 (Run Amok = 1.6초)
    inputs = ["-i", joined.name, "-i", base / spec["narration"],
              "-stream_loop", "-1", "-ss", f"{spec.get('bgm_start', 0)}", "-i", spec["bgm"], "-i", overlay]
    narr_idx, bgm_idx = 1, 2
    fc = ["[0:v][3:v]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[vout]"]
    if spec.get("sfx_duck"):  # 해설이 나올 때 효과음을 자동으로 낮춤
        fc.append(f"[{narr_idx}:a]aresample=48000,apad,asplit=2[nar][key]")
        fc.append(f"[0:a]volume={spec.get('sfx_vol', 0.5)}[sfx0]")
        fc.append("[sfx0][key]sidechaincompress=threshold=0.02:ratio=8:attack=5:release=300:makeup=1[sfx]")
    else:
        fc.append(f"[0:a]volume={spec.get('sfx_vol', 0.5)}[sfx]")
        fc.append(f"[{narr_idx}:a]aresample=48000,apad[nar]")
    fc.append(f"[{bgm_idx}:a]aresample=48000,volume={spec.get('bgm_vol', 0.13)},"
              f"afade=t=out:st={total - 0.6:.3f}:d=0.6[bgm]")
    fc.append("[nar][sfx][bgm]amix=inputs=3:normalize=0:duration=first,"
              "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    p = subprocess.run([str(c) for c in ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
                        "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", FPS,
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]],
                       cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-3000:])
    print(f"완료: {out} ({total:.2f}s)")


if __name__ == "__main__":
    main()
