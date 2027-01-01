"""국도 좁은 골목길 8대 배경 전환 편 — Fish Audio S3 Pro 1.0배속 + 6종 욕설 감정([angry]+<forceful>) + 무정적 타이트 컷팅 + '시'/'개' 첫 음절 부분 삐소리(1000Hz) 합성기."""
import difflib
import json
import math
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\narrow_alley")
AUD = EP / "audio"
AUD.mkdir(parents=True, exist_ok=True)
SR = 48000

PLAIN_LINES = [
    "존나 좁아터진 국도 골목에서 반대편 차랑 딱 마주치면 어떻게 될까요?",
    "전봇대 사이로 비켜 가려다 사이드미러끼리 딱 1센티 남기고 멈췄는데요.",
    "먼저 꺾었다가 긁으면 독박인데 네가 먼저 빼 시발새끼야.",
    "문제는 뒤차들이 엉키며 바깥 4차선 국도 삼거리까지 통째로 막혔다는 겁니다.",
    "트럭들이 빵빵대며 차 빼라고 지랄을 해대도 둘 다 꿈쩍 안 하죠.",
    "밤새 폭우가 쏟아져도 버티는 이 미친새끼들 때문에 국도 위에서 배달 음식까지 시켜 먹는데요.",
    "성질 급한 덤프트럭 돼지새끼가 옆 논두렁으로 우회하려다 진흙탕에 처박히고,",
    "뒤차들까지 미끄러져 논바닥에 스무 대가 거꾸로 꽂혀 버립니다.",
    "결국 8킬로 뒤 고속도로 톨게이트까지 차 오백 대가 꽉 막혀 멈춰 서죠.",
    "양쪽에서 출동한 견인차 두 대마저 터널 한가운데서 마주쳐 비키라고 시발새끼야 싸우다 같이 멈춥니다.",
    "참다못해 불도저로 담벼락을 밀다가 골목 밑 하수관이 터지며 아스팔트가 싱크홀로 푹 꺼지는데요.",
    "6미터 구덩이에 추락한 폐차 속에서도 둘 다 끝까지 브레이크를 안 뗐대요.",
    "난 멈춰 있었으니 무과실이지 개새끼야.",
    "그러니 좁은 골목에서 맞은편 차가 안 비킬 때면 이런 게 궁금해지죠.",
]
assert len(PLAIN_LINES) == 14
(AUD / "lines.txt").write_text("\n".join(PLAIN_LINES) + "\n", encoding="utf-8")

TAGGED_LINES = [
    "[angry] <forceful>존나</forceful> [calm] 좁아터진 국도 골목에서 반대편 차랑 딱 마주치면 어떻게 될까요?",
    "전봇대 사이로 비켜 가려다 사이드미러끼리 딱 1센티 남기고 멈췄는데요.",
    "먼저 꺾었다가 긁으면 독박인데 네가 먼저 빼 [angry] <forceful>시발새끼야.</forceful>",
    "[calm] 문제는 뒤차들이 엉키며 바깥 4차선 국도 삼거리까지 통째로 막혔다는 겁니다.",
    "트럭들이 빵빵대며 차 빼라고 [angry] <forceful>지랄을</forceful> [calm] 해대도 둘 다 꿈쩍 안 하죠.",
    "밤새 폭우가 쏟아져도 버티는 이 [angry] <forceful>미친새끼들</forceful> [calm] 때문에 국도 위에서 배달 음식까지 시켜 먹는데요.",
    "성질 급한 덤프트럭 [angry] <forceful>돼지새끼가</forceful> [calm] 옆 논두렁으로 우회하려다 진흙탕에 처박히고,",
    "뒤차들까지 미끄러져 논바닥에 스무 대가 거꾸로 꽂혀 버립니다.",
    "결국 8킬로 뒤 고속도로 톨게이트까지 차 오백 대가 꽉 막혀 멈춰 서죠.",
    "양쪽에서 출동한 견인차 두 대마저 터널 한가운데서 마주쳐 비키라고 [angry] <forceful>시발새끼야</forceful> [calm] 싸우다 같이 멈춥니다.",
    "참다못해 불도저로 담벼락을 밀다가 골목 밑 하수관이 터지며 아스팔트가 싱크홀로 푹 꺼지는데요.",
    "6미터 구덩이에 추락한 폐차 속에서도 둘 다 끝까지 브레이크를 안 뗐대요.",
    "난 멈춰 있었으니 무과실이지 [angry] <forceful>개새끼야.</forceful>",
    "[calm] 그러니 좁은 골목에서 맞은편 차가 안 비킬 때면 이런 게 궁금해지죠.",
]
(AUD / "lines_tagged_s3pro.txt").write_text("\n".join(TAGGED_LINES) + "\n", encoding="utf-8")

