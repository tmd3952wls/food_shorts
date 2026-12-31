"""만궁실 스타일 BGM 0% 다이제틱 메카닉 폴리(Foley) 사운드트랙 합성 + 60fps 마스터 MP4 빌더.

특징:
1. BGM 0% (배경음악·룸톤 완전 제로 — 대사/효과음 없을 때 디지털 무음 -113 dBFS 유지)
2. 2곳의 데드팬 정적 구간(8.83~9.51s, 55.57~56.13s) 100% 무음 강제 보장
3. 로컬 실녹음 효과음(효과음2869개) 자동 무음 트림(onset 정렬) + 클릭 방지 페이드 + 라우드니스 -15.5 LUFS 마스터링
4. Blender 60fps 시퀀스 + 60fps 자막/노란 숫자 HUD 알파 오버레이(mg_overlay.mov) 하드코딩 합성
"""
import argparse
import json
import math
import subprocess
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SFX_DIR = Path(r"C:\Users\tmd39\Desktop\효과음\효과음2869개")
SR = 48000


def load_audio_stereo(path: Path, sr: int = SR) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path),
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(sr), "pipe:1"
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    return arr


def save_wav_stereo(path: Path, arr: np.ndarray, sr: int = SR):
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(arr, -0.99, 0.99).astype(np.float32)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "pipe:0",
        "-c:a", "pcm_s24le", str(path)
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p.communicate(clipped.tobytes())
    if p.returncode != 0:
        raise RuntimeError(f"Failed saving wav: {path}")


