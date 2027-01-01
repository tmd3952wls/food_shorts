"""Fish Audio 한국어 인기 남성 보이스 7종 3줄 테스트 대본 일괄 샘플 생성 & 음향(피치·발음) 검증기."""
import json
import re
import subprocess
import time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

PROF = Path(r"C:\Users\tmd39\Desktop\factory_shorts\bmat\voice\.fish_profile")
OUT_DIR = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge\voice_samples")
OUT_DIR.mkdir(parents=True, exist_ok=True)

TEST_TEXT = (
    "만약 차 한 대 겨우 지나가는 외나무다리 한가운데서 반대편 차랑 딱 마주친다면?\n"
    "여기서 먼저 엑셀을 밟았다가 옆 차를 스치기라도 하면, 움직인 놈이 독박 쓰고 사고비를 다 물어내야 하거든요.\n"
    "먼저 움직이면 호구 되는 건데 누가 밟냐 시발."
)

# (파일번호_슬러그, 검색어, 카드 매칭 필수 키워드, 설명)
CANDIDATES = [
    ("01_유툽_창훈", "유툽", ["유툽", "창훈"], "깔끔·트렌디한 젊은 쇼츠 스토리텔링 남성 (12.2K 사용)"),
    ("02_애덤tts", "애덤 tts", ["애덤 tts", "s w"], "쇼츠 정석 '애덤' 계열 묵직하고 또렷한 남성 (16.9K 사용)"),
    ("03_정보전달남성_세진", "정보 전달 남성", ["정보 전달 남성", "세진"], "뉴스·다큐처럼 진지한 브리핑 톤 — 욕설 반전 타격감 강함 (10.3K 사용)"),
    ("04_중저음차분_썸웨어코드", "중저음 목소리 의사", ["중저음 목소리 의사", "썸웨어코드"], "차분하고 신뢰감 있는 중저음 바리톤 (5.9K 사용)"),
    ("05_도현_Fish공식", "도현 Dohyeon", ["도현", "Fish Official"], "Fish 공식 스튜디오 20대 후반 표준어 남성 (11.7K 사용)"),
    ("06_다큐멘터리_Selcuk", "다큐멘터리", ["다큐멘터리", "Selcuk"], "건조하고 담백한 정통 다큐멘터리 남성 (12.4K 사용)"),
    ("07_2030정보유튜버_김도담", "2,30대 남성 (정보성 유튜버)", ["2,30대 남성", "김도담"], "텐션 있고 빠른 정보 유튜버 톤 — 치킨 1편 사용 보이스 (7.8K 사용)"),
]


def measure_pitch_and_dur(mp3_path: Path):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(mp3_path),
        "-f", "f32le", "-ac", "1", "-ar", "16000", "pipe:1"
    ])
    x = np.frombuffer(raw, dtype=np.float32)
    sr = 16000
    dur = len(x) / sr
    # Autocorrelation F0 estimation on voiced 40ms frames
    win = int(0.04 * sr)
    hop = int(0.02 * sr)
    f0s = []
    min_lag = int(sr / 260)  # 260 Hz max
    max_lag = int(sr / 75)   # 75 Hz min
    for i in range(0, len(x) - win, hop):
        seg = x[i:i + win]
        if float(np.sqrt(np.mean(seg ** 2))) < 0.03:
            continue
        seg = seg - np.mean(seg)
        corr = np.correlate(seg, seg, mode="full")[win - 1:]
        if corr[0] <= 1e-6:
            continue
        sub = corr[min_lag:max_lag]
        lag = int(np.argmax(sub)) + min_lag
        if corr[lag] / corr[0] > 0.32:
            f0s.append(sr / lag)
    med_hz = round(float(np.median(f0s)), 1) if f0s else 0.0
    return round(dur, 2), med_hz


def master_sample(raw_mp3: Path, out_mp3: Path, tempo: float = 1.06):
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3),
        "-af", f"atempo={tempo},loudnorm=I=-15.5:TP=-1.5:LRA=7.0",
        "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", str(out_mp3)
    ])