raw_mp3 = AUD / "_raw_s3pro_alley14_1x.mp3"

if not raw_mp3.is_file() or raw_mp3.stat().st_size < 100_000:
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROF), channel="chrome", headless=True, viewport={"width": 1440, "height": 1000},
            locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"]
        )
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
        pg.wait_for_timeout(6000)
        pg.keyboard.press("Escape")

        if "정보 전달 남성" not in pg.inner_text("body"):
            chip = pg.evaluate("""() => {
                const els = [...document.querySelectorAll('button, [role="button"]')];
                for (const e of els) {
                    const r = e.getBoundingClientRect();
                    if (r.x > 150 && r.x < 480 && r.y > 50 && r.y < 115 && e.innerText.trim().length > 0) {
                        return {x: r.x + r.width/2, y: r.y + r.height/2};
                    }
                }
                return {x: 250, y: 77};
            }""")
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

        model_btn = pg.locator('button:has-text("Drama 3"), button:has-text("S3 Pro"), button:has-text("S2"), button:has-text("S1")').first
        if "S3 Pro" not in model_btn.inner_text():
            model_btn.click()
            pg.wait_for_timeout(1000)
            pg.get_by_text("S3 Pro").first.click()
            pg.wait_for_timeout(1000)
        print("Verified model:", model_btn.inner_text().replace("\n", " "), flush=True)
        assert "S3 Pro" in model_btn.inner_text()

        norm_row = pg.evaluate("""() => {
            const els = [...document.querySelectorAll('div, label, span')];
            for (const el of els) {
                if ((el.innerText || '').trim() === '음량 정규화') {
                    const r = el.getBoundingClientRect();
                    return {y: r.y + r.height/2};
                }
            }
            return null;
        }""")
        if norm_row:
            on_btns = pg.get_by_text("켬", exact=True)
            for k in range(on_btns.count()):
                b = on_btns.nth(k).bounding_box()
                if b and abs((b["y"] + b["height"] / 2) - norm_row["y"]) < 24:
                    on_btns.nth(k).click()
                    pg.wait_for_timeout(400)
                    break

        ed = pg.locator('[contenteditable="true"]').first
        ed.click(force=True)
        pg.keyboard.press("Control+A")
        pg.keyboard.press("Delete")
        pg.wait_for_timeout(350)
        pg.keyboard.insert_text("\n".join(TAGGED_LINES))
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(AUD / "_s3pro_alley14_editor.png"))
        print("HTML tags count:", ed.inner_html().count("special-node"), ed.inner_html().count("performance-span"), flush=True)

        pg.get_by_text("음성 생성").first.click()
        t0 = time.time()
        pg.wait_for_timeout(12000)
        while time.time() - t0 < 240:
            durs = re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))
            if len(durs) >= 2 and durs[-1] != "0:00":
                break
            pg.wait_for_timeout(2500)
        pg.wait_for_timeout(2500)
        pg.screenshot(path=str(AUD / "_s3pro_alley14_done.png"))
        print("S3 Pro TTS done in", round(time.time() - t0, 1), "s", flush=True)

        bottom_btns = pg.evaluate("""() => {
            return [...document.querySelectorAll('button')].map(b => {
                const r = b.getBoundingClientRect();
                return {x: r.x + r.width/2, y: r.y + r.height/2, w: r.width, h: r.height, t: (b.innerText||'').trim()};
            }).filter(b => b.y > 900 && b.w > 20 && b.w < 60 && b.t === '');
        }""")
        with pg.expect_download(timeout=60000) as dl:
            if bottom_btns:
                pg.mouse.click(bottom_btns[-1]["x"], bottom_btns[-1]["y"])
            else:
                pg.mouse.click(592, 916)
        dl.value.save_as(str(raw_mp3))
        ctx.close()

print(f"Saved S3 Pro MP3: {raw_mp3} ({raw_mp3.stat().st_size} bytes)", flush=True)

