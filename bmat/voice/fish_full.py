"""fish.audio 보이스1로 대본 전체를 한 번에 생성 → 테이크1·2 저장.
사용: fish_full.py <lines.txt> <출력접두어>   (→ 접두어1.mp3, 접두어2.mp3)"""
import sys, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright
PROF = Path(__file__).resolve().parent / ".fish_profile"
lines = [l.strip() for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
text = "\n".join(lines)
outp = sys.argv[2]
VOICE = "보이스1"
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
        locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"], args=["--disable-blink-features=AutomationControlled"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded"); page.wait_for_timeout(6000)
    page.keyboard.press("Escape"); page.wait_for_timeout(800)
    page.mouse.click(600, 132); page.wait_for_timeout(400)
    page.keyboard.press("Control+A"); page.keyboard.press("Delete"); page.wait_for_timeout(600)
    page.keyboard.insert_text("가"); page.wait_for_timeout(1000)
    page.mouse.click(305, 76); page.wait_for_timeout(1500)
    cands = page.get_by_text(re.compile("^" + VOICE + "$"))
    for k in range(cands.count()):
        b = cands.nth(k).bounding_box()
        if b and b["x"] < 460 and 95 < b["y"] < 330:
            cands.nth(k).click(); break
    page.wait_for_timeout(1500)
    page.screenshot(path=outp + "_voice.png")
    page.mouse.click(600, 120); page.wait_for_timeout(400)
    page.keyboard.press("Control+A"); page.keyboard.press("Delete"); page.wait_for_timeout(600)
    page.keyboard.insert_text(text); page.wait_for_timeout(2000)
    page.mouse.wheel(0, -5000); page.wait_for_timeout(800)
    body = page.inner_text("body")
    head = body.split(lines[0])[0][-40:]
    ok = VOICE in head and lines[-1] in body and lines[18] in body
    page.screenshot(path=outp + "_ready.png")
    print("ready", ok, repr(head[-15:]), flush=True)
    if not ok:
        raise SystemExit("text/voice not set")
    page.mouse.click(944, 957)
    t0 = time.time(); page.wait_for_timeout(30000)
    while time.time() - t0 < 600:
        if len(re.findall(r"\b\d:\d\d\b", page.inner_text("body"))) >= 2:
            break
        page.wait_for_timeout(5000)
    page.wait_for_timeout(3000)
    page.screenshot(path=outp + "_gen.png")
    print("gen", round(time.time() - t0), "s", re.findall(r"\b\d:\d\d\b", page.inner_text("body"))[-2:], flush=True)
    for k, x in ((1, 592), (2, 983)):
        try:
            with page.expect_download(timeout=90000) as d:
                page.mouse.click(x, 916)
            d.value.save_as(f"{outp}{k}.mp3"); print("saved", k, flush=True)
        except Exception as e:
            print("FAIL_DL", k, str(e)[:150])
    ctx.close()
