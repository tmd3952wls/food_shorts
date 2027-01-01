"""외나무다리 300대 본편(S3 Pro 1.0배속 감정 태그) timing.json 단어 타임스탬프 1:1 동적 동기화 폴리 믹서 + 60fps 자막·HUD 오버레이 생성기."""
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np

EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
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
    narr = load_stereo(AUD / "narration.wav")
    n_tot = len(narr)
    tot_dur = round(n_tot / SR, 3)
    timing = json.loads((AUD / "timing.json").read_text(encoding="utf-8"))
    pauses = json.loads((AUD / "pauses.json").read_text(encoding="utf-8"))
    sfx = np.zeros_like(narr)

    # 1.0배속 대사 단어 타임스탬프 실시간 조회
    t_meet, _  = fw(timing, 1, "마주치면")
    t_edge, _  = fw(timing, 2, "아슬아슬")
    t_1cm, _   = fw(timing, 2, "1센티")
    t_mov, _   = fw(timing, 3, "움직였다가")
    t_scr, _   = fw(timing, 3, "긁으면")
    t_who, _   = fw(timing, 3, "누가")
    t_l4_s, t_l4_e = timing[3]["start"], timing[3]["end"]
    t_day, _   = fw(timing, 4, "밤낮")
    t_l5_s     = timing[4]["start"]
    t_l6_e     = timing[5]["end"]
    t_bump, _  = fw(timing, 7, "범퍼")
    t_flr, _   = fw(timing, 7, "2층")
    t_300, _   = fw(timing, 8, "300대")
    t_l10_s    = timing[9]["start"]
    t_crk, _   = fw(timing, 10, "우지끈")
    t_horn, _  = fw(timing, 11, "빵")
    t_brg, _   = fw(timing, 11, "외나무다리가")
    t_smsh, _  = fw(timing, 11, "박살")
    t_pour, _  = fw(timing, 11, "쏟아져")
    t_l12_s    = timing[11]["start"]
    t_brk, _   = fw(timing, 12, "브레이크")
    t_l13_s    = timing[12]["start"]
    t_l14_s, t_l14_e = timing[13]["start"], timing[13]["end"]

    cues = [
        # Act 1: 협곡 돌풍 + 슈퍼카 맞돌진 + 급브레이크 + 타이어 오버행 자갈 추락 + 1cm 레이저
        (0.04,            "1313_돌풍 3.mp3", 2.60, -18.5, False, 0.2, 0.08, 0.35,  0.0),
        (0.55,            "0632_자동차 지나가는 소리.mp3", 2.10, -17.5, True, 0.0, 0.04, 0.25, -0.25),
        (1.40,            "0882_나무 바닥이 삐걱거리는 소리 3.mp3", 1.50, -16.5, True, 0.0, 0.02, 0.20,  0.10),
        (t_meet - 0.14,   "313_자동차 급 브레이크 소리.mp3", 1.25, -13.0, True, 0.0, 0.006, 0.22, 0.0),
        (t_edge - 0.05,   "1670_나무 바닥이 삐걱거리는 소리 2.mp3", 2.35, -15.5, True, 0.0, 0.02, 0.25,  0.15),
        (t_edge + 0.42,   "0718_자갈밭 걷기 소리.mp3", 1.75, -18.0, True, 0.0, 0.03, 0.25, -0.20),
        (t_1cm - 0.04,    "1395_렌즈 자동 초점 기계음.mp3", 0.58, -14.0, True, 0.0, 0.005, 0.08, 0.0),

        # Act 2: 엔진 움찔 + 사이드미러 스파크 + 사이드브레이크 -> [Pause #3 무음] -> 밤낮 타임랩스
        (t_mov - 0.02,    "1028_공회전시  엔진 가속 소리.mp3", 0.65, -16.0, True, 0.0, 0.01, 0.08, -0.15),
        (t_scr - 0.02,    "0811_유리 짧게 깨지는 소리.mp3", 0.55, -11.5, True, 0.0, 0.004, 0.10, 0.0),
        (t_scr,           "559_전기 충격 소리.mp3", 0.60, -14.5, True, 0.0, 0.005, 0.12, 0.10),
        (t_who - 0.10,    "2082_자동차 사이드브레이크 소리2.mp3", 0.45, -13.5, True, 0.0, 0.005, 0.06, 0.0),
        (t_l4_s + 0.08,   "1656_오토바이 공회전.mp3", max(1.0, t_l4_e - t_l4_s - 0.15), -22.0, False, 1.5, 0.18, 0.35, 0.0),
        (t_day + 0.05,    "212_쉭쉭 스우쉬.mp3", 0.70, -15.5, True, 0.0, 0.01, 0.12, -0.25),
        (t_day + 1.35,    "212_쉭쉭 스우쉬.mp3", 0.70, -15.5, True, 0.0, 0.01, 0.12,  0.25),
        (t_l4_e - 0.65,   "212_쉭쉭 스우쉬.mp3", 0.55, -16.5, True, 0.0, 0.01, 0.12,  0.0),

        # Act 3: 양쪽 다리 입구 정체 엔진음 + 연속 클락션 + 급브레이크
        (t_l5_s + 0.25,   "1275_버스 엔진.mp3", max(2.0, t_l6_e - t_l5_s - 0.5), -23.5, False, 0.5, 0.30, 0.40,  0.0),
        (t_l5_s + 1.80,   "280_자동차 경적(빵빵) 소리.mp3", 0.92, -16.5, True, 0.0, 0.01, 0.14, -0.35),
        (t_l5_s + 3.80,   "0634_자동차 경적(빠앙) 소리.mp3", 0.72, -17.0, True, 0.0, 0.01, 0.14,  0.35),
        (t_l6_e - 2.30,   "1027_자동차 경적소리5.mp3", 0.85, -16.5, True, 0.0, 0.01, 0.14, -0.20),
        (t_l6_e - 1.05,   "078_급브레이크.mp3", 0.78, -16.0, True, 0.0, 0.01, 0.15,  0.15),

        # Act 4: 범퍼 타고 넘어 2층·3층·300대 금속 차체 연쇄 적층 (-> Line 9 "미친 새끼들이죠" 시작 전 종료!)
        (t_bump + 0.05,   "0611_철문 닫는 소리.mp3", 0.75, -14.5, True, 0.0, 0.006, 0.14, -0.25),
        (t_flr - 0.05,    "1206_철문 두들기는 소리5.mp3", 0.95, -14.5, True, 0.0, 0.008, 0.16,  0.25),
        (t_flr + 1.35,    "0969_철문 두르리는 소리.mp3", 1.05, -14.0, True, 0.0, 0.008, 0.16, -0.15),
        (t_300 - 1.90,    "0822_빡빡한 철문 열고 닫는 소리.mp3", 0.88, -13.5, True, 0.0, 0.006, 0.15,  0.20),
        (t_300 - 0.35,    "1670_나무 바닥이 삐걱거리는 소리 2.mp3", 1.85, -14.5, True, 0.0, 0.02, 0.22,  0.0),
        (t_300 + 0.05,    "0611_철문 닫는 소리.mp3", 0.85, -13.0, True, 0.0, 0.006, 0.16,  0.0),

        # Act 5: 450톤 기둥 삐걱임 -> "우지끈" 나무 파단 -> "빵!" 클락션 -> 외나무다리 전면 붕괴 & 300대 계곡 추락!
        (t_l10_s + 0.35,  "0882_나무 바닥이 삐걱거리는 소리 3.mp3", max(0.8, t_crk - t_l10_s - 0.45), -13.5, True, 0.0, 0.02, 0.18, 0.0),
        (t_crk - 0.03,    "1058_도끼로 나무 자르는 소리1.mp3", 0.65, -11.5, True, 0.0, 0.004, 0.10, -0.1),
        (t_crk + 0.45,    "0881_도끼로 나무 자르는 소리2.mp3", 0.72, -11.5, True, 0.0, 0.004, 0.12,  0.15),
        (t_horn - 0.04,   "0634_자동차 경적(빠앙) 소리.mp3", 0.72, -10.5, True, 0.0, 0.005, 0.08, -0.2),
        (t_brg - 0.02,    "0844_파괴 소리1.mp3", 2.25, -10.5, True, 0.0, 0.005, 0.30, 0.0),
        (t_smsh - 0.04,   "084_폭발 -b묵직.mp3", 2.35, -9.5,  True, 0.0, 0.004, 0.45, 0.0),
        (t_smsh + 0.20,   "0696_유리창 산산조각나는 소리2.mp3", 1.80, -12.5, True, 0.0, 0.008, 0.30, 0.15),
        (t_pour - 0.25,   "1309_물 첨벙 3.mp3", 1.40, -13.0, True, 0.0, 0.01, 0.30, -0.15),
        (t_pour + 0.10,   "0643_물 첨벙 1.mp3", 1.30, -14.0, True, 0.0, 0.01, 0.30,  0.20),

        # Act 6: 계곡 바닥 물소리(Line 13 "어쨌든 난..." 직전 페이드아웃!) + 브레이크 고집
        (t_l12_s + 0.45,  "1403_수량이 조금 있는 계곡 물소리.mp3", max(1.5, t_l13_s - t_l12_s - 0.75), -22.5, False, 0.5, 0.35, 0.55, 0.0),
        (t_brk + 0.10,    "2082_자동차 사이드브레이크 소리2.mp3", 0.48, -14.5, True, 0.0, 0.005, 0.08, 0.0),

        # Act 7: 협곡 절벽 수직 상승 심리스 루프 복귀 바람 스우쉬
        (t_l14_s + 0.04,  "009_쉭.mp3", 0.62, -16.5, True, 0.0, 0.01, 0.15, 0.0),
        (t_l14_s + 0.50,  "046_바람.mp3", max(1.2, t_l14_e - t_l14_s - 0.4), -22.5, False, 0.3, 0.25, 0.45, 0.0),
    ]

    for t0, fn, dur, gdb, tr, off, fi, fo, pan in cues:
        place(sfx, prep_sfx(fn, dur, gdb, trim_onset=tr, offset_s=off, fi_s=fi, fo_s=fo), t0, pan=pan)

    venv = np.max(np.abs(narr), axis=1)
    win = int(0.055 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    senv = np.convolve(venv, kern, mode="same")
    duck = np.convolve(np.where(senv > 0.022, 0.72, 1.0).astype(np.float32), kern, mode="same")[:, None]
    mixed = narr + sfx * duck

    for _, (p0, p1) in pauses.items():
        mixed[int(p0 * SR):int(p1 * SR)] = 0.0

    raw_w = AUD / "_mix_full_raw.wav"
    mst_w = AUD / "master_mix.wav"
    save_wav(raw_w, mixed)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_w),
        "-af", "loudnorm=I=-15.5:TP=-1.8:LRA=7.5",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(mst_w)
    ])
    m_arr = load_stereo(mst_w)[:n_tot]
    for k, (p0, p1) in pauses.items():
        m_arr[int(p0 * SR):int(p1 * SR)] = 0.0
        seg = m_arr[int((p0 + 0.01) * SR):int((p1 - 0.01) * SR)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        print(f"[DEADPAN SILENCE #{k}] {p0:.3f}..{p1:.3f}s -> {20*math.log10(max(rms, 1e-8)):.1f} dBFS")
    save_wav(mst_w, m_arr)
    raw_w.unlink(missing_ok=True)
    print(f"[AUDIO MASTER OK] {mst_w} ({tot_dur:.2f}s, {round(tot_dur * 60)} frames @ 60fps)", flush=True)

    REND.mkdir(parents=True, exist_ok=True)
    ov_mov = REND / "overlay_full.mov"
    subprocess.check_call([
        sys.executable, str(EP / "tools" / "make_log_bridge_overlay.py"),
        str(EP), "--total", f"{tot_dur:.4f}", "--out", str(ov_mov)
    ])
    print(f"[OVERLAY OK] {ov_mov} ({ov_mov.stat().st_size / (1024*1024):.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
