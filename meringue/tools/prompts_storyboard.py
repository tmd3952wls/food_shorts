"""머랭롤(유행 끝 편) 컷 이미지 프롬프트 → img_jobs.json (flowgen_factory.js 이미지 모드, Nano Banana 3, 0크레딧). 대본: meringue/대본_v2"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, bright warm studio lighting. ")
FACTORY = ("Inside a small cardboard dessert factory: giant steel mixing bowls with whisks, a cardboard oven, a long table for rolling cakes, "
           "towers of cardboard egg crates, cardboard walls. ")
STREET = "A winter street of little cardboard shops and a cute cardboard cafe with a striped awning, cotton-wool snow on the roofs. "
YARD = "The backyard of the small cardboard dessert factory. "
FAT = "Every person is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, googly clay eyes. "
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
G = "the girlfriend (very fat young clay woman in a fluffy sky-blue knit sweater, a short black bob haircut and a red hairband)"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt and red necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt and yellow necktie)"
ROLL = "a meringue roll cake (a log of crisp lightly browned meringue sheet rolled in a spiral around white whipped cream and red strawberries)"
YOLK = "glossy bright orange-yellow liquid egg yolk"
WHITE = "clear glossy runny raw egg white"
CAST = "golden rectangular castella sponge loaves with dark brown tops"
TART = "Portuguese egg tarts with flaky pastry shells and glossy yellow custard with caramelized brown spots"
ONLY = "Only the people named in this description appear; there are no other workers or people anywhere in the scene. "
POST = " Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin."
S = [
 ("01", "1 훅 노른자 쓰나미", FACTORY + f"Epic disaster action shot: the big cardboard front gate of the factory bursts open and a gigantic tsunami wave of {YOLK} "
  f"crashes in, {F} and {D} tumbling head over heels in the yolk wave, and on top of the wave crest {M} surfs standing on a giant steel whisk "
  f"like a surfboard, holding {ROLL} high above his head with one hand, a heroic screaming face, broken white eggshells flying through the air "
  "like fireworks, yolk splashes everywhere, motion blur. " + FAT),
 ("02", "2 핸드폰 들이밂", STREET + f"In front of the cafe, {G} shoves her phone right in front of the face of {M}; the phone screen shows a photo of {ROLL}; "
  f"{M} clenches his fist with a determined face. " + FAT),
 ("03", "3 뿔 머랭", FACTORY + f"{M} holds a giant steel bowl upside down above his head and the stiff white meringue inside does not fall out at all, "
  "sharp glossy white meringue peaks pointing down, a big whisk in his other hand, a proud surprised face, a small bag of sugar nearby. " + FAT),
 ("04", "4 돌돌 말기", FACTORY + f"On the long table {M} rolls up a thin lightly browned baked meringue sheet covered with whipped cream and red strawberries, "
  "rolling it with the parchment paper into a spiral log, concentrated tongue sticking out. " + FAT),
 ("05", "5 노른자 양동이", FACTORY + f"A corner of the factory packed with dozens of steel buckets all overflowing with {YOLK}, yolk spilling across the floor; "
  f"{M} stands in the yolk puddle staring blankly, a mountain of broken eggshells behind. " + FAT),
 ("06", "6 삽으로 카스텔라", FACTORY + f"{F} shovels {YOLK} with a big shovel into rectangular wooden castella molds, behind him a tall stack of {CAST}. " + FAT),
 ("07", "7 흰자 양동이", FACTORY + f"The opposite corner of the factory: dozens of steel buckets overflowing with {WHITE}, slippery egg white spilling across the floor; "
  f"{F} frozen with a stiff shocked face, holding a castella loaf. " + FAT),
 ("08", "8 머랭롤 라인", FACTORY + f"In the center foreground {M} (clearly wearing his white mesh hairnet cap) rolls meringue roll cakes at a frantic speed next to a fast conveyor belt line of dozens of meringue roll cakes rushing by; "
  f"in the foreground the yolk buckets overflow again with {YOLK}. " + FAT),
 ("09", "9 오븐 두 대", FACTORY + f"Two cardboard ovens side by side pumping out {CAST}, {F} stacking loaves; in the foreground the egg white buckets "
  f"overflow again with {WHITE}. " + FAT),
 ("10", "10 공장 전경", "High top-down bird's-eye view of a huge cardboard dessert factory floor: an endless white conveyor line of meringue roll cakes "
  "and an endless yellow conveyor line of castella loaves weaving and interlocking like a giant maze, tiny clay workers running everywhere, "
  "mountains of egg crates. " + FAT),
 ("11", "11 꿈에서도 달걀", f"A tiny cardboard bedroom at night, {M} asleep in bed in pajamas and his hairnet cap, eyes closed, still making egg-cracking "
  "hand motions in the air above the blanket, a thought bubble made of clay above his head full of cracking eggs. " + FAT),
 ("12", "12 대리 쓰러짐", FACTORY + f"{D} lies flat on his back spread-eagle on the floor between a bucket of {YOLK} and a bucket of {WHITE}, "
  "a clipboard and a pencil flying from his hands, swirly dizzy eyes. " + FAT),
 ("13", "13 노른자 산 붕괴", YARD + f"A gigantic mountain of {YOLK} taller than the factory collapses and slumps over the small cardboard factory building "
  "like a huge wobbly avalanche, the factory roof disappearing under the yellow flood, eggshells tumbling down. Wide dramatic shot."),
 ("14", "14 노른자 헤엄", f"The inside of the factory flooded to the ceiling lamps with a sea of {YOLK}; {M} doggy-paddles through the yolk sea with only his head "
  f"above the surface, holding {ROLL} high above his head with one hand, floating eggshells and castella loaves around him. " + FAT),
 ("15", "15 눈길 질주", STREET + f"{M} completely covered in dripping {YOLK} sprints at full speed down the snowy street, hugging a clear plastic cake box "
  f"with {ROLL} inside tightly to his chest, yolk drops flying behind him, determined face. " + FAT),
 ("16", "16 빈 줄", STREET + f"In front of the cafe a long line of red velvet queue barriers stands completely empty, a single empty meringue roll cake box "
  "tumbles along the ground in the wind, a lonely dry leaf, no people at all."),
 ("17", "17 싫다고 함", STREET + f"{G} crosses her arms and turns her head sharply away with a bored disgusted face; {M} stands in front of her covered in yolk, "
  f"holding {ROLL} out with both hands, the roll cake drooping sadly, a shocked face. " + FAT),
 ("18", "18 에그타르트 사진", STREET + f"{G} shoves her phone in front of {M}'s face; the phone screen shows a photo of {TART}; {M}'s googly eyes spin and "
  "shake wildly in panic, sweat drops flying. " + FAT),
 ("19", "19 에그타르트 들고 질주", STREET + f"{M} completely covered in dripping {YOLK} sprints at full speed down the snowy street toward the camera, holding a big "
  f"steaming baking tray full of freshly baked {TART} out in front of him with both hands, yolk drops flying behind him, a hopeful determined face. He wears white work trousers and black shoes. " + FAT),
 ("20", "20 머랭롤 다시 유행", STREET + f"In front of the cafe, {G} holds up her phone; the phone screen shows a photo of {ROLL}; behind her a very long "
  "queue of many different chubby clay customers (all with different hair, coats and colors) lines up again at the cafe, several of them holding meringue roll cakes; "
  f"in the foreground {M}, covered in yolk, stands frozen holding a tray of {TART} that tilts down, his jaw dropped wide open in shock. " + FAT),
]
REDO = {"04", "05", "06", "08", "09", "19"}
out = [{"key": k, "note": n, "prompt": PRE + body + (ONLY if k in REDO else "") + POST} for k, n, body in S]
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
jobs = [{"kind": "image", "prompt": o["prompt"], "out": f"{ROOT}/storyboard_v1/scene-{o['key']}.jpeg".replace("\\", "/")} for o in out]
json.dump(jobs, open(os.path.join(HERE, "img_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "prompts")
