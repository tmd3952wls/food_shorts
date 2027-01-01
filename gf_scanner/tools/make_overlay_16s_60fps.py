"""16.02초(961프레임 @ 60.0fps) 테스트용 오디오 슬라이스 + 60fps 알파 자막·HUD 오버레이(540x960) 생성기."""
import json
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
FONTS = ROOT_FACTORY / "assets" / "fonts"
EP = ROOT_FACTORY / "gf_scanner"
AUD = EP / "audio_v2"
OUT = EP / "preview15_living"
ORIGIN = "http://gfoverlay16s.local"

TEST_DUR_S = 16.02
FPS = 60
W, H = 540, 960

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
    if (df < 8) sc = 0.72 + 0.36 * (df / 8.0);
    else if (df < 16) sc = 1.08 - 0.08 * ((df - 8) / 8.0);
    hNum.style.transform = `scale(${sc.toFixed(3)})`;
  }
};
</script></body></html>"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    aud_out = OUT / "audio_16s.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(AUD / "master_mix.wav"),
        "-t", f"{TEST_DUR_S:.3f}",
        "-af", f"afade=t=out:st={TEST_DUR_S - 0.05:.3f}:d=0.05",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le",
        str(aud_out),
    ])
    print(f"[AUDIO 16S OK] {aud_out}", flush=True)

    total_f = int(round(TEST_DUR_S * FPS))
    raw_screens = json.loads((AUD / "screens_synced.json").read_text(encoding="utf-8"))[:9]
    screens = []
    for idx, s in enumerate(raw_screens):
        f0 = 0 if idx == 0 else max(0, int(round(s["t0"] * FPS)))
        f1 = total_f if idx == len(raw_screens) - 1 else min(total_f, int(round(s["t1"] * FPS)))
        screens.append({"text": s["text"], "f0": f0, "f1": f1})

    huds_raw = json.loads((AUD / "hud_events.json").read_text(encoding="utf-8"))
    huds = []
    for h in huds_raw:
        if h["start"] < TEST_DUR_S:
            huds.append({
                "text": h["text"],
                "f0": int(round(h["start"] * FPS)),
                "f1": min(total_f, int(round(h["end"] * FPS))),
            })

    change_frames = {0}
    for s in screens:
        change_frames.add(s["f0"])
        change_frames.add(s["f1"])
    for h in huds:
        for f in range(h["f0"], min(total_f, h["f0"] + 17)):
            change_frames.add(f)
        change_frames.add(h["f1"])

    sc_factor = W / 1080.0
    html_p = OUT / "overlay_16s.html"
    html_p.write_text(
        HTML_TPL.replace("__F__", ORIGIN + "/fonts").replace("__SC__", f"{sc_factor:.5f}"),
        encoding="utf-8",
    )
    ov_mov = OUT / f"overlay_{W}x{H}_{FPS}fps_16s.mov"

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
            "-c:v", "png", "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(ov_mov.resolve()),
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

    print(f"[OVERLAY 16S 60FPS OK] {ov_mov} ({total_f} frames @ {FPS}fps, unique={shots})", flush=True)


if __name__ == "__main__":
    main()