def main():
    results = []
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROF), channel="chrome", headless=True, viewport={"width": 1400, "height": 1000},
            locale="ko-KR", accept_downloads=True, ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"]
        )
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()

        for slug, query, req_words, desc in CANDIDATES:
            print(f"\n=== Generating [{slug}] ({query}) ===", flush=True)
            pg.goto("https://fish.audio/ko/app/text-to-speech/", wait_until="domcontentloaded")
            pg.wait_for_timeout(5500)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(400)

            # 에디터 포커스
            ed = pg.locator('[contenteditable="true"]').first
            ed.click(force=True)
            pg.wait_for_timeout(400)

            # 상단 화자 칩 클릭
            chip = pg.evaluate("""() => {
                const els = [...document.querySelectorAll('button, [role="button"]')];
                for (const e of els) {
                    const r = e.getBoundingClientRect();
                    if (r.x > 150 && r.x < 480 && r.y > 50 && r.y < 115 && e.innerText.trim().length > 0) {
                        return {x: r.x + r.width/2, y: r.y + r.height/2, t: e.innerText.trim()};
                    }
                }
                return {x: 250, y: 77, t: 'fallback'};
            }""")
            pg.mouse.click(chip["x"], chip["y"])
            pg.wait_for_timeout(1200)

            more = pg.get_by_text("음성 더 보기")
            if more.count():
                more.first.click()
                pg.wait_for_timeout(2600)

            # 탐색하기 탭 전환 -> 보이스 검색창 입력
            exp = pg.get_by_text("탐색하기", exact=True)
            if exp.count():
                exp.first.click()
                pg.wait_for_timeout(1800)

            s_in = pg.locator('input[placeholder*="검색"]').first
            s_in.click()
            pg.keyboard.press("Control+A")
            pg.keyboard.press("Delete")
            s_in.fill(query)
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(2800)

            # 검색 결과 카드 중 req_words 모두 포함한 카드 좌표 찾기
            card_box = pg.evaluate("""(reqWords) => {
                const all = [...document.querySelectorAll('div, li, article')];
                let best = null;
                for (const el of all) {
                    const r = el.getBoundingClientRect();
                    if (r.width < 220 || r.width > 520 || r.height < 80 || r.height > 240) continue;
                    if (r.y < 220 || r.y > 880) continue;
                    const txt = (el.innerText || '').trim();
                    if (reqWords.every(w => txt.includes(w))) {
                        if (!best || (r.width * r.height < best.area)) {
                            best = {x: r.x + r.width/2, y: r.y + r.height/2, rx: r.x, ry: r.y, rw: r.width, rh: r.height, area: r.width*r.height, txt: txt.slice(0, 120)};
                        }
                    }
                }
                return best;
            }""", req_words)

            if not card_box:
                pg.screenshot(path=str(OUT_DIR / f"err_{slug}_search.png"))
                print(f"WARN: Card not found in 탐색하기 for {slug}, trying 최근 사용한 tab...", flush=True)
                rec = pg.get_by_text("최근 사용한", exact=True)
                if rec.count():
                    rec.first.click()
                    pg.wait_for_timeout(2000)
                    card_box = pg.evaluate("""(reqWords) => {
                        const all = [...document.querySelectorAll('div, li, article')];
                        let best = null;
                        for (const el of all) {
                            const r = el.getBoundingClientRect();
                            if (r.width < 220 || r.width > 520 || r.height < 80 || r.height > 240) continue;
                            const txt = (el.innerText || '').trim();
                            if (reqWords.every(w => txt.includes(w))) {
                                if (!best || (r.width * r.height < best.area)) {
                                    best = {x: r.x + r.width/2, y: r.y + r.height/2, rx: r.x, ry: r.y, rw: r.width, rh: r.height, area: r.width*r.height, txt: txt.slice(0, 120)};
                                }
                            }
                        }
                        return best;
                    }""", req_words)

            assert card_box, f"Failed to find card for {slug} ({req_words})"
            print("Matched card:", card_box["txt"].replace("\n", " | "), flush=True)
            pg.mouse.move(card_box["x"], card_box["y"])
            pg.wait_for_timeout(900)

            # 호버 시 카드 내부에 나타나는 '사용하기' 버튼 클릭
            clicked_use = False
            use_btns = pg.get_by_text("사용하기")
            for k in range(use_btns.count()):
                ub = use_btns.nth(k).bounding_box()
                if ub and (card_box["rx"] - 30 <= ub["x"] <= card_box["rx"] + card_box["rw"] + 40) and (card_box["ry"] - 20 <= ub["y"] <= card_box["ry"] + card_box["rh"] + 30):
                    use_btns.nth(k).click()
                    clicked_use = True
                    break
            if not clicked_use:
                pg.mouse.click(card_box["x"], card_box["y"])
            pg.wait_for_timeout(1500)

            # 실제 선택된 화자 칩 텍스트 검증!
            chip_after = pg.evaluate("""() => {
                const els = [...document.querySelectorAll('button, [role="button"]')];
                for (const e of els) {
                    const r = e.getBoundingClientRect();
                    if (r.x > 150 && r.x < 480 && r.y > 50 && r.y < 115 && e.innerText.trim().length > 0) {
                        return e.innerText.trim();
                    }
                }
                return '';
            }""")
            print("Selected chip verified:", chip_after, flush=True)
            assert req_words[0][:3] in chip_after, f"Chip mismatch! Expected {req_words[0]}, got {chip_after}"

            # 3줄 대본 입력
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            ed = pg.locator('[contenteditable="true"]').first
            ed.click(force=True)
            pg.keyboard.press("Control+A")
            pg.keyboard.press("Delete")
            pg.wait_for_timeout(300)
            pg.keyboard.insert_text(TEST_TEXT)
            pg.wait_for_timeout(1200)

            # 생성 전 기존 시간 문자열 개수 기록
            before_durs = len(re.findall(r"\b\d:\d\d\b", pg.inner_text("body")))
            gen_btn = pg.get_by_text("음성 생성")
            gen_btn.first.click()

            t0 = time.time()
            pg.wait_for_timeout(7000)
            while time.time() - t0 < 120:
                durs = re.findall(r"\b\d:\d\d\b", pg.inner_text("body"))
                if len(durs) >= before_durs + 2 or len(durs) >= 2:
                    break
                pg.wait_for_timeout(2000)
            pg.wait_for_timeout(2000)
            pg.screenshot(path=str(OUT_DIR / f"{slug}_done.png"))

            raw_mp3 = OUT_DIR / f"_{slug}_raw.mp3"
            final_mp3 = OUT_DIR / f"{slug}.mp3"
            with pg.expect_download(timeout=45000) as dl:
                pg.mouse.click(592, 916)
            dl.value.save_as(str(raw_mp3))

            master_sample(raw_mp3, final_mp3, tempo=1.06)
            raw_mp3.unlink(missing_ok=True)
            dur_s, med_hz = measure_pitch_and_dur(final_mp3)
            print(f"Saved {final_mp3.name} | dur={dur_s}s | median_F0={med_hz}Hz", flush=True)
            results.append({
                "slug": slug,
                "voice_name": chip_after,
                "desc": desc,
                "file": str(final_mp3),
                "duration_s": dur_s,
                "median_pitch_hz": med_hz,
            })

        ctx.close()

    (OUT_DIR / "samples_meta.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    # 원클릭 웹 비교 청취 플레이어 HTML 생성 (로컬 크롬에서 열면 7종 즉시 A/B 비교 가능)
    cards_html = ""
    for idx, r in enumerate(results, 1):
        fname = Path(r["file"]).name
        cards_html += f"""
        <div class="card">
          <div class="head">
            <span class="badge">후보 {idx}</span>
            <span class="vname">{r['voice_name']}</span>
            <span class="meta">피치 {r['median_pitch_hz']}Hz · {r['duration_s']}초</span>
          </div>
          <div class="desc">{r['desc']}</div>
          <audio controls preload="metadata" src="{fname}"></audio>
        </div>"""

    player_html = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<title>외나무다리 편 — Fish Audio 남성 보이스 7종 비교</title>
<style>
body{{margin:0;padding:32px;background:#0d1117;color:#e6edf3;font-family:'Malgun Gothic',sans-serif}}
.wrap{{max-width:780px;margin:0 auto}}
h1{{font-size:24px;margin:0 0 8px;color:#ffd43b}}
.script{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:16px;margin:16px 0 24px;line-height:1.65;color:#c9d1d9;font-size:15px}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:18px;margin-bottom:14px}}
.head{{display:flex;align-items:center;gap:10px;margin-bottom:6px}}
.badge{{background:#ffd43b;color:#0d1117;font-weight:800;padding:3px 10px;border-radius:999px;font-size:13px}}
.vname{{font-size:18px;font-weight:700;color:#fff}}
.meta{{margin-left:auto;font-size:13px;color:#8b949e}}
.desc{{font-size:14px;color:#a5d6ff;margin-bottom:12px}}
audio{{width:100%;height:40px}}
</style></head><body><div class="wrap">
<h1>Fish Audio 한국어 남성 보이스 7종 비교 (1.06배속 / -15.5 LUFS 동일 기준)</h1>
<div class="script"><b>테스트 대본 (3줄):</b><br>
1. 만약 차 한 대 겨우 지나가는 외나무다리 한가운데서 반대편 차랑 딱 마주친다면?<br>
2. 여기서 먼저 엑셀을 밟았다가 옆 차를 스치기라도 하면, 움직인 놈이 독박 쓰고 사고비를 다 물어내야 하거든요.<br>
3. 먼저 움직이면 호구 되는 건데 누가 밟냐 시발.</div>
{cards_html}
</div>
<script>
// 한 보이스 재생 시 다른 오디오 자동 일시정지 (편리한 A/B 비교)
const audios = document.querySelectorAll('audio');
audios.forEach(a => a.addEventListener('play', () => {{
  audios.forEach(other => {{ if (other !== a) other.pause(); }});
}}));
</script></body></html>"""
    (OUT_DIR / "보이스_비교_플레이어.html").write_text(player_html, encoding="utf-8")
    print("\nALL 7 MALE VOICE SAMPLES GENERATED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
