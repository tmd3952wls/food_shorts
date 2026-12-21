"""3개 수정 프레임 시각 확인 + 1080p 0.1초 썸네일 본편 합체 + Vmake 업로드용 ~36MB 중간본 인코딩."""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\yangzhiganlu")
FULL = ROOT / "full"
CHK = ROOT / "_chk"
vid = FULL / "양쯔깐루원가_본편_v1.mp4"

# 1) 수정된 3프레임 시트
W, H = 270, 480
sh = Image.new("RGB", (W * 3, H), (20, 20, 20))
d = ImageDraw.Draw(sh)
for i, t in enumerate((26.45, 43.20, 62.54)):
    fp = CHK / f"fix_{i}.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(vid), "-frames:v", "1", str(fp)], check=True)
    im = Image.open(fp).convert("RGB").resize((W, H))
    sh.paste(im, (i * W, 0))
    d.rectangle([i * W, 0, i * W + 88, 28], fill=(0, 0, 0))
    d.text((i * W + 6, 5), f"{t:.2f}s", fill=(255, 225, 77))
sh.save(CHK / "fixed_3frames.jpg", quality=90)
print("Saved fixed_3frames.jpg")

# 2) 1080p 0.1초 썸네일 합체 (GitHub 100MB 제한 이내 crf 19)
thumb_1080 = ROOT / "thumb" / "thumb_1_공장장충격.jpg"
out_1080_th = FULL / "양쯔깐루원가_본편_v1_썸네일.mp4"
fc = (
    "[0:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[tv];"
    "[2:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[bv];"
    "[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ta];"
    "[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[ba];"
    "[tv][ta][bv][ba]concat=n=2:v=1:a=1[v][a]"
)
subprocess.run([
    "ffmpeg", "-y", "-v", "error",
    "-loop", "1", "-framerate", "30", "-t", "0.1", "-i", str(thumb_1080),
    "-f", "lavfi", "-t", "0.1", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
    "-i", str(vid),
    "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_1080_th)
], check=True)
print(f"Built 1080p+thumb: {out_1080_th} ({out_1080_th.stat().st_size / 1e6:.1f} MB)")

# 3) Vmake 업로드용 ~36MB 중간본 (CDP set_input_files 타임아웃 방지)
for_vmake = FULL / "_v1_for_vmake.mp4"
subprocess.run([
    "ffmpeg", "-y", "-v", "error", "-i", str(vid),
    "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(for_vmake)
], check=True)
print(f"Built Vmake input: {for_vmake} ({for_vmake.stat().st_size / 1e6:.1f} MB)")
