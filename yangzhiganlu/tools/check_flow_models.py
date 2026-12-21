from playwright.sync_api import sync_playwright

PID = "fed35d56-41d2-4656-aa61-56c8572e8819"
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9333", timeout=15000)
    pg = [x for x in b.contexts[0].pages if PID in x.url][0]
    pg.bring_to_front()
    pg.goto(f"https://flow.google.com/project/{PID}?hl=en", wait_until="domcontentloaded")
    pg.wait_for_timeout(8000)
    ed = pg.locator(".ProseMirror").last
    ed.click()
    pg.keyboard.press("Control+A")
    pg.keyboard.press("Delete")
    pg.keyboard.type("/animate", delay=30)
    pg.wait_for_timeout(900)
    pg.get_by_text("/animate", exact=True).last.click()
    pg.wait_for_timeout(900)
    pg.get_by_role("button", name="Settings trigger").click()
    pg.wait_for_timeout(900)
    pane = pg.evaluate("() => [...document.querySelectorAll('.cdk-overlay-pane')].map(e => e.innerText).join(' ## ')")
    print("SETTINGS PANE:\n", pane)
    pg.locator('.cdk-overlay-pane button:has-text("Omni"), .cdk-overlay-pane button:has-text("Veo")').first.click()
    pg.wait_for_timeout(1000)
    models = pg.evaluate("() => [...document.querySelectorAll('[role=menuitemradio],[role=menuitem],[role=option]')].map(e => e.innerText.trim())")
    print("VIDEO MODELS:\n", "\n---\n".join(models))
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
