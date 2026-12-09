"""cut_plan.json + cut_to_clip.json → santa/full/spec.json (build_preview_typo 용)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = os.path.join(HERE, "..", "full")
FLOW = "C:/Users/tmd39/flow-mcp-out/"
plan = json.load(open(os.path.join(FULL, "cut_plan.json"), encoding="utf-8"))
c2c = json.load(open(os.path.join(HERE, "cut_to_clip.json"), encoding="utf-8"))
SFX = {11: 0.4, 18: 0.6, 1: 0.8}   # 해설을 가리는 컷만 낮춤 (12-09 검수: 컷11 -10.2, 컷18 -11.6, 훅 -11.7)

cuts, missing = [], []
for c in plan:
    f = FLOW + c2c[str(c["cut"])]
    if not os.path.exists(f):
        missing.append(f)
    e = {"file": f, "end": round(c["end"], 2)}
    if c["cut"] in SFX:
        e["sfx"] = SFX[c["cut"]]
    cuts.append(e)

spec = {"narration": "audio/narration.wav", "timing": "audio/timing.json", "subs": "audio/subs.ass",
        "bgm": "C:/Users/tmd39/Desktop/factory_shorts/assets/music/RunAmok.mp3",
        "bgm_vol": 0.17, "sfx_vol": 0.6, "bgm_start": 1.6, "cuts": cuts}
json.dump(spec, open(os.path.join(FULL, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cuts", len(cuts), "last end", cuts[-1]["end"], "missing", len(missing))
for m in missing:
    print("  missing", m)
