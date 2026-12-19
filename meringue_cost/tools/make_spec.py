"""full/cut_plan.json → full/spec.json (build_fast_cuts.py 용)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FULL = os.path.join(ROOT, "full")

plan = json.load(open(os.path.join(FULL, "cut_plan.json"), encoding="utf-8"))
SFX = {}  # 검수 후 튀는 컷만 컷 번호(1부터)로 배수 낮춤
cuts, missing = [], []
for c in plan:
    f = os.path.join(ROOT, "vid", f"scene-{c['scene']:02d}.mp4").replace("\\", "/")
    if not os.path.exists(f):
        missing.append(f)
    e = {"file": f, "end": round(c["end"], 2), "ss": c["ss"], "zoom": c["zoom"]}
    if c["cut"] in SFX:
        e["sfx"] = SFX[c["cut"]]
    cuts.append(e)

spec = {
    "narration": "audio/narration.wav",
    "timing": "audio/timing.json",
    "bgm": "C:/Users/tmd39/Desktop/factory_shorts/assets/music/RunAmok.mp3",
    "bgm_vol": 0.16,
    "sfx_vol": 0.55,
    "bgm_start": 1.6,
    "cuts": cuts,
}
json.dump(spec, open(os.path.join(FULL, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"spec.json written: {len(cuts)} cuts, last end {cuts[-1]['end']}s, missing vid files: {len(missing)}")
