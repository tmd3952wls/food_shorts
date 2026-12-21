"""양쯔깐루 원가 편: 자막 100% 검증 + objects_3d.json + cost_events.json + 42컷(42개 고유 씬 1:1) raw_cuts.json 생성."""
import json
from pathlib import Path

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\yangzhiganlu")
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


def find_t(line_n, kw, nth=1):
    cnt = 0
    for w in words:
        if w["n"] == line_n and kw in w["w"]:
            cnt += 1
            if cnt == nth:
                return round(w["t0"], 2)
    raise ValueError((line_n, kw, nth))


def line_start(n):
    return round(timing[n - 1]["start"], 2)


def line_end(n):
    return round(timing[n - 1]["end"], 2)


def safe_split(t_prev, t_end, cand_t, min_half=0.68):
    t = round(cand_t - 0.04, 2)
    if (t - t_prev) < min_half or (t_end - t) < min_half:
        t = round((t_prev + t_end) / 2.0, 2)
    return t


events = [
    {"t": find_t(1, "6,900원"), "type": "badge", "main": "₩6,900", "tag": "양쯔깐루 라지 1잔 판매가", "tone": "red", "dur": 1.7},
    {"t": find_t(4, "520그램"), "type": "badge", "main": "520g", "tag": "라지 1잔 총 중량 (500ml)", "tone": "white", "dur": 1.3},
    {"t": find_t(7, "120원", 1), "type": "add", "delta": 120, "total": 120, "tag": "건조 사고펄 25g (삶은 후 75g)", "tone": "yellow", "dur": 1.0},
    {"t": find_t(7, "120원", 2), "type": "add", "delta": 120, "total": 240, "tag": "코코넛 젤리 (나타드코코) 30g", "tone": "yellow", "dur": 1.0},
    {"t": find_t(8, "350원"), "type": "add", "delta": 350, "total": 590, "tag": "업소용 코코넛 밀크 70ml", "tone": "yellow", "dur": 1.1},
    {"t": find_t(9, "210원"), "type": "add", "delta": 210, "total": 800, "tag": "우유 40ml + 연유 15g", "tone": "yellow", "dur": 1.1},
    {"t": find_t(10, "800원"), "type": "badge", "main": "₩800", "tag": "코코넛 · 사고펄 베이스 합계", "tone": "sky", "dur": 1.1},
    {"t": find_t(12, "750원"), "type": "add", "delta": 750, "total": 1550, "tag": "100% 진한 망고 퓨레 50g", "tone": "yellow", "dur": 1.2},
    {"t": find_t(13, "700원"), "type": "add", "delta": 700, "total": 2250, "tag": "생망고 순과육 50g (수율 65%)", "tone": "yellow", "dur": 1.2},
    {"t": find_t(16, "330원"), "type": "add", "delta": 330, "total": 2580, "tag": "생 레드자몽 순알갱이 30g (수율 35%)", "tone": "red", "dur": 1.2},
    {"t": find_t(19, "50원"), "type": "add", "delta": 50, "total": 2630, "tag": "펄 30분 삶는 가스비 + 블렌더 전기세", "tone": "yellow", "dur": 1.1},
    {"t": find_t(21, "2,630원"), "type": "final", "main": "₩2,630", "tag": "순수 재료 원가", "tone": "red", "dur": 1.4},
    {"t": find_t(22, "2,850원"), "type": "add", "delta": 220, "total": 2850, "tag": "투명 라지 컵 · 돔 뚜껑 · 왕빨대", "tone": "sky", "dur": 1.3},
    {"t": find_t(23, "38%"), "type": "final", "main": "38.1%", "tag": "순수 재료 원가율 (판매가 ₩6,900)", "tone": "red", "dur": 1.5},
    {"t": find_t(24, "41%"), "type": "final", "main": "41.3%", "tag": "포장 포함 원가율", "tone": "sky", "dur": 1.5},
]
# 인접 이벤트 및 '문제는' 경고 줄/다음 줄 시작과 겹치지 않도록 dur 정밀 클램프
stop_points = [round(line_start(11) - 0.05, 2), round(line_start(17) - 0.05, 2), round(line_start(24) - 0.05, 2)]
for k, ev in enumerate(events):
    if k + 1 < len(events):
        gap = round(events[k + 1]["t"] - ev["t"] - 0.08, 2)
        if ev["dur"] > gap:
            ev["dur"] = max(0.55, gap)
    for sp in stop_points:
        if ev["t"] < sp < ev["t"] + ev["dur"]:
            ev["dur"] = max(0.55, round(sp - ev["t"], 2))

