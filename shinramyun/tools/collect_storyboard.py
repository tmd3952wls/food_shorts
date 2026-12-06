"""Flow 결과물을 최종 컷 순서로 shinramyun/storyboard_v1/scene-NN.jpeg 에 모은다."""
import shutil
from pathlib import Path
A = Path("C:/Users/tmd39/flow-mcp-out/SR_storyboard")
F = Path("C:/Users/tmd39/flow-mcp-out/SR_fix")
OUT = Path(__file__).resolve().parents[1] / "storyboard_v1"
ORDER = [  # (원본, 대본 줄)
    (A / "scene-01-v2.jpeg", "1 훅: 신라면 화산 폭발"),
    (A / "scene-03.jpeg", "2 밀가루 반죽"),
    (F / "scene-12.jpeg", "3 롤러·일자 면"),
    (A / "scene-05.jpeg", "4-5 끝없는 일자 면"),
    (A / "scene-06.jpeg", "6-7 트럭, 면 부러짐"),
    (A / "scene-07.jpeg", "8-9 회의, 빈 보드"),
    (A / "scene-08.jpeg", "10-11 위생모 벗자 파마"),
    (F / "scene-13.jpeg", "12-13 공장장 포즈, 꼬불 접기"),
    (A / "scene-10.jpeg", "14 찜기"),
    (F / "scene-14.jpeg", "15-16 파마 풀림"),
    (A / "scene-12.jpeg", "17-18 다시 일자 면, 당황"),
    (F / "scene-15.jpeg", "19-20 거울 보며 울상, 먼 미용실"),
    (F / "scene-16.jpeg", "21 롤러에 머리 말기"),
    (A / "scene-15.jpeg", "22-23 네모 틀"),
    (F / "scene-17.jpeg", "24-25 컨베이어에 실려 감"),
    (F / "scene-18-v1.jpeg", "26-27 튀김기 열기"),
    (F / "scene-19-v1.jpeg", "28 거대 뽀글이 폭발"),
    (F / "scene-20.jpeg", "29-30 극강 꼬불면, 선풍기"),
    (A / "scene-20.jpeg", "31 매운 스프 솥"),
    (F / "scene-21-v1.jpeg", "32-34 머리에 봉지"),
    (F / "scene-22.jpeg", "35-36 집 냄비 + 공장장 사진"),
]
OUT.mkdir(exist_ok=True)
lines = []
for i, (src, note) in enumerate(ORDER, 1):
    shutil.copy2(src, OUT / f"scene-{i:02d}.jpeg")
    lines.append(f"scene-{i:02d}\t{note}\t{src}")
(OUT / "cuts.tsv").write_text("\n".join(lines), encoding="utf-8")
print(len(ORDER), "cuts ->", OUT)
