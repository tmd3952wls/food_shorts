"""Flow 결과물을 최종 컷 순서로 homerunball/storyboard_v1/scene-NN.jpeg 에 모은다."""
import shutil
from pathlib import Path
A = Path("C:/Users/tmd39/flow-mcp-out/HR_storyboard")
F = Path("C:/Users/tmd39/flow-mcp-out/HR_fix")
OUT = Path(__file__).resolve().parents[1] / "storyboard_v1"
ORDER = [  # (원본, 대본 줄)
    (A / "scene-01-v2.jpeg", "1 훅A: 방망이에 쩍 갈라지는 홈런볼"),
    (A / "scene-02-v1.jpeg", "2 훅B: 텅 빈 속 동굴 탐험"),
    (A / "scene-03.jpeg", "3-4 버터·물·밀가루·달걀 반죽"),
    (A / "scene-04.jpeg", "5 동그랗게 짜기"),
    (F / "scene-01.jpeg", "6 전직 야구선수 등장"),
    (A / "scene-06.jpeg", "7-8 동그란 것만 보면 스윙"),
    (A / "scene-07.jpeg", "9-10 오븐으로 홈런"),
    (F / "scene-02.jpeg", "11-12 오븐 속 부풀기"),
    (A / "scene-09.jpeg", "13-14 속이 텅 빈 과자, 머쓱"),
    (A / "scene-10.jpeg", "15 초콜릿 크림 통"),
    (A / "scene-11.jpeg", "16-17 개미 콧구멍만 한 구멍"),
    (A / "scene-12.jpeg", "18-19 풀스윙 짜기"),
    (A / "scene-13.jpeg", "20 크림 분수"),
    (A / "scene-14.jpeg", "21-22 살살 연습"),
    (A / "scene-15.jpeg", "23 크림 딱 반"),
    (A / "scene-16.jpeg", "24-25 일급비밀 금고"),
    (A / "scene-17.jpeg", "26 식히고 포장"),
    (A / "scene-18.jpeg", "27-28 동그란 과자에 눈 번쩍"),
    (A / "scene-19.jpeg", "29 과자 폭풍"),
    (A / "scene-20.jpeg", "30 야구장 과자 비"),
    (A / "scene-21.jpeg", "31-33 관중 환호"),
    (A / "scene-22.jpeg", "34 홈런볼 해돋이"),
    (A / "scene-23.jpeg", "35-36 아직 연습 중, 윙크"),
]
OUT.mkdir(exist_ok=True)
lines = []
for i, (src, note) in enumerate(ORDER, 1):
    shutil.copy2(src, OUT / f"scene-{i:02d}.jpeg")
    lines.append(f"scene-{i:02d}\t{note}\t{src}")
(OUT / "cuts.tsv").write_text("\n".join(lines), encoding="utf-8")
print(len(ORDER), "cuts ->", OUT)