# 1.0배속 48kHz PCM 변환 & Whisper 단어 정렬
pcm = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", str(raw_mp3), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
    capture_output=True, check=True
).stdout
x = np.frombuffer(pcm, dtype=np.float32).copy()
dur = len(x) / SR

a16 = x[::3].copy()
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(
    a16, language="ko", word_timestamps=True, vad_filter=False, beam_size=5,
    initial_prompt=" ".join(PLAIN_LINES)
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

raw_trans = "".join(rc)
print("Whisper transcript:", raw_trans, flush=True)
for leaked in ("angry", "forceful", "calm", "화남"):
    assert leaked not in raw_trans.lower(), f"TAG LEAKED: {leaked}"

sc, words = [], []
for n, t in enumerate(PLAIN_LINES, 1):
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
    # 첫 음절(글자) 자체의 정렬 구간 [tm[a][0], tm[a][1]] 도 함께 기록!
    al.setdefault(n, []).append([tm[a][0], tm[b - 1][1], w, tm[a][0], tm[a][1]])
print(f"Character match: {matched}/{len(sc)}", flush=True)

# ★ 핵심 개선 1: 욕설 뒤 정적 & 문장 사이 무음 공백 완전 제거! (모든 숨·무음 0.03s 칼컷) ★
hop = SR // 100
db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) + 1e-12 for i in range(0, len(x) - hop, hop)])))
silent = db < -43


def quiet_point(a, b):
    i0, i1 = max(0, int(a * 100)), min(len(db) - 1, int(b * 100))
    return (a + b) / 2 if i1 <= i0 else (i0 + int(np.argmin(db[i0:i1 + 1]))) / 100


cuts = [0.0] + [
    quiet_point(min(al[n][-1][1], al[n + 1][0][0]) - 0.10, max(al[n][-1][1], al[n + 1][0][0]) + 0.10)
    for n in range(1, len(PLAIN_LINES))
] + [dur]


def voiced_tight(a, b):
    i0, i1 = int(a * 100), min(len(silent), int(b * 100))
    out, cur_i, run, last = [], None, 0, 0
    for i in range(i0, i1):
        if not silent[i]:
            cur_i = i if cur_i is None else cur_i
            run, last = 0, i
        elif cur_i is not None:
            run += 1
            if run >= 11:  # 0.11s 이상 늘어지는 문장 내부 공백도 즉시 압축!
                out.append((cur_i, last + 1))
                cur_i, run = None, 0
    if cur_i is not None:
        out.append((cur_i, last + 1))
    return [(max(a, s / 100 - 0.028), min(b, e / 100 + 0.024)) for s, e in out] or [(a, b)]


fade = np.linspace(0, 1, int(0.006 * SR), dtype=np.float32)
buf = [np.zeros(int(0.02 * SR), dtype=np.float32)]
cur = 0.02
timing, check = [], []
syl1_candidates = []

for n, text in enumerate(PLAIN_LINES, 1):
    segs_v = voiced_tight(cuts[n - 1], cuts[n])
    tmap, lstart = [], cur
    for k, (s, e) in enumerate(segs_v):
        if k:
            buf.append(np.zeros(int(0.028 * SR), dtype=np.float32))
            cur += 0.028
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

    ws = []
    for s, e, w, c0_s, c0_e in al[n]:
        rs, re_t = round(remap(s), 3), round(remap(e), 3)
        rc0_s, rc0_e = round(remap(c0_s), 3), round(remap(c0_e), 3)
        ws.append([rs, re_t, w])
        clean_w = re.sub(r"[^가-힣]", "", w)
        if clean_w.startswith("시발새끼") or clean_w.startswith("개새끼"):
            syl1_candidates.append({
                "line": n,
                "word": clean_w,
                "syl": clean_w[0],
                "w_start": rs,
                "w_end": re_t,
                "c0_start": rc0_s,
                "c0_end": rc0_e,
            })

    timing.append({"n": n, "text": text, "start": round(lstart, 3), "end": round(cur, 3), "words": ws})
    check.append(f"{n} {lstart:.2f}-{cur:.2f} " + " | ".join(f"{w}@{s}-{e}" for s, e, w in ws))

    # ★ 욕설 뒤 포함 모든 문장 간격을 0.032초(무정적 논스톱)로 고정! 마지막 클로징만 0.12초 여운 ★
    gap_after = 0.12 if n == len(PLAIN_LINES) else 0.032
    buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
    cur += gap_after

