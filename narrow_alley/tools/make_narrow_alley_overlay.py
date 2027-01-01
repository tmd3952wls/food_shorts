"""국도 좁은 골목길 8대 배경 전환 편 — 자막((삐-)발ㅅㄲ야 / (삐-)ㅅㄲ야 / ㅈㄴ / ㅈㄹ / 돼지ㅅㄲ / ㅁㅊㅅㄲ) + 상단 노란 숫자 HUD 알파 오버레이 생성기."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
FONTS = ROOT_FACTORY / "assets" / "fonts"
ORIGIN = "http://naoverlay.local"

CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")

MASK_MAP = [
    ("시발새끼", "(삐-)발ㅅㄲ"),
    ("씨발새끼", "(삐-)발ㅅㄲ"),
    ("개새끼", "(삐-)ㅅㄲ"),
    ("미친새끼", "ㅁㅊㅅㄲ"),
    ("돼지새끼", "돼지ㅅㄲ"),
    ("존나", "ㅈㄴ"),
    ("지랄", "ㅈㄹ"),
    ("시발", "ㅅㅂ"),
    ("미친", "ㅁㅊ"),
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
  font-family:"Pretendard",sans-serif;font-weight:900;font-size:56px;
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
  font-weight:900;font-size:98px;letter-spacing:-0.03em;color:#FFD43B;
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
window.setupData = function(screens, huds) {
  SCREENS = screens;
  HUDS = huds;
};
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
    if (df < 5) {
      sc = 0.68 + 0.40 * (df / 5.0);
    } else if (df < 9) {
      sc = 1.08 - 0.08 * ((df - 5) / 4.0);
    }
    hNum.style.transform = `scale(${sc.toFixed(3)})`;
  }
};
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep_dir", type=Path)
    ap.add_argument("--total", type=float, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    ep = args.ep_dir.resolve()
    aud = ep / "audio"
    W, H, FPS = args.width, args.height, args.fps
    sc_factor = W / 1080.0

    timing = json.loads((aud / "timing.json").read_text(encoding="utf-8"))
    phr = [l.strip() for l in (aud / "phrases_subs.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    huds_raw = json.loads((aud / "hud_events.json").read_text(encoding="utf-8"))

    words = [{"n": e["n"], "t0": w[0], "t1": w[1], "w": CLEAN(w[2]), "raw": w[2]}
             for e in timing for w in e["words"] if CLEAN(w[2])]

    total_f = round(args.total * FPS)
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
        txt = " ".join(disp_toks).replace("1센티", "1cm").replace("8킬로", "8km").replace("6미터", "6m")
        screens.append({
            "text": txt,
            "f0": 0 if si == 1 else max(0, round(w_start["t0"] * FPS)),
            "f1_speech": round(w_end["t1"] * FPS) + 3,
            "line_n": w_end["n"],
        })
    assert wi == len(words), f"Leftover words: {words[wi:]}"

    # 정적 없이 자막도 0.00초부터 끝까지 빈틈없이 연속 연결!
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

    work = args.out.resolve().parent
    work.mkdir(parents=True, exist_ok=True)
    html_p = work / "na_overlay.html"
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
            "-c:v", "png", "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(args.out.resolve())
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
    print(f"Overlay rendered: {args.out} ({total_f} frames @ {FPS}fps, {W}x{H}, unique={shots})", flush=True)


if __name__ == "__main__":
    main()
