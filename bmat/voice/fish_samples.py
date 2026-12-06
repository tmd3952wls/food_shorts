"""fish.audio 목소리 샘플: 같은 문장을 여러 목소리로 생성해 테이크1 저장.
사용: fish_samples.py <문장txt> <출력폴더>"""
import sys, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright
PROF = Path(__file__).resolve().parent / ".fish_profile"
text = Path(sys.argv[1]).read_text(encoding="utf-8").strip()
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
VOICES = ["보이스1", "다큐멘터리", "2,30대 남성", "중저음 목소리 의사", "강렬한 저음 남성", "중후한 자연 다큐"]
URL = "https://fish.audio/ko/app/text-to-speech/"
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
        locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"], args=["--disable-blink-features=AutomationControlled"])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    for i, v in enumerate(VOICES, 1):
        page.goto(URL, wait_until="domcontentloaded"); page.wait_for_timeout(6000)
        page.keyboard.press("Escape"); page.wait_for_timeout(800)
        page.mouse.click(600, 132); page.wait_for_timeout(400)
        page.keyboard.press("Control+A"); page.keyboard.press("Delete"); page.wait_for_timeout(600)
        page.keyboard.insert_text(text); page.wait_for_timeout(1500)
        page.mouse.click(305, 76); page.wait_for_timeout(1500)
        # 드롭다운(왼쪽 위 팝업) 안에서 이름으로 고르기
        cands = page.get_by_text(re.compile("^" + re.escape(v)))
        hit = None
        for k in range(cands.count()):
            b = cands.nth(k).bounding_box()
            if b and b["x"] < 460 and 95 < b["y"] < 330:
                hit = cands.nth(k); break
        if not hit:
            print("NO_ITEM", v); page.screenshot(path=str(out / f"err_{i}.png")); continue
        hit.click(); page.wait_for_timeout(1500)
        label = page.inner_text("body")
        head = label.split(text[:10])[0][-60:]
        if v not in head:
            print("LABEL_MISMATCH", v, repr(head)); page.screenshot(path=str(out / f"err_{i}.png")); continue
        page.mouse.click(944, 957)
        t0 = time.time(); page.wait_for_timeout(20000)
        while time.time() - t0 < 300:
            if len(re.findall(r"\b\d:\d\d\b", page.inner_text("body"))) >= 2:
                break
            page.wait_for_timeout(5000)
        page.wait_for_timeout(3000)
        page.screenshot(path=str(out / f"gen_{i}.png"))
        try:
            with page.expect_download(timeout=60000) as d:
                page.mouse.click(592, 916)
            f = out / f"{i}_{v.replace(',', '').replace(' ', '_')}.mp3"
            d.value.save_as(str(f)); print("saved", f.name, round(time.time() - t0), "s", flush=True)
        except Exception as e:
            print("FAIL_DL", v, str(e)[:150])
    ctx.close()