y_clean = np.concatenate(buf)
sf.write(AUD / "narration_clean.wav", y_clean, SR)

# ★ 핵심 개선 2: '시발새끼야'의 '시' / '개새끼야'의 '개' 딱 첫 1음절에만 정밀 1000Hz 방송 삐소리 삽입! ★
y_bleep = y_clean.copy()
bleep_events = []

for ev in syl1_candidates:
    ws_t, we_t = ev["w_start"], ev["w_end"]
    n_syls = len(ev["word"])  # 시발새끼야=5음절, 개새끼야=4음절
    w_dur = max(0.35, we_t - ws_t)

    # 단어 시작점 주변 실제 발성 온셋(onset) 탐색 후 첫 자음 파열/마찰 골짜기(음절 1->2 경계) 검출!
    i_search0 = max(0, int((ws_t - 0.035) * SR))
    i_search1 = min(len(y_bleep), int((we_t + 0.02) * SR))
    seg = np.abs(y_bleep[i_search0:i_search1])
    win_ms = int(0.004 * SR)
    env = np.convolve(seg, np.ones(win_ms) / max(1, win_ms), mode="same")
    pk = float(np.max(env)) if len(env) else 0.1
    onset_rel = int(np.argmax(env > pk * 0.10)) if pk > 1e-4 else int(0.035 * SR)
    b_start = (i_search0 + onset_rel) / SR

    # 첫 음절 예상 길이: 전체 단어 길이의 1/n_syls (약 0.11~0.16s). [0.095s .. 0.185s] 구간의 에너지 골짜기(다음 자음 폐쇄 구간) 탐색!
    expected_s1 = min(0.165, max(0.115, w_dur / n_syls))
    v0 = min(len(y_bleep) - 1, int((b_start + max(0.090, expected_s1 - 0.035)) * SR))
    v1 = min(len(y_bleep), int((b_start + min(0.195, expected_s1 + 0.035)) * SR))
    if v1 > v0 + 10:
        seg_v = np.convolve(np.abs(y_bleep[v0:v1]), np.ones(win_ms) / max(1, win_ms), mode="same")
        valley_idx = v0 + int(np.argmin(seg_v))
        b_end = valley_idx / SR
    else:
        b_end = b_start + expected_s1

    i0 = max(0, int(round(b_start * SR)))
    i1 = min(len(y_bleep), int(round(b_end * SR)))
    n_b = i1 - i0
    assert n_b > int(0.08 * SR), f"Bleep too short: {ev}"

    # 첫 음절 원음만 -34dB 뮤트하고 방송 예능 표준 1000Hz(+3000Hz 배음 살짝) '삐-' 톤 합성!
    # 나머지 '-발새끼야!' / '-새끼야!' 는 100% 생생하게 그대로 터져 나옴!
    t_vec = np.arange(n_b, dtype=np.float32) / SR
    tone = 0.24 * np.sin(2.0 * math.pi * 1000.0 * t_vec) + 0.025 * np.sin(2.0 * math.pi * 3000.0 * t_vec)
    ramp = min(int(0.004 * SR), n_b // 4)
    if ramp > 1:
        w_env = np.ones(n_b, dtype=np.float32)
        w_env[:ramp] = np.linspace(0.0, 1.0, ramp, dtype=np.float32)
        w_env[-ramp:] = np.linspace(1.0, 0.0, ramp, dtype=np.float32)
        tone *= w_env

    y_bleep[i0:i1] = y_bleep[i0:i1] * 0.02 + tone
    rem_dur = round(we_t - b_end, 3)
    ev_out = {
        **ev,
        "bleep_start": round(b_start, 3),
        "bleep_end": round(b_end, 3),
        "bleep_ms": round((b_end - b_start) * 1000, 1),
        "unbleeped_tail_s": rem_dur,
    }
    bleep_events.append(ev_out)
    print(f"[PARTIAL BLEEP] Line {ev['line']} '{ev['word']}' -> '{ev['syl']}' bleeped @ {b_start:.3f}..{b_end:.3f}s ({ev_out['bleep_ms']}ms), remaining '{ev['word'][1:]}' audible for {rem_dur:.3f}s!", flush=True)

assert len(bleep_events) == 3, f"Expected 3 partial bleeps (2x 시발새끼야, 1x 개새끼야), got {len(bleep_events)}"

tot_dur = len(y_bleep) / SR
sf.write(AUD / "narration.wav", y_bleep, SR)
(AUD / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "bleep_events.json").write_text(json.dumps(bleep_events, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "align_check.txt").write_text("\n".join(check), encoding="utf-8")

phrases = [
    "존나 좁아터진 국도 골목에서",
    "반대편 차랑 딱 마주치면",
    "어떻게 될까요",
    "전봇대 사이로 비켜 가려다",
    "사이드미러끼리 딱 1센티 남기고",
    "멈췄는데요",
    "먼저 꺾었다가 긁으면 독박인데",
    "네가 먼저 빼 시발새끼야",
    "문제는 뒤차들이 엉키며",
    "바깥 4차선 국도 삼거리까지",
    "통째로 막혔다는 겁니다",
    "트럭들이 빵빵대며",
    "차 빼라고 지랄을 해대도",
    "둘 다 꿈쩍 안 하죠",
    "밤새 폭우가 쏟아져도 버티는",
    "이 미친새끼들 때문에",
    "국도 위에서 배달 음식까지 시켜 먹는데요",
    "성질 급한 덤프트럭 돼지새끼가",
    "옆 논두렁으로 우회하려다",
    "진흙탕에 처박히고",
    "뒤차들까지 미끄러져",
    "논바닥에 스무 대가 거꾸로 꽂혀 버립니다",
    "결국 8킬로 뒤 고속도로 톨게이트까지",
    "차 오백 대가 꽉 막혀 멈춰 서죠",
    "양쪽에서 출동한 견인차 두 대마저",
    "터널 한가운데서 마주쳐",
    "비키라고 시발새끼야 싸우다 같이 멈춥니다",
    "참다못해 불도저로 담벼락을 밀다가",
    "골목 밑 하수관이 터지며",
    "아스팔트가 싱크홀로 푹 꺼지는데요",
    "6미터 구덩이에 추락한 폐차 속에서도",
    "둘 다 끝까지 브레이크를 안 뗐대요",
    "난 멈춰 있었으니",
    "무과실이지 개새끼야",
    "그러니 좁은 골목에서",
    "맞은편 차가 안 비킬 때면",
    "이런 게 궁금해지죠",
]
(AUD / "phrases_subs.txt").write_text("\n".join(phrases) + "\n", encoding="utf-8")


def fw(ln, sub):
    for t0, t1, w in timing[ln - 1]["words"]:
        if sub in w:
            return t0, t1
    return timing[ln - 1]["start"], timing[ln - 1]["end"]


huds = [
    {"t0": round(fw(2, "1센티")[0] - 0.05, 2), "t1": round(timing[1]["end"], 2),      "text": "간격 1.0cm"},
    {"t0": round(fw(3, "긁으면")[0] - 0.04, 2), "t1": round(timing[2]["end"], 2),     "text": "과실 100 : 0"},
    {"t0": round(fw(4, "4차선")[0] - 0.05, 2), "t1": round(timing[4]["end"], 2),      "text": "4차선 국도 마비"},
    {"t0": round(fw(6, "폭우")[0] - 0.05, 2),  "t1": round(timing[5]["end"], 2),      "text": "밤샘 우천 대치"},
    {"t0": round(fw(8, "스무")[0] - 0.08, 2),  "t1": round(timing[7]["end"], 2),      "text": "논바닥 20대 추락"},
    {"t0": round(fw(9, "8킬로")[0] - 0.04, 2), "t1": round(timing[8]["end"], 2),      "text": "8km · 500대 고립"},
    {"t0": round(fw(10, "견인차")[0] - 0.04, 2),"t1": round(timing[9]["end"], 2),     "text": "출동 렉카도 고립"},
    {"t0": round(fw(11, "싱크홀")[0] - 0.15, 2),"t1": round(timing[11]["end"], 2),    "text": "지하 6m 싱크홀"},
    {"t0": round(fw(13, "무과실")[0] - 0.08, 2),"t1": round(timing[12]["end"], 2),    "text": "과실 0% 주장"},
]
(AUD / "hud_events.json").write_text(json.dumps(huds, ensure_ascii=False, indent=2), encoding="utf-8")

print("\n".join(check))
print(f"FINAL NARROW ALLEY S3 PRO 1.0x NARRATION (ZERO DEAD SILENCE + PARTIAL BLEEPS): {tot_dur:.2f}s ({round(tot_dur * 30)} frames @ 30fps)")