def prepare_sfx(filename: str, dur_s: float, gain_db: float, trim_onset: bool = True,
                offset_s: float = 0.0, fade_in_s: float = 0.012, fade_out_s: float = 0.08) -> np.ndarray:
    p = SFX_DIR / filename
    if not p.exists():
        raise FileNotFoundError(f"Missing SFX file: {p}")
    a = load_audio_stereo(p)
    if offset_s > 0:
        a = a[int(offset_s * SR):]
    if trim_onset and len(a) > 0:
        mono = np.max(np.abs(a), axis=1)
        pk = float(np.max(mono)) if len(mono) else 0.0
        if pk > 1e-4:
            idx = np.argmax(mono > pk * 0.08)
            a = a[max(0, int(idx) - int(0.008 * SR)):]
    n_want = int(dur_s * SR)
    if len(a) > n_want:
        a = a[:n_want].copy()
    if len(a) == 0:
        return np.zeros((0, 2), dtype=np.float32)
    # Peak-normalize clip to 0 dBFS first so gain_db is deterministic!
    pk = float(np.max(np.abs(a)))
    if pk > 1e-5:
        a = a / pk
    fi = min(int(fade_in_s * SR), len(a) // 3)
    fo = min(int(fade_out_s * SR), len(a) // 2)
    if fi > 1:
        a[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 1:
        a[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    a *= float(10.0 ** (gain_db / 20.0))
    return a


def place(mix: np.ndarray, clip: np.ndarray, start_s: float, pan: float = 0.0):
    i0 = max(0, int(round(start_s * SR)))
    if i0 >= len(mix) or len(clip) == 0:
        return
    i1 = min(len(mix), i0 + len(clip))
    seg = clip[: i1 - i0].copy()
    # Stereo equal-power slight pan (-1.0 left .. +1.0 right)
    angle = (pan + 1.0) * (math.pi / 4.0)
    gl = math.cos(angle) * math.sqrt(2.0)
    gr = math.sin(angle) * math.sqrt(2.0)
    seg[:, 0] *= gl
    seg[:, 1] *= gr
    mix[i0:i1] += seg


def build_audio_master() -> Path:
    narr_p = ROOT / "audio" / "narration.wav"
    narr = load_audio_stereo(narr_p)
    total_n = len(narr)
    sfx_bus = np.zeros_like(narr)

    # === Blender 60fps 키프레임 & 대사 음절 타임스탬프와 1:1 물리 동기화된 다이제틱 폴리 큐 ===
    cues = [
        # Shot 1: 스마트폰 배달 앱 터치 (0.04s)
        (0.04, "1041_버튼 클릭4.mp3", 0.35, -16.0, True, 0.0, 0.005, 0.05, 0.0),
        (0.38, "0864_핸드폰 잠금 해제 소리1.mp3", 0.55, -19.0, True, 0.0, 0.008, 0.08, 0.1),
        # Shot 2: 12개 빨간 신호등 정체 도로 + 오토바이 공회전 & 경적 (1.85~4.85s)
        (1.85, "1656_오토바이 공회전.mp3", 2.95, -20.5, False, 1.0, 0.20, 0.35, -0.15),
        (2.52, "280_자동차 경적(빵빵) 소리.mp3", 0.95, -17.5, True, 0.0, 0.01, 0.15, 0.25),
        (3.98, "0634_자동차 경적(빠앙) 소리.mp3", 0.75, -19.0, True, 0.0, 0.01, 0.18, -0.25),
        # Shot 3: 다 식은 치킨 상자 오픈 (4.92s)
        (4.92, "2857_자동차 글로브박스 여는 소리.mp3", 0.65, -16.5, True, 0.0, 0.008, 0.10, 0.0),
        # Shot 4: 5,000원 배달비 영수증 스냅 (7.20~8.12s -> 8.32s "시발." & 8.82~9.52s 정적 절대 침범 금지!)
        (7.20, "0814_종이 뒤지는 소리.mp3", 0.52, -16.5, True, 0.0, 0.008, 0.08, 0.0),
        (7.72, "010_철컥띵 (캐셔).mp3", 0.38, -17.5, True, 0.0, 0.005, 0.06, 0.0),

        # Shot 5 (One-Take Cutaway 9.52~25.00s):
        # 9.53s 건물 밖 -> 단면도 주방 급강하 스우쉬
        (9.53, "212_쉭쉭 스우쉬.mp3", 0.75, -14.0, True, 0.0, 0.01, 0.15, 0.0),
        # 12.15~17.20s 황금 기름 튀김기 보글보글
        (12.15, "322_기름에 튀기는 소리.mp3", 5.05, -19.5, False, 0.5, 0.25, 0.35, -0.15),
        # 15.05s 티타늄 보온 캡슐 서보 & 해치 오픈 대기
        (15.05, "1395_렌즈 자동 초점 기계음.mp3", 0.70, -16.0, True, 0.0, 0.01, 0.08, 0.1),
        (16.95, "1823_튀김을 채에 기름 터는 소리.mp3", 1.15, -16.5, True, 0.0, 0.02, 0.18, -0.1),
        # 18.00s 6축 로봇팔 초고속 서보 + 0.5초 스윙 + 19.55s 티타늄 해치 '철컥!' 밀봉
        (17.98, "1622_전기드릴1.mp3", 0.65, -16.5, True, 0.0, 0.01, 0.08, 0.2),
        (18.52, "212_쉭쉭 스우쉬.mp3", 0.48, -14.5, True, 0.0, 0.008, 0.08, 0.0),
        (19.52, "0611_철문 닫는 소리.mp3", 0.85, -12.5, True, 0.0, 0.006, 0.15, 0.0),
        # 20.60s 천장 유리 파이프 수직 공압 상승 + 23.64s 옥상 30m 레일건 약실 '철컥' 장전!
        (20.60, "571_빠른 로켓 쉭쉭.mp3", 2.15, -16.0, True, 0.0, 0.05, 0.25, 0.0),
        (23.64, "0822_빡빡한 철문 열고 닫는 소리.mp3", 0.78, -11.5, True, 0.0, 0.006, 0.14, 0.0),
        (23.86, "1327_지하철 도어 닫힘.mp3", 0.82, -16.0, True, 0.0, 0.01, 0.16, 0.0),

        # Shot 6: 25.00s 마하 3 전자기 레일건 플라즈마 방전 & 초음속 발사!
        (24.90, "559_전기 충격 소리.mp3", 0.92, -13.0, True, 0.0, 0.008, 0.12, 0.0),
        (25.00, "1751_레이저 총 충격 파괴.mp3", 1.35, -11.5, True, 0.0, 0.005, 0.20, 0.0),
        (25.06, "0846_미사일 발사 소리.mp3", 3.10, -13.5, True, 0.0, 0.01, 0.45, 0.0),

        # Shot 7: 30.28s "하늘에 꽝 하고 충격파가 터집니다" 이중 소닉붐 폭발!
        (30.28, "084_폭발 -b묵직.mp3", 1.55, -10.0, True, 0.0, 0.005, 0.35, 0.0),

        # Shot 8: 32.20s 거실 외벽 통째 관통 파쇄 시뮬레이션!
        (32.20, "0844_파괴 소리1.mp3", 1.95, -12.0, True, 0.0, 0.006, 0.30, 0.0),
        (32.28, "0696_유리창 산산조각나는 소리2.mp3", 1.65, -14.0, True, 0.0, 0.008, 0.28, 0.15),

        # Shot 9: 36.34s 베란다 10m 앞 역추진 로켓 4구 급제동 분사 -> 38.65s "딱 멈추고" 컷오프!
        (36.34, "0846_미사일 발사 소리.mp3", 2.28, -12.5, True, 0.0, 0.01, 0.14, 0.0),

        # Shot 10: 41.52s 난간 유압 포수 글러브 "퍽 잡아채죠" 클램핑 도킹!
        (41.52, "0719_때리는 효과음(퍽)4.mp3", 0.38, -10.5, True, 0.0, 0.004, 0.06, 0.0),
        (41.55, "0611_철문 닫는 소리.mp3", 0.80, -13.5, True, 0.0, 0.006, 0.16, 0.0),

        # Shot 11: 42.83s 캡슐 해치 슬라이드 오픈 + 지글거리는 뜨거운 치킨
        (42.83, "1327_지하철 도어 닫힘.mp3", 0.92, -15.0, True, 0.0, 0.01, 0.15, 0.0),
        (43.35, "503_지글지글 굽는1.mp3", 2.80, -17.5, False, 1.0, 0.18, 0.35, 0.0),

        # Shot 12: 46.65s 마하 3으로 흔들려 팽창한 서비스 콜라 초고압 탄산 진동
        (46.65, "1156_콜라 탄산 소리.mp3", 3.40, -16.0, True, 0.0, 0.12, 0.20, 0.12),

        # Shot 13: 50.15s 뚜껑 살짝 돌리는 소리 -> 50.80s 15층 아파트 베란다 콜라 거품 대폭발! (53.45s 완전 종료)
        (50.14, "0973_유리병 돌려 닫는 소리.mp3", 0.56, -13.5, True, 0.0, 0.008, 0.06, 0.1),
        (50.56, "443_탄산 피징.mp3", 0.30, -11.5, True, 0.0, 0.005, 0.04, 0.0),
        (50.80, "084_폭발 -b묵직.mp3", 2.45, -9.0, True, 0.0, 0.004, 0.45, 0.0),
        (50.86, "0844_파괴 소리1.mp3", 2.30, -11.5, True, 0.0, 0.006, 0.45, -0.1),

        # Shot 14 (53.68~56.14s): "집주인한테 뭐라고 말하냐 시발." + 0.58s 완전 정적 -> 효과음 제로!
        # Shot 15 (56.16s): 스마트폰 무한 루프 복귀 스우쉬
        (56.16, "009_쉭.mp3", 0.55, -18.0, True, 0.0, 0.01, 0.14, 0.0),
    ]

    for start_s, fname, dur_s, gain_db, trim_on, off_s, fi_s, fo_s, pan in cues:
        clip = prepare_sfx(fname, dur_s, gain_db, trim_onset=trim_on, offset_s=off_s, fade_in_s=fi_s, fade_out_s=fo_s)
        place(sfx_bus, clip, start_s, pan=pan)

    # 대사 발화 중에는 대사 명료도를 위해 SFX 버스를 부드럽게 -2.5dB 사이드체인 더킹
    voice_env = np.max(np.abs(narr), axis=1)
    win = int(0.06 * SR)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(voice_env, kernel, mode="same")
    duck = np.where(smooth_env > 0.025, 0.75, 1.0).astype(np.float32)
    duck_smooth = np.convolve(duck, kernel, mode="same")[:, None]
    mixed = narr + sfx_bus * duck_smooth

    # ★ 만궁실 시그니처 2대 데드팬 정적 구간(Deadpan Silence) 100.0% 디지털 제로 강제! ★
    for s0, s1 in ((8.83, 9.51), (55.57, 56.13)):
        i0, i1 = int(s0 * SR), int(s1 * SR)
        mixed[i0:i1] = 0.0

    raw_mix_p = ROOT / "audio" / "master_mix_raw.wav"
    final_mix_p = ROOT / "audio" / "master_mix.wav"
    save_wav_stereo(raw_mix_p, mixed)

    # 만궁실 타겟 라우드니스(-15.5 LUFS, True Peak -2.0 dBTP) 정밀 마스터링
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mix_p),
        "-af", "loudnorm=I=-15.5:TP=-2.0:LRA=7.0",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(final_mix_p)
    ])

    # 마스터링 후에도 데드팬 정적 2구간 완전 0.0 재확인 클램프
    m_arr = load_audio_stereo(final_mix_p)
    for s0, s1 in ((8.83, 9.51), (55.57, 56.13)):
        m_arr[int(s0 * SR):int(s1 * SR)] = 0.0
    save_wav_stereo(final_mix_p, m_arr[:total_n])
    raw_mix_p.unlink(missing_ok=True)
    print("Master audio built:", final_mix_p, f"({total_n / SR:.2f}s)")
    return final_mix_p


def composite_master_mp4(frames_dir: Path, overlay_mov: Path, audio_wav: Path, out_mp4: Path):
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-framerate", "60", "-start_number", "1", "-i", str(frames_dir / "frame_%04d.jpg"),
        "-i", str(overlay_mov),
        "-i", str(audio_wav),
        "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto:shortest=1[v]",
        "-map", "[v]", "-map", "2:a",
        "-r", "60",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(out_mp4)
    ]
    print("Compositing 1080x1920 60fps master MP4...")
    subprocess.check_call(cmd)
    print("Saved 60fps master MP4:", out_mp4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio-only", action="store_true")
    ap.add_argument("--frames", default=str(ROOT / "renders" / "frames_60fps"))
    ap.add_argument("--overlay", default=str(ROOT / "renders" / "mg_overlay.mov"))
    ap.add_argument("--out", default=str(ROOT / "full" / "치킨3초배달_블렌더샘플_v1_60fps.mp4"))
    args = ap.parse_args()

    audio_wav = build_audio_master()
    if not args.audio_only:
        composite_master_mp4(Path(args.frames), Path(args.overlay), audio_wav, Path(args.out))


if __name__ == "__main__":
    main()
