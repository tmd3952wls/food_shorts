"""머랭롤 원가 편 전용 타이포 자막 + 실시간 원가(+₩) 팝업·누적 카운터 오버레이 (1080x1920 30fps, qtrle argb).
bmat/tools/make_typo_subs.py 기반 확장 — 기존 공용 파일은 건드리지 않음.

사용:
  python meringue_cost/tools/make_typo_cost.py <audio_dir> --style A --total 55.0 --bottom 1015 \
      --spec spec.json --objects audio/objects_3d.json --cost-events audio/cost_events.json --out overlay.mov
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

FPS, W, H = 30, 1080, 1920
ROOT = Path(__file__).resolve().parents[2]          # factory_shorts
FONTS = ROOT / "assets" / "fonts"
VENDOR = ROOT / "assets" / "vendor"
TOOLS = ROOT / "bmat" / "tools"
ORIGIN = "http://typo.local"
CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")
LEAD_F = 1
WORD_F, EM_F, EXIT_F, CARD_F = 6, 7, 3, 5
MAX_W = 900
BOTTOM_Y = 1460

STYLES = {
    "A": {"name": "Clean Editorial", "y": "#B45309", "r": "#DC2626", "scrim": True, "card": False,
          "em_font": "serif", "tilt_r": -1.5},
    "B": {"name": "Bold Magazine Card", "y": "#EAB308", "r": "#DC2626", "scrim": False, "card": True,
          "em_font": "black", "tilt_r": 0.0},
}


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum(hexc):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def text_on(bg):
    return "#FFFFFF" if contrast(bg, "#FFFFFF") >= 4.5 else "#111111"


def build_screens(audio_dir: Path, total_f: int, cut_frames=None, bottom_y=None):
    timing = json.loads((audio_dir / "timing.json").read_text(encoding="utf-8"))
    em = json.loads((audio_dir / "emphasis.json").read_text(encoding="utf-8"))
    words = [{"n": e["n"], "t0": w[0], "t1": w[1], "w": CLEAN(w[2]), "em": None}
             for e in timing for w in e["words"] if CLEAN(w[2])]
    for n_, kw, col in em:
        hit = next((w for w in words if w["n"] == n_ and kw in w["w"] and not w["em"]), None)
        if hit:
            hit["em"] = col
        else:
            print("강조 못 찾음", n_, kw)
    phr = [l.strip() for l in (audio_dir / "phrases_typo.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    screens, i = [], 0
    for s in phr:
        bottom = bottom_y or BOTTOM_Y
        if "@" in s:
            s, b = s.rsplit("@", 1)
            s, bottom = s.strip(), int(b)
        lines = [seg.split() for seg in s.split("/")]
        assert 1 <= len(lines) <= 2, ("최대 2줄", s)
        out = []
        for ln in lines:
            row = []
            for tok in ln:
                w = words[i]
                assert w["w"] == tok, ("phrases_typo 단어 불일치", s, tok, w["w"])
                row.append({"w": tok, "f": max(0, round(w["t0"] * FPS) - LEAD_F), "em": w["em"]})
                i += 1
            out.append(row)
        screens.append({"text": s, "lines": out, "start": out[0][0]["f"], "bottom": bottom})
    assert i == len(words), ("phrases_typo 에 빠진 단어", words[i:i + 5])
    for k, sc in enumerate(screens):
        sc["end"] = screens[k + 1]["start"] if k + 1 < len(screens) else total_f
        last = sc["lines"][-1][-1]["f"]
        for cb in (cut_frames or []):
            if last < cb < sc["end"]:
                sc["end"] = cb
                break
    return screens


def lint(screens):
    bad = []
    ENDINGS = {"거임", "함", "됨", "버림", "되는데", "하고", "때", "건", "전엔"}
    for sc in screens:
        for ln in sc["lines"]:
            if len(ln) == 1 and (len(ln[0]["w"]) <= 2 or ln[0]["w"] in ENDINGS):
                bad.append(("조사/어미 단독 줄", sc["text"]))
    return bad


HTML = r"""<!doctype html><html><head><meta charset="utf-8">
<style>
@font-face{font-family:"Pretendard";font-weight:700;src:url("__F__/Pretendard-Bold.woff2") format("woff2")}
@font-face{font-family:"Pretendard";font-weight:800;src:url("__F__/Pretendard-ExtraBold.woff2") format("woff2")}
@font-face{font-family:"Pretendard";font-weight:900;src:url("__F__/Pretendard-Black.woff2") format("woff2")}
@font-face{font-family:"Noto Serif KR";font-weight:200 900;src:url("__F__/NotoSerifKR-VF.ttf") format("truetype")}
html,body{margin:0;width:1080px;height:1920px;background:transparent;overflow:hidden}
#stage{position:absolute;inset:0}
#scrim{position:absolute;left:0;right:0;bottom:0;height:900px;
  background:linear-gradient(to bottom,rgba(0,0,0,0) 0%,rgba(0,0,0,.10) 35%,rgba(0,0,0,.40) 62%,rgba(0,0,0,.52) 100%)}
