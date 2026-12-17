"""full/cut_plan.json → full/spec.json (build_preview_typo 용). 클립: xmascake/vid/scene-NN.mp4"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); FULL = os.path.join(ROOT, "full")
plan = json.load(open(os.path.join(FULL, "cut_plan.json"), encoding="utf-8"))
SFX = {}   # 튀는 효과음 컷은 확인 후 배수 지정 (예: {1: 0.5})
cuts, missing = [], []
for c in plan:
    f = os.path.join(ROOT, "vid", f"scene-{c['cut']:02d}.mp4").replace("\\", "/")
    if not os.path.exists(f): missing.append(f)
    e = {"file": f, "end": round(c["end"], 2)}
    if c["cut"] in SFX: e["sfx"] = SFX[c["cut"]]
    cuts.append(e)
spec = {"narration": "audio/narration.wav", "timing": "audio/timing.json", "subs": "audio/subs.ass",
        "bgm": "C:/Users/tmd39/Desktop/factory_shorts/assets/music/RunAmok.mp3",
        "bgm_vol": 0.17, "sfx_vol": 0.6, "bgm_start": 1.6, "cuts": cuts}
json.dump(spec, open(os.path.join(FULL, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("cuts", len(cuts), "last end", cuts[-1]["end"], "missing", len(missing))
