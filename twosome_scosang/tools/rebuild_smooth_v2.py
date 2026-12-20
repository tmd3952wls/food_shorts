"""투썸 스초생 원가 편 v2: 렉/느림 0% 고속 44컷 재편집 + 전 컷 >=1.05x 정속/경쾌 가속 + 30fps 부드러운 동적 줌."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\twosome_scosang")
AUDIO = ROOT / "full" / "audio"
W, H, FPS = 1080, 1920, 30

timing = json.loads((AUDIO / "timing.json").read_text(encoding="utf-8"))
CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")
words = [{"n": e["n"], "t0": w[0], "t1": w[1], "w": CLEAN(w[2])}
         for e in timing for w in e["words"] if CLEAN(w[2])]

def find_t(line_n, kw):
    for w in words:
        if w["n"] == line_n and kw in w["w"]:
            return round(w["t0"], 2)
    raise ValueError((line_n, kw))

def line_start(n): return round(timing[n - 1]["start"], 2)
def line_end(n):   return round(timing[n - 1]["end"], 2)

# 각 원본 클립의 순수 활발 모션 구간 [active_start, active_end] (0.3s 모션 프로파일 기반 정지 구간 제거!)
ACTIVE = {
    1:  (0.30, 2.95),
    2:  (0.15, 2.75),
    3:  (0.25, 2.05),   # 2.1~3.0s 정지 제거!
    4:  (0.35, 2.35),   # 2.4~3.0s 정지 제거!
    5:  (0.15, 2.95),
    6:  (0.05, 2.95),
    7:  (0.25, 2.85),
    8:  (0.25, 2.35),   # 19초 부근: 활발 구간만 빠르고 경쾌하게!
    9:  (1.05, 2.95),   # 0~1.0s 느린 도입 제거 → 바로 윕팬 폭발!
    10: (0.25, 1.35),   # 1.4~3.0s 완전 얼음 정지 제거! (눈알 툭 1.1s만 사용!)
    11: (0.35, 2.35),   # 앞뒤 정지 제거!
    12: (0.30, 2.55),
    13: (0.10, 2.75),
    14: (0.35, 2.15),   # 앞뒤 정지 제거!
    15: (0.10, 2.75),
    16: (0.10, 2.95),
    17: (0.10, 2.75),
    18: (0.75, 2.45),   # 앞 0.7s·뒤 0.6s 정지 제거!
    19: (0.35, 2.95),
    20: (0.30, 2.75),
    21: (0.30, 2.95),
    22: (0.75, 2.95),   # 앞 0.75s 느림 제거!
    23: (0.55, 2.25),   # 앞 0.55s·뒤 0.75s 정지 제거!
    24: (0.20, 2.75),
}

TOTAL = round(line_end(26) + 0.60, 2)

# 44개 초고속 컷 (모든 컷 <= 2.1s, 슬로모션 0개! (scene_id, end_t, sub_start_ratio, z0, z1, note))
# sub_start_ratio: 0.0=ACTIVE 시작, 0.35=ACTIVE 중반
raw_cuts = [
    (1,  round(find_t(1, "39,000원") - 0.04, 2), 0.45, 1.00, 1.08, "훅: 스초생 폭발 매크로 (제일 역동적인 후반부)"),
    (2,  round(line_start(2) - 0.04, 2),         0.00, 1.00, 1.07, "영수증 경악 막내"),
    (3,  round(find_t(2, "너무") - 0.04, 2),     0.00, 1.00, 1.06, "돋보기 막내 째려봄"),
    (2,  round(line_start(3) - 0.04, 2),         0.30, 1.08, 1.15, "컷백: 막내 경악 줌"),
    (21, round(find_t(3, "1원까지") - 0.04, 2),  0.00, 1.02, 1.10, "고속 컷백: 계산기 탕"),
    (3,  round(line_start(4) - 0.04, 2),         0.25, 1.08, 1.15, "장비 탕 클로즈업"),
    (4,  round(find_t(4, "총") - 0.04, 2),       0.00, 1.00, 1.07, "대리 스초생 저울 올리기"),
    (4,  round(line_start(5) - 0.04, 2),         0.25, 1.08, 1.16, "저울 726g 펀치줌"),
    (5,  round(find_t(5, "크런치볼") - 0.04, 2), 0.00, 1.00, 1.06, "탑뷰 4구역 수술 분해"),
    (5,  round(line_start(6) - 0.04, 2),         0.30, 1.08, 1.15, "탑뷰 4구역 펀치줌"),
    (6,  round(line_start(7) - 0.04, 2),         0.00, 1.00, 1.07, "대리 시트 재료 돌진"),
    (7,  round(find_t(7, "박력분") - 0.04, 2),   0.00, 1.00, 1.08, "속사포1: 계란 2알 (+460)"),
    (7,  round(line_start(8) - 0.04, 2),         0.30, 1.08, 1.16, "속사포2: 박력분 (+154)"),
    # 19초 부근(sc-08): 절대 슬로모션 금지! 3개 초고속 컷으로 팍팍 전환!
    (8,  round(find_t(8, "발로나") - 0.04, 2),   0.00, 1.00, 1.09, "속사포3: 설탕 (+192, 경쾌 가속)"),
    (8,  round(find_t(8, "15그램") - 0.04, 2),   0.35, 1.08, 1.16, "속사포4: 발로나 코코아 펀치줌"),
    (21, round(line_start(9) - 0.04, 2),         0.35, 1.06, 1.14, "고속 컷백: 계산기 탕 (+630)"),
    (9,  round(find_t(9, "오븐에") - 0.04, 2),   0.00, 1.00, 1.08, "속사포5: 버터·우유 윕팬 (+590)"),
    (9,  round(line_start(10) - 0.04, 2),        0.35, 1.06, 1.14, "오븐 초코시트 굽기"),
    # sc-10은 눈알 툭(1.1s)만 쓰고 뒤는 공장장 경악 컷백으로 정지 0%!
    (10, round(find_t(10, "고작") - 0.04, 2),    0.00, 1.00, 1.08, "초코시트 번쩍 + 공장장 눈알 툭!"),
    (2,  round(line_start(11) - 0.04, 2),        0.20, 1.08, 1.16, "고속 컷백: 경악 (2,026원)"),
    (11, round(find_t(11, "싸구려") - 0.04, 2),  0.00, 1.00, 1.07, "막내 경고 손가락 (문제는#1)"),
    (11, round(line_start(12) - 0.04, 2),        0.20, 1.07, 1.15, "대리 거대 다크초콜릿 등장"),
    (12, round(find_t(12, "250그램") - 0.04, 2), 0.00, 1.00, 1.08, "속사포6: 동물성 생크림 콸콸"),
    (12, round(line_start(13) - 0.04, 2),        0.25, 1.08, 1.16, "생크림 펀치줌 (+2,500)"),
    (13, round(find_t(13, "90그램") - 0.04, 2),  0.00, 1.00, 1.08, "속사포7: 벨기에 다크 커버춰 폭포"),
    (13, round(line_start(14) - 0.04, 2),        0.25, 1.08, 1.16, "다크 커버춰 펀치줌 (+2,340)"),
    (14, round(line_start(15) - 0.04, 2),        0.00, 1.00, 1.08, "막내 크런치볼 핀셋 클로즈업"),
    (15, round(find_t(15, "그냥") - 0.04, 2),    0.00, 1.00, 1.08, "크런치볼 반갈 매크로"),
    (15, round(line_start(16) - 0.04, 2),        0.35, 1.08, 1.16, "크런치볼 바삭 심지 펀치줌"),
    (16, round(find_t(16, "40그램") - 0.04, 2),  0.00, 1.00, 1.08, "속사포8: 발로나 크런치볼 우박"),
    (16, round(line_start(17) - 0.04, 2),        0.35, 1.08, 1.16, "크런치볼 펀치줌 (+2,200)"),
    (17, round(find_t(17, "220그램") - 0.04, 2), 0.00, 1.00, 1.08, "속사포9: 겨울 생딸기 빽빽 토핑"),
    (17, round(line_start(18) - 0.04, 2),        0.30, 1.08, 1.16, "생딸기 펀치줌 (+3,520)"),
    # sc-18은 정지 구간 제거한 0.75~2.45(1.7s)만 쓰고 뒤는 컷백!
    (18, round(find_t(18, "통째로") - 0.04, 2),  0.00, 1.00, 1.08, "물러진 딸기 1알+공장장 한숨 (문제는#2)"),
    (18, round(line_start(19) - 0.04, 2),        0.30, 1.10, 1.18, "공장장 한숨 펀치줌"),
    (19, round(line_start(20) - 0.04, 2),        0.00, 1.00, 1.09, "속사포10: 전기 계량기 초고속 (+220)"),
    (20, round(line_start(21) - 0.04, 2),        0.00, 1.00, 1.08, "스초생 완성 히어로 샷"),
    (21, round(line_start(22) - 0.04, 2),        0.00, 1.00, 1.10, "막내 계산기 탕! (12,806원)"),
    (22, round(line_start(23) - 0.04, 2),        0.00, 1.00, 1.08, "케이크 상자·초·칼 포장 (14,006원)"),
    # sc-23(0.55~2.25 = 1.7s 활발): 절대 0.68x 슬로모션 금지! 3개 고속 컷으로 쪼개기!
    (23, round(find_t(23, "재료") - 0.04, 2),    0.00, 1.00, 1.08, "공장장 기절+대리 부채질"),
    (23, round(line_start(24) - 0.04, 2),        0.25, 1.08, 1.16, "공장장 기절 엄지척 펀치줌 (32.8%)"),
    (21, round(find_t(24, "거의") - 0.04, 2),    0.20, 1.05, 1.13, "고속 컷백: 계산기 스파크"),
    (23, round(line_start(25) - 0.04, 2),        0.10, 1.06, 1.14, "공장장 엄지척 인정 (35.9%)"),
    (17, round(find_t(25, "고급") - 0.04, 2),    0.20, 1.04, 1.12, "회상 고속컷1: 딸기"),
    (16, round(line_start(26) - 0.04, 2),        0.30, 1.04, 1.12, "회상 고속컷2: 고급 초콜릿·크런치볼"),
    (24, TOTAL,                                  0.00, 1.00, 1.08, "엔딩: 막내 한입 초코크림 엄지척"),
]

# Validate EVERY cut has zero slow-motion (avail >= target * 1.02 or minimal speed >= 1.05x!)
plan, cuts = [], []
prev = 0.0
for idx, (sid, end, ratio, z0, z1, note) in enumerate(raw_cuts, 1):
    target = round(end - prev, 2)
    a0, a1 = ACTIVE[sid]
    span = a1 - a0
    # Start offset inside active window, clamped so remaining active span >= target * 1.05 (if span allows)
    desired_ss = a0 + span * ratio
    max_ss = max(a0, a1 - target * 1.08)
    ss = round(min(desired_ss, max_ss), 2)
    avail = round(a1 - ss, 2)
    # Playback speed: ALWAYS >= 1.02x (NEVER slow-motion!). If avail >= target*1.12, play at lively 1.12x~1.22x!
    if avail >= target * 1.18:
        play_speed = 1.18
    elif avail >= target * 1.05:
        play_speed = round(avail / target, 3)
    else:
        # Even if slightly shorter than active span, use full clip up to 2.95s if needed, NEVER < 1.0x!
        full_avail = round(2.95 - ss, 2)
        if full_avail >= target * 1.02:
            play_speed = round(min(1.15, full_avail / target), 3)
        else:
            ss = a0
            play_speed = max(1.02, round((2.95 - ss) / target, 3))
    assert play_speed >= 1.0, f"Cut #{idx} sc-{sid} slowed: {play_speed}"
    plan.append({"cut": idx, "scene": sid, "start": round(prev, 2), "end": end, "dur": target,
                 "ss": ss, "speed": play_speed, "z0": z0, "z1": z1, "note": note})
    cuts.append({"file": str(ROOT / "vid" / f"scene-{sid:02d}.mp4").replace("\\", "/"),
                 "end": end, "ss": ss, "speed": play_speed, "z0": z0, "z1": z1})
    prev = end

(ROOT / "full" / "cut_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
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
print(f"SMOOTH v2 PLAN: {len(plan)} cuts in {TOTAL}s (avg {TOTAL/len(plan):.2f}s/cut, minSpeed={min(c['speed'] for c in plan):.2f}x, maxDur={max(c['dur'] for c in plan):.2f}s)")
for c in plan:
    print(f"  #{c['cut']:02d} sc-{c['scene']:02d} {c['start']:5.2f}-{c['end']:5.2f} ({c['dur']:4.2f}s) ss={c['ss']:4.2f} spd={c['speed']:.2f}x z={c['z0']:.2f}->{c['z1']:.2f} | {c['note']}")

# --- Build smooth 30fps dynamic-zoom cuts ---
work = ROOT / "full" / "_build_typo_v2"
work.mkdir(parents=True, exist_ok=True)

def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-3000:])
    return p.stdout

t0, segs = 0.0, []
for i, c in enumerate(cuts):
    target = round(c["end"] * FPS) / FPS - t0
    nf = round(target * FPS)
    src = Path(c["file"])
    ss = float(c["ss"])
    spd = float(c["speed"])   # >= 1.02 always!
    z0, z1 = float(c["z0"]), float(c["z1"])
    dst = work / f"cut{i:02d}.mkv"

    # 1) Speed up slightly (>=1.02x, ZERO slow-mo!), convert to 30fps, then apply smooth subpixel 30fps zoom!
    # zoompan with d=1 processes every 30fps frame 1:1 -> buttery smooth 30fps camera motion!
    z_expr = f"{z0:.4f}+({z1 - z0:.4f})*min(in/{max(1, nf - 1)},1)"
    vf = (
        f"[0:v]setpts={1.0/spd:.5f}*PTS,"
        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.3,"
        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
        f"setsar=1,format=yuv420p[v];"
        f"[0:a]atempo={min(2.0, spd):.5f},volume=1.0,aresample=48000,apad[a]"
    )
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", src,
         "-filter_complex", vf,
         "-map", "[v]", "-map", "[a]",
         "-frames:v", nf, "-t", f"{target:.4f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-c:a", "pcm_s16le", "-ac", "2", dst])
    segs.append(dst)
    t0 += target

lst = work / "list.txt"
lst.write_text("\n".join(f"file '{s.as_posix()}'" for s in segs), encoding="utf-8")
joined = work / "joined.mkv"
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
print(f"joined.mkv built: {len(segs)} cuts, {t0:.2f}s ({round(t0*FPS)} frames)")
