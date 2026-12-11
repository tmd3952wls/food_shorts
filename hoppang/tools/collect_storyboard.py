"""호빵 v2 컷 이미지를 hoppang/storyboard_v1/scene-NN.jpeg 로 모음 (+cuts.tsv, 스토리보드 시트).
출처: flow-mcp-out/HP_all/pNN.jpeg (pNN = prompts.json 순번; p01=훅A, p02=훅B(미사용), pN(N>=3)=대본 N-1줄)."""
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
A = Path("C:/Users/tmd39/flow-mcp-out/HP_all")
OUT = ROOT / "storyboard_v1"
lines = (ROOT / "lines.txt").read_text(encoding="utf-8").splitlines()
CUTS = [(1, 1, 1, "p01")] + [(n, n, n, f"p{n+1:02d}") for n in range(2, 21)] + [(21, 21, 22, "p22")]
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
S.save(OUT / "호빵_스토리보드.jpg", quality=85)
print(len(rows), "cuts")
