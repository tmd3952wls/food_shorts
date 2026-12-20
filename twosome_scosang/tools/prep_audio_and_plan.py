"""투썸 스초생 원가 편: 자막 검증 + objects_3d.json + cost_events.json + 고속 40컷 cut_plan.json + spec.json."""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\twosome_scosang")
AUDIO = ROOT / "full" / "audio"
timing = json.loads((AUDIO / "timing.json").read_text(encoding="utf-8"))
CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")

words = [{"n": e["n"], "t0": w[0], "t1": w[1], "w": CLEAN(w[2])}
         for e in timing for w in e["words"] if CLEAN(w[2])]
phr = [l.strip() for l in (AUDIO / "phrases_typo.txt").read_text(encoding="utf-8").splitlines() if l.strip()]

i = 0
warn_screens = []
for si, s in enumerate(phr, 1):
    for tok in s.split():
        assert words[i]["w"] == tok, f"Mismatch at screen {si}: expected {words[i]['w']!r}, got {tok!r}"
        if tok == "문제는":
            warn_screens.append((si, words[i]["n"], words[i]["t0"]))
        i += 1
assert i == len(words), f"Leftover words: {words[i:i+5]}"
print(f"OK: {len(words)} words across {len(phr)} screens matched 100%.")
print("3D warning screens:", warn_screens)

objs = [{"screen": si, "word": "문제는", "kind": "warning", "color": "r", "appear": "word"}
        for si, _, _ in warn_screens]
(AUDIO / "objects_3d.json").write_text(json.dumps(objs, ensure_ascii=False, indent=1), encoding="utf-8")

def find_t(line_n, kw):
    for w in words:
        if w["n"] == line_n and kw in w["w"]:
            return round(w["t0"], 2)
    raise ValueError((line_n, kw))

def line_start(n):
    return round(timing[n - 1]["start"], 2)

def line_end(n):
    return round(timing[n - 1]["end"], 2)

