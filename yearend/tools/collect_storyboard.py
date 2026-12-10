"""송년회 v2 컷 이미지를 컷 순서로 yearend/storyboard_v1/scene-NN.jpeg 에 모음 (+cuts.tsv, 스토리보드 시트).
출처: flow-mcp-out/YE_all (2K 3060x5440). a* = Nano Banana 2.1, n* = Nano Banana 3."""
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
A = Path("C:/Users/tmd39/flow-mcp-out/YE_all")
OUT = ROOT / "storyboard_v1"
lines = (ROOT / "lines.txt").read_text(encoding="utf-8").splitlines()
CUTS = [(1, 1, 1, "a01_New_hires_bursting"), (2, 2, 2, "a03_Terrified"), (3, 3, 3, "a04_pointing"), (4, 4, 4, "a05_fist"),
        (5, 5, 5, "n_interview"), (6, 6, 6, "a_shake_office"), (7, 7, 7, "a_shake"), (8, 8, 8, "n_building"),
        (9, 9, 9, "a10_hug"), (10, 10, 10, "a11_floors"), (11, 11, 11, "a12_gym"), (12, 12, 12, "a13_confused"),
        (13, 13, 13, "a14_waitline"), (14, 14, 14, "n01_junior_end"), (15, 15, 15, "x_performing"), (16, 16, 16, "n03_sleeping"),
        (17, 17, 17, "n04_clapping"), (18, 18, 18, "n05_mic_stage"), (19, 19, 19, "n06_mic_clock"), (20, 20, 20, "n07_MC"),
        (21, 21, 22, "n08_Stunned")]
OUT.mkdir(exist_ok=True)
rows, th = [], []
for n, a, b, src in CUTS:
    s = A / f"{src}.jpeg"; d = OUT / f"scene-{n:02d}.jpeg"
    shutil.copy2(s, d); rows.append(f"scene-{n:02d}\t{a}-{b}\t{' '.join(lines[a-1:b])}\t{s}"); th.append((n, d))
(OUT / "cuts.tsv").write_text("\n".join(rows), encoding="utf-8")
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
w, h, cols = 270, 480, 7
rws = -(-len(th) // cols)
S = Image.new("RGB", (w * cols, (h + 34) * rws), "white"); dr = ImageDraw.Draw(S)
for i, (n, p) in enumerate(th):
    x, y = (i % cols) * w, (i // cols) * (h + 34)
    S.paste(Image.open(p).convert("RGB").resize((w, h)), (x, y + 34))
    dr.text((x + 6, y + 5), f"{n}. {lines[CUTS[i][1]-1][:13]}", fill="black", font=font)
S.save(OUT / "송년회_스토리보드.jpg", quality=85)
print(len(rows), "cuts")
