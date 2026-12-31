"""fish.audio 에 저장된 남성 목소리 목록 확인 스크립트."""
from pathlib import Path
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
        locale="ko-KR", ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"]
    )
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
    pg.wait_for_timeout(6000)
    nd = pg.get_by_text("새 초안")
    if nd.count():
        nd.first.click()
        pg.wait_for_timeout(1500)
    # 화자 칩 클릭 후 '음성 더 보기' 열기
    pg.mouse.click(215, 116)
    pg.wait_for_timeout(1500)
    print("=== DROPDOWN TEXT ===")
    print(pg.inner_text("body")[:1500])
    more = pg.get_by_text("음성 더 보기")
    if more.count():
        more.first.click()
        pg.wait_for_timeout(2500)
        pg.screenshot(path=r"C:\Users\tmd39\Desktop\factory_shorts\blender_sample\fish_voices.png")
        print("=== MODAL TEXT ===")
        print(pg.inner_text("body")[-2500:])
    ctx.close()
