"""점심 메뉴 v3 컷 이미지 프롬프트 → prompts.json (Flow 이미지, 0크레딧). 대본: lunch/대본_v3_점심메뉴정하는법.md"""
import json, os

PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, warm cozy office lighting. ")
SET = ("A small cardboard-box office meeting room with corrugated cardboard walls, a popsicle-stick wooden meeting table, "
       "a green felt pinboard with colorful pins and a cardboard filing cabinet. ")
FAT = ("Every man is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, "
       "googly clay eyes. ")
B = "the boss (very fat bald clay man with a little gray side hair, the biggest belly, white shirt, red necktie)"
G = "the manager (very fat clay man with thick black-rimmed glasses, short black hair, white shirt, blue necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white shirt, yellow necktie)"
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
ALL = f"Four office men: {B}; {G}; {D}; {M}. "
POST = " Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin."

S = [
    ("01", "1 훅A 선풍기 손", SET + ALL + FAT + "They stand around the table playing rock-paper-scissors so furiously fast that their hands blur "
     "like spinning electric fan blades, papers blasting up into the air, neckties flying sideways in the wind, intense angry faces."),
    ("01b", "1 훅B 주먹 충돌", SET + ALL + FAT + "Close dramatic low angle over the table: four big clay fists slam together in the middle at the "
     "same moment, a burst of dust, sparks and flying papers, the four angry faces glaring behind their fists."),
    ("02", "2 가위바위보 준비", SET + ALL + FAT + "They stand around the table, each raising a fist ready to play rock-paper-scissors, "
     "eyeing each other seriously."),
    ("03", "3 부장 짐, 분위기 싸늘", SET + ALL + FAT + "The boss shows an open palm (paper) while the other three show scissors: the boss lost. "
     "His face is frozen sour, a small dark grey storm cloud of cotton hangs above his head indoors, a potted plant beside him wilts, "
     "the other three men freeze in terror with sweat drops."),
    ("04", "4 공손히 져 드림", SET + ALL + FAT + "The manager, the assistant manager and the junior bow deeply and politely toward the boss, "
     "holding out their fists respectfully with both hands, nervous sweat drops; the boss stands proudly with crossed arms."),
    ("05", "5 부장 손 관찰", SET + f"Close-up: {G}, {D} and {M} lean in and stare intensely at the clenched fist of {B}. " + FAT +
     "Their eyes are huge and focused."),
    ("06", "6 과장 돋보기 손목", f"Extreme close-up: {G} peers through a big magnifying glass at the wrist of {B}, studying the tiny wrist "
     "tendons, his glasses gleaming with a bright highlight. " + FAT + "Cardboard office background softly blurred."),
    ("07", "7 대리 엑셀 분석", f"{D} sits at a small desk typing furiously on a chunky clay laptop whose screen shows a colorful rising bar chart "
     "with no numbers, towers of old paper files stacked high around him. " + FAT + "Cardboard office background."),
    ("08", "8 3년 무패 트로피", f"{B} stands smugly beside his desk covered with rows of shiny golden fist-shaped trophies, polishing one with "
     "a cloth. " + FAT + "Cardboard office background."),
    ("09", "9 부장 눈치챔", f"Close-up of {B} narrowing his eyes suspiciously, side-eye glance, one eyebrow raised, "
     f"while behind him {G}, {D} and {M} smile too politely. " + FAT + "Cardboard office background."),
    ("10", "10 부장도 지려 함", SET + f"Medium shot of only one man: {B} stands alone in the empty meeting room, grinning slyly and hiding "
     "his hand behind his back, plotting. Nobody else is in the room. " + FAT),
    ("11", "11 모두 지려는 대결", SET + ALL + FAT + "A tense standoff like a western duel around the table: all four crouch slightly with fists "
     "ready, sweat dripping, narrowed eyes, dramatic lighting."),
    ("12", "12 손 모양 바뀜", "Close-up over the popsicle-stick table: four chubby clay hands in white shirt cuffs mid-change between rock, "
     "paper and scissors shapes, each hand in a different shape, motion lines. Cardboard background."),
    ("13", "13 손 잔상", "Close-up over the popsicle-stick table: four chubby clay hands moving so fast they leave multiple ghostly "
     "afterimages like a stop-motion smear, papers lifting off the table. Cardboard background."),
    ("14", "14 바람에 서류·머리카락", SET + ALL + FAT + "A strong wind blasts out from their whirling hands: papers fly everywhere, the boss's "
     "side hair stands straight sideways, neckties fly horizontally, the pinboard notes flap."),
    ("15", "15 초고속 카메라", SET + ALL + FAT + "A big clay high-speed camera on a tripod points at the table; the four men crowd around a "
     "chunky monitor, squinting seriously."),
    ("16", "16 판독: 넷 다 가위", "Close-up of a chunky clay computer monitor showing four chubby hands all making exactly the same "
     "scissors shape, a frozen frame. Behind the monitor stand exactly these four men staring open-mouthed: " + ALL + FAT +
     "No text on the screen."),
    ("17", "17 벙어리장갑", SET + f"{M} hands out thick knitted wool mittens in bright colors to {B}, {G} and {D}. " + FAT),
    ("18", "18 장갑 주먹만", SET + ALL + FAT + "All four wear thick knitted wool mittens in bright colors and bump their round mitten fists "
     "together in the middle of the popsicle-stick table, a tiny puff of lint, frustrated faces. Their white shirts and neckties are clearly visible."),
    ("19", "19 새벽 3시 대리 졸다 보", "The cardboard office meeting room at 3 a.m., dark except for one desk lamp. " + ALL + FAT +
     "Everyone wears knitted mittens except the assistant manager, who has dozed off standing, eyes closed, drool, his bare hand "
     "slowly opening into a flat palm (paper) while the other three hold fists (rock); the others gasp."),
    ("20", "20 아침 해장국", "The cardboard office meeting room at sunrise, golden morning light through the window. " + ALL + FAT +
     "Four exhausted men with dark circles under their eyes, messy hair and loosened neckties sit in front of four steaming "
     "black earthenware bowls of Korean hangover soup on the popsicle-stick table."),
    ("21", "21-22 축하 꽃가루", "The cardboard office meeting room in the morning. " + ALL + FAT + "Colorful paper confetti and streamers "
     "rain down from the ceiling and party poppers burst, while the four exhausted men with dark circles silently eat "
     "steaming Korean hangover soup from black earthenware bowls, deadpan faces."),
]

out = [{"key": k, "note": n, "prompt": PRE + body + POST} for k, n, body in S]
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump([{"type": "image", "prompt": o["prompt"]} for o in out], open(os.path.join(here, "flow_scenes.json"), "w", encoding="utf-8"),
          ensure_ascii=False)
print(len(out), "prompts")
