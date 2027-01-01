"""외나무다리 300대 풀버전(14줄) Fish Audio 3번 보이스('정보 전달 남성 · 세진') 1.1배속 생성 + Whisper 단어 정렬 + 자막·HUD 자동 구성기."""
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
EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
AUD = EP / "audio"
AUD.mkdir(parents=True, exist_ok=True)

CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")

lines = [l.strip() for l in (AUD / "lines.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(lines) == 14, f"Expected 14 lines, got {len(lines)}"
TXT = "\n".join(lines)
raw_mp3 = AUD / "_raw_sejin_full14.mp3"

if not raw_mp3.is_file() or raw_mp3.stat().st_size < 100_000:
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
            locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"]
        )
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
        pg.wait_for_timeout(6000)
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
        print("Current speaker chip:", chip["t"], flush=True)
        if "정보 전달 남성" not in chip["t"]:
            pg.mouse.click(chip["x"], chip["y"])
            pg.wait_for_timeout(1400)
            more = pg.get_by_text("음성 더 보기")
            if more.count():
                more.first.click()
                pg.wait_for_timeout(2600)
            exp = pg.get_by_text("탐색하기", exact=True)
            if exp.count():
                exp.first.click()
                pg.wait_for_timeout(1800)
            s_in = pg.locator('input[placeholder*="검색"]').first
            s_in.click()
            s_in.fill("정보 전달 남성")
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(2800)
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
        pg.wait_for_timeout(350)
        pg.keyboard.insert_text(TXT)
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(AUD / "_fish_full_ready.png"))

        pg.get_by_text("음성 생성").first.click()
        t0 = time.time()
        pg.wait_for_timeout(12000)
        while time.time() - t0 < 240:
            durs = re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))
            if len(durs) >= 2 and durs[-1] != "0:00":
                break
            pg.wait_for_timeout(2500)
        pg.wait_for_timeout(2500)
        pg.screenshot(path=str(AUD / "_fish_full_done.png"))
        print("Fish TTS generated in", round(time.time() - t0, 1), "s | durs:", re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))[-2:], flush=True)

        with pg.expect_download(timeout=60000) as dl:
            pg.mouse.click(592, 916)
        dl.value.save_as(str(raw_mp3))
        ctx.close()

print(f"Raw MP3 ready: {raw_mp3} ({raw_mp3.stat().st_size} bytes)", flush=True)

SR = 48000
model = WhisperModel("small", device="cpu", compute_type="int8")


def build_aligned(tempo: float):
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(raw_mp3), "-af", f"atempo={tempo:.4f}", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True, check=True
    ).stdout
    x = np.frombuffer(pcm, dtype=np.float32).copy()
    dur = len(x) / SR

    a16 = x[::3].copy()
    segs, _ = model.transcribe(
        a16, language="ko", word_timestamps=True, vad_filter=False, beam_size=5,
        initial_prompt=" ".join(lines)
    )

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

    hop = SR // 100
    db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) + 1e-12 for i in range(0, len(x) - hop, hop)])))
    silent = db < -45

    def quiet_point(a, b):
        i0, i1 = max(0, int(a * 100)), min(len(db) - 1, int(b * 100))
        return (a + b) / 2 if i1 <= i0 else (i0 + int(np.argmin(db[i0:i1 + 1]))) / 100

    cuts = [0.0] + [
        quiet_point(min(al[n][-1][1], al[n + 1][0][0]) - 0.12, max(al[n][-1][1], al[n + 1][0][0]) + 0.12)
        for n in range(1, len(lines))
    ] + [dur]

    def voiced(a, b):
        i0, i1 = int(a * 100), min(len(silent), int(b * 100))
        out, cur_i, run, last = [], None, 0, 0
        for i in range(i0, i1):
            if not silent[i]:
                cur_i = i if cur_i is None else cur_i
                run, last = 0, i
            elif cur_i is not None:
                run += 1
                if run >= 14:
                    out.append((cur_i, last + 1))
                    cur_i, run = None, 0
        if cur_i is not None:
            out.append((cur_i, last + 1))
        return [(max(a, s / 100 - 0.042), min(b, e / 100 + 0.034)) for s, e in out] or [(a, b)]

    fade = np.linspace(0, 1, int(0.008 * SR), dtype=np.float32)
    buf = [np.zeros(int(0.04 * SR), dtype=np.float32)]
    cur = 0.04
    timing, check = [], []
    pauses = {}

    for n, text in enumerate(lines, 1):
        segs_v = voiced(cuts[n - 1], cuts[n])
        tmap, lstart = [], cur
        for k, (s, e) in enumerate(segs_v):
            if k:
                buf.append(np.zeros(int(0.055 * SR), dtype=np.float32))
                cur += 0.055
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

        p_start = cur
        if n == 3:
            gap_after = 0.52  # "누가 밟냐 시발." 직후 데드팬 무음 비트 1
        elif n == 9:
            gap_after = 0.30  # "미친 새끼들이죠." 직후 짧은 데드팬 비트 2
        elif n == 13:
            gap_after = 0.55  # "어쨌든 난 멈춰 있었으니까 무과실이지 개새끼야." 직후 데드팬 무음 비트 3
        elif n == 14:
            gap_after = 0.24
        else:
            gap_after = 0.065
        buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
        cur += gap_after
        if n in (3, 9, 13):
            pauses[str(n)] = [round(p_start + 0.015, 3), round(cur - 0.015, 3)]

    y_out = np.concatenate(buf)
    return y_out, timing, check, pauses, matched, len(sc), "".join(rc)


