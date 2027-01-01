"""여친 3D 레이저 스캐너 안경 편(11줄) — Fish Audio S3 Pro 1.0배속 + 감정 연기 + 무정적 타이트 컷팅 + '개새끼야' 첫 글자 '개' 1000Hz 부분 삐소리 생성기."""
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
EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\gf_scanner")
AUD = EP / "audio"
AUD.mkdir(parents=True, exist_ok=True)
SR = 48000

PLAIN_LINES = [
    "만약 데이트하러 나온 여친이 갑자기 눈을 가늘게 뜨고, 오빠 나 오늘 뭐 달라진 거 없어라고 물어본다면?",
    "여기서 3초 안에 정답 못 맞히면 그날 데이트는 바로 지옥행입니다. 솔직히 어제랑 존나 똑같은데 뭘 맞히라는 거야 시발.",
    "인간의 눈으론 어림도 없으니 과학의 힘을 빌려봅시다. 먼저 평범해 보이는 뿔테 안경테 속에 군용 정찰 위성에 들어가는 초정밀 3차원 레이저 스캐너를 심어 둡니다.",
    "여친이 질문을 던지는 즉시 눈에 안 보이는 적외선 수만 줄기가 여친의 머리끝부터 발끝까지 0.1밀리 단위로 싹 다 스캔하죠.",
    "스캔한 데이터는 실시간으로 집에 숨겨둔 슈퍼컴퓨터로 전송돼서, 어제 찍어둔 여친 데이터와 머리카락 십만 가닥을 하나씩 대조하기 시작합니다.",
    "화장 색깔부터 속눈썹 각도까지 초당 오만 개씩 비교하다 보면 마침내 찾아냅니다. 왼쪽 앞머리 끝을 2밀리 잘랐다는 걸 0.5초 만에 골전도 이어폰으로 불러주죠.",
    "그대로 읊어주면 여친이 어머 오빠 어떻게 알았어 하며 감동받는데, 이 정도면 노벨 평화상 줘야 되는 거 아닙니까?",
    "근데 계산량이 너무 많아서 안경 배터리가 과열되더니, 마지막 분석 결과가 이어폰 대신 바깥 스피커로 크게 터져 나와 버립니다.",
    "어제보다 체중 1.8킬로 증가, 어젯밤 야식으로 족발 처먹은 확률 99프로라고 카페 전체에 울려 퍼지죠. 기계가 눈치가 없네 젠장.",
    "결국 앞머리 2밀리 맞히고 뺨을 맞았으니 본전도 못 찾았네요. 내 슈퍼컴퓨터 값 물어내 개새끼야.",
    "그러니 애인이 뭐 달라진 거 없냐고 물어볼 때면 이런 게 궁금해지죠.",
]
assert len(PLAIN_LINES) == 11
(AUD / "lines.txt").write_text("\n".join(PLAIN_LINES) + "\n", encoding="utf-8")

TAGGED_LINES = [
    "[calm] 만약 데이트하러 나온 여친이 갑자기 눈을 가늘게 뜨고, 오빠 나 오늘 뭐 달라진 거 없어라고 물어본다면?",
    "여기서 3초 안에 정답 못 맞히면 그날 데이트는 바로 지옥행입니다. 솔직히 어제랑 [angry] <forceful>존나</forceful> 똑같은데 뭘 맞히라는 거야 <forceful>시발.</forceful>",
    "[calm] 인간의 눈으론 어림도 없으니 과학의 힘을 빌려봅시다. 먼저 평범해 보이는 뿔테 안경테 속에 군용 정찰 위성에 들어가는 초정밀 3차원 레이저 스캐너를 심어 둡니다.",
    "여친이 질문을 던지는 즉시 눈에 안 보이는 적외선 수만 줄기가 여친의 머리끝부터 발끝까지 0.1밀리 단위로 싹 다 스캔하죠.",
    "스캔한 데이터는 실시간으로 집에 숨겨둔 슈퍼컴퓨터로 전송돼서, 어제 찍어둔 여친 데이터와 머리카락 십만 가닥을 하나씩 대조하기 시작합니다.",
    "화장 색깔부터 속눈썹 각도까지 초당 오만 개씩 비교하다 보면 마침내 찾아냅니다. 왼쪽 앞머리 끝을 2밀리 잘랐다는 걸 0.5초 만에 골전도 이어폰으로 불러주죠.",
    "그대로 읊어주면 여친이 어머 오빠 어떻게 알았어 하며 감동받는데, 이 정도면 노벨 평화상 줘야 되는 거 아닙니까?",
    "근데 계산량이 너무 많아서 안경 배터리가 과열되더니, 마지막 분석 결과가 이어폰 대신 바깥 스피커로 크게 터져 나와 버립니다.",
    "<forceful>어제보다 체중 1.8킬로 증가, 어젯밤 야식으로 족발 처먹은 확률 99프로</forceful>라고 카페 전체에 울려 퍼지죠. 기계가 눈치가 없네 [angry] <forceful>젠장.</forceful>",
    "[calm] 결국 앞머리 2밀리 맞히고 뺨을 맞았으니 본전도 못 찾았네요. 내 슈퍼컴퓨터 값 물어내 [angry] <forceful>개새끼야.</forceful>",
    "[calm] 그러니 애인이 뭐 달라진 거 없냐고 물어볼 때면 이런 게 궁금해지죠.",
]
(AUD / "lines_tagged_s3pro.txt").write_text("\n".join(TAGGED_LINES) + "\n", encoding="utf-8")

