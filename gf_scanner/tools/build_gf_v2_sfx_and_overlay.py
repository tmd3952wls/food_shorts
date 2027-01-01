"""여친 스캔 안경 편 v2(2안, 60.31s) — 0.01초 어절 타점 1:1 동기화 리얼 폴리 효과음 26종 + 카페 스피커 에코 믹서 & 알파 자막·HUD 오버레이 생성기."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
FONTS = ROOT_FACTORY / "assets" / "fonts"
EP = ROOT_FACTORY / "gf_scanner"
AUD = EP / "audio_v2"
REND = EP / "renders_v2"
SFX_DIR = Path(r"C:\Users\tmd39\Desktop\효과음\효과음2869개")
ORIGIN = "http://gfoverlayv2.local"
SR = 48000

CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")

MASK_MAP = [
    ("개새끼", "(삐-)ㅅㄲ"),
    ("시발새끼", "(삐-)발ㅅㄲ"),
    ("존나", "ㅈㄴ"),
    ("시발", "ㅅㅂ"),
    ("씨발", "ㅅㅂ"),
    ("새끼", "ㅅㄲ"),
]


def norm_disp(w: str) -> str:
    out = CLEAN(w)
    for k, v in MASK_MAP:
        if k in out:
            out = out.replace(k, v)
    return (
        out.replace("0.1밀리", "0.1mm")
           .replace("2밀리", "2mm")
           .replace("1.8킬로", "1.8kg")
           .replace("99프로", "99%")
    )


HTML_TPL = r"""<!doctype html><html><head><meta charset="utf-8">
<style>
@font-face{font-family:"Pretendard";font-weight:800;src:url("__F__/Pretendard-ExtraBold.woff2") format("woff2")}
@font-face{font-family:"Pretendard";font-weight:900;src:url("__F__/Pretendard-Black.woff2") format("woff2")}
html,body{margin:0;width:100%;height:100%;background:transparent;overflow:hidden}
#stage{position:relative;width:1080px;height:1920px;transform-origin:0 0;transform:scale(__SC__)}
#sub{
  position:absolute;left:0;width:1080px;top:1412px;
  display:flex;justify-content:center;align-items:center;
  font-family:"Pretendard",sans-serif;font-weight:900;font-size:54px;
  letter-spacing:-0.028em;color:#FFFFFF;white-space:nowrap;
  -webkit-text-stroke:11px #08080C;paint-order:stroke fill;
  filter:drop-shadow(0 5px 12px rgba(0,0,0,0.72));
}
#hud{
  position:absolute;left:0;width:1080px;top:228px;
  display:flex;flex-direction:column;align-items:center;gap:8px;
  font-family:"Pretendard",sans-serif;visibility:hidden;
}
#hud .num{
  font-weight:900;font-size:90px;letter-spacing:-0.03em;color:#FFD43B;
  -webkit-text-stroke:14px #0A0A10;paint-order:stroke fill;
  filter:drop-shadow(0 10px 22px rgba(0,0,0,0.78));
  transform-origin:center center;
}
</style></head><body>
<div id="stage">
<div id="hud"><div class="num" id="hud-num"></div></div>
<div id="sub"></div>
</div>
<script>
let SCREENS = [], HUDS = [];
window.setupData = function(screens, huds) { SCREENS = screens; HUDS = huds; };
window.seekFrame = function(f) {
  const sub = document.getElementById('sub');
  let sTxt = '';
  for (let i = 0; i < SCREENS.length; i++) {
    const s = SCREENS[i];
    if (f >= s.f0 && f < s.f1) { sTxt = s.text; break; }
  }
  sub.textContent = sTxt;

  const hud = document.getElementById('hud');
  const hNum = document.getElementById('hud-num');
  let activeH = null;
  for (let i = 0; i < HUDS.length; i++) {
    if (f >= HUDS[i].f0 && f < HUDS[i].f1) { activeH = HUDS[i]; break; }
  }
  if (!activeH) {
    hud.style.visibility = 'hidden';
  } else {
    hud.style.visibility = 'visible';
    hNum.textContent = activeH.text;
    const df = f - activeH.f0;
    let sc = 1.0;
    if (df < 4) sc = 0.72 + 0.36 * (df / 4.0);
    else if (df < 8) sc = 1.08 - 0.08 * ((df - 4) / 4.0);
    hNum.style.transform = `scale(${sc.toFixed(3)})`;
  }
};
</script></body></html>"""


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


def prep_sfx(fname: str, dur_s: float, gain_db: float, trim_onset=True, offset_s=0.0, fi_s=0.008, fo_s=0.07):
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
            a = a[max(0, idx - int(0.006 * SR)):]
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

    # Line 7 '어제보다 체중 1.8킬로 증가 ~ 확률 99프로' 카페 확성 스피커 공간 에코
    t_spk0, _ = fw(timing, 7, "어제보다")
    _, t_spk1 = fw(timing, 7, "99프로")
    is0, is1 = max(0, int(t_spk0 * SR)), min(n_tot, int((t_spk1 + 0.05) * SR))
    if is1 > is0 + 1000:
        seg_sp = narr[is0:is1].copy()
        for delay_s, g_echo in ((0.032, 0.25), (0.068, 0.13)):
            d = int(delay_s * SR)
            if is0 + d < n_tot:
                narr[is0 + d:min(n_tot, is1 + d)] += seg_sp[:min(n_tot, is1 + d) - (is0 + d)] * g_echo

    sfx = np.zeros_like(narr)

    cues = [
        # Line 1: 카페 얼음잔 + '눈을 가늘게 뜨고' 압박 줌인 스우쉬
        (0.08,                         "0896_유리 속의 얼음.mp3",          1.35, -17.5, True, 0.0, 0.02, 0.20, -0.15),
        (fw(timing,1,"눈을")[0]-0.02,  "009_쉭.mp3",                       0.32, -14.5, True, 0.0, 0.004,0.06,  0.00),

        # Line 2: '3초' 시한폭탄 보드 초침 -> '지옥행' 용암 화염 -> '어제랑/존나 똑같은데' 폴라로이드 셔터 2연타 -> '시발' 1프레임 하드컷
        (fw(timing,2,"3초")[0]-0.03,   "0952_무서운 시계소리(틱탁틱탁).mp3", 1.55, -14.0, True, 0.0, 0.005,0.12,  0.00),
        (fw(timing,2,"지옥행")[0]-0.04,"007_쿵 효과음.mp3",                 0.65, -12.5, True, 0.0, 0.004,0.10,  0.00),
        (fw(timing,2,"지옥행")[0],     "2359_불타는 도시.mp3",              0.95, -15.0, True, 0.2, 0.02, 0.18,  0.00),
        (fw(timing,2,"어제랑")[0]-0.02,"502_카메라 플래시 셔터.mp3",        0.45, -13.5, True, 0.0, 0.004,0.08, -0.25),
        (fw(timing,2,"똑같은데")[0]-0.02,"502_카메라 플래시 셔터.mp3",      0.45, -13.5, True, 0.0, 0.004,0.08,  0.25),
        (fw(timing,2,"시발")[0]-0.02,  "009_쉭.mp3",                       0.28, -13.5, True, 0.0, 0.003,0.05,  0.00),

        # Line 3: '과학의 힘' CAD 렌즈 구동 -> '아오 복잡한 건 모르겠고' 되감기 그림체 급변! -> '대충 스캔 안경' 청테이프 찌익! -> '뚝딱' 망치 2연타!
        (fw(timing,3,"인간의")[0]-0.02,"1395_렌즈 자동 초점 기계음.mp3",    0.65, -13.5, True, 0.0, 0.005,0.08, -0.15),
        (fw(timing,3,"과학의")[0]-0.02,"1395_렌즈 자동 초점 기계음.mp3",    0.65, -13.0, True, 0.0, 0.005,0.08,  0.15),
        (fw(timing,3,"아오")[0]-0.18,  "054_되감기.mp3",                    0.55, -12.0, True, 0.0, 0.004,0.08,  0.00),
        (fw(timing,3,"대충")[0]-0.03,  "1904_스카치테이프 소리.mp3",        0.95, -11.0, True, 0.0, 0.004,0.10, -0.10),
        (fw(timing,3,"뚝딱")[0]-0.02,  "0985_망치 소리1.mp3",               0.35, -10.5, True, 0.0, 0.003,0.06,  0.15),
        (fw(timing,3,"뚝딱")[0]+0.17,  "1966_망치 소리2.mp3",               0.38, -10.5, True, 0.0, 0.003,0.06, -0.15),

        # Line 4: 안경 1인칭 레이저 스캔 -> 방구석 슈퍼컴퓨터 굉음 -> 앞머리 2mm 현미경 포커스 -> 귓속말 알림음
        (fw(timing,4,"얼굴")[0]-0.02,  "1186_레이저 총 소리.mp3",           0.65, -14.0, True, 0.0, 0.005,0.12,  0.00),
        (fw(timing,4,"슈퍼컴퓨터")[0]-0.04,"0751_돈 세는 기계.mp3",         1.45, -15.0, True, 0.0, 0.01, 0.18,  0.15),
        (fw(timing,4,"2밀리")[0]-0.03, "1395_렌즈 자동 초점 기계음.mp3",    0.55, -12.5, True, 0.0, 0.004,0.08,  0.00),
        (fw(timing,4,"귓속말")[0]-0.03,"0731_비행기 경고등 점등.mp3",       0.55, -13.0, True, 0.0, 0.004,0.10,  0.00),

        # Line 5: 순정만화 핑크 하트 샤랄라 마법봉 -> 노벨 평화상 시상식 단체 박수
        (fw(timing,5,"어머")[0]-0.04,  "042_마법봉.mp3",                    1.30, -13.5, True, 0.0, 0.005,0.22,  0.00),
        (fw(timing,5,"노벨")[0]-0.08,  "0841_축하하는 단체 박수2.mp3",      1.65, -16.0, True, 0.0, 0.02, 0.30,  0.00),

        # Line 6: 배터리 999도 전기 스파크 -> 바깥 스피커 오류음 & 무전기 팝
        (fw(timing,6,"과열")[0]-0.04,  "559_전기 충격 소리.mp3",            0.85, -11.5, True, 0.0, 0.004,0.12,  0.10),
        (fw(timing,6,"스피커")[0]-0.04,"215_컴퓨터 오류.mp3",               0.60, -11.5, True, 0.0, 0.004,0.08, -0.10),
        (t_spk0 - 0.07,                "1133_무전기 소음4.mp3",             0.32, -13.0, True, 0.0, 0.004,0.05,  0.00),
        (t_spk0 - 0.03,                "1925_경고 종소리.mp3",              0.60, -12.5, True, 0.0, 0.004,0.10,  0.00),

        # Line 7: '+1.8kg' 무쇠 분동 쿵! -> '족발 99%' 스포트라이트 박히는 소리 -> '젠장' 흑화 경보
        (fw(timing,7,"1.8킬로")[0]-0.02,"007_쿵 효과음.mp3",                0.65, -11.0, True, 0.0, 0.003,0.10, -0.15),
        (fw(timing,7,"족발")[0]-0.03,  "181_슉쿵_쿠웅_박히는.mp3",          0.75, -11.5, True, 0.0, 0.004,0.12,  0.15),

        # Line 8 & 9: '뺨을 맞았으니' 리얼 뺨 타격 + 안경 유리 파열 + 창틀 관통 루프 스우쉬
        (fw(timing,8,"뺨을")[0]-0.03,  "392_뺨 맞는 소리1.mp3",             0.55,  -9.0, True, 0.0, 0.002,0.09,  0.00),
        (fw(timing,8,"뺨을")[0]+0.09,  "0811_유리 짧게 깨지는 소리.mp3",    0.58, -12.0, True, 0.0, 0.004,0.10,  0.15),
        (timing[8]["start"] - 0.04,    "212_쉭쉭 스우쉬.mp3",               0.48, -14.5, True, 0.0, 0.005,0.10,  0.00),
    ]

    for t0, fn, dur, gdb, tr, off, fi, fo, pan in cues:
        place(sfx, prep_sfx(fn, dur, gdb, trim_onset=tr, offset_s=off, fi_s=fi, fo_s=fo), t0, pan=pan)

    venv = np.max(np.abs(narr), axis=1)
    win = int(0.045 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    senv = np.convolve(venv, kern, mode="same")
    duck = np.convolve(np.where(senv > 0.020, 0.68, 1.0).astype(np.float32), kern, mode="same")[:, None]
    mixed = narr + sfx * duck

    raw_w = AUD / "_mix_gfv2_raw.wav"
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
    print(f"[AUDIO V2 MASTER OK] {mst_w} ({tot_dur:.2f}s, {round(tot_dur * args.fps)} frames @ {args.fps}fps)", flush=True)

    # 0.01초 어절 정렬 자막 & HUD 알파 오버레이 생성
    W, H, FPS = args.width, args.height, args.fps
    sc_factor = W / 1080.0
    phr = [l.strip() for l in (AUD / "phrases_subs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    huds_raw = json.loads((AUD / "hud_events.json").read_text(encoding="utf-8"))
    words = [{"n": e["n"], "t0": w[0], "t1": w[1], "disp": norm_disp(w[2]), "raw": w[2]}
             for e in timing for w in e["words"] if CLEAN(w[2])]

    total_f = round(tot_dur * FPS)
    screens = []
    wi = 0
    for si, line in enumerate(phr, 1):
        toks = [norm_disp(tk) for tk in line.split()]
        w_start = words[wi]
        for tk in toks:
            assert words[wi]["disp"] == tk, f"Mismatch screen {si}: expected {words[wi]['disp']!r}, got {tk!r}"
            w_end = words[wi]
            wi += 1
        screens.append({
            "text": " ".join(toks),
            "t0": round(w_start["t0"], 3),
            "f0": 0 if si == 1 else max(0, round(w_start["t0"] * FPS)),
            "line_n": w_end["n"],
        })
    assert wi == len(words), f"Leftover words: {words[wi:]}"

    for k, sc in enumerate(screens):
        sc["f1"] = screens[k + 1]["f0"] if k + 1 < len(screens) else total_f
        sc["t1"] = screens[k + 1]["t0"] if k + 1 < len(screens) else tot_dur

    (AUD / "screens_synced.json").write_text(json.dumps(screens, ensure_ascii=False, indent=2), encoding="utf-8")

    huds = [{"text": h["text"], "f0": round(h["start"] * FPS), "f1": round(h["end"] * FPS)} for h in huds_raw]

    change_frames = {0}
    for sc in screens:
        change_frames.add(sc["f0"])
        change_frames.add(sc["f1"])
    for h in huds:
        for f in range(h["f0"], min(total_f, h["f0"] + 9)):
            change_frames.add(f)
        change_frames.add(h["f1"])

    REND.mkdir(parents=True, exist_ok=True)
    ov_mov = REND / f"overlay_{W}x{H}_{FPS}fps.mov"
    html_p = REND / "gf_v2_overlay.html"
    html_p.write_text(
        HTML_TPL.replace("__F__", ORIGIN + "/fonts").replace("__SC__", f"{sc_factor:.5f}"),
        encoding="utf-8"
    )

    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True)
        pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)

        def serve(route):
            rel = route.request.url[len(ORIGIN) + 1:].split("?")[0]
            if rel == "page.html":
                return route.fulfill(path=str(html_p))
            top, _, rest = rel.partition("/")
            if top == "fonts" and (FONTS / rest).is_file():
                return route.fulfill(path=str(FONTS / rest))
            return route.fulfill(status=404, body="")

        pg.route(ORIGIN + "/**", serve)
        pg.goto(ORIGIN + "/page.html")
        pg.evaluate("([s, h]) => window.setupData(s, h)", [screens, huds])

        ff = subprocess.Popen([
            "ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(FPS),
            "-c:v", "png", "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(ov_mov.resolve())
        ], stdin=subprocess.PIPE)

        prev_png = None
        shots = 0
        for f in range(total_f):
            if prev_png is None or f in change_frames:
                pg.evaluate(f"window.seekFrame({f})")
                prev_png = pg.screenshot(omit_background=True, type="png")
                shots += 1
            ff.stdin.write(prev_png)
        ff.stdin.close()
        if ff.wait():
            sys.exit("ffmpeg qtrle overlay failed")
        br.close()
    print(f"[OVERLAY V2 OK] {ov_mov} ({total_f} frames @ {FPS}fps, {W}x{H}, unique={shots})", flush=True)


if __name__ == "__main__":
    main()
