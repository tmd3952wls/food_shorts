"""크리스마스 케이크 컷별 영상 프롬프트 + full/cut_plan.json + vid_jobs.json (Omni 1.2 Flash 720p, start = storyboard_v1 이미지)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every person very fat "
       "with a huge round belly, and keep each person's face, hair, beanie, jacket, sweater and necktie exactly as in the first frame. ")
POST = " No music. No speech, no voices. No text, no subtitles."
B = "the fat boyfriend in the red padded jacket and green beanie"
G = "the fat girlfriend in the pink sweater with pigtails"
F = "the bald fat factory chief with a red necktie"
D = "the fat assistant manager with 2:8 parted hair and a yellow necktie"
M = "the fat junior in a white hairnet cap"
A = {  # 컷: (동작, 카메라, 소리)
 1: (f"From the very first frame {B} keeps sliding fast toward the camera across the ice holding the ribbon cake box high overhead, snow spraying in a big arc, fireworks bursting and sparkling in the sky behind him.",
     "fast push-in with a slight camera shake", "fireworks booming and crackling, a skidding swoosh on ice"),
 2: (f"{G} chats lazily on the phone on the sofa while {B} snaps a stiff salute and nods hard into his phone.",
     "slow push-in", "a phone ring blip, a crisp salute whoosh"),
 3: (f"{B} pushes the bakery door open, sees the totally empty shelves, and his shoulders slump in despair.",
     "slow push-in toward his face", "a door bell jingle, a sad deflating whistle"),
 4: (f"{B} stumbles up to the snowy factory gate panting heavily, breath steaming, and looks up at the factory.",
     "slow tilt up from him to the factory chimney", "heavy panting, crunching snow, howling wind"),
 5: (f"{F} silently pushes the apron and the whisk into {B}'s hands; {B} gulps and nods.",
     "static medium shot", "a fabric rustle, a nervous gulp"),
 6: (f"{B} whisks the egg foam faster and faster, his arm swelling bigger like a balloon, foam splashing out of the bowl.",
     "quick push-in toward the bowl", "frantic whisk clatter on steel, splashing"),
 7: (f"{D} hands the long bread knife to {B}, who takes it with trembling hands and stares at the tall sponge cake.",
     "slow push-in", "a soft knife shing, a nervous hmm"),
 8: ("The single strawberry slowly slides all the way down the steep slanted cake layer and drops off the edge.",
     "static close shot", "a squeaky slide, a tiny plop"),
 9: (f"{B} keeps brushing syrup while big tears keep dropping onto the cake, his lips trembling.",
     "slow push-in toward his face", "soft brush strokes, tiny tear drips, a sniffle"),
 10: (f"{M} hands over the piping bag; the cake turntable starts to spin slowly.",
      "slow push-in toward the turntable", "a soft squish, a gentle turntable whir"),
 11: (f"{B} spins around and around like a top, whipped cream flying off in every direction and splattering the walls, ceiling and the coworkers.",
      "static wide shot with slight shake", "a fast whirring spin, wet cream splats"),
 12: (f"{B} stuffs another broken chocolate plaque into his mouth and chews with bulging cheeks, the pile of failed plaques wobbling.",
      "slow push-in toward his face", "crunchy chocolate snaps, loud chewing"),
 13: (f"{B} hugs the ribbon cake box tighter and sighs; the clock's minute hand ticks once; snow swirls past the window.",
      "slow push-in", "a loud clock tick, a tired sigh, wind outside"),
 14: (f"The last little bus drives away into the snowstorm while {B} reaches out a hand after it, mouth wide open.",
      "static shot, the bus shrinking into the distance", "a bus engine fading away, howling wind"),
 15: (f"Tiny {B} trudges step by step through the deep snow holding the cake box flat like a tray, snow falling hard.",
      "very slow lateral slide", "crunching footsteps in deep snow, wind"),
 16: (f"{B} lies flat on his back in the snow wiggling his legs while hugging the cake box safe on his belly, then lets out a relieved breath.",
      "slow push-in", "a soft snow thump, a relieved sigh"),
 17: (f"{G} keeps snapping photos of the cake from different angles, leaning left and right, while snowman-like {B} shivers next to her.",
      "slow push-in toward the cake", "rapid phone camera shutter clicks, teeth chattering"),
 18: (f"{G} slides the cake across the table toward {B} with one finger and turns her face away; {B} stares at the cake.",
      "slow push-in toward the cake", "a plate sliding on wood, a smug hmph"),
 19: (f"{B} keeps shoveling big spoonfuls of cake into his mouth while crying huge tears, cream smeared on his cheeks.",
      "slow push-in toward his face", "wet sobbing, spoon clinks, munching"),
 20: (f"{G} glares down at the empty plate and slowly raises one eyebrow with a cold stare; {B} shrinks guiltily.",
      "quick push-in toward her face", "a fork clink on an empty plate, an ominous low hum"),
 21: (f"Colorful confetti and streamers burst and keep raining down on {B}, who stands frozen and stunned.",
      "quick push-in, then hold", "a party popper bang, a short tinny fanfare"),
 22: (f"{B} stands still outside the shut door in the falling snow holding the empty cake box, a single confetti piece drifting down; he blinks slowly.",
      "very slow push-in, then hold", "a door slam echo, then quiet wind"),
}
prompts = {str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()}
json.dump(prompts, open(os.path.join(HERE, "prompts_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T = json.load(open(os.path.join(ROOT, "full/audio/timing.json"), encoding="utf-8"))
TOTAL = round(T[-1]["end"] + 0.8, 2)
plan, prev = [], 0.0
for n in range(1, 23):
    end = T[n]["start"] - 0.05 if n < 22 else TOTAL
    dur = end - prev
    plan.append({"cut": n, "lines": [n, n], "start": round(prev, 2), "end": round(end, 2), "dur": round(dur, 2), "gen": max(3, math.ceil(dur))})
    prev = end
json.dump(plan, open(os.path.join(ROOT, "full/cut_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
R = ROOT.replace("\\", "/")
jobs = [{"start": f"{R}/storyboard_v1/scene-{p['cut']:02d}.jpeg", "prompt": prompts[str(p["cut"])], "duration": p["gen"],
         "max_credits": 3 * p["gen"], "out": f"{R}/vid/scene-{p['cut']:02d}.mp4"} for p in plan]
json.dump(jobs, open(os.path.join(HERE, "vid_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
g = sum(p["gen"] for p in plan)
print(len(A), "prompts; total", TOTAL, "s; gen", g, "s =", 3 * g, "credits;", [(p["cut"], p["dur"], p["gen"]) for p in plan])
