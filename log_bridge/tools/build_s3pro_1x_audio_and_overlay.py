"""S3 Pro 1.0배속 감정 태그 내레이션 타임스탬프(timing.json)에 1:1 자동 동기화되는 BGM 0% 다이제틱 폴리 믹서 + 60fps 자막·HUD 오버레이 빌더."""
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np

ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
EP = ROOT_LOG / "preview_s3pro_1x"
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


def prep_sfx(fname: str, dur_s: float, gain_db: float, trim_onset=True, offset_s=0.0, fi_s=0.01, fo_s=0.08):
    p = SFX_DIR / fname
    a = load_stereo(p)
    if offset_s > 0:
        a = a[int(offset_s * SR):]
    if trim_onset and len(a) > 0:
        mono = np.max(np.abs(a), axis=1)
        pk = float(np.max(mono))
        if pk > 1e-4:
            idx = int(np.argmax(mono > pk * 0.08))
            a = a[max(0, idx - int(0.008 * SR)):]
    n_want = int(dur_s * SR)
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


def find_w(timing, line_n, sub):
    for t0, t1, w in timing[line_n - 1]["words"]:
        if sub in w:
            return t0, t1
    return timing[line_n - 1]["start"], timing[line_n - 1]["end"]


def main():
    narr = load_stereo(AUD / "narration.wav")
    n_tot = len(narr)
    tot_dur = round(n_tot / SR, 3)
    timing = json.loads((AUD / "timing.json").read_text(encoding="utf-8"))
    pauses = json.loads((AUD / "pauses.json").read_text(encoding="utf-8"))
    p0, p1 = pauses["3"]

    t_meet, _ = find_w(timing, 1, "마주치면")
    t_edge, _ = find_w(timing, 2, "아슬아슬")
    t_1cm, _  = find_w(timing, 2, "1센티")
    t_mov, _  = find_w(timing, 3, "움직였다가")
    t_scr, _  = find_w(timing, 3, "긁으면")
    t_who, _  = find_w(timing, 3, "누가")
    t_l4      = timing[3]["start"]
    t_day, _  = find_w(timing, 4, "밤낮")

    sfx = np.zeros_like(narr)
    cues = [
        (0.04,             "1313_돌풍 3.mp3", 2.60, -18.5, False, 0.2, 0.08, 0.35, 0.0),
        (0.55,             "0632_자동차 지나가는 소리.mp3", 2.10, -17.5, True, 0.0, 0.04, 0.25, -0.25),
        (1.40,             "0882_나무 바닥이 삐걱거리는 소리 3.mp3", 1.50, -16.5, True, 0.0, 0.02, 0.20, 0.10),
        (t_meet - 0.12,    "313_자동차 급 브레이크 소리.mp3", 1.25, -13.0, True, 0.0, 0.006, 0.22, 0.0),
        (t_edge - 0.05,    "1670_나무 바닥이 삐걱거리는 소리 2.mp3", 2.35, -15.5, True, 0.0, 0.02, 0.25, 0.15),
        (t_edge + 0.40,    "0718_자갈밭 걷기 소리.mp3", 1.75, -18.0, True, 0.0, 0.03, 0.25, -0.20),
        (t_1cm - 0.04,     "1395_렌즈 자동 초점 기계음.mp3", 0.58, -14.0, True, 0.0, 0.005, 0.08, 0.0),
        (t_mov - 0.02,     "1028_공회전시  엔진 가속 소리.mp3", 0.65, -16.0, True, 0.0, 0.01, 0.08, -0.15),
        (t_scr - 0.02,     "0811_유리 짧게 깨지는 소리.mp3", 0.55, -11.5, True, 0.0, 0.004, 0.10, 0.0),
        (t_scr,            "559_전기 충격 소리.mp3", 0.62, -14.5, True, 0.0, 0.005, 0.12, 0.10),
        (t_who - 0.12,     "2082_자동차 사이드브레이크 소리2.mp3", 0.45, -13.5, True, 0.0, 0.005, 0.06, 0.0),
        (t_l4 + 0.08,      "1656_오토바이 공회전.mp3", max(1.5, tot_dur - t_l4 - 0.25), -22.0, False, 1.5, 0.20, 0.35, 0.0),
        (t_day + 0.05,     "212_쉭쉭 스우쉬.mp3", 0.72, -15.5, True, 0.0, 0.01, 0.12, -0.2),
        (t_day + 1.45,     "212_쉭쉭 스우쉬.mp3", 0.72, -15.5, True, 0.0, 0.01, 0.12, 0.2),
        (tot_dur - 1.55,   "280_자동차 경적(빵빵) 소리.mp3", 0.90, -16.5, True, 0.0, 0.01, 0.14, -0.35),
        (tot_dur - 0.85,   "0634_자동차 경적(빠앙) 소리.mp3", 0.62, -17.5, True, 0.0, 0.01, 0.14, 0.35),
    ]
    for t0, fn, dur, gdb, tr, off, fi, fo, pan in cues:
        place(sfx, prep_sfx(fn, dur, gdb, trim_onset=tr, offset_s=off, fi_s=fi, fo_s=fo), t0, pan=pan)

    venv = np.max(np.abs(narr), axis=1)
    win = int(0.05 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    senv = np.convolve(venv, kern, mode="same")
    # 욕설 감정이 선명하게 뚫고 나오도록 대사 구간엔 SFX 더킹을 깊게 적용!
    duck = np.convolve(np.where(senv > 0.022, 0.70, 1.0).astype(np.float32), kern, mode="same")[:, None]
    mixed = narr + sfx * duck
    mixed[int(p0 * SR):int(p1 * SR)] = 0.0

    raw_w = AUD / "_mix_raw.wav"
    mst_w = AUD / "master_mix.wav"
    save_wav(raw_w, mixed)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_w),
        "-af", "loudnorm=I=-15.5:TP=-1.8:LRA=7.5",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(mst_w)
    ])
    m_arr = load_stereo(mst_w)[:n_tot]
    m_arr[int(p0 * SR):int(p1 * SR)] = 0.0
    save_wav(mst_w, m_arr)
    raw_w.unlink(missing_ok=True)
    print(f"[S3PRO 1.0x AUDIO OK] {mst_w} ({tot_dur:.2f}s, deadpan={p0:.2f}..{p1:.2f}s)", flush=True)

    REND.mkdir(parents=True, exist_ok=True)
    ov_mov = REND / "overlay.mov"
    subprocess.check_call([
        sys.executable, str(ROOT_LOG / "tools" / "make_log_bridge_overlay.py"),
        str(EP), "--total", f"{tot_dur:.4f}", "--out", str(ov_mov)
    ])
    print(f"[S3PRO 1.0x OVERLAY OK] {ov_mov}", flush=True)


if __name__ == "__main__":
    main()
