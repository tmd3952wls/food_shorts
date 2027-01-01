"""Fish Audio 'S3 Pro' 모델 + 1.0배속(원본 속도) + 욕설마다 감정([angry] + <forceful>) 적용 오프닝 내레이션 생성 및 정밀 정렬기."""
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
EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge\preview_s3pro_1x")
AUD = EP / "audio"
REND = EP / "renders"
AUD.mkdir(parents=True, exist_ok=True)
REND.mkdir(parents=True, exist_ok=True)

# 자막·정렬용 순수 원문 대사 (4줄)
PLAIN_LINES = [
    "존나 좁아터진 외나무다리에서 반대편 차랑 딱 마주치면 어떻게 될까요?",
    "아슬아슬하게 비켜 가려다 사이드미러끼리 딱 1센티 남기고 멈춰 섰는데요.",
    "먼저 움직였다가 긁으면 독박인데 누가 밟냐 시발.",
    "결국 둘 다 밤낮없이 시동도 안 끄고 존나 버티기 시작합니다.",
]

# Fish Audio S3 Pro 전용 연기·감정 태그 대본 (욕설마다 화남/힘차게 감정 부여 후 해설 톤 복귀!)
TAGGED_LINES = [
    "[angry] <forceful>존나</forceful> [calm] 좁아터진 외나무다리에서 반대편 차랑 딱 마주치면 어떻게 될까요?",
    "아슬아슬하게 비켜 가려다 사이드미러끼리 딱 1센티 남기고 멈춰 섰는데요.",
    "먼저 움직였다가 긁으면 독박인데 누가 밟냐 [angry] <forceful>시발.</forceful>",
    "[calm] 결국 둘 다 밤낮없이 시동도 안 끄고 [angry] <forceful>존나</forceful> [calm] 버티기 시작합니다.",
]

(AUD / "lines.txt").write_text("\n".join(PLAIN_LINES) + "\n", encoding="utf-8")
(AUD / "lines_tagged_s3pro.txt").write_text("\n".join(TAGGED_LINES) + "\n", encoding="utf-8")

