"""외나무다리 300대 풀버전(14줄) Fish Audio 'S3 Pro' 모델 + 1.0배속(원본 속도) + 전 욕설 감정([angry]+<forceful>) 내레이션 생성 및 정밀 정렬기."""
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

PLAIN_LINES = [l.strip() for l in (AUD / "lines.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(PLAIN_LINES) == 14, f"Expected 14 lines, got {len(PLAIN_LINES)}"

# 14줄 전 구간 욕설 6곳 모두 [angry] <forceful>...</forceful> 감정·강세 부여 + 직후 [calm] 해설 톤 복귀!
TAGGED_LINES = [
    "[angry] <forceful>존나</forceful> [calm] 좁아터진 외나무다리에서 반대편 차랑 딱 마주치면 어떻게 될까요?",
    "아슬아슬하게 비켜 가려다 사이드미러끼리 딱 1센티 남기고 멈춰 섰는데요.",
    "먼저 움직였다가 긁으면 독박인데 누가 밟냐 [angry] <forceful>시발.</forceful>",
    "[calm] 결국 둘 다 밤낮없이 시동도 안 끄고 [angry] <forceful>존나</forceful> [calm] 버티기 시작합니다.",
    "문제는 그사이 양쪽 다리 입구로 영문도 모르는 차들이 끝없이 밀려 들어온다는 겁니다.",
    "뒤에서 계속 밀고 들어오니 이제 후진도 못 하고,",
    "갈 곳 잃은 차들이 범퍼를 타고 넘어 다리 위에 2층, 3층으로 무수히 쌓이기 시작하죠.",
    "고작 차 두 대가 안 비켰을 뿐인데 외나무다리에 자동차 300대가 산처럼 포개진 겁니다.",
    "[angry] <forceful>미친 새끼들이죠.</forceful>",
    "[calm] 결국 450톤을 못 버틴 나무 기둥이 우지끈 갈라지더니,",
    "맨 뒤차가 못 참고 [angry] <forceful>시발</forceful> [calm] 클락션을 <forceful>빵</forceful> 누르는 순간 외나무다리가 통째로 박살 나며 계곡 아래로 싹 다 쏟아져 내립니다.",
    "근데 다 박살 난 폐차 더미 속에서도 맨 처음 두 운전자는 끝까지 브레이크에서 발을 안 뗐대요.",
    "어쨌든 난 멈춰 있었으니까 무과실이지 [angry] <forceful>개새끼야.</forceful>",
    "[calm] 그러니 좁은 길에서 맞은편 차가 끝까지 안 비킬 때면 이런 게 궁금해지죠.",
]
(AUD / "lines_tagged_s3pro.txt").write_text("\n".join(TAGGED_LINES) + "\n", encoding="utf-8")

raw_mp3 = AUD / "_raw_s3pro_full14_1x.mp3"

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
    if "정보 전달 남성" not in pg.inner_text("body"):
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
    if "S3 Pro" not in model_btn.inner_text():
        model_btn.click()
        pg.wait_for_timeout(1000)
        pg.get_by_text("S3 Pro").first.click()
        pg.wait_for_timeout(1000)
    print("Verified model:", model_btn.inner_text().replace("\n", " "), flush=True)
    assert "S3 Pro" in model_btn.inner_text()

    # 3) 음량 정규화 '켬', 속도 '1x' 확인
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

    # 4) 14줄 전체 감정 태그 대본 입력
    ed = pg.locator('[contenteditable="true"]').first
    ed.click(force=True)
    pg.keyboard.press("Control+A")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(350)
    pg.keyboard.insert_text("\n".join(TAGGED_LINES))
    pg.wait_for_timeout(1500)
    pg.screenshot(path=str(AUD / "_s3pro_full14_editor.png"))
    print("Full 14-line HTML tags count:", ed.inner_html().count("special-node"), ed.inner_html().count("performance-span"), flush=True)

    # 5) 음성 생성 & 다운로드 (1.0배속 원본)
    pg.get_by_text("음성 생성").first.click()
    t0 = time.time()
    pg.wait_for_timeout(12000)
    while time.time() - t0 < 240:
        durs = re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))
        if len(durs) >= 2 and durs[-1] != "0:00":
            break
        pg.wait_for_timeout(2500)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=str(AUD / "_s3pro_full14_done.png"))
    print("S3 Pro Full 14-line TTS done in", round(time.time() - t0, 1), "s | durs:", re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))[-2:], flush=True)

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

print(f"Saved S3 Pro Full 1.0x MP3: {raw_mp3} ({raw_mp3.stat().st_size} bytes)", flush=True)

# ★ 1.0배속 원본 그대로(atempo 변환 없음!) 48kHz PCM 변환 & Whisper 정렬 ★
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
print("Whisper S3 Pro Full 1.0x transcript:", raw_trans, flush=True)
for leaked in ("angry", "forceful", "calm", "화남"):
    assert leaked not in raw_trans.lower(), f"TAG LEAKED: {leaked} in {raw_trans}"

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
    return [(max(a, s / 100 - 0.045), min(b, e / 100 + 0.038)) for s, e in out] or [(a, b)]


fade = np.linspace(0, 1, int(0.008 * SR), dtype=np.float32)
buf = [np.zeros(int(0.04 * SR), dtype=np.float32)]
cur = 0.04
timing, check = [], []
pauses = {}

