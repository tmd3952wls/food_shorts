"""프리미엄 타이포 자막 오버레이 (HTML/CSS + GSAP + Playwright, 1080x1920 30fps, 알파 채널).

기존 make_subs.py(주아체 ASS)는 그대로 두고, 이 파일이 새 방식의 자막을 만든다.

python tools/make_typo_subs.py <audio_dir> --style A|B --total 55.16 --out overlay.mov
python tools/make_typo_subs.py <audio_dir> --style A --total 55.16 --stills 1.05,14.85 --still-dir <dir>
python tools/make_typo_subs.py <audio_dir> --style A --total 55.17 --spec spec.json --objects objects_3d.json --out overlay.mov

입력 (audio_dir):
  timing.json        단어 시각 (fish_narr.py / faster-whisper)
  phrases_typo.txt   한 줄 = 한 화면(자막 묶음). 화면 안 줄바꿈은 ' / ' (최대 2줄). 단어는 대본 순서 그대로
                     줄 끝 '@1250' = 그 화면만 자막 아래 끝을 y=1250 으로 옮김 (제품 로고와 겹칠 때만)
  emphasis.json      [[대본 줄번호, "단어", "y|r"], ...]  → 그 단어(어절)를 컬러 박스로
  objects_3d.json    (선택) 3D 오브제 큐시트 [{"screen": 화면번호(1부터), "word": "어절", "kind": warning|snow|inflate|burst,
                     "color": y|r|c, "appear": word|screen, "pop_delay": 프레임}] → tools/three_layer.js 가 Three.js 로 렌더
출력:
  overlay.mov (qtrle argb, 알파) + typo_report.json (화면별 글자 크기 배율·줄 폭·검사 결과)

렌더링: GSAP 타임라인을 멈춰 두고(paused) 프레임마다 tl.time(f/30) 로 맞춘 뒤 투명 PNG 를 찍어
ffmpeg 로 바로 넘긴다(실시간 녹화 X → 프레임 밀림 없음). 움직임이 없는 프레임은 직전 PNG 재사용.
브라우저는 PC 에 설치된 크롬(channel=chrome)을 화면 없이 따로 띄움 (공용 크롬 9333 과 무관).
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
TOOLS = Path(__file__).resolve().parent
ORIGIN = "http://typo.local"      # 페이지·폰트·스크립트를 로컬 파일에서 이 가짜 주소로 서빙 (ES 모듈 import 용)
CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")
LEAD_F = 1                       # 글자 움직임은 말소리보다 1프레임 먼저 시작
WORD_F, EM_F, EXIT_F, CARD_F = 6, 7, 3, 5
MAX_W = 900                      # 좌우 안전 여백 (1080 - 900) / 2 = 90px
BOTTOM_Y = 1460                  # 자막 덩어리 아래 끝 (마지막 줄 기준선 ≈ 1440)

STYLES = {
    # 1안: 깔끔한 에디토리얼 — 하단 소프트 그라데이션 + 명조 강조 박스
    "A": {"name": "Clean Editorial", "y": "#B45309", "r": "#DC2626", "scrim": True, "card": False,
          "em_font": "serif", "tilt_r": -1.5},
    # 2안: 매거진 카드 — 반투명 매트 카드 + Pretendard Black 솔리드 박스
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
    """박스 배경에 흰 글자가 4.5:1 이상이면 흰색, 아니면 거의 검정."""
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
    for k, sc in enumerate(screens):           # 다음 화면이 뜰 때까지 유지, 마지막은 영상 끝까지
        sc["end"] = screens[k + 1]["start"] if k + 1 < len(screens) else total_f
        last = sc["lines"][-1][-1]["f"]
        for cb in (cut_frames or []):          # 컷이 바뀌면 그 프레임에서 같이 끝냄 (다음 컷으로 넘어가지 않게)
            if last < cb < sc["end"]:
                sc["end"] = cb
                break
    return screens


def lint(screens):
    """가독성 규칙: 조사·어미만 남은 줄, 한 단어짜리 짧은 줄, 3줄 이상."""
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
.card .inner{padding:calc(24px*var(--k)) calc(38px*var(--k)) calc(28px*var(--k))}
.cardbg{position:absolute;inset:0;border-radius:28px;background:rgba(14,14,18,.70);
  border:1px solid rgba(255,255,255,.08);box-shadow:0 18px 44px rgba(0,0,0,.40)}
.cardbg:before{content:"";position:absolute;left:38px;top:0;width:64px;height:5px;border-radius:0 0 4px 4px;
  background:#EAB308}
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
</style></head><body><div id="stage"></div>
<script src="__ORIGIN__/vendor/gsap-3.12.5.min.js"></script>
<script type="importmap">{"imports":{"three":"__ORIGIN__/vendor/three-0.160.0.module.js"}}</script>
<script type="module">import {init3D} from "__ORIGIN__/tools/three_layer.js"; window.init3D = init3D;</script>
<script>
const FPS=30, MAXW=__MAXW__;
window.setup = async (SCREENS, ST, CUES) => {
  const samp = "투게더를 만들려면 문제는 뽁 30도";
  await Promise.all([document.fonts.load('800 72px Pretendard', samp), document.fonts.load('900 86px Pretendard', samp),
    document.fonts.load('700 91px "Noto Serif KR"', samp)]);
  await document.fonts.ready;
  const stage = document.getElementById('stage');
  if (ST.scrim) { const s = document.createElement('div'); s.id = 'scrim'; stage.appendChild(s);
    if (ST.band) {   // 자막을 화면 가운데에 둘 땐 아래 그라데이션 대신 자막 뒤 가로 띠만 은은하게
      s.style.cssText = `top:${ST.band[0]}px;bottom:auto;height:${ST.band[1]}px;` +
        'background:linear-gradient(to bottom,rgba(0,0,0,0) 0%,rgba(0,0,0,.26) 38%,rgba(0,0,0,.26) 62%,rgba(0,0,0,0) 100%)'; } }
  let cv = null;                     // 3D 캔버스: 스크림 위, 자막 아래 (자막 글자를 덮지 않음)
  if (CUES && CUES.length) { cv = document.createElement('canvas'); cv.id = 'three-layer'; cv.width = 1080; cv.height = 1920;
    cv.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px'; stage.appendChild(cv); }
  const els = [];
  SCREENS.forEach((sc, i) => {
    const el = document.createElement('div'); el.className = 'screen' + (ST.card ? ' card' : ''); el.id = 's' + i;
    el.style.bottom = (1920 - sc.bottom) + 'px';
    const inner = document.createElement('div'); inner.className = 'inner';
    if (ST.card) { const bg = document.createElement('div'); bg.className = 'cardbg'; inner.appendChild(bg); }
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
  // 최종 배치를 먼저 확정: 줄 폭이 안전 폭을 넘으면 그 화면 글자만 같은 비율로 줄임 (단어는 투명한 채로 자리 차지)
  const report = [];
  els.forEach((el, i) => {
    el.style.visibility = 'visible';
    const lim = MAXW - (ST.card ? 76 : 0);
    let rows = [...el.querySelectorAll('.line')];
    let wmax = Math.max(...rows.map(r => r.getBoundingClientRect().width));
    let k = 1;
    if (wmax > lim) { k = Math.max(0.8, lim / wmax * 0.995); el.style.setProperty('--k', k); }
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
    if (ST.card) tl.fromTo(el.querySelector('.cardbg'), {opacity: 0, scale: 0.97}, {opacity: 1, scale: 1,
        duration: __CARD_F__ / FPS, ease: 'power3.out'}, sc.start / FPS);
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
  window.tl = tl;
  let L3 = null;
  if (cv) {
    for (let n = 0; n < 200 && !window.init3D; n++) await new Promise(r => setTimeout(r, 25));
    L3 = window.init3D(cv, CUES, report);
  }
  // 자막(GSAP)과 3D(스프링 테이블·셰이더)가 같은 프레임 번호로 한 번에 맞춰짐
  window.seekToFrame = f => { tl.time(f / FPS, true); return L3 ? L3.render3D(f) : null; };
  return {report, three: L3 ? {placement: L3.placement, active: L3.activeFrames, gpu: L3.renderer} : null};
};
</script></body></html>"""


