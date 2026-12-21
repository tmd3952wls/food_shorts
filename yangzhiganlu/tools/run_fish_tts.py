"""안정화된 fish.audio 보이스1 전체 대본 TTS 생성기 (새 UI 셀렉터 기반)."""
import re
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
lines = [l.strip() for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
text = "\n".join(lines)
outp = sys.argv[2]
VOICE = "보이스1"

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROF),
        channel="chrome",
        headless=True,
        viewport={"width": 1400, "height": 1000},
        locale="ko-KR",
        accept_downloads=True,
        ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"],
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
    page.wait_for_timeout(600)

    # 새 초안 클릭 (있으면)
    nd = page.get_by_text("새 초안")
    if nd.count():
        nd.first.click()
        page.wait_for_timeout(1800)

    print("editor:", focus_editor(), flush=True)
    page.keyboard.press("Control+A")
    page.keyboard.press("Delete")
    page.wait_for_timeout(500)
    page.keyboard.insert_text("가")
    page.wait_for_timeout(1000)

    # 현재 화자 확인 — 보이스1이 아니면 화자 칩 클릭 후 보이스1 선택
    body0 = page.inner_text("body")
    head0 = body0.split("가")[0][-60:] if "가" in body0 else body0[:300]
    if VOICE not in head0:
        # 에디터 바로 위 화자 칩(y ~ 100~140, x ~ 170~280) 클릭
        page.mouse.click(215, 116)
        page.wait_for_timeout(1500)
        cands = page.get_by_text(re.compile("^" + VOICE + "$"))
        picked = False
        for k in range(cands.count()):
            b = cands.nth(k).bounding_box()
            if b and b["x"] < 500 and 125 < b["y"] < 520:
                cands.nth(k).click()
                picked = True
                break
        if not picked:
            more = page.get_by_text("음성 더 보기")
            if more.count():
                more.first.click()
                page.wait_for_timeout(2500)
                v = page.get_by_text(re.compile("^" + VOICE + "$")).first
                vb = v.bounding_box()
                v.hover()
                page.wait_for_timeout(700)
                use = page.get_by_text("사용하기")
                for k in range(use.count()):
                    ub = use.nth(k).bounding_box()
                    if ub and vb["x"] - 80 < ub["x"] < vb["x"] + 380 and vb["y"] < ub["y"] < vb["y"] + 130:
                        use.nth(k).click()
                        break
        page.wait_for_timeout(1500)

    page.screenshot(path=outp + "_voice.png")
    focus_editor()
    page.keyboard.press("Control+A")
    page.keyboard.press("Delete")
    page.wait_for_timeout(500)
    page.keyboard.insert_text(text)
    page.wait_for_timeout(2000)
    page.mouse.wheel(0, -5000)
    page.wait_for_timeout(700)

    body = page.inner_text("body")
    head = body.split(lines[0])[0][-50:] if lines[0] in body else ""
    ok = (VOICE in body) and (lines[0] in body) and (lines[-1] in body) and (lines[15] in body)
    page.screenshot(path=outp + "_ready.png")
    print("ready:", ok, "head:", repr(head[-20:]), flush=True)
    if not ok:
        raise SystemExit("text/voice not set properly")

    gen_btn = page.get_by_text("음성 생성")
    if gen_btn.count():
        gen_btn.first.click()
    else:
        page.mouse.click(675, 860)

    t0 = time.time()
    page.wait_for_timeout(22000)
    while time.time() - t0 < 480:
        durs = re.findall(r"\b\d:\d\d\b", page.inner_text("body"))
        if len(durs) >= 2:
            break
        page.wait_for_timeout(4000)
    page.wait_for_timeout(2500)
    page.screenshot(path=outp + "_gen.png")
    print("gen done in", round(time.time() - t0), "s | durs:", re.findall(r"\b\d:\d\d\b", page.inner_text("body"))[-2:], flush=True)

    for k, x in ((1, 424), (2, 703)):
        # 동적으로 다운로드 버튼(하단 오디오 플레이어 우측 다운로드 아이콘) 찾기 + 좌표 폴백
        pass

    # 하단 플레이어 다운로드 버튼 SVG/button 자동 탐색
    dl_btns = page.evaluate("""() => {
        const btns = [...document.querySelectorAll('button')];
        return btns
          .map(b => { const r = b.getBoundingClientRect(); return {x: r.x + r.width/2, y: r.y + r.height/2, w: r.width, h: r.height, txt: b.innerText.trim()}; })
          .filter(r => r.y > 870 && r.y < 960 && r.w >= 24 && r.w <= 48 && r.txt === '');
    }""")
    print("bottom icon buttons:", dl_btns, flush=True)
    # 기존 검증된 다운로드 버튼 좌표: 테이크1=(592, 916), 테이크2=(983, 916)
    targets = [(1, 592, 916), (2, 983, 916)]

    for k, x, y in targets:
        try:
            with page.expect_download(timeout=60000) as d:
                page.mouse.click(x, y)
            d.value.save_as(f"{outp}{k}.mp3")
            print(f"saved {outp}{k}.mp3", flush=True)
        except Exception as e:
            print("FAIL_DL", k, (x, y), str(e)[:140], flush=True)

    ctx.close()