raw_mp3 = AUD / "_raw_s3pro_1x.mp3"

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

    # 1) 화자 확인: 정보 전달 남성 · 세진
    body0 = pg.inner_text("body")
    if "정보 전달 남성" not in body0:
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

    # 2) 모델: 반드시 'Fish Audio S3 Pro' 선택 확인!
    model_btn = pg.locator('button:has-text("Drama 3"), button:has-text("S3 Pro"), button:has-text("S2"), button:has-text("S1")').first
    cur_model_txt = model_btn.inner_text()
    print("Initial model button:", cur_model_txt.replace("\n", " "), flush=True)
    if "S3 Pro" not in cur_model_txt:
        model_btn.click()
        pg.wait_for_timeout(1000)
        pg.get_by_text("S3 Pro").first.click()
        pg.wait_for_timeout(1000)
    print("Verified model button:", model_btn.inner_text().replace("\n", " "), flush=True)
    assert "S3 Pro" in model_btn.inner_text(), "Failed to select S3 Pro!"

    # 3) 사용자 스크린샷 동일 설정: 음량 정규화 '켬' 클릭 (속도 1x 유지)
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

    # 4) 감정 태그 대본 입력
    ed = pg.locator('[contenteditable="true"]').first
    ed.click(force=True)
    pg.keyboard.press("Control+A")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    pg.keyboard.insert_text("\n".join(TAGGED_LINES))
    pg.wait_for_timeout(1200)
    pg.screenshot(path=str(AUD / "_s3pro_editor_ready.png"))
    print("Editor HTML preview:", ed.inner_html()[:600], flush=True)

    # 5) 1.0x 원본 음성 생성 및 다운로드
    pg.get_by_text("음성 생성").first.click()
    t0 = time.time()
    pg.wait_for_timeout(6000)
    while time.time() - t0 < 120:
        durs = re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))
        if len(durs) >= 2 and durs[-1] != "0:00":
            break
        pg.wait_for_timeout(2000)
    pg.wait_for_timeout(2000)
    pg.screenshot(path=str(AUD / "_s3pro_generated.png"))
    print("S3 Pro TTS done in", round(time.time() - t0, 1), "s | durs:", re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))[-2:], flush=True)

    # 하단 플레이어 다운로드 아이콘 클릭 (좌표 또는 다운로드 버튼 탐색)
    dl_btn = pg.evaluate("""() => {
        const btns = [...document.querySelectorAll('button')];
        for (const b of btns) {
            const r = b.getBoundingClientRect();
            const al = (b.getAttribute('aria-label') || b.getAttribute('title') || '').toLowerCase();
            if (r.y > 880 && (al.includes('download') || al.includes('다운로드'))) {
                return {x: r.x + r.width/2, y: r.y + r.height/2, label: al};
            }
        }
        return null;
    }""")
    with pg.expect_download(timeout=45000) as dl:
        if dl_btn:
            pg.mouse.click(dl_btn["x"], dl_btn["y"])
        else:
            # 1440x1000 뷰포트 하단 플레이어 다운로드 아이콘 스캔
            bottom_btns = pg.evaluate("""() => {
                return [...document.querySelectorAll('button')].map(b => {
                    const r = b.getBoundingClientRect();
                    return {x: r.x + r.width/2, y: r.y + r.height/2, w: r.width, h: r.height, t: (b.innerText||'').trim()};
                }).filter(b => b.y > 900 && b.w > 20 && b.w < 60 && b.t === '');
            }""")
            print("Bottom icon buttons:", bottom_btns, flush=True)
            if bottom_btns:
                # 보통 재생(좌측) 다음 우측 아이콘이 다운로드
                pg.mouse.click(bottom_btns[-1]["x"], bottom_btns[-1]["y"])
            else:
                pg.mouse.click(592, 916)
    dl.value.save_as(str(raw_mp3))
    ctx.close()

print(f"Saved S3 Pro 1.0x MP3: {raw_mp3} ({raw_mp3.stat().st_size} bytes)", flush=True)

# ★ 1.0배속 그대로 (atempo 없음!) 48kHz 변환 및 Whisper 전사/감정 에너지 검증 ★
SR = 48000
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
print("Whisper 1.0x S3 Pro transcript:", raw_trans, flush=True)
for leaked in ("angry", "forceful", "calm", "화남"):
    assert leaked not in raw_trans.lower(), f"TAG LEAKED INTO AUDIO: {leaked} in {raw_trans}"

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
    al.setdefault(n, []).append([tm[a][0], tm[b - 1][1], w])
print(f"Character match: {matched}/{len(sc)}", flush=True)

hop = SR // 100
db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) + 1e-12 for i in range(0, len(x) - hop, hop)])))
silent = db < -45


def quiet_point(a, b):
    i0, i1 = max(0, int(a * 100)), min(len(db) - 1, int(b * 100))
    return (a + b) / 2 if i1 <= i0 else (i0 + int(np.argmin(db[i0:i1 + 1]))) / 100