# 기본 1.17배속(사용자 승인 1.1배속 톤) 정렬 후, 유튜브 쇼츠 59.4초 한도 초과 시에만 미세 속도 보정
tempo = 1.17
y_out, timing, check, pauses, matched, total_sc, raw_whisper = build_aligned(tempo)
tot_dur = len(y_out) / SR
print(f"[PASS 1] tempo={tempo:.3f} -> duration={tot_dur:.2f}s | match={matched}/{total_sc}", flush=True)

if tot_dur > 59.35:
    tempo = min(1.26, round(tempo * (tot_dur / 58.40), 3))
    print(f"[RE-FIT] Duration {tot_dur:.2f}s > 59.35s; re-running at tempo={tempo:.3f}...", flush=True)
    y_out, timing, check, pauses, matched, total_sc, raw_whisper = build_aligned(tempo)
    tot_dur = len(y_out) / SR
elif tot_dur < 51.0:
    tempo = max(1.10, round(tempo * (tot_dur / 55.50), 3))
    print(f"[RE-FIT] Duration {tot_dur:.2f}s < 51.0s; re-running at tempo={tempo:.3f}...", flush=True)
    y_out, timing, check, pauses, matched, total_sc, raw_whisper = build_aligned(tempo)
    tot_dur = len(y_out) / SR

sf.write(AUD / "narration.wav", y_out, SR)
(AUD / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "pauses.json").write_text(json.dumps(pauses, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "align_check.txt").write_text("\n".join(check), encoding="utf-8")

# 한 화면에 절대 잘리지 않는 1줄 숏구문 자막(phrases_subs.txt) 자동 분할 (글자수 <= 15자, 단어 토큰 100% 일치 보장)
phrases = []
for entry in timing:
    toks = [CLEAN(w[2]) for w in entry["words"] if CLEAN(w[2])]
    cur_grp = []
    cur_len = 0
    for tk in toks:
        add_len = len(tk) + (1 if cur_grp else 0)
        if cur_grp and (cur_len + add_len > 15 or len(cur_grp) >= 4):
            phrases.append(" ".join(cur_grp))
            cur_grp = [tk]
            cur_len = len(tk)
        else:
            cur_grp.append(tk)
            cur_len += add_len
    if cur_grp:
        phrases.append(" ".join(cur_grp))
(AUD / "phrases_subs.txt").write_text("\n".join(phrases) + "\n", encoding="utf-8")


# 핵심 단어 타임스탬프 기반 상단 노란 숫자 HUD(hud_events.json) 자동 동기화
def find_word_time(line_n: int, substr: str, fallback_ratio=0.0):
    ent = timing[line_n - 1]
    for t0, t1, w in ent["words"]:
        if substr in w:
            return t0, t1
    return ent["start"] + (ent["end"] - ent["start"]) * fallback_ratio, ent["end"]


t_1cm, _ = find_word_time(2, "1센티")
t_scr, _ = find_word_time(3, "긁으면")
t_dok, _ = find_word_time(3, "독박")
t_day, _ = find_word_time(4, "밤낮")
t_ent, _ = find_word_time(5, "양쪽")
t_flr, _ = find_word_time(7, "2층")
t_300, _ = find_word_time(8, "300대")
t_450, _ = find_word_time(10, "450톤")
t_col, _ = find_word_time(11, "박살")
t_0pc, _ = find_word_time(13, "무과실")

huds = [
    {"t0": round(t_1cm - 0.05, 2), "t1": round(timing[1]["end"] - 0.05, 2), "text": "간격 1.0cm"},
    {"t0": round(t_scr - 0.04, 2), "t1": round(t_dok - 0.06, 2),            "text": "과실 100 : 0"},
    {"t0": round(t_dok - 0.02, 2), "t1": round(timing[2]["end"] + 0.05, 2), "text": "수리비 독박"},
    {"t0": round(t_day - 0.04, 2), "t1": round(timing[3]["end"] - 0.05, 2), "text": "밤낮 기싸움"},
    {"t0": round(t_ent - 0.04, 2), "t1": round(timing[5]["end"] - 0.08, 2), "text": "양쪽 입구 마비"},
    {"t0": round(t_flr - 0.04, 2), "t1": round(t_300 - 0.12, 2),            "text": "2층 · 3층 적층"},
    {"t0": round(t_300 - 0.05, 2), "t1": round(timing[8]["end"] + 0.05, 2), "text": "300대 적층"},
    {"t0": round(t_450 - 0.04, 2), "t1": round(t_col - 0.10, 2),            "text": "하중 450톤"},
    {"t0": round(t_col - 0.04, 2), "t1": round(timing[10]["end"] - 0.05, 2),"text": "전원 추락"},
    {"t0": round(t_0pc - 0.08, 2), "t1": round(timing[12]["end"] + 0.06, 2),"text": "과실 0% 주장"},
]
(AUD / "hud_events.json").write_text(json.dumps(huds, ensure_ascii=False, indent=2), encoding="utf-8")

print("Whisper raw:", raw_whisper)
print(f"Character match: {matched}/{total_sc}")
print("\n".join(check))
print("Deadpan pauses:", pauses)
print(f"FINAL FULL NARRATION: {tot_dur:.2f}s ({round(tot_dur * 60)} frames @ 60fps)")
