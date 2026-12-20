"""투썸 스초생 원가 편 v3: 연속 중복 0% (42개 고유 씬 · 46컷) + 자동 모션 프로파일 정지 구간 제거 + 전 컷 >=1.02x + 30fps 동적 줌."""
import json, subprocess, sys
import numpy as np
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

# 1) 42개 전 클립의 0.1s 단위 모션 프로파일을 자동 분석해 정지 구간 제거한 황금 활발 구간 [a0, a1] 추출
def find_active_window(mp4_path: Path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(mp4_path), "-vf", "scale=120:214", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True
    ).stdout
    fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 214, 120).astype(np.float32)
    diffs = np.mean(np.abs(fr[1:] - fr[:-1]), axis=(1, 2))
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4_path)],
        capture_output=True, text=True, check=True
    ).stdout.strip())
    fps = len(fr) / dur
    # 0.25s moving average
    win = max(3, int(round(0.25 * fps)))
    sm = np.convolve(diffs, np.ones(win) / win, mode="same")
    # Active frames: sm >= 1.5
    idx = np.where(sm >= 1.5)[0]
    if len(idx) < int(0.8 * fps):
        return (0.15, round(dur - 0.10, 2), round(dur, 2))
    a0 = max(0.08, round(float(idx[0]) / fps, 2))
    a1 = min(round(dur - 0.08, 2), round(float(idx[-1] + 1) / fps, 2))
    if a1 - a0 < 1.1:
        a0, a1 = 0.15, round(dur - 0.10, 2)
    return (a0, a1, round(dur, 2))

ACTIVE = {}
print("=== AUTO MOTION PROFILE (42 CLIPS) ===")
for sid in range(1, 43):
    p = ROOT / "vid" / f"scene-{sid:02d}.mp4"
    a0, a1, sd = find_active_window(p)
    if sid == 39:
        a0, a1 = 0.05, 1.15   # 1.2s 이후 저울 '500g' 텍스트 노출 원천 차단
    ACTIVE[sid] = (a0, a1, sd)
    if sid >= 25 or (a1 - a0) < 2.0:
        print(f"  sc-{sid:02d}: active=[{a0:4.2f}, {a1:4.2f}] ({a1-a0:4.2f}s / {sd:4.2f}s)")

TOTAL = round(line_end(26) + 0.60, 2)