cuts = [0.0] + [
    quiet_point(min(al[n][-1][1], al[n + 1][0][0]) - 0.12, max(al[n][-1][1], al[n + 1][0][0]) + 0.12)
    for n in range(1, len(PLAIN_LINES))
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
            if run >= 16:
                out.append((cur_i, last + 1))
                cur_i, run = None, 0
    if cur_i is not None:
        out.append((cur_i, last + 1))
    return [(max(a, s / 100 - 0.048), min(b, e / 100 + 0.040)) for s, e in out] or [(a, b)]


fade = np.linspace(0, 1, int(0.008 * SR), dtype=np.float32)
buf = [np.zeros(int(0.04 * SR), dtype=np.float32)]
cur = 0.04
timing, check = [], []
pause_3 = None

for n, text in enumerate(PLAIN_LINES, 1):
    segs_v = voiced(cuts[n - 1], cuts[n])
    tmap, lstart = [], cur
    for k, (s, e) in enumerate(segs_v):
        if k:
            buf.append(np.zeros(int(0.065 * SR), dtype=np.float32))
            cur += 0.065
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

    p0 = cur
    if n == 3:
        gap_after = 0.55  # "시발." 직후 데드팬 정적!
    elif n == 4:
        gap_after = 0.24
    else:
        gap_after = 0.08
    buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
    cur += gap_after
    if n == 3:
        pause_3 = [round(p0 + 0.015, 3), round(cur - 0.015, 3)]

y_out = np.concatenate(buf)
sf.write(AUD / "narration.wav", y_out, SR)
(AUD / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "pauses.json").write_text(json.dumps({"3": pause_3}, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "align_check.txt").write_text("\n".join(check), encoding="utf-8")

# 욕설 구간 음향 에너지(RMS dB) vs 일반 대사 평균 RMS dB 실측 비교!
all_word_dbs = []
swear_dbs = []
for ent in timing:
    for s0, s1, w in ent["words"]:
        seg = y_out[int(s0 * SR):max(int(s0 * SR) + 400, int(s1 * SR))]
        w_db = 20.0 * np.log10(float(np.sqrt(np.mean(seg ** 2))) + 1e-9)
        if any(sw in w for sw in ("존나", "시발")):
            swear_dbs.append((w, round(s1 - s0, 3), round(w_db, 1)))
        else:
            all_word_dbs.append(w_db)
print(f"[EMOTION METER] Normal words mean RMS = {np.mean(all_word_dbs):.1f} dBFS | Swear words = {swear_dbs}", flush=True)

# 1줄 초성 마스킹용 구문 분할
CLEAN = lambda s: s.strip("\"'").rstrip(".?!,…~\"'")
phrases = [
    "존나 좁아터진 외나무다리에서",
    "반대편 차랑 딱 마주치면",
    "어떻게 될까요",
    "아슬아슬하게 비켜 가려다",
    "사이드미러끼리 딱 1센티 남기고",
    "멈춰 섰는데요",
    "먼저 움직였다가 긁으면 독박인데",
    "누가 밟냐 시발",
    "결국 둘 다 밤낮없이",
    "시동도 안 끄고",
    "존나 버티기 시작합니다",
]
(AUD / "phrases_subs.txt").write_text("\n".join(phrases) + "\n", encoding="utf-8")


def fw(ln, sub):
    for t0, t1, w in timing[ln - 1]["words"]:
        if sub in w:
            return t0, t1
    return timing[ln - 1]["start"], timing[ln - 1]["end"]


t_1cm, _ = fw(2, "1센티")
t_scr, _ = fw(3, "긁으면")
t_dok, _ = fw(3, "독박")
t_day, _ = fw(4, "밤낮")

huds = [
    {"t0": round(t_1cm - 0.05, 2), "t1": round(timing[1]["end"] - 0.04, 2), "text": "간격 1.0cm"},
    {"t0": round(t_scr - 0.04, 2), "t1": round(t_dok - 0.05, 2),            "text": "과실 100 : 0"},
    {"t0": round(t_dok - 0.02, 2), "t1": round(timing[2]["end"] + 0.05, 2), "text": "수리비 독박"},
    {"t0": round(t_day - 0.04, 2), "t1": round(timing[3]["end"] - 0.04, 2), "text": "밤낮 기싸움"},
]
(AUD / "hud_events.json").write_text(json.dumps(huds, ensure_ascii=False, indent=2), encoding="utf-8")

print("\n".join(check))
print(f"FINAL S3 PRO 1.0x DURATION: {len(y_out)/SR:.2f}s ({round(len(y_out)/SR * 60)} frames @ 60fps)")
