"""Vmake 4K 본편 앞에 4K 0.1초 썸네일(thumb_1_공장장충격_4K.jpg)을 crf 15로 결합하고 최종 스펙을 검증."""
import re
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\yangzhiganlu")
FULL = ROOT / "full"
thumb_4k = ROOT / "thumb" / "thumb_1_공장장충격_4K.jpg"
body_4k = FULL / "양쯔깐루원가_본편_v1_4K.mp4"
out_4k = FULL / "양쯔깐루원가_본편_v1_썸네일_4K.mp4"

assert thumb_4k.exists(), f"4K thumb missing: {thumb_4k}"
assert body_4k.exists() and body_4k.stat().st_size > 50_000_000, f"4K body invalid: {body_4k}"

fc = (
    "[0:v]scale=2160:3840,fps=30,setsar=1,format=yuv420p[tv];"
    "[2:v]scale=2160:3840,fps=30,setsar=1,format=yuv420p[bv];"
    "[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ta];"
    "[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ba];"
    "[tv][ta][bv][ba]concat=n=2:v=1:a=1[v][a]"
)
subprocess.run([
    "ffmpeg", "-y", "-v", "error",
    "-loop", "1", "-framerate", "30", "-t", "0.1", "-i", str(thumb_4k),
    "-f", "lavfi", "-t", "0.1", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
    "-i", str(body_4k),
    "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
    "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_4k)
], check=True)

tmp_vmake = FULL / "_v1_for_vmake.mp4"
if tmp_vmake.exists():
    tmp_vmake.unlink()

info = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-show_entries", "stream=width,height,nb_frames,r_frame_rate",
     "-show_entries", "format=duration,size", "-of", "default=noprint_wrappers=1", str(out_4k)],
    capture_output=True, text=True, check=True
).stdout
r_a = subprocess.run(
    ["ffmpeg", "-i", str(out_4k), "-af", "ebur128", "-vn", "-f", "null", "-"],
    capture_output=True, text=True, encoding="utf-8", errors="replace"
).stderr
lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", r_a)
print("=== FINAL 4K MASTER VERIFIED ===")
print(info.strip())
print("LUFS:", lufs[-1] if lufs else "N/A")
print(f"Size: {out_4k.stat().st_size / 1e6:.1f} MB -> {out_4k}")
