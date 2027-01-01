"""15초 프리뷰 전용 3번 보이스(정보 전달 남성 · 세진) 1.1배속 생성 및 정확히 ~15.0초 타이밍 정렬기."""
import difflib
import json
import re
import subprocess
import time
from pathlib import Path
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge\preview15")
AUD = EP / "audio"
REND = EP / "renders"
AUD.mkdir(parents=True, exist_ok=True)
REND.mkdir(parents=True, exist_ok=True)

lines = [l.strip() for l in (AUD / "lines.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
TXT = "\n".join(lines)
raw_mp3 = AUD / "_raw_sejin15.mp3"

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
        locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"]
    )
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
    pg.wait_for_timeout(5500)
    pg.keyboard.press("Escape")
    ed = pg.locator('[contenteditable="true"]').first
    ed.click(force=True)
    pg.wait_for_timeout(400)

    chip = pg.evaluate("""() => {
        const els = [...document.querySelectorAll('button, [role="button"]')];
        for (const e of els) {
            const r = e.getBoundingClientRect();
            if (r.x > 150 && r.x < 480 && r.y > 50 && r.y < 115 && e.innerText.trim().length > 0) {
                return {x: r.x + r.width/2, y: r.y + r.height/2, t: e.innerText.trim()};
            }
        }
        return {x: 250, y: 77, t: ''};
    }""")
    print("Chip:", chip["t"], flush=True)
    if "정보 전달 남성" not in chip["t"]:
        pg.mouse.click(chip["x"], chip["y"])
        pg.wait_for_timeout(1200)
        more = pg.get_by_text("음성 더 보기")
        if more.count():
            more.first.click()
            pg.wait_for_timeout(2400)
        exp = pg.get_by_text("탐색하기", exact=True)
        if exp.count():
            exp.first.click()
            pg.wait_for_timeout(1600)
        s_in = pg.locator('input[placeholder*="검색"]').first
        s_in.click()
        s_in.fill("정보 전달 남성")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(2600)
        card_box = pg.evaluate("""() => {
            const all = [...document.querySelectorAll('div, li, article')];
            let best = null;
            for (const el of all) {
                const r = el.getBoundingClientRect();
                if (r.width < 220 || r.width > 520 || r.height < 80 || r.height > 240 || r.y < 220) continue;
                const txt = (el.innerText || '').trim();
                if (txt.includes('정보 전달 남성') && txt.includes('세진')) {
                    if (!best || r.width * r.height < best.area) {
                        best = {x: r.x + r.width/2, y: r.y + r.height/2, rx: r.x, ry: r.y, rw: r.width, rh: r.height, area: r.width*r.height};
                    }
                }
            }
            return best;
        }""")
        assert card_box, "Could not find 정보 전달 남성 · 세진"
        pg.mouse.move(card_box["x"], card_box["y"])
        pg.wait_for_timeout(800)
        use_btns = pg.get_by_text("사용하기")
        for k in range(use_btns.count()):
            ub = use_btns.nth(k).bounding_box()
            if ub and card_box["rx"] - 30 <= ub["x"] <= card_box["rx"] + card_box["rw"] + 40 and card_box["ry"] - 20 <= ub["y"] <= card_box["ry"] + card_box["rh"] + 30:
                use_btns.nth(k).click()
                break
        pg.wait_for_timeout(1500)

    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    ed.click(force=True)
    pg.keyboard.press("Control+A")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    pg.keyboard.insert_text(TXT)
    pg.wait_for_timeout(1000)

    pg.get_by_text("음성 생성").first.click()
    t0 = time.time()
    pg.wait_for_timeout(6000)
    while time.time() - t0 < 90:
        if len(re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))) >= 2:
            break
        pg.wait_for_timeout(2000)
    pg.wait_for_timeout(1800)
    with pg.expect_download(timeout=45000) as dl:
        pg.mouse.click(592, 916)
    dl.value.save_as(str(raw_mp3))
    ctx.close()

SR = 48000
tempo = 1.18  # 4줄 전체가 정확히 ~15.0초 안에 타이트하게 들어오도록 미세 조율
pcm = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(raw_mp3), "-af", f"atempo={tempo}", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
    capture_output=True, check=True
).stdout
x = np.frombuffer(pcm, dtype=np.float32).copy()
dur = len(x) / SR

a16 = x[::3].copy()
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(a16, language="ko", word_timestamps=True, vad_filter=False, beam_size=5,
                           initial_prompt=" ".join(lines))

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
        p_i = max([k for k in known if k < i], default=None)
        q_i = min([k for k in known if k > i], default=None)
        if p_i is None:
            tm[i] = (tm[q_i][0], tm[q_i][0])
        elif q_i is None:
            tm[i] = (tm[p_i][1], tm[p_i][1])
        else:
            tt = tm[p_i][1] + (tm[q_i][0] - tm[p_i][1]) * (i - p_i) / (q_i - p_i)
            tm[i] = (tt, tt)

al = {}
for n, w, a, b in words:
    al.setdefault(n, []).append([tm[a][0], tm[b - 1][1], w])
print(f"Whisper raw: {''.join(rc)}")
print(f"글자 일치 {matched}/{len(sc)}")

hop = SR // 100
db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) + 1e-12 for i in range(0, len(x) - hop, hop)])))
silent = db < -45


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
            if run >= 14:
                out.append((cur, last + 1))
                cur, run = None, 0
    if cur is not None:
        out.append((cur, last + 1))
    return [(max(a, s / 100 - 0.045), min(b, e / 100 + 0.035)) for s, e in out] or [(a, b)]


fade = np.linspace(0, 1, int(0.008 * SR), dtype=np.float32)
buf = [np.zeros(int(0.04 * SR), dtype=np.float32)]
cur = 0.04
timing, check = [], []
for n, text in enumerate(lines, 1):
    segs_v = voiced(cuts[n - 1], cuts[n])
    tmap, lstart = [], cur
    for k, (s, e) in enumerate(segs_v):
        if k:
            buf.append(np.zeros(int(0.06 * SR), dtype=np.float32))
            cur += 0.06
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

    if n == 3:
        gap_after = 0.45  # "누가 밟냐 시발." 직후 0.45초 데드팬 무음 비트!
    elif n == 4:
        gap_after = max(0.18, round(15.05 - cur, 3)) if cur < 15.05 else 0.18
    else:
        gap_after = 0.06
    buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
    cur += gap_after

y_out = np.concatenate(buf)
sf.write(AUD / "narration.wav", y_out, SR)
(AUD / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "align_check.txt").write_text("\n".join(check), encoding="utf-8")
print("\n".join(check))
print(f"Total 15s preview duration: {len(y_out)/SR:.2f}s ({round(len(y_out)/SR*60)} frames @ 60fps)")
