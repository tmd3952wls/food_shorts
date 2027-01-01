"""외나무다리 300대 편 음성 정렬기:
- 첫 단어 0.04초 즉시 시작 ("만약~")
- 4번 줄("누가 밟냐 시발.") 뒤 0.65초, 11번 줄("미친 새끼들이죠.") 뒤 0.22초, 15번 줄("무과실이지 개새끼야.") 뒤 0.60초 완전 디지털 무음 정적 삽입!
- 마지막 줄 종료 후 0.12초 칼컷 (무한 루프 연결)
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

src = Path(sys.argv[1]).resolve()
d = Path(sys.argv[2]).resolve()
tempo = float(sys.argv[3]) if len(sys.argv) > 3 else 1.08
SR = 48000
HEAD = 0.04
TAIL = 0.12
GAP_IN = 0.08
GAP_LINE = 0.07
DEADPAN_AFTER = {4: 0.65, 11: 0.22, 15: 0.60}

lines = [l.strip() for l in (d / "lines.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
pcm = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(src), "-af", f"atempo={tempo}", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
    capture_output=True, check=True
).stdout
x = np.frombuffer(pcm, dtype=np.float32).copy()
dur = len(x) / SR

a16 = x[::3].copy()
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
            rc.append(c)
            rt.append((w.start + i * dt, w.start + (i + 1) * dt))

sc, words = [], []
for n, t in enumerate(lines, 1):
    for w in t.split():
        cs = re.sub(r"[^가-힣A-Za-z0-9]", "", w)
        words.append((n, w, len(sc), len(sc) + len(cs)))
        sc.extend(cs)

m = difflib.SequenceMatcher(None, sc, rc, autojunk=False)
tm = [None] * len(sc)
for a, b, size in m.get_matching_blocks():
    for k in range(size):
        tm[a + k] = rt[b + k]
matched = sum(1 for v in tm if v)
known = [i for i, v in enumerate(tm) if v]
for i in range(len(tm)):
    if tm[i] is None:
        p = max([k for k in known if k < i], default=None)
        q = min([k for k in known if k > i], default=None)
        if p is None:
            tm[i] = (tm[q][0], tm[q][0])
        elif q is None:
            tm[i] = (tm[p][1], tm[p][1])
        else:
            t = tm[p][1] + (tm[q][0] - tm[p][1]) * (i - p) / (q - p)
            tm[i] = (t, t)

al = {}
for n, w, a, b in words:
    al.setdefault(n, []).append([tm[a][0], tm[b - 1][1], w])
print(f"글자 일치 {matched} / {len(sc)} ({100.0 * matched / max(1, len(sc)):.1f}%)")

hop = SR // 100
db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) + 1e-12 for i in range(0, len(x) - hop, hop)])))
silent = db < -40


def quiet_point(a, b):
    i0, i1 = max(0, int(a * 100)), min(len(db) - 1, int(b * 100))
    return (a + b) / 2 if i1 <= i0 else (i0 + int(np.argmin(db[i0:i1 + 1]))) / 100


cuts = [0.0] + [
    quiet_point(min(al[n][-1][1], al[n + 1][0][0]) - 0.10, max(al[n][-1][1], al[n + 1][0][0]) + 0.10)
    for n in range(1, len(lines))
] + [dur]


def voiced(a, b):
    i0, i1 = int(a * 100), min(len(silent), int(b * 100))
    out, cur, run, last = [], None, 0, 0
    for i in range(i0, i1):
        if not silent[i]:
            cur = i if cur is None else cur
            run, last = 0, i
        elif cur is not None:
            run += 1
            if run >= 12:
                out.append((cur, last + 1))
                cur, run = None, 0
    if cur is not None:
        out.append((cur, last + 1))
    return [(max(a, s / 100 - 0.02), min(b, e / 100 + 0.03)) for s, e in out] or [(a, b)]


fade = np.linspace(0, 1, int(0.008 * SR), dtype=np.float32)
buf = [np.zeros(int(HEAD * SR), dtype=np.float32)]
cur = HEAD
timing, check = [], []

for n, text in enumerate(lines, 1):
    segs_v = voiced(cuts[n - 1], cuts[n])
    tmap, lstart = [], cur
    for k, (s, e) in enumerate(segs_v):
        if k:
            buf.append(np.zeros(int(GAP_IN * SR), dtype=np.float32))
            cur += GAP_IN
        ch = x[int(s * SR):int(e * SR)].copy()
        if len(ch) > 2 * len(fade):
            ch[:len(fade)] *= fade
            ch[-len(fade):] *= fade[::-1]
        tmap.append((s, e, cur))
        buf.append(ch)
        cur += len(ch) / SR

    def remap(t):
        for s, e, o in tmap:
            if t <= e:
                return o + max(0.0, t - s)
        s, e, o = tmap[-1]
        return o + (e - s)

    ws = [[round(remap(s), 3), round(remap(e), 3), w] for s, e, w in al[n]]
    timing.append({"n": n, "text": text, "start": round(lstart, 3), "end": round(cur, 3), "words": ws})
    check.append(f"{n} {lstart:.2f}-{cur:.2f} " + " | ".join(f"{w}@{s}-{e}" for s, e, w in ws))

    gap_after = DEADPAN_AFTER.get(n, GAP_LINE if n < len(lines) else TAIL)
    buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
    cur += gap_after

y_out = np.concatenate(buf)
sf.write(d / "narration.wav", y_out, SR)
(d / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(d / "align_check.txt").write_text("\n".join(check), encoding="utf-8")
ko_syl = len(re.findall(r"[가-힣]", " ".join(lines)))
print(f"원본 {dur:.2f}s (x{tempo}) → 최종 {len(y_out)/SR:.2f}s ({ko_syl / (len(y_out)/SR):.2f} 음절/초), {len(lines)}줄, {round(len(y_out)/SR*60)}f @ 60fps")
