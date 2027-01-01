"""여친 3D 레이저 스캐너 안경 편 — 리얼 폴리 효과음(시한폭탄 초침, 광학 스캐너, 슈퍼컴퓨터, 배터리 과열 스파크, 외장 스피커 알림/울림, 뺨 타격음) 믹서 + 정중앙 자막·HUD 오버레이 생성기."""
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
AUD = EP / "audio"
REND = EP / "renders"
SFX_DIR = Path(r"C:\Users\tmd39\Desktop\효과음\효과음2869개")
ORIGIN = "http://gfoverlay.local"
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


def mask_word(w: str) -> str:
    out = w
    for k, v in MASK_MAP:
        if k in out:
            out = out.replace(k, v)
    return out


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
  position:absolute;left:0;width:1080px;top:238px;
  display:flex;flex-direction:column;align-items:center;gap:8px;
  font-family:"Pretendard",sans-serif;visibility:hidden;
}
#hud .num{
  font-weight:900;font-size:94px;letter-spacing:-0.03em;color:#FFD43B;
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
    if (df < 5) sc = 0.68 + 0.40 * (df / 5.0);
    else if (df < 9) sc = 1.08 - 0.08 * ((df - 5) / 4.0);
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

    # ★ Line 9 '어제보다 체중 1.8킬로 증가 ~ 확률 99프로' 구간에만 미세한 카페 스피커 공간 잔향(Room Slapback Echo) 추가! ★
    t_spk0, _ = fw(timing, 9, "어제보다")
    _, t_spk1 = fw(timing, 9, "99프로")
    is0, is1 = max(0, int(t_spk0 * SR)), min(n_tot, int((t_spk1 + 0.05) * SR))
    if is1 > is0 + 1000:
        seg_sp = narr[is0:is1].copy()
        d1 = int(0.032 * SR)
        d2 = int(0.068 * SR)
        if is0 + d1 < n_tot:
            narr[is0 + d1:min(n_tot, is1 + d1)] += seg_sp[:min(n_tot, is1 + d1) - (is0 + d1)] * 0.24
        if is0 + d2 < n_tot:
            narr[is0 + d2:min(n_tot, is1 + d2)] += seg_sp[:min(n_tot, is1 + d2) - (is0 + d2)] * 0.12

    sfx = np.zeros_like(narr)

    t_3s, _     = fw(timing, 2, "3초")
    t_w2        = timing[2]["start"]
    t_glass, _  = fw(timing, 3, "뿔테")
    t_lidar, _  = fw(timing, 3, "스캐너")
    t_w3        = timing[3]["start"]
    t_ir, _     = fw(timing, 4, "적외선")
    t_scan, _   = fw(timing, 4, "스캔")
    t_w4        = timing[4]["start"]
    t_100k, _   = fw(timing, 5, "십만")
    t_w5        = timing[5]["start"]
    t_2mm, _    = fw(timing, 6, "2밀리")
    t_ear, _    = fw(timing, 6, "이어폰")
    t_w6        = timing[6]["start"]
    t_nobel, _  = fw(timing, 7, "노벨")
    t_w7        = timing[7]["start"]
    t_hot, _    = fw(timing, 8, "과열")
    t_outsp, _  = fw(timing, 8, "스피커")
    t_slap, _   = fw(timing, 10, "뺨을")
    t_w8        = timing[10]["start"]

    cues = [
        # World 1: 카페 얼음잔 달그락 + 3초 시한폭탄 초침 째깍째깍!
        (0.10,          "0896_유리 속의 얼음.mp3", 1.50, -17.5, True, 0.0, 0.02, 0.25, -0.15),
        (t_3s - 0.05,   "0952_무서운 시계소리(틱탁틱탁).mp3", 2.80, -15.0, True, 0.0, 0.01, 0.20, 0.0),

        # World 2: 뿔테 안경 3D 분해도(Exploded View) & 군용 광학 렌즈 포커스 구동음
        (t_w2 - 0.04,   "212_쉭쉭 스우쉬.mp3", 0.45, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_glass - 0.04,"1395_렌즈 자동 초점 기계음.mp3", 0.70, -13.5, True, 0.0, 0.005, 0.10, -0.2),
        (t_lidar - 0.06,"1395_렌즈 자동 초점 기계음.mp3", 0.65, -13.0, True, 0.0, 0.005, 0.10, 0.2),

        # World 3: 적외선 레이저 수만 줄기 0.1mm 전신 격자 스캔!
        (t_w3 - 0.04,   "009_쉭.mp3", 0.40, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_ir - 0.05,   "1186_레이저 총 소리.mp3", 0.75, -14.5, True, 0.0, 0.005, 0.15, -0.25),
        (t_scan - 0.35, "0885_카메라 셔터 연속으로.mp3", 1.15, -15.5, True, 0.0, 0.01, 0.18, 0.20),

        # World 4: 집 지하 슈퍼컴퓨터 서버실 고속 연산 & 머리카락 10만 가닥 대조
        (t_w4 - 0.04,   "212_쉭쉭 스우쉬.mp3", 0.45, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_w4 + 0.15,   "0752_기계 소음.mp3", max(1.8, t_w5 - t_w4 - 0.2), -21.0, False, 0.4, 0.15, 0.25, 0.0),
        (t_100k - 0.10, "0751_돈 세는 기계.mp3", 1.50, -15.5, True, 0.0, 0.01, 0.20, 0.15),

        # World 5: 500배 나노 현미경 앞머리 2mm 검출 & 골전도 이어폰 알림음
        (t_w5 - 0.04,   "009_쉭.mp3", 0.40, -14.5, True, 0.0, 0.005, 0.08, 0.0),
        (t_2mm - 0.05,  "1395_렌즈 자동 초점 기계음.mp3", 0.55, -13.0, True, 0.0, 0.005, 0.08, 0.0),
        (t_ear - 0.05,  "0731_비행기 경고등 점등.mp3", 0.60, -13.5, True, 0.0, 0.005, 0.12, 0.0),

        # World 6: 여친 감동 성공 & 노벨 평화상 유리잔 건배 + 축하 박수!
        (t_w6 - 0.04,   "212_쉭쉭 스우쉬.mp3", 0.42, -15.0, True, 0.0, 0.005, 0.08, 0.0),
        (t_w6 + 0.40,   "0761_유리잔 건배2.mp3", 0.80, -14.5, True, 0.0, 0.005, 0.15, -0.15),
        (t_nobel - 0.10,"0841_축하하는 단체 박수2.mp3", 1.80, -17.0, True, 0.0, 0.03, 0.35, 0.0),

        # World 7: 안경 배터리 과열 스파크 -> 외장 스피커 오작동 경고음 & 카페 충격파!
        (t_hot - 0.05,  "559_전기 충격 소리.mp3", 0.90, -12.0, True, 0.0, 0.005, 0.15, 0.10),
        (t_outsp - 0.05,"215_컴퓨터 오류.mp3", 0.65, -12.0, True, 0.0, 0.005, 0.10, -0.10),
        (t_spk0 - 0.08, "1133_무전기 소음4.mp3", 0.35, -13.5, True, 0.0, 0.005, 0.06, 0.0),
        (t_spk0 - 0.04, "1925_경고 종소리.mp3", 0.65, -13.0, True, 0.0, 0.005, 0.12, 0.0),

        # World 8: '앞머리 2밀리 맞히고 뺨을 맞았으니' 찰진 뺨 소리 + 안경알 와장창 + 루프 복귀 스우쉬!
        (t_slap - 0.03, "392_뺨 맞는 소리1.mp3", 0.55, -9.5, True, 0.0, 0.003, 0.10, 0.0),
        (t_slap + 0.08, "0811_유리 짧게 깨지는 소리.mp3", 0.60, -12.5, True, 0.0, 0.004, 0.12, 0.15),
        (t_w8 - 0.04,   "212_쉭쉭 스우쉬.mp3", 0.50, -15.0, True, 0.0, 0.005, 0.12, 0.0),
    ]

    for t0, fn, dur, gdb, tr, off, fi, fo, pan in cues:
        place(sfx, prep_sfx(fn, dur, gdb, trim_onset=tr, offset_s=off, fi_s=fi, fo_s=fo), t0, pan=pan)

    venv = np.max(np.abs(narr), axis=1)
    win = int(0.050 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    senv = np.convolve(venv, kern, mode="same")
    duck = np.convolve(np.where(senv > 0.020, 0.68, 1.0).astype(np.float32), kern, mode="same")[:, None]
    mixed = narr + sfx * duck

    raw_w = AUD / "_mix_gf_raw.wav"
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

    # 정중앙 풀사이즈 알파 오버레이 생성
    W, H, FPS = args.width, args.height, args.fps
    sc_factor = W / 1080.0
    phr = [l.strip() for l in (AUD / "phrases_subs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    huds_raw = json.loads((AUD / "hud_events.json").read_text(encoding="utf-8"))
    words = [{"n": e["n"], "t0": w[0], "t1": w[1], "w": CLEAN(w[2]), "raw": w[2]}
             for e in timing for w in e["words"] if CLEAN(w[2])]

    total_f = round(tot_dur * FPS)
    screens = []
    wi = 0
    for si, line in enumerate(phr, 1):
        toks = line.split()
        w_start = words[wi]
        disp_toks = []
        for tk in toks:
            assert words[wi]["w"] == tk, f"Mismatch screen {si}: expected {words[wi]['w']!r}, got {tk!r}"
            w_end = words[wi]
            disp_toks.append(mask_word(tk))
            wi += 1
        txt = (
            " ".join(disp_toks)
            .replace("0.1밀리", "0.1mm")
            .replace("2밀리", "2mm")
            .replace("1.8킬로", "1.8kg")
            .replace("99프로", "99%")
        )
        screens.append({
            "text": txt,
            "f0": 0 if si == 1 else max(0, round(w_start["t0"] * FPS)),
            "line_n": w_end["n"],
        })
    assert wi == len(words), f"Leftover words: {words[wi:]}"

    for k, sc in enumerate(screens):
        sc["f1"] = screens[k + 1]["f0"] if k + 1 < len(screens) else total_f

    huds = [{"text": h["text"], "f0": round(h["t0"] * FPS), "f1": round(h["t1"] * FPS)} for h in huds_raw]

    change_frames = {0}
    for sc in screens:
        change_frames.add(sc["f0"])
        change_frames.add(sc["f1"])
    for h in huds:
        for f in range(h["f0"], min(total_f, h["f0"] + 10)):
            change_frames.add(f)
        change_frames.add(h["f1"])

    REND.mkdir(parents=True, exist_ok=True)
    ov_mov = REND / f"overlay_{W}x{H}_{FPS}fps.mov"
    html_p = REND / "gf_overlay.html"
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
    print(f"[OVERLAY OK] {ov_mov} ({total_f} frames @ {FPS}fps, {W}x{H}, unique={shots})", flush=True)


if __name__ == "__main__":
    main()
