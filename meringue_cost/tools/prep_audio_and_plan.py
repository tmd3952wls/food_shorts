"""자막 단어 일치 검증 + objects_3d 화면번호 자동 맞춤 + cost_events.json + 고속 컷 cut_plan.json 생성."""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\meringue_cost")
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

# Update objects_3d.json with exact screen numbers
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

# Cost popup + HUD timeline
events = [
    {"t": find_t(1, "9,500원"), "type": "badge", "main": "₩9,500", "tag": "카페 판매가 (1조각)", "tone": "red", "dur": 1.6},
    {"t": find_t(6, "6,900원"), "type": "badge", "main": "₩6,900", "tag": "특란 30구 1판", "tone": "white", "dur": 1.2},
    {"t": find_t(9, "288원"), "type": "add", "delta": 288, "total": 288, "tag": "계란 1.25알 (노른자 포함)", "tone": "yellow", "dur": 1.1},
    {"t": find_t(10, "123원"), "type": "add", "delta": 123, "total": 411, "tag": "백설탕 51g", "tone": "yellow", "dur": 1.0},
    {"t": find_t(11, "11원"), "type": "add", "delta": 11, "total": 422, "tag": "옥수수전분 3g", "tone": "yellow", "dur": 1.0},
    {"t": find_t(12, "10원"), "type": "add", "delta": 10, "total": 432, "tag": "레몬즙 1.25g", "tone": "yellow", "dur": 1.0},
    {"t": find_t(14, "432원"), "type": "badge", "main": "₩432", "tag": "머랭 시트 합계", "tone": "sky", "dur": 1.5},
    {"t": find_t(16, "600원"), "type": "add", "delta": 600, "total": 1032, "tag": "동물성 생크림 60g", "tone": "yellow", "dur": 1.1},
    {"t": find_t(17, "285원"), "type": "add", "delta": 285, "total": 1317, "tag": "마스카포네 치즈 15g", "tone": "yellow", "dur": 1.1},
    {"t": find_t(19, "800원"), "type": "add", "delta": 800, "total": 2117, "tag": "겨울 생딸기 50g", "tone": "red", "dur": 1.1},
    {"t": find_t(20, "55원"), "type": "add", "delta": 55, "total": 2172, "tag": "오븐 30분 전기세", "tone": "yellow", "dur": 1.0},
    {"t": find_t(23, "2,172원"), "type": "final", "main": "₩2,172", "tag": "순수 재료 원가", "tone": "red", "dur": 1.1},
    {"t": find_t(23, "2,422원"), "type": "add", "delta": 250, "total": 2422, "tag": "포장 박스 · 유산지 포함", "tone": "sky", "dur": 1.2},
    {"t": find_t(24, "23%"), "type": "final", "main": "22.9%", "tag": "재료 원가율 (판매가 ₩9,500)", "tone": "red", "dur": 1.8},
]
(AUDIO / "cost_events.json").write_text(json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8")
print("cost_events.json written:", len(events), "events")
for e in events:
    lbl = e.get("main") or f"+₩{e['delta']}"
    print(f"  t={e['t']:5.2f}s | {lbl:8s} | {e['tag']}")

# Fast-cut timeline (34 cuts from 24 unique 3s Flow clips, avg ~1.75s, rapid-fire 0.9~1.4s)
# Each entry: (scene_id, end_time, ss_offset, zoom_factor, note)
TOTAL = round(line_end(26) + 0.55, 2)
raw_cuts = [
    (1,  round(find_t(1, "9,500원") - 0.04, 2), 0.0, 1.00, "훅: 머랭롤 폭발 매크로"),
    (2,  round(line_start(2) - 0.04, 2),        0.0, 1.00, "영수증 경악 막내"),
    (3,  round(line_start(3) - 0.04, 2),        0.0, 1.00, "돋보기 막내 째려봄"),
    (8,  round(find_t(3, "1원까지") - 0.04, 2), 0.0, 1.08, "고속 컷백: 계산기 탕"),
    (3,  round(line_start(4) - 0.04, 2),        1.4, 1.12, "장비 탕 클로즈업"),
    (4,  round(find_t(4, "한") - 0.04, 2),      0.0, 1.00, "탑뷰 머랭롤 수술 시작"),
    (21, round(line_start(5) - 0.04, 2),        0.0, 1.10, "고속 인서트: 단면 클로즈업"),
    (4,  round(line_start(6) - 0.04, 2),        1.2, 1.12, "탑뷰 껍질·크림·딸기 줄세움"),
    (5,  round(line_start(7) - 0.04, 2),        0.0, 1.00, "대리 30구 계란판 돌진"),
    (6,  round(line_start(8) - 0.04, 2),        0.0, 1.00, "탑뷰 달걀 5개 연속 깨기"),
    (7,  round(line_start(9) - 0.04, 2),        0.0, 1.00, "노른자 5개+공장장 한숨 (문제는#1)"),
    (8,  round(find_t(9, "한") - 0.04, 2),      0.0, 1.00, "막내 계산기 탕탕"),
    (6,  round(line_start(10) - 0.04, 2),       1.5, 1.14, "고속 컷백: 흰자 288원"),
    (9,  round(line_start(11) - 0.04, 2),       0.0, 1.00, "속사포1: 백설탕 폭포 (+123)"),
    (10, round(line_start(12) - 0.04, 2),       0.0, 1.00, "속사포2: 옥수수전분 연기 (+11)"),
    (11, round(line_start(13) - 0.04, 2),       0.0, 1.00, "속사포3: 레몬즙 방울 (+10)"),
    (12, round(find_t(13, "오븐에") - 0.04, 2), 0.0, 1.00, "머랭 뿔 고속 휘핑"),
    (12, round(line_start(14) - 0.04, 2),       1.5, 1.14, "오븐 굽기 펀치줌"),
    (13, round(line_start(15) - 0.04, 2),       0.0, 1.00, "시트 번쩍+공장장 경악 (432원)"),
    (14, round(find_t(15, "진짜") - 0.04, 2),   0.0, 1.00, "막내 손가락 흔듦"),
    (14, round(line_start(16) - 0.04, 2),       1.4, 1.12, "대리 거대 생크림팩 펀치줌"),
    (15, round(find_t(16, "60그램에") - 0.04, 2), 0.0, 1.00, "속사포4: 생크림 콸콸"),
    (15, round(line_start(17) - 0.04, 2),       1.5, 1.15, "생크림 펀치줌 (+600)"),
    (16, round(find_t(17, "15그램에") - 0.04, 2), 0.0, 1.00, "속사포5: 마스카포네 스쿱"),
    (16, round(line_start(18) - 0.04, 2),       1.5, 1.15, "마스카포네 펀치줌 (+285)"),
    (17, round(line_start(19) - 0.04, 2),       0.0, 1.00, "겨울 딸기 꼭지 핀셋 제거"),
    (18, round(line_start(20) - 0.04, 2),       0.0, 1.00, "속사포6: 딸기 저울 탁 (+800)"),
    (19, round(line_start(21) - 0.04, 2),       0.0, 1.00, "속사포7: 전기 계량기 초고속 (+55)"),
    (20, round(line_start(22) - 0.04, 2),       0.0, 1.00, "머랭 쩍 갈라짐 (문제는#2)"),
    (21, round(line_start(23) - 0.04, 2),       0.0, 1.00, "완성 머랭롤 단면 매크로"),
    (8,  round(find_t(23, "포장까지") - 0.04, 2), 0.8, 1.12, "계산기 탕! (2,172원)"),
    (22, round(line_start(24) - 0.04, 2),       0.0, 1.00, "포장 박스 쏙 (2,422원)"),
    (23, round(line_start(25) - 0.04, 2),       0.0, 1.00, "공장장 기절+대리 부채질 (22.9%)"),
    (13, round(find_t(25, "딸기랑") - 0.04, 2), 1.2, 1.12, "회상 고속컷1: 시트 400원"),
    (18, round(line_start(26) - 0.04, 2),       1.2, 1.12, "회상 고속컷2: 딸기+크림"),
    (24, TOTAL,                                 0.0, 1.00, "엔딩: 막내 한입 정색"),
]

plan = []
prev = 0.0
for idx, (sid, end, ss, zoom, note) in enumerate(raw_cuts, 1):
    dur = round(end - prev, 2)
    assert dur >= 0.65, f"Cut {idx} too short: {dur}s ({note})"
    plan.append({"cut": idx, "scene": sid, "start": round(prev, 2), "end": end, "dur": dur, "ss": ss, "zoom": zoom, "note": note})
    prev = end

(ROOT / "full" / "cut_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
avg_dur = round(TOTAL / len(plan), 2)
print(f"\nFAST CUT PLAN: {len(plan)} cuts in {TOTAL}s (avg {avg_dur}s/cut, min {min(c['dur'] for c in plan)}s, max {max(c['dur'] for c in plan)}s)")
for c in plan:
    print(f"  #{c['cut']:02d} sc-{c['scene']:02d} {c['start']:5.2f}-{c['end']:5.2f} ({c['dur']:4.2f}s) ss={c['ss']} z={c['zoom']} | {c['note']}")
