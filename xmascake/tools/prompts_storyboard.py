"""크리스마스 케이크(남자친구 편) 컷 이미지 프롬프트 → img_jobs.json (flowgen_factory.js 이미지 모드, Nano Banana 3, 0크레딧). 대본: xmascake/대본_v2"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, warm cozy Christmas lighting. ")
FACTORY = ("Inside a small cardboard cake factory at night: big steel mixing bowls, whisks, a cardboard oven, a cake turntable, "
           "crates of red strawberries, piping bags, little Christmas fairy lights on cardboard walls. ")
STREET = "A snowy winter night street of little cardboard houses with cotton-wool snow, warm window lights and falling snowflakes. "
HOME = "A cozy little cardboard apartment living room at night with a tiny Christmas tree with fairy lights, a small round table. "
FAT = ("Every person is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, googly clay eyes. ")
B = "the boyfriend (very fat young clay man in a puffy red padded winter jacket and a green knitted beanie)"
G = "the girlfriend (very fat young clay woman in a fluffy pink knit sweater with two pigtails)"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt and red necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt and yellow necktie)"
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
BOX = "a white cardboard cake box tied with a red ribbon"
CAKE = "a round white whipped-cream Christmas cake topped with a ring of bright red strawberries"
POST = " Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin."
S = [
 ("01", "1 훅 빙판 질주", STREET + f"Dramatic action shot: {B} slides at full speed across an icy street on his belly-and-knees like a hero, holding {BOX} high "
  "above his head with both hands, snow spraying up in a big arc, huge colorful fireworks bursting in the night sky behind him, motion blur, "
  "an epic heroic determined face. " + FAT),
 ("02", "2 전화 경례", f"Split scene: on the left {G} lounges on a cardboard sofa talking on a phone; on the right {B} stands stiffly holding his phone "
  "to his ear and saluting with the other hand, very serious face. " + FAT),
 ("03", "3 빈 진열대", f"Inside a small cardboard bakery: completely empty glass display cases and empty cake shelves, {B} at the door staring in "
  "with despair, snow blowing in behind him. " + FAT),
 ("04", "4 공장 정문", STREET + f"{B} arrives panting in front of the big snow-covered gate of a small cardboard cake factory with a chimney puffing "
  "steam, his breath steaming, snow piled on his beanie. " + FAT),
 ("05", "5 앞치마·거품기", FACTORY + f"{F} silently hands a white apron and a big steel whisk to {B} with a stern deadpan face, {B} gulping nervously. " + FAT),
 ("06", "6 달걀 마흔 개", FACTORY + f"{B} wearing a white apron over his red jacket whisks frantically in a giant steel bowl of egg foam, his arm swollen huge "
  "like a balloon, dozens of empty broken eggshells piled up around the bowl, egg foam flying, sweating. " + FAT),
 ("07", "7 빵칼", FACTORY + f"A tall golden round sponge cake just out of the oven on a board, {D} hands a long serrated bread knife to {B}, "
  "{B} wearing a white apron. " + FAT),
 ("08", "8 미끄럼틀 빵", f"Close-up on a cardboard table: a round sponge cake cut into three badly slanted layers like a steep slide, a single red strawberry "
  f"sliding down the slanted top layer, {B}'s shaking hands holding the bread knife at the edge of frame."),
 ("09", "9 시럽 눈물", FACTORY + f"{B} brushes clear syrup onto a sponge cake layer with a pastry brush while big shiny tears drip from his eyes onto the "
  "cake, trembling lips. " + FAT),
 ("10", "10 돌림판·짤주머니", FACTORY + f"A sponge cake on a cake turntable, {M} hands a big white whipped-cream piping bag and a spatula to {B}. " + FAT),
 ("11", "11 빙글빙글", FACTORY + f"Chaos: {B} spinning around like a top faster than the cake turntable, whipped cream splattering everywhere on the walls, "
  f"the ceiling, his face and on {F} and {M}, motion swirl lines. " + FAT),
 ("12", "12 초콜릿 판", FACTORY + f"{B} sits at a table with a huge pile of broken failed chocolate plaques covered in messy squiggles, stuffing one into his "
  f"mouth, cheeks bulging, next to {CAKE}. " + FAT),
 ("13", "13 11시 반", FACTORY + f"{B} hugs {BOX} tightly to his chest with an exhausted face; behind him a round cardboard wall clock with only hands "
  "(no numbers on its face) pointing to half past eleven, a window showing a heavy snowstorm. " + FAT),
 ("14", "14 버스 끊김", STREET + f"{B} holding {BOX} stands alone at an empty snowy cardboard bus stop, the back of the last little clay bus driving away "
  "into the snowstorm, his mouth wide open in shock. " + FAT),
 ("15", "15 눈길 십 킬로", f"Wide shot of a long endless snowy country road at night winding over cotton-wool snow hills, tiny {B} trudging alone "
  f"through deep snow carrying {BOX} flat on his palms like a waiter's tray, snowstorm. " + FAT),
 ("16", "16 몸으로 지킴", STREET + f"{B} has fallen flat on his back in the snow, legs in the air, but {BOX} sits perfectly safe on top of his big round belly, "
  "his arms wrapped protectively around it, a relieved face. " + FAT),
 ("17", "17 사진 백 장", HOME + f"{CAKE} on the table; {G} leans over it taking photos with her phone from a weird angle; next to her stands {B} completely "
  "covered in snow like a snowman, icicles hanging from his eyebrows, shivering. " + FAT),
 ("18", "18 너 다 먹어", HOME + f"{G} pushes {CAKE} across the table toward {B} with one finger, turning her face away with a smug dieting look, "
  f"{B} staring at the cake in disbelief, snow melting off him. " + FAT),
 ("19", "19 울면서 먹기", HOME + f"{B} alone at the table eats a whole Christmas cake straight from the plate with a big spoon, whipped cream all over his "
  "face, crying huge tears and a runny nose, half the cake gone. " + FAT),
 ("20", "20 진짜 다 먹었냐", HOME + f"{G} stands with arms crossed glaring with a cold icy stare at an empty plate with only crumbs, {B} sitting with "
  "a cream-covered guilty face, a tiny dark cloud above. " + FAT),
 ("21", "21 축하 꽃가루", HOME + f"Colorful confetti, streamers and party poppers rain down everywhere on {B} who stands stunned in the middle of the "
  "room, cream on his face, golden sparkles. " + FAT),
 ("22", "22 현관 밖 혼자", STREET + f"{B} stands all alone outside a closed apartment front door in the falling snow holding an empty open cake box, "
  "a few confetti pieces still on his beanie and shoulders, a blank stunned face, the door shut behind him. " + FAT),
]
out = [{"key": k, "note": n, "prompt": PRE + body + POST} for k, n, body in S]
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
jobs = [{"kind": "image", "prompt": o["prompt"], "out": f"{ROOT}/storyboard_v1/scene-{o['key']}.jpeg".replace("\\", "/")} for o in out]
json.dump(jobs, open(os.path.join(HERE, "img_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "prompts")
