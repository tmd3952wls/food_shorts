"""클립마다 프레임 3장씩 뽑아 검토 시트를 만든다. 사용: python clip_sheet.py <out.jpg> <clip.mp4> ..."""
import sys, subprocess, tempfile, os
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
tmp = os.path.join(tempfile.gettempdir(), "_clipsheet.png")
rows = []
for f in files:
    d = float(subprocess.check_output(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode().strip())
    fr = []
    for k in range(3):
        subprocess.run(['ffmpeg', '-v', '0', '-y', '-ss', str(d * (0.08 + 0.42 * k)), '-i', f, '-frames:v', '1', '-vf', 'scale=180:-2', tmp])
        fr.append(Image.open(tmp).convert('RGB'))
    rows.append((os.path.basename(f), fr, d))
h = rows[0][1][0].height; w = 185 * 3; cols = 4; R = (len(rows) + cols - 1) // cols
s = Image.new('RGB', (cols * (w + 20), R * (h + 30)), 'white'); dr = ImageDraw.Draw(s)
for k, (n, fr, d) in enumerate(rows):
    x = (k % cols) * (w + 20); y = (k // cols) * (h + 30)
    dr.text((x + 4, y + 6), f'{n} {d:.1f}s', fill='black')
    for j, im in enumerate(fr):
        s.paste(im, (x + j * 185, y + 24))
s.save(out, quality=85)
print("saved", out, len(rows))
