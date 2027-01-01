"""국도 좁은 골목길 8대 배경 전환 편 — 무정적 논스톱 폴리 효과음 믹서 + 자막·HUD 알파 오버레이 빌더."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np

EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\narrow_alley")
AUD = EP / "audio"
REND = EP / "renders"
SFX_DIR = Path(r"C:\Users\tmd39\Desktop\효과음\효과음2869개")
SR = 48000


def load_stereo(p: Path) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(p),
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(SR), "pipe:1"
    ])
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def save_wav(p: Path, arr: np.ndarray):
    p.parent.mkdir(parents=True, exist_ok=True)
    cl = np.clip(arr, -0.99, 0.99).astype(np.float32)
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
        "-c:a", "pcm_s24le", str(p)
    ], stdin=subprocess.PIPE)
    proc.communicate(cl.tobytes())
    if proc.returncode != 0:
        raise RuntimeError(f"Failed saving {p}")


def prep_sfx(fname: str, dur_s: float, gain_db: float, trim_onset=True, offset_s=0.0, fi_s=0.01, fo_s=0.08):
    p = SFX_DIR / fname
    if not p.is_file():
        raise FileNotFoundError(f"Missing SFX: {p}")
    a = load_stereo(p)
    if offset_s > 0:
        a = a[int(offset_s * SR):]
    if trim_onset and len(a) > 0:
        mono = np.max(np.abs(a), axis=1)
        pk = float(np.max(mono))
        if pk > 1e-4:
            idx = int(np.argmax(mono > pk * 0.08))
            a = a[max(0, idx - int(0.008 * SR)):]
    n_want = max(0, int(dur_s * SR))
    if len(a) > n_want:
        a = a[:n_want].copy()
    if len(a) == 0:
        return np.zeros((0, 2), dtype=np.float32)
    pk = float(np.max(np.abs(a)))
    if pk > 1e-5:
        a = a / pk
    fi = min(int(fi_s * SR), len(a) // 3)
    fo = min(int(fo_s * SR), len(a) // 2)
    if fi > 1:
        a[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 1:
        a[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return a * float(10.0 ** (gain_db / 20.0))


def place(mix: np.ndarray, clip: np.ndarray, t0: float, pan: float = 0.0):
    i0 = max(0, int(round(t0 * SR)))
    if i0 >= len(mix) or len(clip) == 0:
        return
    i1 = min(len(mix), i0 + len(clip))
    seg = clip[:i1 - i0].copy()
    ang = (pan + 1.0) * (math.pi / 4.0)
    seg[:, 0] *= math.cos(ang) * math.sqrt(2.0)
    seg[:, 1] *= math.sin(ang) * math.sqrt(2.0)
    mix[i0:i1] += seg


def fw(timing, ln, sub):
    for t0, t1, w in timing[ln - 1]["words"]:
        if sub in w:
            return t0, t1
    return timing[ln - 1]["start"], timing[ln - 1]["end"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    narr = load_stereo(AUD / "narration.wav")
    n_tot = len(narr)
    tot_dur = round(n_tot / SR, 3)
    timing = json.loads((AUD / "timing.json").read_text(encoding="utf-8"))
    sfx = np.zeros_like(narr)

    # 8대 배경 전환 타점 & 단어 타임스탬프 매핑
    t_meet, _  = fw(timing, 1, "마주치면")
    t_1cm, _   = fw(timing, 2, "1센티")
    t_turn, _  = fw(timing, 3, "꺾었다가")
    t_scr, _   = fw(timing, 3, "긁으면")

    t_w2       = timing[3]["start"]   # World 2: 왕복 4차선 국도 삼거리
    t_horn1, _ = fw(timing, 5, "빵빵")

    t_w3       = timing[5]["start"]   # World 3: 폭우 내리는 야간 네온 국도
    t_w4       = timing[6]["start"]   # World 4: 시골 논두렁 진흙 농로
    t_mud, _   = fw(timing, 7, "진흙탕")
    t_slip, _  = fw(timing, 8, "미끄러져")
    t_paddy, _ = fw(timing, 8, "꽂혀")

    t_w5       = timing[8]["start"]   # World 5: 6차선 고속도로 톨게이트 & 고가교
    t_w6       = timing[9]["start"]   # World 6: 주황 조명 산악 터널 양방향 렉카
    t_tun_m, _ = fw(timing, 10, "마주쳐")

    t_w7       = timing[10]["start"]  # World 7: 불도저 담벼락 철거 & 지하 하수관 싱크홀 붕괴
    t_wall, _  = fw(timing, 11, "밀다가")
    t_pipe, _  = fw(timing, 11, "터지며")
    t_sink, _  = fw(timing, 11, "싱크홀")
    t_fall, _  = fw(timing, 12, "추락한")
    t_brk, _   = fw(timing, 12, "브레이크")

    t_w8       = timing[13]["start"]  # World 8: 해 질 녘 국도 골목 입구 루프

    # 배경 전환 시마다 경쾌한 카메라 휩 스우쉬(212_쉭쉭 스우쉬 / 009_쉭) + 공간별 실감 폴리 사운드 배치!
    cues = [
        # World 1: 좁은 벽돌 골목 진입 & 급브레이크 & 1cm 레이저 & 미러 스파크
        (0.05,          "0632_자동차 지나가는 소리.mp3", 1.85, -16.5, True, 0.0, 0.03, 0.25, -0.2),
        (t_meet - 0.12, "313_자동차 급 브레이크 소리.mp3", 1.15, -12.5, True, 0.0, 0.005, 0.20, 0.0),
        (t_1cm - 0.04,  "1395_렌즈 자동 초점 기계음.mp3", 0.55, -13.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_turn - 0.02, "1028_공회전시  엔진 가속 소리.mp3", 0.65, -15.0, True, 0.0, 0.01, 0.08, -0.15),
        (t_scr - 0.02,  "0811_유리 짧게 깨지는 소리.mp3", 0.50, -11.5, True, 0.0, 0.004, 0.08, 0.05),
        (t_scr,         "559_전기 충격 소리.mp3", 0.52, -14.0, True, 0.0, 0.005, 0.10, 0.10),

        # World 2: 왕복 4차선 국도 삼거리 전환 스우쉬 + 트럭 엔진 + 연속 경적 대란
        (t_w2 - 0.05,   "212_쉭쉭 스우쉬.mp3", 0.48, -14.5, True, 0.0, 0.005, 0.10, 0.0),
        (t_w2 + 0.15,   "1275_버스 엔진.mp3", max(2.5, t_w3 - t_w2 - 0.2), -21.5, False, 0.5, 0.20, 0.30, 0.0),
        (t_w2 + 1.40,   "280_자동차 경적(빵빵) 소리.mp3", 0.90, -15.0, True, 0.0, 0.01, 0.12, -0.35),
        (t_horn1 - 0.05,"0634_자동차 경적(빠앙) 소리.mp3", 0.85, -13.5, True, 0.0, 0.008, 0.12, 0.30),
        (t_horn1 + 0.95,"1027_자동차 경적소리5.mp3", 0.80, -15.0, True, 0.0, 0.01, 0.12, -0.20),

        # World 3: 폭우 내리는 한밤중 야간 네온 국도 (돌풍/빗소리 앰비언스 + 오토바이 배달음)
        (t_w3 - 0.05,   "009_쉭.mp3", 0.42, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_w3 + 0.05,   "1403_수량이 조금 있는 계곡 물소리.mp3", max(2.0, t_w4 - t_w3 - 0.1), -19.5, False, 0.8, 0.20, 0.25, 0.0),
        (t_w3 + 2.10,   "1656_오토바이 공회전.mp3", 1.80, -18.5, False, 1.0, 0.15, 0.25, 0.25),

        # World 4: 시골 논두렁 진흙 농로 덤프트럭 처박힘 & 20대 논물 도미노 첨벙!
        (t_w4 - 0.05,   "212_쉭쉭 스우쉬.mp3", 0.45, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_w4 + 0.20,   "1028_공회전시  엔진 가속 소리.mp3", 1.40, -15.5, True, 0.0, 0.02, 0.18, -0.20),
        (t_mud - 0.05,  "1309_물 첨벙 3.mp3", 1.35, -12.0, True, 0.0, 0.006, 0.22, -0.15),
        (t_slip - 0.05, "078_급브레이크.mp3", 0.90, -14.0, True, 0.0, 0.008, 0.15, 0.15),
        (t_paddy - 0.20,"0643_물 첨벙 1.mp3", 1.30, -12.5, True, 0.0, 0.008, 0.22, 0.20),
        (t_paddy + 0.15,"0611_철문 닫는 소리.mp3", 0.75, -14.0, True, 0.0, 0.006, 0.15, -0.10),

        # World 5: 6차선 고속도로 톨게이트 & 고가교 500대 마비
        (t_w5 - 0.05,   "009_쉭.mp3", 0.42, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_w5 + 0.15,   "1275_버스 엔진.mp3", max(1.8, t_w6 - t_w5 - 0.15), -21.0, False, 1.2, 0.18, 0.25, 0.0),
        (t_w5 + 1.10,   "280_자동차 경적(빵빵) 소리.mp3", 0.85, -15.5, True, 0.0, 0.01, 0.12, 0.30),
        (t_w5 + 2.30,   "1027_자동차 경적소리5.mp3", 0.80, -16.0, True, 0.0, 0.01, 0.12, -0.30),

        # World 6: 산악 터널 내부 양방향 견인차 출동 & 급정거 대치
        (t_w6 - 0.05,   "212_쉭쉭 스우쉬.mp3", 0.45, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_w6 + 0.20,   "0632_자동차 지나가는 소리.mp3", 1.70, -15.5, True, 0.0, 0.02, 0.20, -0.25),
        (t_tun_m - 0.10,"313_자동차 급 브레이크 소리.mp3", 1.05, -12.5, True, 0.0, 0.005, 0.16, 0.0),
        (t_tun_m + 0.35,"0634_자동차 경적(빠앙) 소리.mp3", 0.65, -14.0, True, 0.0, 0.006, 0.10, 0.20),

        # World 7: 불도저 담벼락 철거 -> 노후 하수관 폭발 -> 아스팔트 싱크홀 대붕괴 & 6m 추락!
        (t_w7 - 0.05,   "009_쉭.mp3", 0.42, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_wall - 0.10, "0969_철문 두르리는 소리.mp3", 1.10, -13.0, True, 0.0, 0.006, 0.16, -0.15),
        (t_pipe - 0.05, "1309_물 첨벙 3.mp3", 1.25, -12.5, True, 0.0, 0.006, 0.20, 0.10),
        (t_sink - 0.08, "0844_파괴 소리1.mp3", 2.15, -10.5, True, 0.0, 0.005, 0.30, 0.0),
        (t_sink + 0.12, "084_폭발 -b묵직.mp3", 2.20, -10.0, True, 0.0, 0.005, 0.40, 0.0),
        (t_fall - 0.05, "0696_유리창 산산조각나는 소리2.mp3", 1.50, -13.0, True, 0.0, 0.008, 0.25, 0.15),
        (t_brk + 0.06,  "2082_자동차 사이드브레이크 소리2.mp3", 0.48, -13.5, True, 0.0, 0.005, 0.08, 0.0),

        # World 8: 해 질 녘 국도 골목 입구 상승 루프 복귀
        (t_w8 - 0.04,   "212_쉭쉭 스우쉬.mp3", 0.50, -15.0, True, 0.0, 0.006, 0.12, 0.0),
        (t_w8 + 0.35,   "046_바람.mp3", max(1.2, tot_dur - t_w8 - 0.4), -21.5, False, 0.3, 0.20, 0.35, 0.0),
    ]

    for t0, fn, dur, gdb, tr, off, fi, fo, pan in cues:
        place(sfx, prep_sfx(fn, dur, gdb, trim_onset=tr, offset_s=off, fi_s=fi, fo_s=fo), t0, pan=pan)

    venv = np.max(np.abs(narr), axis=1)
    win = int(0.050 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    senv = np.convolve(venv, kern, mode="same")
    duck = np.convolve(np.where(senv > 0.020, 0.68, 1.0).astype(np.float32), kern, mode="same")[:, None]
    mixed = narr + sfx * duck

    raw_w = AUD / "_mix_alley_raw.wav"
    mst_w = AUD / "master_mix.wav"
    save_wav(raw_w, mixed)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_w),
        "-af", "loudnorm=I=-15.5:TP=-1.5:LRA=7.0",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(mst_w)
    ])
    m_arr = load_stereo(mst_w)[:n_tot]
    save_wav(mst_w, m_arr)
    raw_w.unlink(missing_ok=True)
    print(f"[AUDIO MASTER OK] {mst_w} ({tot_dur:.2f}s, {round(tot_dur * args.fps)} frames @ {args.fps}fps)", flush=True)

    REND.mkdir(parents=True, exist_ok=True)
    ov_mov = REND / f"overlay_{args.width}x{args.height}_{args.fps}fps.mov"
    subprocess.check_call([
        sys.executable, str(EP / "tools" / "make_narrow_alley_overlay.py"),
        str(EP), "--total", f"{tot_dur:.4f}", "--out", str(ov_mov),
        "--width", str(args.width), "--height", str(args.height), "--fps", str(args.fps),
    ])
    print(f"[OVERLAY OK] {ov_mov} ({ov_mov.stat().st_size / (1024*1024):.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
