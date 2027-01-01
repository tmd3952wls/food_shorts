"""Fish Audio '음성 더 보기' 모달에서 한국어 남성 보이스 후보(내 음성 + 추천/인기 한국어 남성) 전수 탐색."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
OUT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge\voice_samples")
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROF), channel="chrome", headless=True, viewport={"width": 1440, "height": 1050},
        locale="ko-KR", ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"]
    )
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
    pg.wait_for_timeout(6000)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)

    # 에디터 포커스 후 화자 칩 클릭
    for sel in ('[contenteditable="true"]', "textarea"):
        loc = pg.locator(sel)
        if loc.count():
            loc.first.click()
            pg.wait_for_timeout(400)
            break

    chip = pg.evaluate("""() => {
        const els = [...document.querySelectorAll('button, [role="button"]')];
        for (const e of els) {
            const r = e.getBoundingClientRect();
            if (r.x > 150 && r.x < 480 && r.y > 50 && r.y < 115 && e.innerText.trim().length > 0) {
                return {x: r.x + r.width/2, y: r.y + r.height/2, t: e.innerText.trim()};
            }
        }
        return {x: 240, y: 77, t: 'fallback'};
    }""")
    print("Chip:", chip)
    pg.mouse.click(chip["x"], chip["y"])
    pg.wait_for_timeout(1500)
    pg.screenshot(path=str(OUT / "01_dropdown.png"))

    more = pg.get_by_text("음성 더 보기")
    if more.count():
        more.first.click()
        pg.wait_for_timeout(3200)
    pg.screenshot(path=str(OUT / "02_modal_default.png"))

    print("=== MODAL FULL TEXT (DEFAULT TAB) ===")
    print(pg.inner_text("body")[-3500:])

    # 모달 내 탭/필터 요소 모두 스캔
    els = pg.evaluate("""() => {
        return [...document.querySelectorAll('button, [role="tab"], [role="option"], input, a')]
            .map(e => {
                const r = e.getBoundingClientRect();
                return {
                    tag: e.tagName,
                    t: (e.innerText || e.placeholder || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' '),
                    x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)
                };
            })
            .filter(o => o.w > 10 && o.h > 10 && o.t.length > 0 && o.t.length < 80);
    }""")
    print("=== UI CONTROLS ===")
    for e in els:
        print(e)

    # 만약 '남성' 필터가 있으면 클릭 후 스크롤하며 카드 수집
    male_btn = pg.get_by_text("남성", exact=True)
    if male_btn.count():
        for i in range(male_btn.count()):
            b = male_btn.nth(i).bounding_box()
            if b and b["y"] < 350:
                male_btn.nth(i).click()
                pg.wait_for_timeout(2500)
                print("Clicked top 남성 filter at", b)
                break
    pg.screenshot(path=str(OUT / "03_modal_male.png"))
    print("=== AFTER MALE FILTER ===")
    print(pg.inner_text("body")[-3500:])
    ctx.close()
