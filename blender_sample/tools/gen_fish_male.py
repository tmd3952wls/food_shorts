"""fish.audio 남성 보이스('2,30대 남성' 우선, 없으면 '보이스1') 정확 선택 및 검증 TTS 생성기."""
import re
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
lines = [l.strip() for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
text = "\n".join(lines)
outp = sys.argv[2]
PREF_VOICES = ["2,30대 남성", "보이스1"]

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
        locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"]
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()

    def focus_editor():
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        for sel in ('[contenteditable="true"]', "textarea"):
            loc = page.locator(sel)
            if loc.count():
                loc.first.click()
                page.wait_for_timeout(300)
                return sel
        page.mouse.click(400, 200)
        page.wait_for_timeout(300)
        return "xy"

    page.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)

    focus_editor()
    page.keyboard.press("Control+A")
    page.keyboard.press("Delete")
    page.wait_for_timeout(400)
    page.keyboard.insert_text("가나다")
    page.wait_for_timeout(1000)

    # 에디터 상단 화자 칩: x in [170..330], y in [55..105]
    chip = page.evaluate("""() => {
        const els = [...document.querySelectorAll('button, [role="button"]')];
        for (const e of els) {
            const r = e.getBoundingClientRect();
            if (r.x > 165 && r.x < 340 && r.y > 55 && r.y < 105 && e.innerText.trim().length > 0) {
                return {x: r.x + r.width/2, y: r.y + r.height/2, t: e.innerText.trim()};
            }
        }
        return {x: 220, y: 76, t: 'fallback'};
    }""")
    print("speaker chip:", chip, flush=True)
    page.mouse.click(chip["x"], chip["y"])
    page.wait_for_timeout(1500)
    page.screenshot(path=outp + "_dropdown.png")

    chosen = None
    for vn in PREF_VOICES:
        cands = page.get_by_text(re.compile(re.escape(vn)))
        for k in range(cands.count()):
            b = cands.nth(k).bounding_box()
            if b and b["x"] < 550 and 95 < b["y"] < 500:
                cands.nth(k).click()
                chosen = vn
                break
        if chosen:
            break

    if not chosen:
        more = page.get_by_text("음성 더 보기")
        if more.count():
            more.first.click()
            page.wait_for_timeout(2800)
            page.screenshot(path=outp + "_modal.png")
            for vn in PREF_VOICES:
                cands = page.get_by_text(re.compile(re.escape(vn)))
                if cands.count():
                    for idx in range(cands.count()):
                        v = cands.nth(idx)
                        vb = v.bounding_box()
                        if not vb:
                            continue
                        v.hover()
                        page.wait_for_timeout(800)
                        use = page.get_by_text("사용하기")
                        for k in range(use.count()):
                            ub = use.nth(k).bounding_box()
                            if ub and vb["x"] - 100 < ub["x"] < vb["x"] + 420 and vb["y"] - 30 < ub["y"] < vb["y"] + 160:
                                use.nth(k).click()
                                chosen = vn
                                break
                        if chosen:
                            break
                if chosen:
                    break
            page.wait_for_timeout(1500)

    print("chosen male voice:", chosen, flush=True)
    page.wait_for_timeout(1200)
    focus_editor()
    page.keyboard.press("Control+A")
    page.keyboard.press("Delete")
    page.wait_for_timeout(500)
    page.keyboard.insert_text(text)
    page.wait_for_timeout(2000)
    page.screenshot(path=outp + "_ready.png")

    body = page.inner_text("body")
    if "일반여성" in body.split(lines[0])[0][-60:]:
        raise SystemExit("ERROR: Still female voice selected! Check _dropdown.png / _modal.png")
    assert "남성" in body, "ERROR: 남성 voice tag not found on page!"

    gen_btn = page.get_by_text("음성 생성")
    if gen_btn.count():
        gen_btn.first.click()
    else:
        page.mouse.click(675, 860)

    t0 = time.time()
    page.wait_for_timeout(20000)
    while time.time() - t0 < 360:
        durs = re.findall(r"\b\d:\d\d\b", page.inner_text("body"))
        if len(durs) >= 2:
            break
        page.wait_for_timeout(4000)
    page.wait_for_timeout(2500)
    page.screenshot(path=outp + "_gen.png")
    print("gen done in", round(time.time() - t0), "s | durs:", re.findall(r"\b\d:\d\d\b", page.inner_text("body"))[-2:], flush=True)

    with page.expect_download(timeout=60000) as d:
        page.mouse.click(592, 916)
    d.value.save_as(f"{outp}1.mp3")
    print(f"saved {outp}1.mp3", flush=True)
    ctx.close()
