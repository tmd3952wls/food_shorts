"""머랭롤 컷별 영상 프롬프트 + full/cut_plan.json + vid_jobs.json (Omni 1.2 Flash 720p, start = storyboard_v1 이미지)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every person very fat "
       "with a huge round belly, and keep each person's face, hair, hairnet cap, sweater, hairband and necktie exactly as in the first frame. ")
POST = " No music. No speech, no voices. No text, no subtitles."
M = "the fat junior in the white hairnet cap"
G = "the fat girlfriend in the sky-blue sweater and red hairband"
F = "the bald fat factory chief with a red necktie"
D = "the fat assistant manager with 2:8 parted hair and a yellow necktie"
A = {  # 컷: (동작, 카메라, 소리)
 1: (f"From the very first frame the giant yolk wave keeps crashing forward toward the camera, {M} rides the whisk on the wave crest holding the roll cake high, "
     "the two coworkers tumble and roll in the yolk, eggshells fly and splash everywhere.",
     "fast push-in with strong camera shake", "a huge whooshing liquid wave crash, eggshells cracking, splashing"),
 2: (f"{G} pushes the phone closer to {M}'s face and wiggles it; {M} clenches his fist harder and nods firmly.",
     "slow push-in", "a phone tap blip, a determined hmph"),
 3: (f"{M} holds the upside-down bowl steady overhead and shakes it a little; the stiff meringue peaks stay stuck inside and do not fall; he grins proudly.",
     "slow tilt up to the bowl", "a metal bowl clang, a proud ta-da hum"),
 4: (f"{M} rolls the meringue sheet over the cream and strawberries into a neat spiral log, pushing with both hands.",
     "slow push-in toward the cake", "soft paper rustle, a squishy roll"),
 5: (f"Yolk keeps overflowing from the buckets and spreading across the floor around {M}'s feet; he blinks blankly.",
     "slow pull-back revealing more buckets", "gloopy liquid overflowing, drips"),
 6: (f"{F} shovels yolk into the castella molds again and again, the stack of castella loaves growing taller.",
     "slow push-in", "a shovel scrape, thick gloopy pouring"),
 7: (f"Egg white keeps overflowing from the buckets; {F}'s face stiffens and the castella loaf slips from his hand.",
     "quick push-in toward his face", "slimy liquid overflowing, a soft thud"),
 8: (f"The roll cakes race faster along the conveyor while {M} rolls frantically; the yolk buckets in front overflow again.",
     "lateral slide following the conveyor", "a fast conveyor rattle, gloopy overflow"),
 9: (f"Both ovens pop out castella loaves one after another, {F} stacks them; the egg white buckets in front overflow again.",
     "slow push-in", "oven dings, slimy overflow"),
 10: ("The white and yellow conveyor lines keep moving and interlocking, tiny workers running back and forth like ants.",
      "slow top-down rotation", "a busy factory clatter and conveyor hum"),
 11: (f"Asleep in bed, {M} keeps making egg-cracking hand motions in the air; the dream bubble eggs crack one after another.",
      "very slow push-in", "soft snoring, little egg cracks"),
 12: (f"{D} lies flat between the buckets with swirly dizzy eyes, his clipboard landing next to him with a bounce.",
      "slow top-down push-in", "a dizzy cartoon wobble, a clipboard clatter"),
 13: ("The giant yolk mountain wobbles, collapses and slumps over the factory, the yellow avalanche swallowing the roof.",
      "static wide shot with heavy shake", "a deep rumbling gloopy avalanche, a big splash"),
 14: (f"{M} doggy-paddles forward through the yolk sea keeping the roll cake high above his head, ripples spreading.",
      "slow lateral tracking shot", "sloshy swimming splashes, panting"),
 15: (f"{M} sprints toward the camera down the snowy street hugging the cake box, yolk drops flying off him.",
      "fast pull-back in front of him", "pounding footsteps on snow, heavy panting"),
 16: ("The empty cake box tumbles slowly across the ground past the empty queue barriers in the wind.",
      "static wide shot", "a lonely whistling wind, a cardboard box scraping"),
 17: (f"{G} turns her head away sharply and keeps her arms crossed; the roll cake in {M}'s hands droops down slowly.",
      "slow push-in toward his face", "a sharp hmph, a sad deflating whistle"),
 18: (f"{G} shoves the phone closer; {M}'s googly eyes spin and shake wildly, sweat drops flying off.",
      "quick push-in toward his eyes", "a phone tap blip, a crazy boing-boing wobble"),
 19: (f"{M} sprints toward the camera down the snowy street holding the steaming tray of egg tarts out in front, yolk drops flying off him, a hopeful grin.",
      "fast pull-back in front of him", "pounding footsteps on snow, heavy panting, a tray rattle"),
 20: (f"{G} cheerfully waves the phone with the meringue roll photo; the long queue of customers behind her shuffles forward holding roll cakes; "
      f"{M} stays frozen with his jaw dropped and the egg tart tray slowly tilts down in his hands.",
      "slow push-in toward his shocked face, then hold", "a cheerful phone blip, crowd murmur, a sad deflating whistle"),
}
prompts = {str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()}
json.dump(prompts, open(os.path.join(HERE, "prompts_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T = json.load(open(os.path.join(ROOT, "full/audio/timing.json"), encoding="utf-8"))
T = T["lines"] if isinstance(T, dict) else T
TOTAL = round(T[-1]["end"] + 0.8, 2)
N = len(A); plan, prev = [], 0.0
for n in range(1, N + 1):
    end = T[n]["start"] - 0.05 if n < N else TOTAL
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
