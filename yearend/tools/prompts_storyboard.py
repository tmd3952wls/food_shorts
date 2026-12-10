"""송년회 장기자랑 v2 컷 이미지 프롬프트 → prompts.json / flow_scenes.json (Flow 이미지, 0크레딧). 대본: yearend/대본_v2_송년회장기자랑안하는법.md"""
import json, os

PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, warm cozy lighting. ")
OFFICE = "A small cardboard-box office with corrugated cardboard walls, popsicle-stick desks and a green felt pinboard. "
GYM = ("A huge cardboard gymnasium decorated for a year-end company party: a small stage with a red felt curtain, colorful paper "
       "garlands and string lights, endless rows of little folding chairs. ")
FAT = ("Every man is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, "
       "googly clay eyes. ")
B = "the boss (very fat bald clay man with a little gray side hair, the biggest belly, white shirt, red necktie)"
G = "the manager (very fat clay man with thick black-rimmed glasses, short black hair, white shirt, blue necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white shirt, yellow necktie)"
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
N = "new hires (identical very fat young clay men in plain black suits and white shirts with no necktie, short black hair)"
POST = " Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin."

S = [
    ("01", "1 훅A 신입 쏟아짐", f"Wide shot from inside a cardboard office lobby: hundreds of {N} burst through the front glass door like a "
     "tidal wave, the cardboard door frame bending, papers and potted plants flying, an avalanche of chubby bodies. " + FAT),
    ("01b", "1 훅B 체육관 난장판", GYM + f"Dozens of {N} perform all at once on the stage: one sings into a microphone, one pulls a rabbit "
     "from a hat, one jump-ropes, one juggles, sparklers and confetti cannons exploding, spotlights crossing wildly. " + FAT),
    ("02", "2 막내 달력 보고 떪", OFFICE + f"{M} stands in front of a wall calendar where one day is covered in sparkly party stickers, "
     "trembling with fear, sweat drops flying. " + FAT),
    ("03", "3 셋이 막내 가리킴", OFFICE + f"{B}, {G} and {D} all point their fingers at {M} at the same time; the junior gasps, shocked. " + FAT),
    ("04", "4 막내 결의", OFFICE + f"Close-up of {M} clenching his fist with burning determined eyes, a dramatic glint in his eye. " + FAT),
    ("05", "5 막내 면접 악수", OFFICE + f"{M} sits behind a small interview desk and shakes hands with one of the {N}. " + FAT),
    ("06", "6 신입이 또 뽑음", OFFICE + f"Right next to that desk, the new hire in a black suit is already sitting at his own interview desk "
     f"shaking hands with another of the {N}, while {M} watches in the background. " + FAT),
    ("07", "7 악수 도미노", OFFICE + f"A long diagonal chain of interview desks stretching into the distance: each of the {N} shakes hands "
     "with the next new hire, like dominoes. " + FAT),
    ("08", "8 사무실 꽉 참", f"Exterior of a small cardboard office building packed to bursting with {N}: chubby arms and legs stick out of "
     "every window, the walls bulge. " + FAT),
    ("09", "9 부장 감격", OFFICE + f"{B} weeps tears of joy and hugs a crowd of {N} with his arms spread wide, sparkles around him. " + FAT),
    ("10", "10 층 올라감", f"Exterior: a little cardboard office building as two new cardboard floors are stacked on top by giant clay hands, "
     f"{B} proudly watching from the street below with arms crossed. " + FAT),
    ("11", "11 체육관", GYM + f"Wide shot, {B} stands proudly in the middle of the vast empty gym with arms spread. " + FAT),
    ("12", "12 누가 막내?", OFFICE + f"Dozens of identical {N} look at each other confused, shrugging, pointing at one another. " + FAT),
    ("13", "13 끝없는 대기 줄", GYM + f"An endless line of {N} waits beside the stage, the line snaking out through the gym door and beyond. " + FAT),
    ("14", "14 줄 맨 끝 막내", GYM + f"At the very end of the endless waiting line stands {M}, small and alone, looking at the distant stage "
     "with hope. " + FAT),
    ("15", "15 무대 장기자랑 연속", GYM + f"On the stage, {N} perform one after another: a singer, a magician, a jump-roper, a dancer, motion "
     "blur suggesting fast changes. " + FAT),
    ("16", "16 다들 졸음, 사회자 목", GYM + f"The audience of {N} dozes off in their chairs, heads drooping, and an MC on stage grabs his "
     "throat with a hoarse face. " + FAT),
    ("17", "17 부장 퉁퉁 부은 손", GYM + f"Close-up of {B} sitting in the front row, clapping, his hands swollen to twice their size like "
     "puffy bread rolls, bright red. " + FAT),
    ("18", "18 막내 마이크", GYM + f"{M} stands alone in the center of the stage under a single spotlight holding a microphone, terrified, "
     "the gym dark. " + FAT),
    ("19", "19 자정 새해 불꽃", GYM + f"A big round cardboard wall clock above the stage with both hands pointing straight up at twelve, "
     f"New Year fireworks bursting through the gym windows, {M} frozen with the microphone. " + FAT + "The clock face has only tick marks, no numbers."),
    ("20", "20 조명 꺼짐", GYM + f"An MC quietly takes the microphone away from {M}; the stage lights switch off one by one, the junior "
     "stands blank-faced. " + FAT),
    ("21", "21-22 축하 꽃가루", GYM + f"Colorful confetti, streamers and party poppers rain down on the dark stage while {M} stands frozen "
     "with an empty hand still raised as if holding a microphone, deadpan stunned face. " + FAT),
]

out = [{"key": k, "note": n, "prompt": PRE + body + POST} for k, n, body in S]
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump([{"type": "image", "prompt": o["prompt"]} for o in out], open(os.path.join(here, "flow_scenes.json"), "w", encoding="utf-8"),
          ensure_ascii=False)
print(len(out), "prompts")