.screen{position:absolute;left:0;width:1080px;bottom:__BOTTOM__px;display:flex;justify-content:center;
  visibility:hidden;--k:1}
.inner{position:relative;display:flex;flex-direction:column;align-items:center;row-gap:calc(4px*var(--k))}
.line{position:relative;display:flex;align-items:baseline;justify-content:center;column-gap:calc(17px*var(--k));
  white-space:nowrap}
.w{display:inline-block;font-family:"Pretendard";font-weight:800;font-size:calc(72px*var(--k));
  line-height:1.18;letter-spacing:-0.02em;color:#FFFFFF;
  text-shadow:0 3px 10px rgba(0,0,0,.65),0 1px 3px rgba(0,0,0,.85);will-change:transform,opacity}
.em{font-size:calc(86px*var(--k));padding:calc(6px*var(--k)) calc(18px*var(--k)) calc(8px*var(--k));border-radius:12px;
  box-shadow:0 8px 20px rgba(0,0,0,.38);text-shadow:none;line-height:1.12}
.em.serif{font-family:"Noto Serif KR";font-weight:700;font-size:calc(91px*var(--k));letter-spacing:-0.01em}
.em.serif span{position:relative;top:calc(__SERIF_DY__px*var(--k))}
.em.black{font-weight:900;letter-spacing:-0.025em}

/* 상단 실시간 누적 원가 카운터 */
#cost-hud{
  position:absolute;top:175px;left:50%;transform:translateX(-50%);
  display:flex;align-items:center;gap:22px;padding:16px 38px;border-radius:999px;
  background:rgba(12,12,18,0.84);border:3px solid rgba(255,225,77,0.75);
  box-shadow:0 12px 32px rgba(0,0,0,0.48);visibility:hidden;opacity:0;
  font-family:"Pretendard";white-space:nowrap;z-index:20;
}
#cost-hud .hud-lbl{font-size:34px;font-weight:800;color:#E5E7EB;letter-spacing:-0.02em}
#cost-hud .hud-val{font-size:56px;font-weight:900;color:#FFE14D;letter-spacing:-0.03em;
  text-shadow:0 3px 10px rgba(0,0,0,0.6)}

