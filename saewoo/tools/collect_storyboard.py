"""Flow 결과물을 최종 컷 순서로 saewoo/storyboard_v1/scene-NN.jpeg 에 모은다."""
import shutil
from pathlib import Path
A = Path("C:/Users/tmd39/flow-mcp-out/SW_storyboard")
F = Path("C:/Users/tmd39/flow-mcp-out/SW_storyboard_fix")
OUT = Path(__file__).resolve().parents[1] / "storyboard_v1"
ORDER = [  # (원본, 대본 줄)
    (A / "scene-01-v2.jpeg", "1-2 훅: 봉지 폭발"),
    (A / "scene-03.jpeg", "3-4 새우 트럭"),
    (A / "scene-02-v2.jpeg", "5-6 새우 폭포 소용돌이"),
    (A / "scene-05.jpeg", "7-8 지붕 갈매기"),
    (A / "scene-06.jpeg", "9-10 반죽 습격"),
    (A / "scene-07.jpeg", "11 면접"),
    (F / "scene-01.jpeg", "12-14 감별"),
    (A / "scene-09.jpeg", "15-16 숙성 이불"),
    (F / "scene-02.jpeg", "17-18 반죽 품기"),
    (A / "scene-11.jpeg", "19-20 압연·성형"),
    (F / "scene-03.jpeg", "21-22 컨베이어 질주"),
    (A / "scene-13.jpeg", "23-25 건조, 부리 휨"),
    (A / "scene-14.jpeg", "26-27 파칭 뻥"),
    (A / "scene-15.jpeg", "28-29 냄새가 바다로"),
    (A / "scene-16.jpeg", "30 갈매기 떼"),
    (A / "scene-17.jpeg", "31-33 시즈닝 중독"),
    (A / "scene-18.jpeg", "34-35 질소 포장"),
    (F / "scene-04.jpeg", "36 회상: 열 마리→다섯"),
    (A / "scene-20.jpeg", "37 봉지 속 다섯 마리"),
    (A / "scene-21.jpeg", "38-39 바닷가 갈매기"),
]
OUT.mkdir(exist_ok=True)
lines = []
for i, (src, note) in enumerate(ORDER, 1):
    shutil.copy2(src, OUT / f"scene-{i:02d}.jpeg")
    lines.append(f"scene-{i:02d}\t{note}\t{src}")
(OUT / "cuts.tsv").write_text("\n".join(lines), encoding="utf-8")
print(len(ORDER), "cuts ->", OUT)
