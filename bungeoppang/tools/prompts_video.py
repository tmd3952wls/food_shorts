"""붕어빵 v2(A안) 컷별 영상 프롬프트 + cut_plan.json (Omni 1.2 Flash 720p, first_frame = storyboard_v1 이미지).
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
BUN = "golden fish-shaped pastry"
A = {  # 컷: (동작, 카메라, 소리)
 1: (f"From the very first frame the golden fish-shaped pastries keep bursting out of the snapping open molds and flapping in the air "
     f"like live fish jumping out of water, crumbs and steam flying, {F} and {M} stumbling backwards.",
     "fast push-in with a hard camera shake", "a burst of metal clanks, flapping fish slaps, a sizzling hiss"),
 2: (f"{M} finishes pouring batter, drops the red bean paste into the middle of the fish mold and closes the mold with a clank.",
     "slow push-in toward the mold", "batter pouring glug, a soft plop, a metal clank"),
 3: ("Warm steam curls up from the cut-open pastry; the camera reveals the red bean lump in the belly and the empty head and tail.",
     "very slow lateral slide from head to tail", "a gentle steam hiss"),
 4: (f"{C} chews slowly, looks down at the bitten empty tail of the pastry in his hands, his face slowly falling into deadpan disappointment.",
     "slow push-in toward his face", "slow chewing, a sad deflating whistle"),
 5: (f"{D} carefully drags the spatula, stretching the line of red bean paste all the way to the tail, tongue out in concentration.",
     "slow push-in toward the mold", "a soft squishing scrape"),
 6: ("The tilted fish mold swings the rest of the way over with a clank, and in the cutaway window the red bean paste slides back into the middle of the fish, steam puffing.",
     "static close shot", "a metal clank, a gooey slide, a steam hiss"),
 7: (f"{F} snaps his fingers once and raises his eyebrow with a sly confident smile.",
     "quick push-in toward his face", "a crisp finger snap, a sparkle ding"),
 8: (f"The two lines of customers shuffle forward one step in the snow, {C} at the front of one line.",
     "slow crane up over the two lines", "crunching footsteps in snow, a gentle crowd murmur"),
 9: ("Both customers take a big bite, chew happily and sway with blissful closed-eye smiles.",
     "slow push-in", "happy mmm hums, crunchy bites"),
 10: (f"{C} pulls the pastry apart, the red bean paste stretches, and the customers around him gasp and lean back.",
      "quick push-in toward the torn pastry", "a crisp tearing crunch, a crowd gasp"),
 11: (f"{M} finishes unrolling the third mat and customers quickly shuffle into a new line behind it.",
      "slow pull-back", "a mat unrolling flap, crunching footsteps"),
 12: ("Each customer bites into his own strange spot at the same moment: one the side fin, one the back fin, one the lips.",
      "slow sideways dolly along the row", "three crunchy bites in a row"),
 13: ("The twelve lines of tiny customers shuffle forward slowly, snow falling over the packed alley.",
      "slow high crane pull-up", "a big crowd murmur, crunching snow"),
 14: (f"{F} lifts the big fish picture board higher and taps it proudly with one finger.",
      "slow push-in", "a cardboard tap, a proud hmm"),
 15: (f"{C} presses the red dot sticker onto the fish drawing while {D} nods and makes a check mark gesture with his pen.",
      "static medium shot", "a sticker pat, a pen scratch"),
 16: (f"{C} turns the pastry from tail to head and back to tail again, unable to decide, eyes darting.",
      "slow push-in toward his face", "an indecisive hmm, a tiny ticking"),
 17: (f"More paper order forms flutter down onto the huge pile burying {D}; his hand waves weakly from under the pile.",
      "slow tilt down the paper mountain", "paper rustling, a muffled groan"),
 18: (f"{F} shows the empty inside of the pastry to the camera and nods firmly.",
      "slow push-in", "a crisp break, a firm hmm"),
 19: ("Steam rises from the cup of glossy red bean paste dip next to the golden fish-shaped pastry.",
      "slow push-in toward the dip cup", "a soft steam hiss"),
 20: (f"{C} dips the tail into the red bean paste dip, takes a crunchy bite and melts with bliss, eyes closed.",
      "slow push-in toward his face", "a gooey dip, a crunchy bite, a blissful mmm"),
 21: (f"Colorful confetti and streamers keep raining down while {C} stands proudly still holding the pastry and the dip cup.",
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