raw_mp3 = AUD / "_raw_s3pro_gf11_1x.mp3"

def _fetch_mp3():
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

        # 이미 방금 생성된 테이크가 기록 탭 맨 위에 있으면 0크레딧 즉시 다운로드!
        pg.get_by_text("기록", exact=True).first.click()
        pg.wait_for_timeout(2500)
        hist_txt = pg.inner_text("body")
        if "데이트하러 나온 여친이" in hist_txt:
            with pg.expect_download(timeout=60000) as dl:
                pg.locator('button[aria-label="다운로드"]').first.click()
            dl.value.save_as(str(raw_mp3))
            ctx.close()
            return

        pg.get_by_text("설정", exact=True).first.click()
        pg.wait_for_timeout(800)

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
        pg.screenshot(path=str(AUD / "_s3pro_gf11_editor.png"))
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
        pg.screenshot(path=str(AUD / "_s3pro_gf11_done.png"))
        print("S3 Pro TTS done in", round(time.time() - t0, 1), "s", flush=True)

        pg.get_by_text("기록", exact=True).first.click()
        pg.wait_for_timeout(2500)
        with pg.expect_download(timeout=60000) as dl:
            pg.locator('button[aria-label="다운로드"]').first.click()
        dl.value.save_as(str(raw_mp3))
        ctx.close()


if not raw_mp3.is_file() or raw_mp3.stat().st_size < 100_000:
    _fetch_mp3()

print(f"Saved S3 Pro MP3: {raw_mp3} ({raw_mp3.stat().st_size} bytes)", flush=True)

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
    al.setdefault(n, []).append([tm[a][0], tm[b - 1][1], w, tm[a][0], tm[a][1]])
print(f"Character match: {matched}/{len(sc)}", flush=True)

# 무정적 타이트 컷팅 (모든 욕설 뒤 및 문장 사이 어색한 공백 0.03s 칼컷)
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
            if run >= 11:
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
        if clean_w.startswith("개새끼") or clean_w.startswith("시발새끼"):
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

    gap_after = 0.12 if n == len(PLAIN_LINES) else 0.032
    buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
    cur += gap_after

y_clean = np.concatenate(buf)
sf.write(AUD / "narration_clean.wav", y_clean, SR)

# '개새끼야' 첫 글자 '개' 1음절에만 1000Hz 방송 '삐-' 삽입 -> 뒤의 '-새끼야!'는 생생하게 터짐!
y_bleep = y_clean.copy()
bleep_events = []

for ev in syl1_candidates:
    ws_t, we_t = ev["w_start"], ev["w_end"]
    n_syls = len(ev["word"])
    w_dur = max(0.35, we_t - ws_t)

    i_search0 = max(0, int((ws_t - 0.035) * SR))
    i_search1 = min(len(y_bleep), int((we_t + 0.02) * SR))
    seg = np.abs(y_bleep[i_search0:i_search1])
    win_ms = int(0.004 * SR)
    env = np.convolve(seg, np.ones(win_ms) / max(1, win_ms), mode="same")
    pk = float(np.max(env)) if len(env) else 0.1
    onset_rel = int(np.argmax(env > pk * 0.10)) if pk > 1e-4 else int(0.035 * SR)
    b_start = (i_search0 + onset_rel) / SR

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

assert len(bleep_events) == 1, f"Expected 1 partial bleep on 개새끼야, got {bleep_events}"