for n, text in enumerate(PLAIN_LINES, 1):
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

    p_start = cur
    if n == 3:
        gap_after = 0.55  # "누가 밟냐 시발." 직후 데드팬 정적 1
    elif n == 9:
        gap_after = 0.32  # "미친 새끼들이죠." 직후 데드팬 정적 2
    elif n == 13:
        gap_after = 0.58  # "...무과실이지 개새끼야." 직후 데드팬 정적 3
    elif n == 14:
        gap_after = 0.25
    else:
        gap_after = 0.075
    buf.append(np.zeros(int(gap_after * SR), dtype=np.float32))
    cur += gap_after
    if n in (3, 9, 13):
        pauses[str(n)] = [round(p_start + 0.015, 3), round(cur - 0.015, 3)]

y_out = np.concatenate(buf)
tot_dur = len(y_out) / SR
sf.write(AUD / "narration.wav", y_out, SR)
(AUD / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "pauses.json").write_text(json.dumps(pauses, ensure_ascii=False, indent=2), encoding="utf-8")
(AUD / "align_check.txt").write_text("\n".join(check), encoding="utf-8")

# 수작업 검수 완료된 41개 1줄 자막 구문 저장 ("존나" 표기 반영 -> make_log_bridge_overlay.py 가 "ㅈㄴ" 으로 자동 마스킹!)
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
    "문제는 그사이 양쪽 다리 입구로",
    "영문도 모르는 차들이",
    "끝없이 밀려 들어온다는 겁니다",
    "뒤에서 계속 밀고 들어오니",
    "이제 후진도 못 하고",
    "갈 곳 잃은 차들이",
    "범퍼를 타고 넘어",
    "다리 위에 2층 3층으로",
    "무수히 쌓이기 시작하죠",
    "고작 차 두 대가",
    "안 비켰을 뿐인데",
    "외나무다리에 자동차 300대가",
    "산처럼 포개진 겁니다",
    "미친 새끼들이죠",
    "결국 450톤을 못 버틴",
    "나무 기둥이 우지끈 갈라지더니",
    "맨 뒤차가 못 참고 시발",
    "클락션을 빵 누르는 순간",
    "외나무다리가 통째로 박살 나며",
    "계곡 아래로 싹 다",
    "쏟아져 내립니다",
    "근데 다 박살 난",
    "폐차 더미 속에서도",
    "맨 처음 두 운전자는 끝까지",
    "브레이크에서 발을 안 뗐대요",
    "어쨌든 난 멈춰 있었으니까",
    "무과실이지 개새끼야",
    "그러니 좁은 길에서",
    "맞은편 차가 끝까지 안 비킬 때면",
    "이런 게 궁금해지죠",
]
(AUD / "phrases_subs.txt").write_text("\n".join(phrases) + "\n", encoding="utf-8")


def fw(ln, sub):
    for t0, t1, w in timing[ln - 1]["words"]:
        if sub in w:
            return t0, t1
    return timing[ln - 1]["start"], timing[ln - 1]["end"]


t_1cm, _ = fw(2, "1센티")
t_scr, _ = fw(3, "긁으면")
t_who, _ = fw(3, "누가")
t_day, _ = fw(4, "밤낮")
t_ent, _ = fw(5, "양쪽")
t_flr, _ = fw(7, "2층")
t_300, _ = fw(8, "300대")
t_450, _ = fw(10, "450톤")
t_col, _ = fw(11, "외나무다리가")
t_0pc, _ = fw(13, "무과실")

huds = [
    {"t0": round(t_1cm - 0.05, 2), "t1": round(timing[1]["end"] - 0.05, 2), "text": "간격 1.0cm"},
    {"t0": round(t_scr - 0.04, 2), "t1": round(t_who - 0.06, 2),            "text": "과실 100 : 0"},
    {"t0": round(t_who - 0.02, 2), "t1": round(timing[2]["end"] + 0.05, 2), "text": "수리비 독박"},
    {"t0": round(t_day - 0.04, 2), "t1": round(timing[3]["end"] - 0.05, 2), "text": "밤낮 기싸움"},
    {"t0": round(t_ent - 0.04, 2), "t1": round(timing[5]["end"] - 0.08, 2), "text": "양쪽 입구 마비"},
    {"t0": round(t_flr - 0.04, 2), "t1": round(t_300 - 0.12, 2),            "text": "2층 · 3층 적층"},
    {"t0": round(t_300 - 0.05, 2), "t1": round(timing[8]["end"] + 0.05, 2), "text": "300대 적층"},
    {"t0": round(t_450 - 0.04, 2), "t1": round(t_col - 0.10, 2),            "text": "하중 450톤"},
    {"t0": round(t_col - 0.04, 2), "t1": round(timing[10]["end"] - 0.05, 2),"text": "전원 추락"},
    {"t0": round(t_0pc - 0.08, 2), "t1": round(timing[12]["end"] + 0.06, 2),"text": "과실 0% 주장"},
]
(AUD / "hud_events.json").write_text(json.dumps(huds, ensure_ascii=False, indent=2), encoding="utf-8")

print("\n".join(check))
print("Deadpan pauses:", pauses)
print(f"FINAL S3 PRO FULL 1.0x NARRATION: {tot_dur:.2f}s ({round(tot_dur * 60)} frames @ 60fps)")
