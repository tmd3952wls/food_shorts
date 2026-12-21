import json
from pathlib import Path

HERE = Path(r"C:\Users\tmd39\Desktop\factory_shorts\yangzhiganlu\tools")
jobs = json.loads((HERE / "vid_jobs.json").read_text(encoding="utf-8"))
for j in jobs:
    j["model"] = "Veo 3.1 - Lite"
    j["duration"] = 4
    j["max_credits"] = 9
(HERE / "vid_jobs_veo.json").write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")
(HERE / "test_job3_veo.json").write_text(json.dumps([jobs[2]], ensure_ascii=False, indent=1), encoding="utf-8")
print("Wrote vid_jobs_veo.json (47 jobs x 5 credits = 235 credits) and test_job3_veo.json (scene-03).")