# 15 cost events synced to exact word timestamps
events = [
    {"t": find_t(1, "39,000원"), "type": "badge", "main": "₩39,000", "tag": "투썸 스초생 1호 판매가", "tone": "red", "dur": 1.8},
    {"t": find_t(4, "726그램"), "type": "badge", "main": "726g", "tag": "투썸 1호 홀케이크 중량", "tone": "white", "dur": 1.3},
    {"t": find_t(7, "460원"), "type": "add", "delta": 460, "total": 460, "tag": "특란 2알", "tone": "yellow", "dur": 1.1},
    {"t": find_t(7, "154원"), "type": "add", "delta": 154, "total": 614, "tag": "박력분 70g", "tone": "yellow", "dur": 1.0},
    {"t": find_t(8, "192원"), "type": "add", "delta": 192, "total": 806, "tag": "백설탕 80g", "tone": "yellow", "dur": 1.0},
    {"t": find_t(8, "630원"), "type": "add", "delta": 630, "total": 1436, "tag": "발로나 코코아파우더 15g", "tone": "yellow", "dur": 1.1},
    {"t": find_t(9, "590원"), "type": "add", "delta": 590, "total": 2026, "tag": "버터 25g + 우유 30g", "tone": "yellow", "dur": 1.1},
    {"t": find_t(10, "2,026원"), "type": "badge", "main": "₩2,026", "tag": "초코 시트 합계", "tone": "sky", "dur": 1.5},
    {"t": find_t(12, "2,500원"), "type": "add", "delta": 2500, "total": 4526, "tag": "동물성 생크림 250g", "tone": "yellow", "dur": 1.2},
    {"t": find_t(13, "2,340원"), "type": "add", "delta": 2340, "total": 6866, "tag": "벨기에 다크 커버춰 90g", "tone": "yellow", "dur": 1.2},
    {"t": find_t(16, "2,200원"), "type": "add", "delta": 2200, "total": 9066, "tag": "발로나 크런치볼 40g (1kg ₩55,000)", "tone": "red", "dur": 1.3},
    {"t": find_t(17, "3,520원"), "type": "add", "delta": 3520, "total": 12586, "tag": "12월 겨울 생딸기 220g", "tone": "red", "dur": 1.3},
    {"t": find_t(19, "220원"), "type": "add", "delta": 220, "total": 12806, "tag": "오븐 30분 전기세", "tone": "yellow", "dur": 1.1},
    {"t": find_t(21, "12,806원"), "type": "final", "main": "₩12,806", "tag": "순수 재료 원가", "tone": "red", "dur": 1.5},
    {"t": find_t(22, "14,006원"), "type": "add", "delta": 1200, "total": 14006, "tag": "케이크 상자 · 금색 판 · 초 · 칼", "tone": "sky", "dur": 1.4},
    {"t": find_t(23, "33%"), "type": "final", "main": "32.8%", "tag": "순수 재료 원가율 (판매가 ₩39,000)", "tone": "red", "dur": 1.6},
    {"t": find_t(24, "36%"), "type": "final", "main": "35.9%", "tag": "포장 포함 원가율", "tone": "sky", "dur": 1.5},
]
(AUDIO / "cost_events.json").write_text(json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8")
print("cost_events.json written:", len(events), "events")

# 40 fast camera cuts across ~70s (avg ~1.75s, rapid-fire 0.9~1.5s)
TOTAL = round(line_end(26) + 0.60, 2)
raw_cuts = [
    (1,  round(find_t(1, "39,000원") - 0.04, 2), 0.0, 1.00, "훅: 스초생 폭발 매크로"),
    (2,  round(line_start(2) - 0.04, 2),         0.0, 1.00, "영수증 경악 막내"),
    (3,  round(line_start(3) - 0.04, 2),         0.0, 1.00, "돋보기 막내 째려봄"),
    (21, round(find_t(3, "1원까지") - 0.04, 2),  0.0, 1.08, "고속 컷백: 계산기 탕"),
    (3,  round(line_start(4) - 0.04, 2),         1.3, 1.12, "장비 탕 클로즈업"),
    (4,  round(line_start(5) - 0.04, 2),         0.0, 1.00, "대리 스초생 저울 726g"),
    (5,  round(find_t(5, "크런치볼") - 0.04, 2), 0.0, 1.00, "탑뷰 4구역 수술 분해"),
    (5,  round(line_start(6) - 0.04, 2),         1.4, 1.14, "탑뷰 4구역 펀치줌"),
    (6,  round(line_start(7) - 0.04, 2),         0.0, 1.00, "대리 시트 재료 돌진"),
    (7,  round(find_t(7, "박력분") - 0.04, 2),   0.0, 1.00, "속사포1: 계란 2알 (+460)"),
    (7,  round(line_start(8) - 0.04, 2),         1.3, 1.14, "속사포2: 박력분 (+154)"),
    (8,  round(find_t(8, "발로나") - 0.04, 2),   0.0, 1.00, "속사포3: 설탕 (+192)"),
    (8,  round(line_start(9) - 0.04, 2),         1.3, 1.14, "속사포4: 발로나 코코아 (+630)"),
    (9,  round(find_t(9, "오븐에") - 0.04, 2),   0.0, 1.00, "속사포5: 버터·우유 (+590)"),
    (9,  round(line_start(10) - 0.04, 2),        1.5, 1.12, "오븐 초코시트 굽기"),
    (10, round(line_start(11) - 0.04, 2),        0.0, 1.00, "초코시트 번쩍+공장장 경악 (2,026원)"),
    (11, round(find_t(11, "싸구려") - 0.04, 2),  0.0, 1.00, "막내 경고 손가락 (문제는#1)"),
    (11, round(line_start(12) - 0.04, 2),        1.3, 1.12, "대리 거대 다크초콜릿 등장"),
    (12, round(find_t(12, "250그램") - 0.04, 2), 0.0, 1.00, "속사포6: 동물성 생크림 콸콸"),
    (12, round(line_start(13) - 0.04, 2),        1.4, 1.14, "생크림 펀치줌 (+2,500)"),
    (13, round(find_t(13, "90그램") - 0.04, 2),  0.0, 1.00, "속사포7: 벨기에 다크 커버춰 폭포"),
    (13, round(line_start(14) - 0.04, 2),        1.4, 1.14, "다크 커버춰 펀치줌 (+2,340)"),
    (14, round(line_start(15) - 0.04, 2),        0.0, 1.00, "막내 크런치볼 핀셋 클로즈업"),
    (15, round(line_start(16) - 0.04, 2),        0.0, 1.00, "크런치볼 반갈 매크로"),
    (16, round(find_t(16, "40그램") - 0.04, 2),  0.0, 1.00, "속사포8: 발로나 크런치볼 우박"),
    (16, round(line_start(17) - 0.04, 2),        1.4, 1.14, "크런치볼 펀치줌 (+2,200)"),
    (17, round(find_t(17, "220그램") - 0.04, 2), 0.0, 1.00, "속사포9: 겨울 생딸기 빽빽 토핑"),
    (17, round(line_start(18) - 0.04, 2),        1.4, 1.14, "생딸기 펀치줌 (+3,520)"),
    (18, round(line_start(19) - 0.04, 2),        0.0, 1.00, "물러진 딸기 1알+공장장 한숨 (문제는#2)"),
    (19, round(line_start(20) - 0.04, 2),        0.0, 1.00, "속사포10: 전기 계량기 초고속 (+220)"),
    (20, round(line_start(21) - 0.04, 2),        0.0, 1.00, "스초생 완성 히어로 샷"),
    (21, round(line_start(22) - 0.04, 2),        0.0, 1.00, "막내 계산기 탕! (12,806원)"),
    (22, round(line_start(23) - 0.04, 2),        0.0, 1.00, "케이크 상자·초·칼 포장 (14,006원)"),
    (23, round(line_start(24) - 0.04, 2),        0.0, 1.00, "공장장 기절+대리 부채질 (32.8%)"),
    (23, round(line_start(25) - 0.04, 2),        1.4, 1.15, "공장장 엄지척 펀치줌 (35.9%)"),
    (17, round(find_t(25, "고급") - 0.04, 2),    0.4, 1.10, "회상 고속컷1: 딸기"),
    (16, round(line_start(26) - 0.04, 2),        0.4, 1.10, "회상 고속컷2: 고급 초콜릿·크런치볼"),
    (24, TOTAL,                                  0.0, 1.00, "엔딩: 막내 한입 초코크림 엄지척"),
]

plan = []
prev = 0.0
for idx, (sid, end, ss, zoom, note) in enumerate(raw_cuts, 1):
    dur = round(end - prev, 2)
    assert dur >= 0.65, f"Cut {idx} too short: {dur}s ({note})"
    plan.append({"cut": idx, "scene": sid, "start": round(prev, 2), "end": end, "dur": dur, "ss": ss, "zoom": zoom, "note": note})
    prev = end

(ROOT / "full" / "cut_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

cuts = [
    {"file": str(ROOT / "vid" / f"scene-{c['scene']:02d}.mp4").replace("\\", "/"),
     "end": round(c["end"], 2), "ss": c["ss"], "zoom": c["zoom"]}
    for c in plan
]
spec = {
    "narration": "audio/narration.wav",
    "timing": "audio/timing.json",
    "bgm": "C:/Users/tmd39/Desktop/factory_shorts/assets/music/RunAmok.mp3",
    "bgm_vol": 0.16,
    "sfx_vol": 0.55,
    "bgm_start": 1.6,
    "cuts": cuts,
}
(ROOT / "full" / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")

avg_dur = round(TOTAL / len(plan), 2)
print(f"\nFAST CUT PLAN: {len(plan)} cuts in {TOTAL}s (avg {avg_dur}s/cut, min {min(c['dur'] for c in plan)}s, max {max(c['dur'] for c in plan)}s)")
