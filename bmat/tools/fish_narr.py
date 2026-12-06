"""fish.audio 통째 테이크 → 숨 없는 narration.wav + timing.json (make_subs.py 형식)
사용: python tools/fish_narr.py <take.mp3> <audio_dir> [--tempo 1.1]
1) 속도 조절(atempo) → 2) faster-whisper 단어 시각을 대본(lines.txt) 글자에 difflib 정렬
3) 줄 경계 = 두 줄 사이 가장 조용한 곳, 줄 앞뒤 무음 제거, 줄 안 쉼은 GAP_IN 으로, 줄 사이 GAP_LINE
출력 timing.json = [{"n","text","start","end","words":[[s,e,w]]}], 확인용 align_check.txt
"""
import difflib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf

src, d = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
tempo = float(sys.argv[sys.argv.index("--tempo") + 1]) if "--tempo" in sys.argv else 1.0
SR, HEAD, GAP_IN, GAP_LINE = 48000, 0.25, 0.10, 0.06
lines = [l.strip() for l in (d / "lines.txt").read_text(encoding="utf-8").splitlines() if l.strip()]

pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-af", f"atempo={tempo}", "-f", "f32le", "-ac", "1",
                      "-ar", str(SR), "-"], capture_output=True, check=True).stdout
x = np.frombuffer(pcm, dtype=np.float32).copy()
dur = len(x) / SR

# --- 2) 정렬
from faster_whisper import WhisperModel
a16 = x[::3].copy()                                   # 48k → 16k
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(a16, language="ko", word_timestamps=True, vad_filter=False, beam_size=5,
                           initial_prompt=" ".join(lines)[:800])
rc, rt = [], []
for s in segs:
    for w in s.words:
        cs = re.sub(r"[^가-힣A-Za-z0-9]", "", w.word)
        if not cs:
            continue
        dt = (w.end - w.start) / len(cs)
        for i, c in enumerate(cs):
            rc.append(c); rt.append((w.start + i * dt, w.start + (i + 1) * dt))
sc, words = [], []
for n, t in enumerate(lines, 1):
    for w in t.split():
        cs = re.sub(r"[^가-힣A-Za-z0-9]", "", w)
        words.append((n, w, len(sc), len(sc) + len(cs))); sc.extend(cs)
m = difflib.SequenceMatcher(None, sc, rc, autojunk=False)
tm = [None] * len(sc)
for a, b, size in m.get_matching_blocks():
    for k in range(size):
        tm[a + k] = rt[b + k]
matched = sum(1 for v in tm if v)
known = [i for i, v in enumerate(tm) if v]
for i in range(len(tm)):
    if tm[i] is None:
        p = max([k for k in known if k < i], default=None); q = min([k for k in known if k > i], default=None)
        if p is None: tm[i] = (tm[q][0], tm[q][0])
        elif q is None: tm[i] = (tm[p][1], tm[p][1])
        else:
            t = tm[p][1] + (tm[q][0] - tm[p][1]) * (i - p) / (q - p); tm[i] = (t, t)
al = {}
for n, w, a, b in words:
    al.setdefault(n, []).append([tm[a][0], tm[b - 1][1], w])
print("글자 일치", matched, "/", len(sc))

# --- 3) 조립
hop = SR // 100
db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) + 1e-12 for i in range(0, len(x) - hop, hop)])))
silent = db < -40
def quiet_point(a, b):
    i0, i1 = max(0, int(a * 100)), min(len(db) - 1, int(b * 100))
    return (a + b) / 2 if i1 <= i0 else (i0 + int(np.argmin(db[i0:i1 + 1]))) / 100
cuts = [0.0] + [quiet_point(min(al[n][-1][1], al[n + 1][0][0]) - 0.10, max(al[n][-1][1], al[n + 1][0][0]) + 0.10)
                for n in range(1, len(lines))] + [dur]
def voiced(a, b):
    i0, i1 = int(a * 100), min(len(silent), int(b * 100))
    out, cur, run, last = [], None, 0, 0
    for i in range(i0, i1):
        if not silent[i]:
            cur = i if cur is None else cur; run, last = 0, i
        elif cur is not None:
            run += 1
            if run >= 12:
                out.append((cur, last + 1)); cur, run = None, 0
    if cur is not None: out.append((cur, last + 1))
    return [(max(a, s / 100 - 0.03), min(b, e / 100 + 0.03)) for s, e in out if e - s >= 3]
def fade(p):
    n1, n2 = min(len(p), int(0.008 * SR)), min(len(p), int(0.012 * SR)); p = p.copy()
    p[:n1] *= np.linspace(0, 1, n1); p[len(p) - n2:] *= np.linspace(1, 0, n2); return p
parts, timing, T = [np.zeros(int(HEAD * SR), np.float32)], [], HEAD
for n in range(1, len(lines) + 1):
    a, b = cuts[n - 1], cuts[n]
    sg = voiced(a, b) or [(a, b)]
    start, mp = T, []
    for j, (s0, s1) in enumerate(sg):
        p = fade(x[int(s0 * SR):int(s1 * SR)]); parts.append(p); mp.append((s0, s1, T)); T += len(p) / SR
        if j < len(sg) - 1:
            parts.append(np.zeros(int(GAP_IN * SR), np.float32)); T += GAP_IN
    def remap(t):
        for s0, s1, n0 in mp:
            if t <= s1: return n0 + max(0.0, t - s0)
        s0, s1, n0 = mp[-1]; return n0 + (s1 - s0)
    ws = [[round(remap(w0), 3), round(max(remap(w1), remap(w0) + 0.05), 3), w] for w0, w1, w in al[n]]
    timing.append({"n": n, "text": lines[n - 1], "start": round(start, 3), "end": round(T, 3), "words": ws})
    parts.append(np.zeros(int(GAP_LINE * SR), np.float32)); T += GAP_LINE
voice = np.concatenate(parts)
sf.write(d / "narration.wav", voice, SR, subtype="PCM_16")
(d / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8")
with open(d / "align_check.txt", "w", encoding="utf-8") as f:
    for e in timing:
        f.write(f"{e['n']} {e['start']}-{e['end']} " + " | ".join(f"{w[2]}@{w[0]}-{w[1]}" for w in e["words"]) + "\n")
print(f"원본 {dur:.2f}s (x{tempo}) → 숨 제거 {len(voice) / SR:.2f}s, {len(lines)}줄")
