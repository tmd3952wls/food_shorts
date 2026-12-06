"""하루 쇼츠 한국어 자막 스타일 그대로 (haru_short/여사친의하트/audio/make_subs.py 이식).

python tools/make_subs.py <audio_dir>
필요: timing.json(단어 시각), phrases.txt(줄마다 '/'로 2~3단어 덩어리), emphasis.json([[줄번호,"단어","y|r"],...])
출력: subs.ass — 주아체 120, 흰 글자 + 검정 외곽선 3.5 + 부드러운 그림자, (540,1400), 튀어나오는 등장,
      강조 덩어리는 노랑(발견·희망)/빨강(충격) + 살짝 크게(138)
"""
import json
import sys
from pathlib import Path

d = Path(sys.argv[1]).resolve()
lines = json.loads((d / "timing.json").read_text(encoding="utf-8"))
PH = [l.strip() for l in (d / "phrases.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
EM = json.loads((d / "emphasis.json").read_text(encoding="utf-8")) if (d / "emphasis.json").exists() else []
LEAD = 0.033                                   # 글자는 소리보다 1프레임 먼저
# 자막 높이는 영상 내내 고정 (공장 쇼츠: 하루 기본 1400에서 글자 크기 반(60)만큼 위 = 1340, 2026-12-06 사용자 지시)
Y_FIX = 1340
Y_AT = lambda t: Y_FIX
CLEAN = lambda x: x.strip("\"'").rstrip(".?!,…~\"'")


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Jua,120,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,3.5,0,5,80,80,0,1
Style: Shadow,Jua,120,&H1A000000,&H1A000000,&H1A000000,&H00000000,0,0,0,0,100,100,0,0,1,3.5,0,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
COL = {"y": r"\c&H0000E1FF&", "r": r"\c&H002E2EFF&"}
BIG = 138
SH, BL = 6, 4

words, used = [], set()
for e in lines:
    ws = [[max(0.0, w[0] - LEAD), w[1], CLEAN(w[2])] for w in e["words"]]
    ws = [w for w in ws if w[2]]
    groups = [g.split() for g in PH[e["n"] - 1].split("/")]
    assert sum(len(g) for g in groups) == len(ws), (e["n"], [w[2] for w in ws], groups)
    assert all(len(g) <= 3 for g in groups), (e["n"], groups)       # 한 자막 최대 3단어
    i = 0
    for g in groups:
        part = ws[i:i + len(g)]
        i += len(g)
        c = " ".join(w[2] for w in part)
        hl = None
        for n_, kw, col in EM:
            if n_ == e["n"] and kw in c:
                hl = col
                used.add((n_, kw))
                break
        words.append((part[0][0], max(part[-1][1], part[0][0] + 0.12), c, hl))
for n_, kw, _ in EM:
    if (n_, kw) not in used:
        print("강조 못 찾음", n_, kw)

ev = []
for i, (t0, t1, w, hl) in enumerate(words):
    if i + 1 < len(words):
        nxt = words[i + 1][0]
        end = nxt if nxt - t1 < 0.25 else t1 + 0.15
    else:
        end = t1 + 10.0                        # 마지막 자막은 영상 끝까지 유지 (영상보다 길어도 잘려서 문제없음)
    if hl:
        pop = rf"\fs{BIG}\fscx70\fscy70\t(0,70,\fscx112\fscy112)\t(70,140,\fscx100\fscy100)"
        sh, col = SH + 2, COL[hl]
    else:
        pop, sh, col = r"\fscx80\fscy80\t(0,80,\fscx100\fscy100)", SH, ""
    n_ch = len(w.replace(" ", ""))
    if n_ch >= 7:                              # 긴 덩어리는 화면 폭 안에 들어오게 글자 줄임
        fs = int(min(BIG if hl else 120, 880 / (n_ch * 1.0 + 0.4 * w.count(" "))))
        pop = pop.replace(rf"\fs{BIG}", "") + rf"\fs{fs}"
    y = Y_AT(t0)
    ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},Shadow,,0,0,0,,{{\\pos({540 + sh},{y + sh})\\blur{BL}{pop}}}{w}")
    ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},Word,,0,0,0,,{{\\pos(540,{y}){pop}{col}}}{w}")
(d / "subs.ass").write_text(head + "\n".join(ev) + "\n", encoding="utf-8-sig")
print("자막 덩어리", len(words))
