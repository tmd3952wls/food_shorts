"""무블렌더(No-Blender) Three.js WebGL + 2D 병맛 웹툰 하이브리드 고속 GPU 렌더러.

--mode check : 12개 전 구간 대표 16프레임을 3초 만에 뽑아 qa_noblen_check.jpg 시트로 저장
--mode full  : 20.80초(1,248프레임 @ 60.0fps, 720x1280 HD) 전체를 GPU Chromium -> FFmpeg 파이프로 초고속 렌더링 후 Fish Audio S3 Pro 마스터 오디오와 합성!
"""
import argparse
import base64
import functools
import http.server
import io
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
FACTORY_ROOT = HERE.parent.parent  # C:\Users\tmd39\Desktop\factory_shorts
DURATION_S = 20.80


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def find_chromium_exe():
    local_app = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    cands = sorted(local_app.glob("chromium-*/chrome-win64/chrome.exe"))
    return str(cands[-1]) if cands else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["check", "full"], default="check")
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--fps", type=int, default=60)
    args = ap.parse_args()

    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(QuietHandler, directory=str(FACTORY_ROOT)),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/gf_scanner/noblen_preview/index.html?w={args.width}"

    check_times = [
        0.35, 1.25, 2.35, 4.15,
        5.60, 6.35, 7.88, 8.85,
        10.75, 12.55, 14.05, 15.60,
        16.82, 17.55, 19.00, 19.76, 20.45,
    ]
    tot_frames = int(round(DURATION_S * args.fps))
    times = check_times if args.mode == "check" else [i / args.fps for i in range(tot_frames)]

    exe = find_chromium_exe()
    launch_kw = dict(
        headless=True,
        args=[
            "--enable-gpu",
            "--use-angle=d3d11",
            "--ignore-gpu-blocklist",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
        ],
    )
    if exe:
        launch_kw["executable_path"] = exe
    else:
        launch_kw["channel"] = "chrome"

    raw_mp4 = HERE / "_video_raw_60fps.mp4"
    final_mp4 = HERE / "여친스캔안경_무블렌더_WebGL병맛하이브리드_21초프리뷰_60fps.mp4"

    with sync_playwright() as p:
        br = p.chromium.launch(**launch_kw)
        pg = br.new_page()
        pg.on("pageerror", lambda ex: print("[PAGE ERROR]", ex, flush=True))
        pg.on("console", lambda m: print("[CONSOLE]", m.text[:300], flush=True) if m.type == "error" else None)
        pg.goto(url)
        pg.wait_for_function("typeof window.frame === 'function'", timeout=60000)

        t0 = time.time()
        if args.mode == "check":
            cols = 5
            tw, th = 270, 480
            rows = (len(times) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * tw, rows * th), (15, 16, 22))
            font = ImageFont.load_default()
            for idx, tm in enumerate(times):
                b64 = pg.evaluate("t => window.frame(t)", tm).split(",", 1)[1]
                im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                dr = ImageDraw.Draw(im)
                dr.rectangle([4, 4, 125, 26], fill=(0, 0, 0))
                dr.text((10, 9), f"t={tm:.2f}s", fill=(255, 230, 90), font=font)
                sheet.paste(im, ((idx % cols) * tw, (idx // cols) * th))
            out_sheet = HERE / "qa_noblen_check.jpg"
            sheet.save(out_sheet, quality=92)
            print(f"[CHECK SHEET OK] {out_sheet} in {time.time()-t0:.2f}s", flush=True)
        else:
            ff = subprocess.Popen([
                "ffmpeg", "-y", "-v", "error",
                "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(args.fps), "-i", "-",
                "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                str(raw_mp4),
            ], stdin=subprocess.PIPE)

            for i, tm in enumerate(times):
                b64 = pg.evaluate("t => window.frame(t)", tm).split(",", 1)[1]
                ff.stdin.write(base64.b64decode(b64))
                if (i + 1) % 180 == 0 or (i + 1) == tot_frames:
                    el = time.time() - t0
                    print(f"[WEBGL 60FPS] {i+1}/{tot_frames} ({(i+1)/el:.1f} fps) elapsed={el:.1f}s", flush=True)

            ff.stdin.close()
            if ff.wait() != 0:
                sys.exit("FFmpeg raw video encode failed")

            subprocess.check_call([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(raw_mp4),
                "-i", str(HERE / "audio_20p8s.wav"),
                "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                str(final_mp4),
            ])
            raw_mp4.unlink(missing_ok=True)

            pr = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(final_mp4)
            ]).decode("utf-8"))
            vs = next(s for s in pr["streams"] if s["codec_type"] == "video")
            print(f"[NOBLEN FULL MP4 OK] {final_mp4} | {int(pr['format']['size'])/1e6:.2f}MB | dur={float(pr['format']['duration']):.2f}s | {vs['width']}x{vs['height']} @ {vs['r_frame_rate']}fps", flush=True)

        br.close()


if __name__ == "__main__":
    main()