/* 중상단 +₩ 재료 가격 팝업 (자막 y=900~1015 위쪽 안전 위치) */
.cpop{
  position:absolute;left:0;width:1080px;top:430px;display:flex;flex-direction:column;
  align-items:center;gap:12px;visibility:hidden;opacity:0;z-index:25;font-family:"Pretendard";
}
.cpop .main{
  font-size:108px;font-weight:900;letter-spacing:-0.03em;line-height:1.05;
  color:#FFE14D;
  -webkit-text-stroke:5px #111111;paint-order:stroke fill;
  text-shadow:0 10px 26px rgba(0,0,0,0.72);
}
.cpop.is-red .main{color:#FF4D4F}
.cpop.is-sky .main{color:#38BDF8}
.cpop.is-white .main{color:#FFFFFF}
.cpop .tag{
  font-size:38px;font-weight:800;color:#FFFFFF;background:rgba(15,15,22,0.86);
  border:2px solid rgba(255,255,255,0.22);padding:10px 28px;border-radius:16px;
  box-shadow:0 8px 20px rgba(0,0,0,0.45);letter-spacing:-0.02em;
}
.cpop.is-final{top:390px}
.cpop.is-final .main{font-size:120px}
.cpop.is-final .tag{font-size:46px;background:#DC2626;border-color:#FFE14D;color:#FFFFFF;padding:12px 34px}
</style></head><body><div id="stage"></div>
<script src="__ORIGIN__/vendor/gsap-3.12.5.min.js"></script>
<script type="importmap">{"imports":{"three":"__ORIGIN__/vendor/three-0.160.0.module.js"}}</script>
<script type="module">import {init3D} from "__ORIGIN__/tools/three_layer.js"; window.init3D = init3D;</script>
<script>
const FPS=30, MAXW=__MAXW__;
const fmtWon = n => '₩' + Math.round(n).toLocaleString('en-US');

window.setup = async (SCREENS, ST, CUES, COST) => {
  const samp = "머랭롤 원가 9,500원 2,172원 문제는 +₩600";
  await Promise.all([document.fonts.load('800 72px Pretendard', samp), document.fonts.load('900 108px Pretendard', samp),
    document.fonts.load('700 91px "Noto Serif KR"', samp)]);
  await document.fonts.ready;
  const stage = document.getElementById('stage');
  if (ST.scrim) { const s = document.createElement('div'); s.id = 'scrim'; stage.appendChild(s);
    if (ST.band) {
      s.style.cssText = `top:${ST.band[0]}px;bottom:auto;height:${ST.band[1]}px;` +
        'background:linear-gradient(to bottom,rgba(0,0,0,0) 0%,rgba(0,0,0,.26) 38%,rgba(0,0,0,.26) 62%,rgba(0,0,0,0) 100%)'; } }
  let cv = null;
  if (CUES && CUES.length) { cv = document.createElement('canvas'); cv.id = 'three-layer'; cv.width = 1080; cv.height = 1920;
    cv.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px'; stage.appendChild(cv); }

  const els = [];
  SCREENS.forEach((sc, i) => {
    const el = document.createElement('div'); el.className = 'screen'; el.id = 's' + i;
    el.style.bottom = (1920 - sc.bottom) + 'px';
    const inner = document.createElement('div'); inner.className = 'inner';
    sc.lines.forEach(ln => {
      const row = document.createElement('div'); row.className = 'line';
      ln.forEach(w => {
        const sp = document.createElement('span'); sp.className = 'w';
        if (w.em) {
          sp.className += ' em ' + (ST.em_font === 'serif' ? 'serif' : 'black');
          sp.style.background = ST.box[w.em]; sp.style.color = ST.box_text[w.em];
          const t = document.createElement('span'); t.textContent = w.w; sp.appendChild(t);
        } else sp.textContent = w.w;
        row.appendChild(sp);
      });
      inner.appendChild(row);
    });
    el.appendChild(inner); stage.appendChild(el); els.push(el);
  });

  const report = [];
  els.forEach((el, i) => {
    el.style.visibility = 'visible';
    let rows = [...el.querySelectorAll('.line')];
    let wmax = Math.max(...rows.map(r => r.getBoundingClientRect().width));
    let k = 1;
    if (wmax > MAXW) { k = Math.max(0.8, MAXW / wmax * 0.995); el.style.setProperty('--k', k); }
    const widths = rows.map(r => Math.round(r.getBoundingClientRect().width));
    const box = el.querySelector('.inner').getBoundingClientRect();
    const words = [...el.querySelectorAll('.line > .w')].map(w => { const r = w.getBoundingClientRect();
      return {left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom)}; });
    report.push({i, k: +k.toFixed(3), widths, bottom_y: SCREENS[i].bottom, top: Math.round(box.top), bottom: Math.round(box.bottom),
                 left: Math.round(box.left), right: Math.round(box.right), words});
    el.style.visibility = 'hidden';
  });

  const tl = gsap.timeline({paused: true});
  SCREENS.forEach((sc, i) => {
    const el = els[i];
    gsap.set(el, {autoAlpha: 0});
    tl.set(el, {autoAlpha: 1, y: 0}, sc.start / FPS);
    const spans = el.querySelectorAll('.line > .w');
    let j = 0;
    sc.lines.forEach(ln => ln.forEach(w => {
      const sp = spans[j++];
      if (w.em) {
        const rot = (w.em === 'r') ? ST.tilt_r : 0;
        tl.fromTo(sp, {opacity: 0, y: 28, scale: 0.86, rotation: rot},
                      {opacity: 1, y: 0, scale: 1, rotation: rot, duration: __EM_F__ / FPS, ease: 'back.out(1.7)'}, w.f / FPS);
      } else {
        tl.fromTo(sp, {opacity: 0, y: 28, scale: 0.94},
                      {opacity: 1, y: 0, scale: 1, duration: __WORD_F__ / FPS, ease: 'expo.out'}, w.f / FPS);
      }
    }));
    if (i + 1 < SCREENS.length) {
      tl.to(el, {opacity: 0, y: -10, duration: __EXIT_F__ / FPS, ease: 'power2.in'}, (sc.end - __EXIT_F__) / FPS);
      tl.set(el, {autoAlpha: 0}, sc.end / FPS);
    }
  });

  // --- 원가 HUD + 팝업 레이어 ---
  let hudEl = null, hudValEl = null, hudState = [];
  if (COST && COST.length) {
    hudEl = document.createElement('div'); hudEl.id = 'cost-hud';
    hudEl.innerHTML = '<span class="hud-lbl">누적 원가</span><span class="hud-val">₩0</span>';
    stage.appendChild(hudEl);
    hudValEl = hudEl.querySelector('.hud-val');
    let hudStarted = false;
    let prevTotal = 0;

    COST.forEach((ev, idx) => {
      const f0 = ev.f0, f1 = ev.f1;
      const pop = document.createElement('div');
      let cls = 'cpop';
      if (ev.tone === 'red') cls += ' is-red';
      else if (ev.tone === 'sky') cls += ' is-sky';
      else if (ev.tone === 'white') cls += ' is-white';
      if (ev.type === 'final') cls += ' is-final';
      pop.className = cls;
      const mainTxt = ev.main || (ev.delta ? '+' + fmtWon(ev.delta) : '');
      const tagHtml = ev.tag ? `<div class="tag">${ev.tag}</div>` : '';
      pop.innerHTML = `<div class="main">${mainTxt}</div>${tagHtml}`;
      stage.appendChild(pop);

      gsap.set(pop, {autoAlpha: 0});
      tl.fromTo(pop,
        {autoAlpha: 0, y: 42, scale: 0.65},
        {autoAlpha: 1, y: 0, scale: 1, duration: 7 / FPS, ease: 'back.out(2.0)'},
        f0 / FPS);
      tl.to(pop,
        {autoAlpha: 0, y: -22, scale: 0.95, duration: 4 / FPS, ease: 'power2.in'},
        Math.max(f0 + 8, f1 - 4) / FPS);

      if (typeof ev.total === 'number') {
        if (!hudStarted) {
          hudStarted = true;
          tl.fromTo(hudEl, {autoAlpha: 0, y: -24, scale: 0.9},
                    {autoAlpha: 1, y: 0, scale: 1, duration: 7 / FPS, ease: 'back.out(1.6)'}, f0 / FPS);
        } else {
          tl.fromTo(hudEl, {scale: 1.15}, {scale: 1, duration: 7 / FPS, ease: 'back.out(2.2)'}, f0 / FPS);
        }
        hudState.push({f0, from: prevTotal, to: ev.total, dur: 9});
        prevTotal = ev.total;
      }
    });
  }

  window.tl = tl;
  let L3 = null;
  if (cv) {
    for (let n = 0; n < 200 && !window.init3D; n++) await new Promise(r => setTimeout(r, 25));
    L3 = window.init3D(cv, CUES, report);
  }
  window.seekToFrame = f => {
    tl.time(f / FPS, true);
    if (hudValEl && hudState.length) {
      let val = 0;
      for (const h of hudState) {
        if (f < h.f0) break;
        const p = Math.min(1, (f - h.f0) / h.dur);
        const eased = 1 - Math.pow(1 - p, 3);
        val = h.from + (h.to - h.from) * eased;
      }
      hudValEl.textContent = fmtWon(val);
    }
    return L3 ? L3.render3D(f) : null;
  };
  return {report, three: L3 ? {placement: L3.placement, active: L3.activeFrames, gpu: L3.renderer} : null};
};
</script></body></html>"""


def build_cues(path, screens):
    cues = []
    for c in json.loads(Path(path).read_text(encoding="utf-8")):
        si = c["screen"] - 1
        sc = screens[si]
        flat = [w for ln in sc["lines"] for w in ln]
        wi = next(i for i, w in enumerate(flat) if c["word"] in w["w"])
        wf = flat[wi]["f"]
        cu = {"screen": si, "word_idx": wi, "kind": c["kind"], "color": c["color"], "end": sc["end"], "at": c.get("at")}
        cu["f0"] = sc["start"] if c.get("appear") == "screen" else wf
        cues.append(cu)
    return cues


def build_cost(path, total_f):
    if not path:
        return []
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for e in raw:
        f0 = max(0, round(e["t"] * FPS))
        f1 = min(total_f, round((e["t"] + e.get("dur", 1.1)) * FPS))
        out.append({**e, "f0": f0, "f1": f1})
    return out


def render(audio_dir, style, total, out=None, stills=None, still_dir=None, serif_dy=0.0, spec=None,
           objects=None, still_frames=None, bottom_y=None, cost_events=None):
    total_f = round(total * FPS)
    cut_frames = None
    if spec:
        cut_frames = [round(c["end"] * FPS) for c in json.loads(Path(spec).read_text(encoding="utf-8"))["cuts"]]
    st = dict(STYLES[style])
    st["box"] = {"y": st["y"], "r": st["r"]}
    st["box_text"] = {k: text_on(v) for k, v in st["box"].items()}
    screens = build_screens(audio_dir, total_f, cut_frames, bottom_y)
    if bottom_y and bottom_y < 1300 and st["scrim"]:
        st["band"] = [bottom_y - 230, 300]
    cues = build_cues(objects, screens) if objects else []
    cost = build_cost(cost_events, total_f)

    html = (HTML.replace("__F__", ORIGIN + "/fonts").replace("__ORIGIN__", ORIGIN)
            .replace("__MAXW__", str(MAX_W)).replace("__BOTTOM__", str(H - BOTTOM_Y))
            .replace("__SERIF_DY__", str(serif_dy))
            .replace("__WORD_F__", str(WORD_F)).replace("__EM_F__", str(EM_F))
            .replace("__EXIT_F__", str(EXIT_F)).replace("__CARD_F__", str(CARD_F)))
    work = Path(out or still_dir).resolve().parent if out else Path(still_dir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    page_path = work / f"typo_cost_{style}.html"
    page_path.write_text(html, encoding="utf-8")

    active = set()
    for sc in screens:
        active.update(range(sc["start"], sc["start"] + CARD_F + 2))
        for ln in sc["lines"]:
            for w in ln:
                active.update(range(w["f"], w["f"] + (EM_F if w["em"] else WORD_F) + 2))
        active.update(range(max(0, sc["end"] - EXIT_F - 1), sc["end"] + 1))
    for ev in cost:
        active.update(range(ev["f0"], min(total_f, ev["f0"] + 12)))
        active.update(range(max(0, ev["f1"] - 6), min(total_f, ev["f1"] + 2)))

    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=d3d11", "--ignore-gpu-blocklist"])
        pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        dirs = {"fonts": FONTS, "vendor": VENDOR, "tools": TOOLS}

        def serve(route):
            rel = route.request.url[len(ORIGIN) + 1:].split("?")[0]
            if rel == "page.html":
                return route.fulfill(path=str(page_path))
            top, _, rest = rel.partition("/")
            f = dirs.get(top, Path("/nonexistent")) / rest
            return route.fulfill(path=str(f)) if f.is_file() else route.fulfill(status=404, body="")
        pg.route(ORIGIN + "/**", serve)
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(ORIGIN + "/page.html")
        pg.wait_for_function("typeof gsap !== 'undefined' && typeof window.setup === 'function'")
        res = pg.evaluate("([s, st, c, cost]) => window.setup(s, st, c, cost)", [screens, st, cues, cost])
        if errs:
            print("브라우저 로그:", *errs[:8], sep="\n  ")
        report, three = res["report"], res["three"]
        if three:
            active.update(three["active"])
            print("3D GPU:", three["gpu"])
        for r, sc in zip(report, screens):
            r["text"] = sc["text"]
            ws = r["widths"]
            r["balance"] = round(min(ws) / max(ws), 2) if len(ws) > 1 else 1.0
        rep = {"style": style, "name": st["name"], "frames": total_f,
               "lint": lint(screens), "screens": report, "cues": cues, "cost_events": len(cost)}
        frames3d = {}

        def seek(f):
            r = pg.evaluate(f"window.seekToFrame({f})")
            if r:
                frames3d[f] = r
            return r

        if stills or still_frames:
            Path(still_dir).mkdir(parents=True, exist_ok=True)
            for f in [round(t * FPS) for t in (stills or [])] + list(still_frames or []):
                seek(f)
                pg.screenshot(path=str(Path(still_dir) / f"typo_{style}_{f:05d}.png"), omit_background=True)
        if out:
            ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(FPS),
                                   "-c:v", "png", "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(out)],
                                  stdin=subprocess.PIPE)
            prev, shots = None, 0
            for f in range(total_f):
                if prev is None or f in active:
                    seek(f)
                    prev = pg.screenshot(omit_background=True, type="png")
                    shots += 1
                ff.stdin.write(prev)
                if f % 300 == 0:
                    print(f"..{f}/{total_f} 프레임", flush=True)
            ff.stdin.close()
            if ff.wait():
                sys.exit("ffmpeg 실패")
            rep["shots"] = shots
            Path(out).with_name("typo_report.json").write_text(
                json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"완료: {out} ({total_f}프레임, 새로 찍은 프레임 {shots})")
        br.close()
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio_dir")
    ap.add_argument("--style", choices=list(STYLES), default="A")
    ap.add_argument("--total", type=float, required=True)
    ap.add_argument("--out")
    ap.add_argument("--stills")
    ap.add_argument("--still-dir")
    ap.add_argument("--serif-dy", type=float, default=0.0)
    ap.add_argument("--spec")
    ap.add_argument("--objects")
    ap.add_argument("--cost-events")
    ap.add_argument("--frames")
    ap.add_argument("--bottom", type=int)
    a = ap.parse_args()
    stills = [float(x) for x in a.stills.split(",")] if a.stills else None
    frames = [int(x) for x in a.frames.split(",")] if a.frames else None
    render(Path(a.audio_dir).resolve(), a.style, a.total, a.out, stills, a.still_dir, a.serif_dy, a.spec,
           a.objects, frames, a.bottom, a.cost_events)


if __name__ == "__main__":
    main()
