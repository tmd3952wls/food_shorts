"""호빵 v2(C안) 컷 이미지 프롬프트 → prompts.json / flow_scenes.json (Flow 이미지 Nano Banana 3, 0크레딧). 대본: hoppang/대본_v2_호빵만드는법.md"""
import json, os
PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, warm cozy lighting. ")
FACTORY = ("Inside a small cardboard steamed-bun factory: giant stacked round steel steamers puffing white steam, cardboard walls, "
           "little conveyor belts and trays of glossy white round steamed buns. ")
STREET = ("A snowy winter street of little cardboard shops with cotton-wool snow, warm window lights, a small cardboard convenience "
          "store with a glass steamer case of white buns. ")
FAT = ("Every man is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, "
       "googly clay eyes. ")
BUN = "glossy white round Korean steamed bun (hoppang) as big as a fist"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt and red necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt and yellow necktie)"
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
C = "the customer (very fat clay man in a brown winter coat, red knitted beanie and red-white striped scarf)"
POST = " Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin."
S = [
 ("01", "1 훅 팥 화산", STREET + f"Close-up of {C} who has just bitten into a {BUN}: the red bean filling erupts out of the bite like a volcano "
  "of glowing molten lava, white steam shooting out of his mouth and both ears like a steam train, eyes bulging, sweat drops flying. " + FAT),
 ("01b", "1 훅B 찜기 폭발", FACTORY + f"A giant steamer lid blasts open with an explosion of white steam and hundreds of {BUN}s pop up into the air at once, "
  f"{F}, {D} and {M} blown backwards in surprise. " + FAT),
 ("02", "2 찜기", FACTORY + f"{F} proudly lifts the lid of a huge steamer, clouds of steam revealing rows of {BUN}s. " + FAT),
 ("03", "3 속 팥 용암", f"Extreme macro close-up of a {BUN} torn in half on a cardboard table: fluffy white bread outside, the red bean paste "
  "inside glowing orange-red and bubbling like molten volcanic lava, tiny lava bubbles popping, heat shimmer."),
 ("04", "4 입천장 데임", STREET + f"A row of customers like {C}, each holding a bitten {BUN}, clutching their mouths and jumping in pain, "
  "steam puffing out of their mouths. " + FAT),
 ("05", "5 냉각 터널로", FACTORY + f"{BUN}s ride a conveyor belt into a cardboard cooling tunnel glowing icy blue with little spinning fans "
  f"and frost around its entrance, {M} watching. " + FAT),
 ("06", "6 서리 낀 호빵", FACTORY + f"At the exit of the icy blue cooling tunnel, {BUN}s come out covered in white frost and tiny icicles; "
  f"{M} touches one and shivers. " + FAT),
 ("07", "7 안 사 감", STREET.replace("A snowy winter street of little cardboard shops with cotton-wool snow, warm window lights, a", "Inside a")
  + f"{C} pokes a frosty cold {BUN} at the counter and shakes his head with a disgusted face, pushing it away. " + FAT),
 ("08", "8 공장장 칠판", FACTORY + f"{F} stands at a small chalkboard pointing with a stick at a chalk drawing of a bun cross-section: red "
  "flame-colored outer ring and a calm blue center. " + FAT + "The chalkboard has only drawings, no writing."),
 ("09", "9 얼린 팥소", FACTORY + f"{M} carefully places frozen icy red bean balls, covered in blue frost crystals, onto flat white dough "
  "circles, cold mist drifting from the balls. " + FAT),
 ("10", "10 이가 딱", STREET + f"{C} bites into a {BUN} and his teeth clank on a hard frozen red bean ice core: the cross-section shows a solid "
  "ice center with icicles, a little spark flies from his teeth, his eyes wide in shock. " + FAT),
 ("11", "11 대리 초시계", FACTORY + f"{D} stands in front of a big steaming steamer holding a huge silver stopwatch, serious determined face. " + FAT),
 ("12", "12 꺼냈다 넣었다", FACTORY + f"{D} frantically pulls a {BUN} out of the steamer and puts it back again and again, his arms "
  "blurred into many arms with motion blur, steam everywhere. " + FAT),
 ("13", "13 얼음 vs 용암", FACTORY + f"Two {BUN}s side by side on a tray: the left one encased in ice with icicles and frost, the right one "
  f"erupting like a tiny red lava volcano; {D} stands between them, sweating. " + FAT),
 ("14", "14 아주 작은 틈", FACTORY + f"Close-up of {D} holding up his thumb and index finger with a tiny gap between them, squinting with intense "
  "eyes. " + FAT),
 ("15", "15 공장장 결의", FACTORY + f"{F} clenches his fist with fierce determination, a dramatic glint in his eye, steam swirling behind him. " + FAT),
 ("16", "16 호빵 대포", FACTORY + f"A giant shiny clay cannon is installed right next to the steamer, its barrel loaded with a {BUN}, "
  f"{F} and {D} patting it proudly. " + FAT),
 ("17", "17 막내 조준 발사", FACTORY + f"{M} aims through a brass telescope sight mounted on the giant cannon pointed out of an open "
  "factory window; the cannon fires with a big puff of white smoke. " + FAT),
 ("18", "18 하늘 나는 호빵", f"A {BUN} flies across a pale winter sky high above a little snowy cardboard town, leaving a long curly white "
  "steam trail behind it, cotton-wool clouds."),
 ("19", "19 바람에 식음", f"Close-up of a flying {BUN} in mid-air with cartoon wind streaks rushing past it, its steam blown away "
  "behind it as it cools, snowflakes swirling, cotton-wool clouds."),
 ("20", "20 입에 쏙", STREET + f"{C} stands in the street with his mouth wide open and a {BUN} flying straight into his mouth, a perfect "
  "landing, his eyes closing with bliss. " + FAT),
 ("21", "21-22 축하", STREET + f"Colorful confetti, streamers and party poppers rain down on {C}, who stands with a whole {BUN} stuck in "
  "his mouth, eyes closed, a blissful satisfied face, snowflakes and confetti mixing. " + FAT),
]
out = [{"key": k, "note": n, "prompt": PRE + body + POST} for k, n, body in S]
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump([{"type": "image", "prompt": o["prompt"]} for o in out], open(os.path.join(here, "flow_scenes.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(out), "prompts")