def build_cues(path, screens):
    """objects_3d.json → 프레임 단위 큐 (등장 f0, 터짐 pop, 끝 end = 그 자막 화면 끝)."""
    cues = []
    for c in json.loads(Path(path).read_text(encoding="utf-8")):
        si = c["screen"] - 1
        sc = screens[si]
        flat = [w for ln in sc["lines"] for w in ln]
        wi = next(i for i, w in enumerate(flat) if c["word"] in w["w"])
        wf = flat[wi]["f"]
        cu = {"screen": si, "word_idx": wi, "kind": c["kind"], "color": c["color"], "end": sc["end"], "at": c.get("at")}
        if c["kind"] == "burst":
            if c.get("appear") == "screen" and wi > 0:
                cu["f0"], cu["pop"] = sc["start"], wf + LEAD_F          # 말소리 '뽁' 프레임에 터짐
            else:
                cu["f0"], cu["pop"] = wf, wf + c.get("pop_delay", 9)
        else:
            cu["f0"] = sc["start"] if c.get("appear") == "screen" else wf   # 마지막 어절이면 화면 시작에 띄워 충분히 보이게
        cues.append(cu)
    return cues


def render(audio_dir, style, total, out=None, stills=None, still_dir=None, serif_dy=0.0, spec=None,
           objects=None, still_frames=None, bottom_y=None):
    total_f = round(total * FPS)
    cut_frames = None
    if spec:
        cut_frames = [round(c["end"] * FPS) for c in json.loads(Path(spec).read_text(encoding="utf-8"))["cuts"]]
    st = dict(STYLES[style])
    st["box"] = {"y": st["y"], "r": st["r"]}
    st["box_text"] = {k: text_on(v) for k, v in st["box"].items()}
    screens = build_screens(audio_dir, total_f, cut_frames, bottom_y)
    if bottom_y and bottom_y < 1300 and st["scrim"]:
        st["band"] = [bottom_y - 230, 300]          # 한 줄 자막(약 110px) 위아래로 넉넉한 띠
    cues = build_cues(objects, screens) if objects else []
    html = (HTML.replace("__F__", ORIGIN + "/fonts").replace("__ORIGIN__", ORIGIN)
            .replace("__MAXW__", str(MAX_W)).replace("__BOTTOM__", str(H - BOTTOM_Y))
            .replace("__SERIF_DY__", str(serif_dy))
            .replace("__WORD_F__", str(WORD_F)).replace("__EM_F__", str(EM_F))
            .replace("__EXIT_F__", str(EXIT_F)).replace("__CARD_F__", str(CARD_F)))
    work = Path(out or still_dir).resolve().parent if out else Path(still_dir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    page_path = work / f"typo_{style}.html"
    page_path.write_text(html, encoding="utf-8")

    # 움직이는 프레임만 새로 찍고, 나머지는 직전 PNG 재사용
    active = set()
    for sc in screens:
        active.update(range(sc["start"], sc["start"] + CARD_F + 2))
        for ln in sc["lines"]:
            for w in ln:
                active.update(range(w["f"], w["f"] + (EM_F if w["em"] else WORD_F) + 2))
        active.update(range(sc["end"] - EXIT_F - 1, sc["end"] + 1))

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
        res = pg.evaluate("([s, st, c]) => window.setup(s, st, c)", [screens, st, cues])
        if errs:
            print("브라우저 로그:", *errs[:8], sep="\n  ")
        report, three = res["report"], res["three"]
        if three:
            active.update(three["active"])
            print("3D GPU:", three["gpu"])
            for pl in three["placement"]:
                print("  3D", pl)
        for r, sc in zip(report, screens):
            r["text"] = sc["text"]
            ws = r["widths"]
            r["balance"] = round(min(ws) / max(ws), 2) if len(ws) > 1 else 1.0
        rep = {"style": style, "name": st["name"], "frames": total_f,
               "box_contrast": {k: round(contrast(v, st["box_text"][k]), 2) for k, v in st["box"].items()},
               "lint": lint(screens), "screens": report, "cues": cues,
               "three": {"placement": three["placement"], "gpu": three["gpu"]} if three else None}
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
            (Path(still_dir) / f"typo_report_{style}.json").write_text(
                json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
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
            rep["three_frames"] = qa3d(frames3d, report, cues)
            Path(out).with_name("typo_report.json").write_text(
                json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"완료: {out} ({total_f}프레임, 새로 찍은 프레임 {shots})")
        if (stills or still_frames) and frames3d:
            rep["three_frames"] = qa3d(frames3d, report, cues)
            (Path(still_dir) / f"typo_report_{style}.json").write_text(
                json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        br.close()
    return rep


def qa3d(frames3d, report, cues, margin=10):
    """3D 오브제 메쉬 화면 범위 vs 그 화면 자막 글자 범위 (±10px) 겹침 검사."""
    out = {"overlap_frames": [], "frames": {}}
    for f, r in sorted(frames3d.items()):
        out["frames"][f] = r
        b = r.get("bbox")
        if not b:
            continue
        sc = report[cues[r["id"]]["screen"]]
        for w in sc["words"]:
            if b[0] < w["right"] + margin and b[2] > w["left"] - margin and b[1] < w["bottom"] + margin and b[3] > w["top"] - margin:
                out["overlap_frames"].append(f)
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio_dir")
    ap.add_argument("--style", choices=list(STYLES), default="A")
    ap.add_argument("--total", type=float, required=True, help="영상 길이(초) = spec 마지막 컷 end")
    ap.add_argument("--out")
    ap.add_argument("--stills", help="쉼표로 구분한 초 (스타일 프레임용)")
    ap.add_argument("--still-dir")
    ap.add_argument("--serif-dy", type=float, default=0.0, help="명조 강조어 세로 보정(px)")
    ap.add_argument("--spec", help="spec.json — 컷 경계에서 자막 묶음을 끝내기 위해 읽음")
    ap.add_argument("--objects", help="objects_3d.json — Three.js 3D 오브제 큐시트")
    ap.add_argument("--frames", help="쉼표로 구분한 프레임 번호 (스틸)")
    ap.add_argument("--bottom", type=int, help="모든 자막 묶음의 아래 끝 y (기본 1460). 화면 가운데 고정이면 1015")
    a = ap.parse_args()
    stills = [float(x) for x in a.stills.split(",")] if a.stills else None
    frames = [int(x) for x in a.frames.split(",")] if a.frames else None
    render(Path(a.audio_dir).resolve(), a.style, a.total, a.out, stills, a.still_dir, a.serif_dy, a.spec,
           a.objects, frames, a.bottom)


if __name__ == "__main__":
    main()
