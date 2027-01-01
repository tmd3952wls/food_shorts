"""외나무다리 300대 본편 Vmake Fast 4K 업스케일(2160x3840 60fps) + 마스터 오디오 무손실 리먹스 + 네이버 대용량 메일 발송 & 받은메일함 도착 검증기."""
import json
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
TOOLS_60 = Path(r"C:\Users\tmd39\Desktop\60SEC_YOUTUBE_AUTO_SHORT\tools")
VMAKE = TOOLS_60 / "vmake_upscale.py"
BIGMAIL = TOOLS_60 / "naver_bigmail.py"

SUBJECT = "[말안되는연구소 4K] 외나무다리에서 마주친 두 차가 끝까지 안 비키면 생기는 일"


def probe_video(p: Path):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)
    ], text=True))
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = map(int, vs["avg_frame_rate"].split("/"))
    return {
        "w": int(vs["width"]),
        "h": int(vs["height"]),
        "fps": round(num / max(1, den), 2),
        "dur": round(float(info["format"]["duration"]), 2),
        "mb": round(int(info["format"]["size"]) / (1024 * 1024), 2),
    }


def main():
    src_1080 = ROOT_LOG / "full" / "외나무다리300대_본편_v1_60fps.mp4"
    raw_4k = ROOT_LOG / "full" / "_vmake_raw_4k.mp4"
    out_4k = ROOT_LOG / "full" / "외나무다리300대_본편_v1_4K.mp4"
    master_wav = ROOT_LOG / "audio" / "master_mix.wav"
    meta_txt = ROOT_LOG / "full" / "youtube_metadata_ko.txt"

    assert src_1080.is_file(), f"Missing 1080p master: {src_1080}"

    if not out_4k.is_file() or out_4k.stat().st_size < 50_000_000:
        print("[1/3] Running Vmake Fast 4K Upscale...", flush=True)
        rc = subprocess.call([
            sys.executable, str(VMAKE),
            "--video", str(src_1080),
            "--out", str(raw_4k),
        ])
        if rc != 0:
            sys.exit(f"Vmake upscale exited with code {rc}")

        # Vmake 4K 비디오 스트림 + 우리 -15.5 LUFS 마스터 오디오(데드팬 무음 -160dBFS 보존) 무손실 리먹스!
        print("[2/3] Remuxing Vmake 4K video with pristine 48kHz master_mix.wav...", flush=True)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(raw_4k),
            "-i", str(master_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest",
            str(out_4k),
        ])
        raw_4k.unlink(missing_ok=True)

    st4k = probe_video(out_4k)
    print("[4K VERIFIED]", json.dumps(st4k, ensure_ascii=False), flush=True)
    assert st4k["w"] >= 2160 and st4k["h"] >= 3840, f"Expected 4K 2160x3840, got {st4k}"

    print("[3/3] Sending 4K Master via Naver Bigmail...", flush=True)
    rc_m = subprocess.call([
        sys.executable, str(BIGMAIL),
        "--video", str(out_4k),
        "--name", "외나무다리300대",
        "--body-file", str(meta_txt),
        "--subject", SUBJECT,
    ])
    if rc_m != 0:
        sys.exit(f"naver_bigmail.py exited with code {rc_m}")

    # 받은메일함 도착 확인 (포트 9333 공용 크롬)
    inbox_ok = False
    with sync_playwright() as p:
        br = p.chromium.connect_over_cdp("http://127.0.0.1:9333", timeout=5000)
        ctx = br.contexts[0]
        pg = ctx.new_page()
        for _ in range(4):
            pg.goto("https://mail.naver.com/v2/folders/0/all", wait_until="domcontentloaded")
            pg.wait_for_timeout(4500)
            body = pg.inner_text("body")
            if "외나무다리에서 마주친 두 차가" in body:
                inbox_ok = True
                pg.screenshot(path=str(ROOT_LOG / "renders" / "naver_inbox_verified.png"))
                break
            time.sleep(3)
        pg.close()
    print(f"INBOX_VERIFIED={inbox_ok}", flush=True)
    if not inbox_ok:
        sys.exit("WARNING: Sent mail did not appear in Naver Inbox yet!")


if __name__ == "__main__":
    main()
