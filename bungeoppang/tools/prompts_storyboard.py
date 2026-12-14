"""붕어빵 v2(A안) 컷 이미지 프롬프트 → prompts.json / flow_scenes.json (Flow 이미지 Nano Banana 3, 0크레딧). 대본: bungeoppang/대본_v2_붕어빵만드는법.md"""
import json, os
PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, warm cozy lighting. ")
FACTORY = ("Inside a small cardboard fish-shaped-pastry factory: a big round rotating cast-iron griddle carousel with dozens of "
           "black fish-shaped waffle molds, little gas flames under it, cardboard walls, trays of golden fish-shaped pastries. ")
STREET = ("A snowy winter alley of little cardboard shops with cotton-wool snow and warm window lights, in front of a small cardboard "
          "street stall selling golden fish-shaped pastries, a cast-iron fish mold griddle steaming on the stall. ")
FAT = ("Every man is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, "
       "googly clay eyes. ")
BUN = "golden-brown crispy fish-shaped Korean pastry (bungeoppang) the size of a hand, with a fish head, fins, scales pattern and a tail"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt and red necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt and yellow necktie)"
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
C = "the customer (very fat clay man in a brown winter coat, red knitted beanie and red-white striped scarf)"
CROWD = "other very fat clay customers in colorful knitted hats, scarves and winter coats"
POST = " Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin."
S = [
 ("01", "1 훅 틀 열리며 펄떡", FACTORY + f"Dozens of cast-iron fish molds on the rotating griddle all snap open at once and dozens of golden-brown crispy fish-shaped Korean pastries (bungeoppang) leap "
  f"out into the air flapping like live fish, crumbs and steam flying, {F} and {M} jumping back in surprise. " + FAT),
 ("02", "2 반죽·팥", FACTORY + f"{M} pours pale batter from a big kettle into an open fish mold and drops a spoonful of dark red bean paste "
  "into the middle. " + FAT),
 ("03", "3 가운데만 팥", f"Extreme macro close-up of a {BUN} cut open lengthwise on a cardboard table: a fat lump of dark red bean paste "
  "only in the belly, the head and the tail completely empty bread, warm steam rising."),
 ("04", "4 꼬리 빵만", STREET + f"{C} has just bitten off the tail of a {BUN} and stares at the empty bread inside with a deeply "
  "disappointed, deadpan face. " + FAT),
 ("05", "5 팥 펴 넣기", FACTORY + f"{D} carefully spreads dark red bean paste in a long thin line from the head to the tail of an open fish "
  "mold with a little spatula, very serious face. " + FAT),
 ("06", "6 뒤집자 쏠림", FACTORY + f"Close-up of a cast-iron fish mold being flipped over on the griddle, with a cutaway cross-section view "
  "showing the red bean paste sliding back into the middle of the fish, steam puffing. "),
 ("07", "7 공장장 번뜩", FACTORY + f"{F} snaps his fingers with a bright idea face, raising one eyebrow, holding a {BUN}. " + FAT),
 ("08", "8 두 줄", STREET + f"In front of the stall, two separate lines of customers ({C} at the front of one line, {CROWD}); on the snowy "
  "ground in front of the left line is a mat with a painted fish head, in front of the right line a mat with a painted fish tail. " + FAT),
 ("09", "9 각자 행복", STREET + f"Two customers side by side: one bites the head of his {BUN}, the other bites the tail of his, both bites "
  "full of dark red bean paste, both with blissful happy faces. " + FAT),
 ("10", "10 반으로 쩍", STREET + f"{C} tears a {BUN} in half right through the middle with both hands, dark red bean paste stretching, "
  f"and {CROWD} around him gasp in shock with wide eyes. " + FAT),
 ("11", "11 세 번째 줄", STREET + f"{M} unrolls a third mat on the snowy ground painted with a fish cut in half, a new third line of "
  f"customers forming behind it. " + FAT),
 ("12", "12 지느러미·입술파", STREET + f"A row of {CROWD}, each holding a {BUN} up to his mouth ready to bite a different strange spot: one "
  "the side fin, one the back fin, one the fish's lips. " + FAT),
 ("13", "13 열두 줄", "High-angle bird's-eye view of a snowy cardboard alley completely packed with twelve long parallel lines of tiny very "
  "fat clay customers in colorful hats, all leading to one small fish-pastry street stall, cotton-wool snow."),
 ("14", "14 붕어 그림판", FACTORY + f"{F} proudly holds up a big cardboard board with a large painted picture of a fish-shaped pastry, "
  "with no writing. " + FAT),
 ("15", "15 스티커 주문서", STREET + f"{C} sticks a round red dot sticker onto a paper order form showing only a drawing of a fish-shaped "
  f"pastry, while {D} holds a clipboard beside him. " + FAT + "The paper has only a drawing, no writing."),
 ("16", "16 마음 바뀜", STREET + f"{C} about to bite the tail of a {BUN} but suddenly turning it around toward the head, a torn indecisive "
  "face, eyes darting. " + FAT),
 ("17", "17 주문서 더미", FACTORY + f"A huge mountain of paper order forms with fish drawings piled on a desk, {D} buried underneath with only "
  "one hand and his yellow necktie sticking out. " + FAT + "The papers have only drawings, no writing."),
 ("18", "18 빈 붕어빵", FACTORY + f"{F} breaks open a {BUN} that is completely empty inside with no filling, nodding with a firm decided "
  "face, rows of plain empty fish pastries behind him. " + FAT),
 ("19", "19 팥 소스 통", STREET + f"On the stall counter, a {BUN} lies next to a small round cup of warm glossy dark red bean paste dip, "
  "steam rising from the dip like a dipping sauce."),
 ("20", "20 팥 찍먹", STREET + f"{C} dips the tail of a {BUN} into a cup of dark red bean paste dip and takes a bite with an ecstatic blissful "
  "face, eyes closed. " + FAT),
 ("21", "21-22 축하", STREET + f"Colorful confetti, streamers and party poppers rain down on {C}, who stands holding a {BUN} in one hand and "
  "a cup of red bean paste dip in the other, a proud blissful face, snowflakes and confetti mixing. " + FAT),
]
out = [{"key": k, "note": n, "prompt": PRE + body + POST} for k, n, body in S]
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump([{"type": "image", "model": "Nano Banana 3", "max_credits": 0, "download_quality": "original", "prompt": o["prompt"]} for o in out],
          open(os.path.join(here, "flow_scenes.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(out), "prompts")
