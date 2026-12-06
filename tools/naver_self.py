"""네이버 내게쓰기: 영상 첨부 + 본문(메타 txt) → 저장. 비밀번호 입력 없음(로그인 필요 시 사용자가 창에서 직접).
사용: naver_self.py <프로필 | cdp:http://127.0.0.1:9333> <영상> <메타txt> <제목> [send]
  cdp: = 항상 켜져 있는 전용 크롬(.vmake_chrome, 포트 9333, 네이버 로그인 유지)에 새 탭만 열어 쓰고 그 탭만 닫는다.
"""
import sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

prof, video, meta, subject = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
SEND = len(sys.argv) > 5 and sys.argv[5] == "send"
shots = Path(__file__).resolve().parent / "mailshots"
shots.mkdir(exist_ok=True)
body = meta.read_text(encoding="utf-8").strip() + "\n"

with sync_playwright() as p:
    CDP = prof.startswith("cdp:")
    if CDP:
        br = p.chromium.connect_over_cdp(prof[4:])
        ctx = br.contexts[0]
        pg = ctx.new_page()
        pg.set_viewport_size({"width": 1400, "height": 1000})
    else:
        ctx = p.chromium.launch_persistent_context(prof, channel="chrome", headless=False,
                                                   viewport={"width": 1400, "height": 1000})
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://mail.naver.com/v2/new", wait_until="domcontentloaded")
    pg.bring_to_front()
    pg.wait_for_timeout(6000)
    if "nid.naver.com" in pg.url:
        print("LOGIN_NEEDED: 창에서 로그인해 주세요", flush=True)
        t0 = time.time()
        while "nid.naver.com" in pg.url and time.time() - t0 < 1200:
            pg.wait_for_timeout(3000)
        if "nid.naver.com" in pg.url:
            print("LOGIN TIMEOUT"); (pg.close() if CDP else ctx.close()); sys.exit(2)
        print("LOGGED_IN", flush=True)
        pg.goto("https://mail.naver.com/v2/new", wait_until="domcontentloaded"); pg.wait_for_timeout(6000)
    try:
        pg.get_by_text("내게쓰기", exact=True).first.click(timeout=5000)
        pg.wait_for_timeout(2500)
    except Exception as e:
        print("no 내게쓰기 toggle:", str(e)[:120])
    pg.locator("#subject_title").fill(subject)
    ed = None
    for fr in pg.frames:
        loc = fr.locator("div.workseditor-content[contenteditable=true]")
        if loc.count():
            ed = loc.first; break
    ed.click()
    pg.keyboard.insert_text(body)
    pg.wait_for_timeout(500)
    cdp = ctx.new_cdp_session(pg)
    root = cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
    node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": "#ATTACH_LOCAL_FILE_ELEMENT_ID"})["nodeId"]
    cdp.send("DOM.setFileInputFiles", {"nodeId": node, "files": [str(video.resolve())]})
    print("attach start", round(video.stat().st_size / 1e6), "MB", flush=True)
    pg.wait_for_timeout(3000)
    for _ in range(3):
        try:
            pg.get_by_role("button", name="확인").filter(visible=True).first.click(timeout=2000)
            pg.wait_for_timeout(1500)
        except Exception:
            break
    size_txt = f"{video.stat().st_size / 1048576:.2f}MB"
    t0 = time.time()
    while time.time() - t0 < 900:
        pg.wait_for_timeout(5000)
        txt = pg.inner_text("body")
        area = txt.split("파일첨부", 1)[-1]
        busy = "%" in area.split("굴림", 1)[0] or "업로드 중" in area
        if size_txt in area and not busy:
            break
    pg.wait_for_timeout(2000)
    pg.screenshot(path=str(shots / "ready.png"))
    print("ready", round(time.time() - t0), "s", flush=True)
    if not SEND:
        print("DRY"); (pg.close() if CDP else ctx.close()); sys.exit(0)
    pg.get_by_role("button", name="저장", exact=True).first.click()
    t0 = time.time()
    while time.time() - t0 < 900:
        pg.wait_for_timeout(3000)
        b = pg.inner_text("body")
        if "저장되었습니다" in b or "보냈습니다" in b or "/new" not in pg.url:
            pg.screenshot(path=str(shots / "sent.png")); print("SENT", pg.url); break
    else:
        pg.screenshot(path=str(shots / "sent_unknown.png")); print("CHECK")
    (pg.close() if CDP else ctx.close())