tot_dur = len(y_bleep) / SR
sf.write(AUD / "narration.wav", y_bleep, SR)
(AUD / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "bleep_events.json").write_text(json.dumps(bleep_events, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "align_check.txt").write_text("\n".join(check), encoding="utf-8")

phrases = [
    "만약 데이트하러 나온 여친이",
    "갑자기 눈을 가늘게 뜨고",
    "오빠 나 오늘 뭐 달라진 거 없어라고 물어본다면",
    "여기서 3초 안에 정답 못 맞히면",
    "그날 데이트는 바로 지옥행입니다",
    "솔직히 어제랑 존나 똑같은데",
    "뭘 맞히라는 거야 시발",
    "인간의 눈으론 어림도 없으니",
    "과학의 힘을 빌려봅시다",
    "먼저 평범해 보이는 뿔테 안경테 속에",
    "군용 정찰 위성에 들어가는",
    "초정밀 3차원 레이저 스캐너를 심어 둡니다",
    "여친이 질문을 던지는 즉시",
    "눈에 안 보이는 적외선 수만 줄기가",
    "여친의 머리끝부터 발끝까지",
    "0.1밀리 단위로 싹 다 스캔하죠",
    "스캔한 데이터는 실시간으로",
    "집에 숨겨둔 슈퍼컴퓨터로 전송돼서",
    "어제 찍어둔 여친 데이터와",
    "머리카락 십만 가닥을 하나씩 대조하기 시작합니다",
    "화장 색깔부터 속눈썹 각도까지",
    "초당 오만 개씩 비교하다 보면 마침내 찾아냅니다",
    "왼쪽 앞머리 끝을 2밀리 잘랐다는 걸",
    "0.5초 만에 골전도 이어폰으로 불러주죠",
    "그대로 읊어주면 여친이",
    "어머 오빠 어떻게 알았어 하며 감동받는데",
    "이 정도면 노벨 평화상 줘야 되는 거 아닙니까",
    "근데 계산량이 너무 많아서",
    "안경 배터리가 과열되더니",
    "마지막 분석 결과가 이어폰 대신",
    "바깥 스피커로 크게 터져 나와 버립니다",
    "어제보다 체중 1.8킬로 증가",
    "어젯밤 야식으로 족발 처먹은 확률 99프로라고",
    "카페 전체에 울려 퍼지죠",
    "기계가 눈치가 없네 젠장",
    "결국 앞머리 2밀리 맞히고 뺨을 맞았으니",
    "본전도 못 찾았네요",
    "내 슈퍼컴퓨터 값 물어내 개새끼야",
    "그러니 애인이 뭐 달라진 거 없냐고",
    "물어볼 때면 이런 게 궁금해지죠",
]
(AUD / "phrases_subs.txt").write_text("\n".join(phrases) + "\n", encoding="utf-8")


def fw(ln, sub):
    for t0, t1, w in timing[ln - 1]["words"]:
        if sub in w:
            return t0, t1
    return timing[ln - 1]["start"], timing[ln - 1]["end"]


huds = [
    {"t0": round(fw(2, "3초")[0] - 0.04, 2),      "t1": round(timing[1]["end"], 2),      "text": "제한시간 3.0초"},
    {"t0": round(fw(3, "정찰")[0] - 0.05, 2),     "t1": round(timing[2]["end"], 2),      "text": "군용 3D 스캐너"},
    {"t0": round(fw(4, "0.1밀리")[0] - 0.08, 2),  "t1": round(timing[3]["end"], 2),      "text": "오차 0.1mm 스캔"},
    {"t0": round(fw(5, "십만")[0] - 0.08, 2),     "t1": round(timing[4]["end"], 2),      "text": "머리카락 100,000가닥"},
    {"t0": round(fw(6, "2밀리")[0] - 0.08, 2),    "t1": round(timing[5]["end"], 2),      "text": "앞머리 -2.0mm 검출"},
    {"t0": round(fw(8, "과열")[0] - 0.08, 2),     "t1": round(timing[7]["end"], 2),      "text": "배터리 과열 오작동"},
    {"t0": round(fw(9, "1.8킬로")[0] - 0.06, 2),  "t1": round(fw(9, "족발")[0] - 0.08, 2),"text": "체중 +1.8kg 증가"},
    {"t0": round(fw(9, "족발")[0] - 0.04, 2),     "t1": round(timing[8]["end"], 2),      "text": "야식 족발 99%"},
]
(AUD / "hud_events.json").write_text(json.dumps(huds, ensure_ascii=False, indent=2), encoding="utf-8")

print("\n".join(check))
print(f"FINAL GF SCANNER S3 PRO 1.0x NARRATION: {tot_dur:.2f}s ({round(tot_dur * 30)} frames @ 30fps)")
