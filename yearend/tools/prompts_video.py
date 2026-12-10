"""송년회 장기자랑 v2 컷별 영상 프롬프트 + cut_plan.json (Omni 1.2 Flash 720p, first_frame = storyboard_v1 이미지).
flow MCP 가 'NO SUBTITLES…' 앞말·뒷말을 자동으로 붙이므로 본문만 쓴다. 인물 설명은 매 컷 넣는다(빼면 Flow가 모르는 사람을 그림)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every man very fat "
       "with a huge round belly, and keep each man's face, hair, glasses, cap and necktie exactly as in the first frame. ")
POST = " No music. No speech, no voices."
B = "the bald fat boss with a red necktie"
G = "the fat manager with black-rimmed glasses and a blue necktie"
D = "the fat assistant manager with 2:8 parted hair and a yellow necktie"
M = "the fat junior in a white hairnet cap and white work coat"
N = "the identical fat new hires in black suits"
A = {  # 컷: (동작, 카메라, 소리)
 1: (f"From the very first frame hundreds of {N} keep pouring through the bent door like a tidal wave, tumbling and rolling over "
     "each other toward the camera, papers and potted plants flying, the cardboard door frame bending further.",
     "fast push-in with a hard camera shake", "a rumbling stampede of footsteps, cardboard creaking, papers flapping"),
 2: (f"{M} stares at the sparkly calendar and trembles harder and harder, knees knocking, sweat drops flying off his face.",
     "slow push-in toward the junior's face", "a nervous rattling tremble, a gulp"),
 3: (f"{B}, {G} and {D} jab their fingers toward {M} at the same time, twice, firmly; the junior leans back in shock.",
     "quick push-in toward the junior", "a sharp dramatic sting, a gasp"),
 4: (f"{M} squeezes his fist tighter, his eyes flash with a bright glint, he nods once with fierce determination.",
     "slow push-in toward his eyes", "a sharp sparkle ding, a determined huff"),
 5: (f"{M} and the new hire in the black suit shake hands vigorously across the interview desk, both smiling widely.",
     "static medium shot, slight push-in", "a squishy clay handshake, a soft pleased hum"),
 6: (f"Right next to the junior, the new hire in the black suit eagerly shakes hands with another new hire at his own desk, "
     f"while {M} turns his head and watches, puzzled.", "slow sideways dolly", "squishy clay handshakes, a puzzled hmm"),
 7: (f"Along the long chain of desks {N} shake hands one after another like falling dominoes, the handshakes rippling "
     "into the distance.", "slow push-in along the chain of desks", "a rapid series of squishy handshakes like dominoes clicking"),
 8: (f"The cardboard office building packed with {N} bulges and wobbles like jelly; more chubby arms and legs pop out "
     "of the windows, a door bursts open.", "slow push-in with slight shake", "cardboard creaking and squeaking, muffled crowd chatter"),
 9: (f"{B} weeps big tears of joy and squeezes {N} tighter in a huge hug, rocking side to side, sparkles twinkling around them.",
     "slow push-in toward the boss's face", "happy sobbing sniffles, a sparkling twinkle"),
 10: (f"The giant clay hands press another cardboard floor down on top of the building with a bounce; {B} below nods proudly with "
      "arms crossed while the two workers look up.", "slow tilt up toward the top floor", "a cardboard thump, a creak"),
 11: (f"{B} stands alone in the middle of the vast gym and spreads his arms wider, the string lights twinkling and paper "
      "garlands swaying.", "slow pull-back revealing the huge gym", "a big echoing hall ambience, a proud hum echoing"),
 12: (f"Dozens of {N} turn their heads to look at each other, shrug their shoulders, and point at one another, confused.",
      "slow high-angle push-in", "a confused murmur of clay mumbles, shuffling"),
 13: (f"The endless line of {N} shuffles forward one tiny step together, snaking beside the stage and out the gym door.",
      "slow tilt up along the endless line", "shuffling footsteps in a big echoing hall"),
 14: (f"At the very end of the endless line {M} stands on tiptoe and cranes his neck toward the distant stage, then sighs, shoulders dropping.",
      "slow push-in past the junior's shoulder toward the stage", "a long tired sigh, distant echoing applause"),
 15: (f"On the stage {N} perform in fast succession: one sings, one pulls a rabbit from a hat, one jump-ropes, one dances, "
      "each swapping in quickly.", "slow push-in toward the stage", "a quick sequence of a cheesy note, a magic poof and a jump-rope whip"),
 16: (f"The audience of {N} nods off, heads drooping one by one; on the stage the MC clutches his throat and coughs hoarsely.",
      "slow push-in over the dozing crowd toward the stage", "soft snores, a hoarse cough"),
 17: (f"{B} keeps clapping happily, his swollen red hands puffing up even bigger with each clap like rising bread.",
      "slow push-in toward his swollen hands", "squishy clay claps getting puffier"),
 18: (f"{M} alone on the stage under the single spotlight slowly raises the microphone to his mouth, trembling, swallowing hard.",
      "slow push-in toward the stage", "a hushed hall, a microphone feedback squeal, a gulp"),
 19: (f"The clock hands above the stage click into twelve; New Year fireworks burst bright in the gym windows; {M} freezes with the microphone.",
      "slow tilt down from the clock to the junior", "a loud clock tick-tock then a chime, fireworks booming"),
 20: (f"The MC quietly takes the microphone out of {M}'s hand and walks off; the stage lights switch off one by one; the junior stands blank-faced.",
      "slow push-in toward the junior", "clunky light switch clicks one by one, quiet footsteps"),
 21: (f"Colorful confetti and streamers keep raining down on the stage while {M} stands completely frozen with a deadpan stunned face, "
      "not reacting at all.", "very slow push-in, then hold", "a party popper bang, a short tinny fanfare, then quiet"),
}
json.dump({str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()},
          open(os.path.join(HERE, "prompts_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# cut_plan: 컷 끝 = 다음 컷 첫 줄 시작 0.05초 전(같은 프레임이면 한 단어 자막이 1프레임만 뜸), 마지막 = 해설 끝 + 0.8
T = json.load(open(os.path.join(ROOT, "full/audio/timing.json"), encoding="utf-8"))
TOTAL = round(T[-1]["end"] + 0.8, 2)
cuts = [(i, i, i) for i in range(1, 21)] + [(21, 21, 22)]
plan, prev = [], 0.0
for k, (n, a, b) in enumerate(cuts):
    end = T[cuts[k + 1][1] - 1]["start"] - 0.05 if k + 1 < len(cuts) else TOTAL
    plan.append({"cut": n, "lines": [a, b], "start": round(prev, 2), "end": round(end, 2), "dur": round(end - prev, 2),
                 "gen": 4 if n in (12, 20, 21) else 3})
    prev = end
os.makedirs(os.path.join(ROOT, "full"), exist_ok=True)
json.dump(plan, open(os.path.join(ROOT, "full/cut_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bad = [p["cut"] for p in plan if p["dur"] > p["gen"]]
print(len(A), "prompts; total", TOTAL, "s; gen", sum(p["gen"] for p in plan), "s =", 3 * sum(p["gen"] for p in plan),
      "credits; over:", bad)
