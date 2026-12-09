"""점심 메뉴 v3 컷 이미지를 최종 컷 순서로 lunch/storyboard_v1/scene-NN.jpeg 에 모은다 (+cuts.tsv, 스토리보드 시트).
Flow 출력: LUNCH_storyboard(첫 묶음) / LUNCH_sb2(새 프로젝트 재생성, 타일 메뉴 오류 우회)."""
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
F = Path("C:/Users/tmd39/flow-mcp-out")
A, B = F / "LUNCH_storyboard", F / "LUNCH_sb2"
OUT = ROOT / "storyboard_v1"
lines = (ROOT / "full/audio/lines.txt").read_text(encoding="utf-8").splitlines()
# (컷, 대본 줄 a-b, 원본)
CUTS = [(1, 1, 1, B / "scene-01.jpeg"),   # 훅 A 선풍기 손 (B안 = LUNCH_sb2/scene-02 예비)
        (2, 2, 2, A / "scene-03.jpeg"), (3, 3, 3, A / "scene-04.jpeg"), (4, 4, 4, B / "scene-03.jpeg"),
        (5, 5, 5, A / "scene-06.jpeg"), (6, 6, 6, A / "scene-07.jpeg"), (7, 7, 7, A / "scene-08.jpeg"),
        (8, 8, 8, A / "scene-09.jpeg"), (9, 9, 9, A / "scene-10.jpeg"), (10, 10, 10, A / "scene-23.jpeg"),
        (11, 11, 11, B / "scene-04.jpeg"), (12, 12, 12, A / "scene-13.jpeg"), (13, 13, 13, A / "scene-14.jpeg"),
        (14, 14, 14, B / "scene-10.jpeg"), (15, 15, 15, B / "scene-06.jpeg"), (16, 16, 16, B / "scene-09.jpeg"),
        (17, 17, 17, A / "scene-18.jpeg"), (18, 18, 18, B / "scene-08.jpeg"), (19, 19, 19, B / "scene-07.jpeg"),
        (20, 20, 20, A / "scene-21.jpeg"), (21, 21, 22, A / "scene-22.jpeg")]

OUT.mkdir(exist_ok=True)
rows, thumbs = [], []
for n, a, b, src in CUTS:
    dst = OUT / f"scene-{n:02d}.jpeg"
    shutil.copy2(src, dst)
    rows.append(f"scene-{n:02d}\t{a}-{b}\t{' '.join(lines[a - 1:b])}\t{src}")
    thumbs.append((n, dst))
(OUT / "cuts.tsv").write_text("\n".join(rows), encoding="utf-8")
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
w, h, cols = 270, 480, 7
rws = -(-len(thumbs) // cols)
S = Image.new("RGB", (w * cols, (h + 34) * rws), "white"); d = ImageDraw.Draw(S)
for i, (n, p) in enumerate(thumbs):
    x, y = (i % cols) * w, (i // cols) * (h + 34)
    S.paste(Image.open(p).convert("RGB").resize((w, h)), (x, y + 34))
    d.text((x + 6, y + 4), f"{n}. {lines[CUTS[i][1] - 1][:12]}", fill="black", font=font)
S.save(OUT / "점심메뉴_스토리보드.jpg", quality=85)
print(len(rows), "cuts ->", OUT)