# 2) 46컷 — 연속 중복 0% (42개 고유 씬 배치!)
# (scene_id, end_t, z0, z1, note)
raw_cuts = [
    (1,  round(find_t(1, "39,000원") - 0.04, 2), 1.00, 1.07, "훅: 스초생 폭발 매크로"),
    (2,  round(line_start(2) - 0.04, 2),         1.00, 1.06, "영수증 경악 막내"),
    (3,  round(find_t(2, "너무") - 0.04, 2),     1.00, 1.06, "돋보기 막내 째려봄"),
    (25, round(line_start(3) - 0.04, 2),         1.00, 1.07, "신규25: 막내 가격 억울 손가락 정면샷"),
    (21, round(find_t(3, "1원까지") - 0.04, 2),  1.00, 1.07, "막내 계산기 탕"),
    (26, round(line_start(4) - 0.04, 2),         1.00, 1.07, "신규26: 계량 장비 탑뷰 클로즈업"),
    (4,  round(find_t(4, "총") - 0.04, 2),       1.00, 1.06, "대리 스초생 저울 올리기"),
    (27, round(line_start(5) - 0.04, 2),         1.00, 1.07, "신규27: 저울 위 스초생 726g 초근접 매크로"),
    (5,  round(find_t(5, "크런치볼") - 0.04, 2), 1.00, 1.06, "탑뷰 4구역 수술 분해"),
    (28, round(line_start(6) - 0.04, 2),         1.00, 1.07, "신규28: 분해 딸기·크런치볼 매크로"),
    (6,  round(line_start(7) - 0.04, 2),         1.00, 1.06, "대리 시트 재료 돌진"),
    (7,  round(find_t(7, "박력분") - 0.04, 2),   1.00, 1.07, "속사포1: 계란 2알 (+460)"),
    (29, round(line_start(8) - 0.04, 2),         1.00, 1.07, "신규29: 박력분 포대 밀가루 스쿱 (+154)"),
    (8,  round(find_t(8, "발로나") - 0.04, 2),   1.00, 1.07, "속사포3: 백설탕 폭포 (+192)"),
    (30, round(find_t(8, "15그램") - 0.04, 2),   1.00, 1.07, "신규30: 발로나 코코아파우더 체 전용"),
    (31, round(line_start(9) - 0.04, 2),         1.00, 1.07, "신규31: 초코 반죽 거품기 휘젓기 (+630)"),
    (9,  round(find_t(9, "오븐에") - 0.04, 2),   1.00, 1.07, "속사포5: 버터·우유 윕팬 (+590)"),
    (32, round(line_start(10) - 0.04, 2),        1.00, 1.07, "신규32: 오븐에서 초코시트 꺼내기"),
    (10, round(find_t(10, "고작") - 0.04, 2),    1.00, 1.07, "초코시트 번쩍 + 공장장 눈알 툭!"),
    (33, round(line_start(11) - 0.04, 2),        1.00, 1.08, "신규33: 공장장 눈알 경악 단독 클로즈업 (2,026원)"),
    (11, round(find_t(11, "싸구려") - 0.04, 2),  1.00, 1.07, "막내 경고 손가락 + 대리 거대 초콜릿 (문제는#1)"),
    (34, round(line_start(12) - 0.04, 2),        1.00, 1.07, "신규34: 대리 다크초콜릿 도마 칼질"),
    (12, round(find_t(12, "250그램") - 0.04, 2), 1.00, 1.07, "속사포6: 동물성 생크림 콸콸"),
    (35, round(line_start(13) - 0.04, 2),        1.00, 1.07, "신규35: 생크림 고속 휘핑 탑뷰 (+2,500)"),
    (13, round(find_t(13, "90그램") - 0.04, 2),  1.00, 1.07, "속사포7: 벨기에 다크 커버춰 폭포"),
    (36, round(line_start(14) - 0.04, 2),        1.00, 1.07, "신규36: 초코 가나슈 크림 소용돌이 (+2,340)"),
    (14, round(line_start(15) - 0.04, 2),        1.00, 1.07, "막내 크런치볼 핀셋 클로즈업"),
    (15, round(find_t(15, "그냥") - 0.04, 2),    1.00, 1.07, "크런치볼 반갈 매크로"),
    (37, round(line_start(16) - 0.04, 2),        1.00, 1.07, "신규37: 막내 크런치볼 한알 씹고 감탄"),
    (16, round(find_t(16, "40그램") - 0.04, 2),  1.00, 1.07, "속사포8: 발로나 크런치볼 우박"),
    (38, round(line_start(17) - 0.04, 2),        1.00, 1.07, "신규38: 케이크 단면 크런치볼 샌딩 (+2,200)"),
    (17, round(find_t(17, "220그램") - 0.04, 2), 1.00, 1.07, "속사포9: 겨울 생딸기 빽빽 토핑"),
    (39, round(find_t(17, "3,520원") - 0.04, 2), 1.00, 1.08, "신규39: 겨울 생딸기 한바구니 저울 (빈화면 앞1초만)"),
    (27, round(line_start(18) - 0.04, 2),        1.05, 1.13, "스초생 윗면 생딸기 꽉참 (+3,520)"),
    (18, round(find_t(18, "통째로") - 0.04, 2),  1.00, 1.07, "물러진 딸기 1알+공장장 한숨 (문제는#2)"),
    (40, round(line_start(19) - 0.04, 2),        1.00, 1.07, "신규40: 물러진 딸기 보고 좌절 막내"),
    (19, round(line_start(20) - 0.04, 2),        1.00, 1.08, "속사포10: 전기 계량기 초고속 (+220)"),
    (20, round(line_start(21) - 0.04, 2),        1.00, 1.07, "스초생 완성 히어로 샷"),
    (21, round(line_start(22) - 0.04, 2),        1.00, 1.08, "막내 계산기 탕! (12,806원)"),
    (22, round(line_start(23) - 0.04, 2),        1.00, 1.07, "케이크 상자·초·칼 포장 (14,006원)"),
    (23, round(find_t(23, "재료") - 0.04, 2),    1.00, 1.07, "공장장 기절+대리 부채질"),
    (41, round(line_start(24) - 0.04, 2),        1.00, 1.08, "신규41: 공장장 바닥 엄지척 타이트 (32.8%)"),
    (42, round(line_start(25) - 0.04, 2),        1.00, 1.07, "신규42: 3인 나란히 엄지척 인정 (35.9%)"),
    (39, round(find_t(25, "고급") - 0.04, 2),    1.04, 1.12, "회상 콜백1: 겨울 생딸기 바구니"),
    (38, round(line_start(26) - 0.04, 2),        1.04, 1.12, "회상 콜백2: 크런치볼 초코 단면"),
    (24, TOTAL,                                  1.00, 1.07, "엔딩: 막내 한입 초코크림 엄지척"),
]

# Verify ZERO consecutive duplicate scenes!
for i in range(1, len(raw_cuts)):
    assert raw_cuts[i][0] != raw_cuts[i - 1][0], f"Consecutive duplicate at cut {i+1}: sc-{raw_cuts[i][0]}"

plan, cuts = [], []
prev = 0.0
for idx, (sid, end, z0, z1, note) in enumerate(raw_cuts, 1):
    target = round(end - prev, 2)
    a0, a1, sd = ACTIVE[sid]
    avail = round(a1 - a0, 2)
    ss = a0
    if avail >= target * 1.16:
        spd = 1.16
    elif avail >= target * 1.04:
        spd = round(avail / target, 3)
    else:
        # Use up to sd-0.06 so we NEVER slow down (<1.0x)!
        full_avail = round(sd - 0.06 - ss, 2)
        if full_avail >= target * 1.02:
            spd = round(min(1.14, full_avail / target), 3)
        else:
            ss = 0.05
            spd = max(1.02, round((sd - 0.06 - ss) / target, 3))
    assert spd >= 1.0, f"Cut #{idx} slowed: {spd}"
    plan.append({"cut": idx, "scene": sid, "start": round(prev, 2), "end": end, "dur": target,
                 "ss": ss, "speed": spd, "z0": z0, "z1": z1, "note": note})
    cuts.append({"file": str(ROOT / "vid" / f"scene-{sid:02d}.mp4").replace("\\", "/"),
                 "end": end, "ss": ss, "speed": spd, "z0": z0, "z1": z1})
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
uniq = len(set(c["scene"] for c in plan))
print(f"\nUNIQUE v3 PLAN: {len(plan)} cuts ({uniq} unique scenes, 0 consecutive dupes!) in {TOTAL}s (avg {TOTAL/len(plan):.2f}s/cut, minSpeed={min(c['speed'] for c in plan):.2f}x)")

work = ROOT / "full" / "_build_typo_v3"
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
    ss, spd, z0, z1 = float(c["ss"]), float(c["speed"]), float(c["z0"]), float(c["z1"])
    dst = work / f"cut{i:02d}.mkv"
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
print(f"joined.mkv v3 built: {len(segs)} cuts, {t0:.2f}s ({round(t0*FPS)} frames)")
