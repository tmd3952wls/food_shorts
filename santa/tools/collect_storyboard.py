"""Flow 컷 이미지를 최종 컷 순서로 santa/storyboard_v1/scene-NN.jpeg 에 모은다 (+cuts.tsv)."""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLOW = Path("C:/Users/tmd39/flow-mcp-out")
OUT = ROOT / "storyboard_v1"
plan = json.load(open(ROOT / "full/cut_plan.json", encoding="utf-8"))
lines = (ROOT / "full/audio/lines.txt").read_text(encoding="utf-8").splitlines()
FIX = {13: FLOW / "SANTA_fix/scene-01.jpeg", 14: FLOW / "SANTA_full/scene-26.jpeg",
       16: FLOW / "SANTA_fix/scene-03.jpeg", 21: FLOW / "SANTA_fix/scene-04.jpeg",
       22: FLOW / "SANTA_fix/scene-05.jpeg"}

OUT.mkdir(exist_ok=True)
rows = []
for c in plan:
    n = c["cut"]
    src = FIX.get(n, FLOW / f"SANTA_storyboard/scene-{c['scene']:02d}.jpeg")
    shutil.copy2(src, OUT / f"scene-{n:02d}.jpeg")
    a, b = c["lines"]
    rows.append(f"scene-{n:02d}\t{a}-{b}\t{' '.join(lines[a - 1:b])}\t{src}")
(OUT / "cuts.tsv").write_text("\n".join(rows), encoding="utf-8")
print(len(rows), "cuts ->", OUT)
