"""호빵 v2(C안) 컷별 영상 프롬프트 + cut_plan.json (Omni 1.2 Flash 720p, first_frame = storyboard_v1 이미지).
flow MCP 가 'NO SUBTITLES…' 앞말·뒷말을 자동으로 붙이므로 본문만 쓴다. 인물 설명은 매 컷 넣는다."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every man very fat "
       "with a huge round belly, and keep each man's face, hair, cap, hat, scarf and necktie exactly as in the first frame. ")
POST = " No music. No speech, no voices."
F = "the bald fat factory chief with a red necktie"
D = "the fat assistant manager with 2:8 parted hair and a yellow necktie"
M = "the fat junior in a white hairnet cap"
C = "the fat customer in a red beanie and striped scarf"
BUN = "white steamed bun"
A = {  # 컷: (동작, 카메라, 소리)
 1: (f"From the very first frame the red bean lava keeps erupting out of the bitten {BUN} like a volcano while thick white steam "
     f"jets blast out of {C}'s mouth and ears like a steam train whistle, his eyes bulging and cheeks puffing.",
     "fast push-in with a hard camera shake", "a lava eruption gurgle, a loud steam train whistle"),
 2: (f"{F} lifts the steamer lid higher and big clouds of steam billow up, revealing the rows of buns; he smiles proudly.",
     "slow push-in toward the steamer", "a hissing steam whoosh, a metal lid clank"),
 3: ("The red bean paste inside the torn bun bubbles and pops like molten lava, little bubbles bursting, heat shimmer rising.",
     "very slow push-in", "thick bubbling lava gurgles, sizzling"),
 4: ("The customers hop up and down clutching their mouths one after another, little puffs of steam popping out of their mouths.",
     "slow sideways dolly along the row", "comic pained yelps without words, steam puffs, hopping thumps"),
 5: (f"The {BUN}s ride the conveyor belt slowly into the icy blue cooling tunnel, the little fans spinning; {M} watches them go.",
     "slow push-in toward the tunnel", "a conveyor belt rattle, whirring fans, a cold wind"),
 6: (f"Frosted {BUN}s slide out of the tunnel; {M} pokes one, jerks his finger back and shivers hard, teeth chattering.",
     "slow push-in toward the junior", "an icy crackle, chattering teeth"),
 7: (f"{C} pokes the frosty bun twice, frowns, shakes his head and pushes it away across the counter.",
     "static medium shot, slight push-in", "a hard icy tap tap, a disappointed grunt"),
 8: (f"{F} taps the stick on the chalk drawing twice and nods firmly, then turns toward the camera with a confident face.",
     "slow push-in toward the chief", "chalkboard stick taps, a confident hmm"),
 9: (f"{M} places another frozen red bean ball onto a dough circle, cold mist curling from the icy balls, he blows on his fingers.",
     "slow push-in toward his hands", "icy crackling, a cold breath"),
 10: (f"{C} bites down and his teeth clank on the frozen core; a tiny spark flies, he freezes with wide eyes and his teeth vibrate.",
      "quick push-in toward his face", "a loud clank like biting a rock, a vibrating boing"),
 11: (f"{D} raises the big silver stopwatch to his eye and presses the button with great seriousness, steam drifting behind him.",
      "slow push-in toward the stopwatch", "a stopwatch click, ticking, steam hiss"),
 12: (f"{D} frantically pulls the bun out of the steamer and puts it back again and again at super speed, arms blurring, steam puffing.",
      "static shot with slight shake", "rapid lid clanks and whooshes, fast ticking"),
 13: (f"The left bun cracks with more icicles growing while the right bun erupts a small red lava fountain; {D} looks left and right, sweating.",
      "slow push-in between the two buns", "icy crackle on one side, lava gurgle on the other"),
 14: (f"{D} slowly narrows the tiny gap between his thumb and finger even more, squinting harder and harder.",
      "very slow push-in toward his fingers", "a tense rising hum, a tiny squeak"),
 15: (f"{F} raises his clenched fist higher, his eyes flash with a bright glint, steam swirling dramatically around him.",
      "slow push-in toward his face", "a dramatic sting, a sparkle ding"),
 16: (f"{F} and {D} proudly pat the giant cannon; the cannon barrel tilts up with a clunk and the bun inside wiggles.",
      "slow tilt up along the cannon barrel", "a metal clunk, proud pats"),
 17: (f"{M} squints through the brass telescope sight, adjusts it, and the cannon fires the bun out of the window with a big puff of smoke.",
      "static shot, recoil shake on the shot", "a click, a loud cannon boom, a whoosh"),
 18: (f"The {BUN} soars across the winter sky over the little snowy town, its long curly steam trail stretching behind it.",
      "camera follows the bun sideways", "a long flying whoosh, gentle wind"),
 19: (f"Wind streaks rush past the flying {BUN}, blowing its steam away until it stops steaming, snowflakes swirling.",
      "camera flies alongside the bun", "a strong blowing wind, a soft cooling hiss"),
 20: (f"The {BUN} flies straight into {C}'s wide open mouth with a perfect landing; he closes his mouth and his eyes close with bliss.",
      "slow push-in toward his face", "a soft plop, a happy mmm hum"),
 21: (f"Colorful confetti and streamers keep raining down while {C} stands blissfully still with the bun in his mouth, eyes closed.",
      "very slow push-in, then hold", "a party popper bang, a short tinny fanfare, then quiet"),
}
json.dump({str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()},
          open(os.path.join(HERE, "prompts_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T = json.load(open(os.path.join(ROOT, "full/audio/timing.json"), encoding="utf-8"))
TOTAL = round(T[-1]["end"] + 0.8, 2)
cuts = [(i, i, i) for i in range(1, 21)] + [(21, 21, 22)]
plan, prev = [], 0.0
for k, (n, a, b) in enumerate(cuts):
    end = T[cuts[k + 1][1] - 1]["start"] - 0.05 if k + 1 < len(cuts) else TOTAL
    dur = end - prev
    plan.append({"cut": n, "lines": [a, b], "start": round(prev, 2), "end": round(end, 2), "dur": round(dur, 2),
                 "gen": max(3, math.ceil(dur))})
    prev = end
json.dump(plan, open(os.path.join(ROOT, "full/cut_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
g = sum(p["gen"] for p in plan)
print(len(A), "prompts; total", TOTAL, "s; gen", g, "s =", 3 * g, "credits;", [(p["cut"], p["dur"], p["gen"]) for p in plan])