(AUDIO / "cost_events.json").write_text(json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8")
print("cost_events.json written:", len(events), "events")

TOTAL = round(line_end(26) + 0.60, 2)


def b_line(next_line_n):
    return round(line_start(next_line_n) - 0.04, 2)


raw_specs = [
    # Line 1 -> sc 1, 2
    (1,  safe_split(0.0, b_line(2), find_t(1, "유행")), "훅: 양쯔깐루 왕빨대 폭발 매크로"),
    (2,  b_line(2), "영수증 경악 막내"),
    # Line 2 -> sc 3, 4
    (3,  safe_split(b_line(2), b_line(3), find_t(2, "너무")), "돋보기 막내 투명펄 관찰"),
    (4,  b_line(3), "막내 가격 억울 삿대질"),
    # Line 3 -> sc 5, 6
    (5,  safe_split(b_line(3), b_line(4), find_t(3, "1원까지")), "막내 계산기 주먹 탕"),
    (6,  b_line(4), "계량 장비 탑뷰 세팅"),
    # Line 4 -> sc 7, 8
    (7,  safe_split(b_line(4), b_line(5), find_t(4, "꽉")), "대리 양쯔깐루 저울 올리기"),
    (8,  b_line(5), "저울 위 3단 양쯔깐루 매크로 (520g)"),
    # Line 5 -> sc 9, 10
    (9,  safe_split(b_line(5), b_line(6), find_t(5, "망고")), "탑뷰 4구역 수술 분해"),
    (10, b_line(6), "분해 사고펄·빨간자몽 매크로"),
    # Line 6 -> sc 11
    (11, b_line(7), "대리 사고펄 자루·냄비 돌진"),
    # Line 7 -> sc 12, 13
    (12, safe_split(b_line(7), b_line(8), find_t(7, "코코넛")), "속사포1: 끓는 냄비 투명 사고펄 (+120)"),
    (13, b_line(8), "속사포2: 네모 코코넛 젤리 투하 (+120)"),
    # Line 8 -> sc 14
    (14, b_line(9), "속사포3: 진한 코코넛 밀크 콸콸 (+350)"),
    # Line 9 -> sc 15, 16
    (15, safe_split(b_line(9), b_line(10), find_t(9, "넣고")), "속사포4: 우유·연유 투하 (+210)"),
    (16, b_line(10), "탑뷰 코코넛·사고 거품기 휘젓기"),
    # Line 10 -> sc 17, 18
    (17, safe_split(b_line(10), b_line(11), find_t(10, "원가는")), "코코넛 베이스 번쩍 막내+공장장 놀람"),
    (18, b_line(11), "공장장 눈알 튀어나온 단독 클로즈업 (800원)"),
    # Line 11 -> sc 19, 20
    (19, safe_split(b_line(11), b_line(12), find_t(11, "감기약")), "막내 싸구려 시럽 X 경고 (문제는#1)"),
    (20, b_line(12), "대리 황금 생망고 나무상자 등장"),
    # Line 12 -> sc 21, 22
    (21, safe_split(b_line(12), b_line(13), find_t(12, "50그램")), "속사포5: 진한 황금 망고 퓨레 폭포"),
    (22, b_line(13), "블렌더 속 황금 망고 소용돌이 (+750)"),
    # Line 13 -> sc 23, 24
    (23, safe_split(b_line(13), b_line(14), find_t(13, "생망고")), "대리 도마 위 생망고 바둑판 칼질"),
    (24, b_line(14), "속사포6: 노란 생망고 큐브 와르르 (+700)"),
    # Line 14 -> sc 25
    (25, b_line(15), "막내 핀셋으로 빨간 자몽 알갱이 집기"),
    # Line 15 -> sc 26, 43
    (26, safe_split(b_line(15), b_line(16), find_t(15, "한국에선")), "홍콩 연두빛 포멜로 과일 클로즈업"),
    (43, b_line(16), "초근접 한국 생 레드자몽 반갈 과즙 매크로"),
    # Line 16 -> sc 27, 28
    (27, safe_split(b_line(16), b_line(17), find_t(16, "30그램")), "저울 위 빨간 자몽 알갱이 계량"),
    (28, b_line(17), "속사포7: 황금 망고 위 빨간 자몽 보석 토핑 (+330)"),
    # Line 17 -> sc 29, 30
    (29, safe_split(b_line(17), b_line(18), find_t(17, "써서")), "흰 속껍질 쓴맛에 얼굴 구겨진 공장장 (문제는#2)"),
    (30, b_line(18), "핀셋으로 자몽 까다 손목 떨리는 대리"),
    # Line 18 -> sc 31, 44
    (31, safe_split(b_line(18), b_line(19), find_t(18, "식으면")), "막내 30분 사고펄 냄비 땀뻘뻘 젓기"),
    (44, b_line(19), "식어서 떡처럼 굳은 사고펄 냄비와 좌절 막내"),
    # Line 19 -> sc 32, 45
    (32, safe_split(b_line(19), b_line(20), find_t(19, "블렌더")), "속사포8: 파란 가스 불꽃 활활 매크로"),
    (45, b_line(20), "벽면 빈 전기 계량기 스파크 초고속 회전 (+50)"),
    # Line 20 -> sc 33, 46
    (33, safe_split(b_line(20), b_line(21), find_t(20, "양쯔깐루")), "양쯔깐루 완성 3단 컵 클로즈업 히어로"),
    (46, b_line(21), "완성 컵 뒤 땀 닦으며 뿌듯한 막내"),
    # Line 21 -> sc 34
    (34, b_line(22), "막내 계산기 탕 스파크 (2,630원)"),
    # Line 22 -> sc 35, 47
    (35, safe_split(b_line(22), b_line(23), find_t(22, "왕빨대까지")), "투명 컵 돔 뚜껑 닫기 탑뷰"),
    (47, b_line(23), "돔 뚜껑 옆 노란 왕빨대 세팅 클로즈업 (2,850원)"),
    # Line 23 -> sc 36, 37
    (36, safe_split(b_line(23), b_line(24), find_t(23, "재료")), "공장장 기절+대리 부채질"),
    (37, b_line(24), "바닥 공장장 빙글 눈 엄지척 클로즈업 (38.1%)"),
    # Line 24 -> sc 38
    (38, b_line(25), "3인 나란히 엄지척 인정 샷 (41.3%)"),
    # Line 25 -> sc 39, 40
    (39, safe_split(b_line(25), b_line(26), find_t(25, "생망고")), "회상1: 컵 측면 망고·코코넛 마블링 매크로"),
    (40, b_line(26), "회상2: 자몽 껍질 산더미 옆 루비 자몽 매크로"),
    # Line 26 -> sc 41, 42
    (41, safe_split(b_line(26), TOTAL, find_t(26, "알바생")), "막내 왕빨대 한모금 볼빵빵 엄지척"),
    (42, TOTAL, "엔딩: 자몽 껍질 옆 손목 파스 붙이고 뻗은 대리"),
]

cuts = []
prev = 0.0
max_dur = 0.0
for idx, (sid, end, note) in enumerate(raw_specs, 1):
    dur = round(end - prev, 2)
    max_dur = max(max_dur, dur)
    assert dur >= 0.58, f"Cut #{idx} too short: {dur}s ({note})"
    assert dur <= 2.65, f"Cut #{idx} too long (>2.65s risks <1.02x on 3s clip): {dur}s ({note})"
    cuts.append({"scene": sid, "end": end, "z0": 1.00, "z1": 1.07, "note": note})
    prev = end

cfg = {
    "bgm_vol": 0.16,
    "sfx_vol": 0.55,
    "bgm_start": 1.6,
    "clamps": {},
    "sfx_overrides": {},
    "cuts": cuts,
}
(ROOT / "tools" / "raw_cuts.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"raw_cuts.json written: {len(cuts)} cuts (42 unique scenes 1:1), total={TOTAL}s, avg={TOTAL/len(cuts):.2f}s/cut, maxCut={max_dur:.2f}s")
