"""외나무다리 15.18초(910f @ 60fps) 무컷 시네마 드론 저화질 프리뷰 전용 BGM 0% 다이제틱 폴리 합성기."""
import math
import subprocess
from pathlib import Path
import numpy as np

EP = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge\preview15")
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


def main():
    narr = load_stereo(EP / "audio" / "narration.wav")
    n_tot = len(narr)
    sfx = np.zeros_like(narr)

    cues = [
        # Phase 1: FPV 절벽 스킴 비행 돌풍 + 양쪽 차량 진입 + 통나무 다리 삐걱임 + 2.62s("딱 마주치면") 급브레이크!
        (0.04, "1313_돌풍 3.mp3", 2.35, -18.5, False, 0.2, 0.08, 0.35, 0.0),
        (0.45, "0632_자동차 지나가는 소리.mp3", 1.90, -17.5, True, 0.0, 0.04, 0.25, -0.25),
        (1.25, "0882_나무 바닥이 삐걱거리는 소리 3.mp3", 1.40, -16.5, True, 0.0, 0.02, 0.20, 0.1),
        (2.60, "313_자동차 급 브레이크 소리.mp3", 1.15, -13.0, True, 0.0, 0.006, 0.22, 0.0),

        # Phase 2 & 3: 절벽 끝 타이어 오버행 통나무 삐걱임 + 돌멩이 추락 + 6.24s("딱 1센티") 레이저 측정음
        (3.95, "1670_나무 바닥이 삐걱거리는 소리 2.mp3", 2.15, -15.5, True, 0.0, 0.02, 0.25, 0.15),
        (4.35, "0718_자갈밭 걷기 소리.mp3", 1.60, -18.0, True, 0.0, 0.03, 0.25, -0.2),
        (6.24, "1395_렌즈 자동 초점 기계음.mp3", 0.55, -14.0, True, 0.0, 0.005, 0.08, 0.0),

        # Phase 4: 8.38s("움직였다가") 엔진 가속 + 8.96s("긁으면") 사이드미러 스파크 충돌 + 10.05s 사이드브레이크 채움!
        (8.38, "1028_공회전시  엔진 가속 소리.mp3", 0.65, -16.0, True, 0.0, 0.01, 0.08, -0.15),
        (8.96, "0811_유리 짧게 깨지는 소리.mp3", 0.55, -11.5, True, 0.0, 0.004, 0.10, 0.0),
        (8.98, "559_전기 충격 소리.mp3", 0.62, -14.5, True, 0.0, 0.005, 0.12, 0.1),
        (10.05, "2082_자동차 사이드브레이크 소리2.mp3", 0.45, -13.5, True, 0.0, 0.005, 0.06, 0.0),

        # [11.06~11.62s: "시발." 직후 0.56초 100% 디지털 무음!]

        # Phase 5 (11.65~15.18s): 초고속 낮밤 타임랩스 스우쉬 + 시동 안 끈 공회전 + 밀려든 뒤차들의 답답한 경적!
        (11.70, "1656_오토바이 공회전.mp3", 3.35, -22.0, False, 1.5, 0.20, 0.35, 0.0),
        (12.20, "212_쉭쉭 스우쉬.mp3", 0.72, -15.5, True, 0.0, 0.01, 0.12, -0.2),
        (13.55, "212_쉭쉭 스우쉬.mp3", 0.72, -15.5, True, 0.0, 0.01, 0.12, 0.2),
        (13.88, "280_자동차 경적(빵빵) 소리.mp3", 0.92, -16.5, True, 0.0, 0.01, 0.14, -0.35),
        (14.48, "0634_자동차 경적(빠앙) 소리.mp3", 0.62, -17.5, True, 0.0, 0.01, 0.14, 0.35),
    ]
    for t0, fn, dur, gdb, tr, off, fi, fo, pan in cues:
        place(sfx, prep_sfx(fn, dur, gdb, trim_onset=tr, offset_s=off, fi_s=fi, fo_s=fo), t0, pan=pan)

    venv = np.max(np.abs(narr), axis=1)
    win = int(0.05 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    senv = np.convolve(venv, kern, mode="same")
    duck = np.convolve(np.where(senv > 0.025, 0.76, 1.0).astype(np.float32), kern, mode="same")[:, None]
    mixed = narr + sfx * duck

    # "누가 밟냐 시발." 직후 데드팬 정적(11.07~11.61s) 100.0% 디지털 제로 보장!
    mixed[int(11.07 * SR):int(11.61 * SR)] = 0.0

    raw_w = EP / "audio" / "_mix_raw.wav"
    mst_w = EP / "audio" / "master_mix.wav"
    save_wav(raw_w, mixed)
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_w),
        "-af", "loudnorm=I=-15.5:TP=-1.8:LRA=7.0",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(mst_w)
    ])
    m_arr = load_stereo(mst_w)[:n_tot]
    m_arr[int(11.07 * SR):int(11.61 * SR)] = 0.0
    save_wav(mst_w, m_arr)
    raw_w.unlink(missing_ok=True)

    frames_dir = EP / "renders" / "frames_draft"
    ov_mov = EP / "renders" / "overlay.mov"
    out_mp4 = EP / "외나무다리_15초드론원테이크_저화질프리뷰.mp4"

    subprocess.check_call([
        "ffmpeg", "-y", "-v", "warning",
        "-framerate", "60", "-start_number", "1", "-i", str(frames_dir / "frame_%04d.jpg"),
        "-i", str(ov_mov),
        "-i", str(mst_w),
        "-filter_complex", "[1:v]scale=540:960:flags=lanczos[ov];[0:v][ov]overlay=0:0:format=auto:shortest=1[v]",
        "-map", "[v]", "-map", "2:a",
        "-r", "60",
        "-c:v", "libx264", "-preset", "fast", "-crf", "24", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4)
    ])
    print("Saved 15s drone preview MP4:", out_mp4, f"({out_mp4.stat().st_size / 1048576:.2f} MB)")


if __name__ == "__main__":
    main()
