"""3번 보이스(정보 전달 남성 · 세진) '존~나 좁아터진...' 오프닝 훅 1.1배속 발음·장음 검증 샘플 생성기."""
import re
import subprocess
import time
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
OUT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge\voice_samples")
TXT = (
    "존~나 좁아터진 외나무다리에서 반대편 차랑 딱 마주치면 어떻게 될까요?\n"
    "아슬아슬하게 비켜 가려다 사이드미러끼리 딱 1센티 남기고 멈춰 섰는데요.\n"
    "먼저 움직이면 호구 되는 건데 누가 밟냐 시발."
)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
        locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"],
        args=["--disable-blink-features=AutomationControlled"]
    )
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
    pg.wait_for_timeout(5500)
    pg.keyboard.press("Escape")
    ed = pg.locator('[contenteditable="true"]').first
    ed.click(force=True)
    pg.wait_for_timeout(400)

    chip = pg.evaluate("""() => {
        const els = [...document.querySelectorAll('button, [role="button"]')];
        for (const e of els) {
            const r = e.getBoundingClientRect();
            if (r.x > 150 && r.x < 480 && r.y > 50 && r.y < 115 && e.innerText.trim().length > 0) {
                return {x: r.x + r.width/2, y: r.y + r.height/2, t: e.innerText.trim()};
            }
        }
        return {x: 250, y: 77, t: ''};
    }""")
    print("Initial chip:", chip["t"], flush=True)
    if "정보 전달 남성" not in chip["t"]:
        pg.mouse.click(chip["x"], chip["y"])
        pg.wait_for_timeout(1200)
        more = pg.get_by_text("음성 더 보기")
        if more.count():
            more.first.click()
            pg.wait_for_timeout(2400)
        exp = pg.get_by_text("탐색하기", exact=True)
        if exp.count():
            exp.first.click()
            pg.wait_for_timeout(1600)
        s_in = pg.locator('input[placeholder*="검색"]').first
        s_in.click()
        s_in.fill("정보 전달 남성")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(2600)

        card_box = pg.evaluate("""() => {
            const all = [...document.querySelectorAll('div, li, article')];
            let best = null;
            for (const el of all) {
                const r = el.getBoundingClientRect();
                if (r.width < 220 || r.width > 520 || r.height < 80 || r.height > 240 || r.y < 220) continue;
                const txt = (el.innerText || '').trim();
                if (txt.includes('정보 전달 남성') && txt.includes('세진')) {
                    if (!best || r.width * r.height < best.area) {
                        best = {x: r.x + r.width/2, y: r.y + r.height/2, rx: r.x, ry: r.y, rw: r.width, rh: r.height, area: r.width*r.height};
                    }
                }
            }
            return best;
        }""")
        assert card_box, "Could not find 정보 전달 남성 · 세진"
        pg.mouse.move(card_box["x"], card_box["y"])
        pg.wait_for_timeout(800)
        use_btns = pg.get_by_text("사용하기")
        for k in range(use_btns.count()):
            ub = use_btns.nth(k).bounding_box()
            if ub and card_box["rx"] - 30 <= ub["x"] <= card_box["rx"] + card_box["rw"] + 40 and card_box["ry"] - 20 <= ub["y"] <= card_box["ry"] + card_box["rh"] + 30:
                use_btns.nth(k).click()
                break
        pg.wait_for_timeout(1500)

    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    ed.click(force=True)
    pg.keyboard.press("Control+A")
    pg.keyboard.press("Delete")
    pg.wait_for_timeout(300)
    pg.keyboard.insert_text(TXT)
    pg.wait_for_timeout(1000)

    pg.get_by_text("음성 생성").first.click()
    t0 = time.time()
    pg.wait_for_timeout(6000)
    while time.time() - t0 < 90:
        if len(re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))) >= 2:
            break
        pg.wait_for_timeout(2000)
    pg.wait_for_timeout(1800)

    raw_p = OUT / "_hook_raw.mp3"
    out_p = OUT / "03_오프닝_존나좁아터진_1.1배속.mp3"
    with pg.expect_download(timeout=45000) as dl:
        pg.mouse.click(592, 916)
    dl.value.save_as(str(raw_p))
    ctx.close()

subprocess.check_call([
    "ffmpeg", "-y", "-v", "error", "-i", str(raw_p),
    "-af", "silenceremove=start_periods=1:start_threshold=-42dB:stop_periods=-1:stop_duration=0.12:stop_threshold=-42dB,atempo=1.166,loudnorm=I=-15.5:TP=-1.5:LRA=7.0",
    "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", str(out_p)
])
raw_p.unlink(missing_ok=True)

raw16 = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(out_p), "-f", "f32le", "-ac", "1", "-ar", "16000", "pipe:1"])
a16 = np.frombuffer(raw16, dtype=np.float32)
model = WhisperModel("small", device="cpu", compute_type="int8")
segs, _ = model.transcribe(a16, language="ko", vad_filter=False, beam_size=3)
print(f"Saved {out_p.name} ({len(a16)/16000:.2f}s):", " ".join(s.text.strip() for s in segs))
