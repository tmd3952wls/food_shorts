"""점심 메뉴 v3 컷별 영상 프롬프트 + cut_plan.json (Omni 1.2 Flash 720p 3초, first_frame = storyboard_v1 이미지).
flow MCP 가 'NO SUBTITLES…' 앞말·뒷말을 자동으로 붙이므로 본문만 쓴다."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every man very fat "
       "with a huge round belly, and keep each man's face, hair, glasses and necktie exactly as in the first frame. ")
POST = " No music. No speech, no voices."
A = {  # 컷: (동작, 카메라, 소리)
 1: ("From the very first frame all four men play rock-paper-scissors insanely fast, their hands whirling into blurry fan blades; "
     "a gale of wind blasts papers up into the air, neckties flap wildly, a chair tips over.", "fast push-in with a hard camera shake",
     "a loud whooshing wind like a big electric fan, papers flapping"),
 2: ("The four men raise their fists together and pump them once in sync, ready to play rock-paper-scissors, eyeing each other seriously.",
     "static, slight push-in", "a short clay shuffle, a tense beat"),
 3: ("The boss stares at his open palm and the others' scissors; his face darkens, the grey cotton storm cloud above him rumbles, "
     "the potted plant droops further, the other three freeze and sweat.", "slow push-in toward the boss", "a low thunder rumble, an awkward silence"),
 4: ("The three men bow even deeper toward the boss, holding out their fists respectfully; the boss nods proudly with arms crossed.",
     "static medium shot", "polite shuffling, a small cough"),
 5: ("The three men lean closer and closer toward the boss's clenched fist, eyes growing huge and focused, not blinking.",
     "slow push-in toward the fist", "a tense rising hum"),
 6: ("The manager slides the big magnifying glass along the boss's wrist; his glasses flash with a bright glint of light.",
     "slow push-in, slight tilt", "a tiny sparkling ding on the glint"),
 7: ("The assistant manager types furiously; the colorful bars on the laptop screen grow taller one by one; a stack of files wobbles.",
     "slow push-in toward the laptop", "fast keyboard clatter, a soft whoosh as the bars grow"),
 8: ("The boss polishes a golden fist trophy with a cloth, holds it up proudly and admires it, the rows of trophies gleaming.",
     "slow sideways dolly along the trophies", "a squeaky polishing sound, a soft sparkle"),
 9: ("The boss slowly narrows his eyes and slides them sideways toward the three smiling men behind him; their smiles freeze stiffly.",
     "slow push-in toward the boss's face", "a suspicious low string-like hum"),
 10: ("Alone in the room, the boss grins slyly, hides his hand behind his back and wiggles his eyebrows as if plotting.",
     "slow push-in", "a sneaky tiptoe-like plucking sound"),
 11: ("The four men slowly circle the table like a western duel, crouching, fists ready, sweat dripping, narrowed eyes.",
     "slow orbit around the table", "a whistling desert wind, a tumbleweed-like rustle"),
 12: ("The four clay hands rapidly switch between rock, paper and scissors shapes, each change copying the others, faster and faster.",
     "static top-down close-up", "quick clay squishing pops"),
 13: ("The hands move so fast they become smeared ghostly afterimages; papers start lifting off the table.",
     "static close-up with growing shake", "a rising buzzing whir"),
 14: ("The whirling hands blast a gale across the room: papers swirl, neckties stream sideways, the boss's side hair is blown flat, "
      "everyone squints against the wind.", "static wide shot with shake", "a roaring wind like a giant fan, papers flapping"),
 15: ("The camera on the tripod slowly turns toward the table; the four men lean in and squint at the monitor together.",
      "slow push-in toward the monitor", "a camera motor whir and a shutter-like click"),
 16: ("The frozen frame on the monitor flickers forward one frame at a time, but all four hands stay in the same scissors shape; "
      "the four men's jaws drop lower and lower.", "slow push-in toward the four faces", "button clicks, a monitor buzz"),
 17: ("The junior hands out the bright knitted mittens one by one; the boss holds his up, puzzled.",
      "static medium shot", "soft woolly rustling"),
 18: ("The four mitten fists bump together again and again in the middle of the table, a puff of lint each time, faces growing frustrated.",
      "static, slight push-in", "soft muffled woolly thumps, repeated"),
 19: ("In the dim lamp light the dozing assistant manager sways, his bare hand slowly opening into a flat palm; the others gasp and lean back.",
      "slow push-in toward his opening hand", "a soft snore, then a collective gasp"),
 20: ("Morning sunlight slowly fills the room; the exhausted men slump over their steaming bowls of hangover soup, steam rising.",
      "slow push-in", "morning birds chirping, a soft slurp"),
 21: ("Confetti and streamers keep raining down while the four exhausted men silently eat their soup with deadpan faces, not reacting at all.",
      "very slow push-in, then hold", "a party popper bang, a short tinny fanfare, then quiet slurping"),
}
json.dump({str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()},
          open(os.path.join(HERE, "prompts_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# cut_plan: 컷 끝 = 다음 컷 첫 줄의 시작 (훅은 2줄 시작에서 바로 끊김), 마지막 = 해설 끝
T = json.load(open(os.path.join(ROOT, "full/audio/timing.json"), encoding="utf-8"))
TOTAL = 50.65
cuts = [(i, i, i) for i in range(1, 21)] + [(21, 21, 22)]
plan, prev = [], 0.0
for k, (n, a, b) in enumerate(cuts):
    # 컷 끝은 다음 줄 시작 0.05초 전: 같은 프레임이면 한 단어짜리 자막('과장님은'·'축하합니다')이 1프레임만 뜨고 꺼짐 (12-10 검수)
    end = T[cuts[k + 1][1] - 1]["start"] - 0.05 if k + 1 < len(cuts) else TOTAL
    plan.append({"cut": n, "lines": [a, b], "start": round(prev, 2), "end": round(end, 2), "dur": round(end - prev, 2),
                 "gen": 4 if n == 20 else 3})
    prev = end
json.dump(plan, open(os.path.join(ROOT, "full/cut_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(A), "prompts;", "max dur", max(p["dur"] for p in plan))
