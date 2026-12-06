"""해설 음성 만들기 (edge-tts, 줄마다 따로 생성 → 앞뒤 무음 잘라 이어 붙임) + 단어 시각.

python tools/tts_build.py <audio_dir>   (audio_dir/lines.txt 필요)
출력: narration.wav, timing.json = [{"n":1,"text":...,"start":..,"end":..,"words":[[s,e,"단어"],...]}]
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts

VOICE, RATE = "ko-KR-InJoonNeural", "+12%"
GAP, HEAD = 0.06, 0.25        # 줄 사이 틈(호흡 없음), 맨 앞 여유


async def gen(text, mp3):
    c = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    wb = []
    with open(mp3, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                wb.append([ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]])
    return wb


def main():
    d = Path(sys.argv[1]).resolve()
    lines = [l.strip() for l in (d / "lines.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    t, timing, parts = HEAD, [], []
    for n, text in enumerate(lines, 1):
        mp3 = d / f"line_{n:02d}.mp3"
        wb = asyncio.run(gen(text, mp3))
        wav = d / f"line_{n:02d}.wav"
        tail = d / f"_tail_{n:02d}.wav"
        sr = "silenceremove=start_periods=1:start_threshold=-45dB"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", f"areverse,{sr},areverse",
                        "-ar", "48000", "-ac", "1", tail], check=True)           # 뒤 무음 제거
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tail, "-af", sr, wav], check=True)  # 앞 무음 제거
        dur = lambda f: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                                       "format=duration", "-of", "csv=p=0", f]).decode())
        L = dur(wav)
        a = dur(tail) - L                       # 앞에서 잘린 길이만큼 단어 시각을 당김
        tail.unlink()
        words = [[round(t + max(0.0, s - a), 3), round(t + min(max(0.05, e - a), L), 3), w] for s, e, w in wb]
        timing.append({"n": n, "text": text, "start": round(t, 3), "end": round(t + L, 3), "words": words})
        parts.append((wav, t))
        t += L + GAP
    inp, fc = [], []
    for k, (f, st) in enumerate(parts):
        inp += ["-i", f]
        fc.append(f"[{k}]adelay={int(round(st * 1000))}:all=1[a{k}]")
    fc.append("".join(f"[a{k}]" for k in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc),
                    "-map", "[o]", "-ar", "48000", d / "narration.wav"], check=True)
    (d / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(lines)}줄, {t:.2f}s")


if __name__ == "__main__":
    main()
