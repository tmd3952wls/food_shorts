"""머랭롤 원가 편 컷 이미지 프롬프트 24장 → img_jobs.json (flowgen_factory.js 이미지 모드, Nano Banana 3, 0크레딧).
대본: meringue_cost/대본_v1_머랭롤원가.md (고속 카메라 컷 전환 + 원가 해부 포맷)
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, bright warm studio lighting. ")
FACTORY = ("Inside a small cardboard dessert factory kitchen: stainless steel mixing bowls, a cardboard oven, a long wooden worktable, "
           "cardboard walls. ")
CAFE = "Inside a cute miniature cardboard dessert cafe counter with warm glass display case and pastel cardboard walls. "
FAT = "Every person is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, googly clay eyes. "
M = "the junior (very fat young clay man wearing a white mesh hairnet cap and a white work coat)"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt and red necktie)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt and yellow necktie)"
ROLL = "a strawberry meringue roll cake slice (a crisp lightly browned meringue shell rolled in a spiral around fluffy white whipped cream and glossy red strawberries)"
YOLK = "glossy bright orange-yellow raw egg yolks"
ONLY = "Only the people named in this description appear; there are no other workers or people anywhere in the scene. "
NO_TEXT = "Any digital scale screen, calculator, receipt, carton or meter must be completely blank with zero numbers, zero letters, and zero logos. "
POST = " Absolutely no text, letters, numbers, or logos anywhere. All humans have the same plain peach-beige clay skin."

S = [
    ("01", "1 훅 머랭롤 폭발 매크로",
     "Extreme macro close-up food explosion shot on a studio worktable: a shiny silver bread knife slices right down the middle of a giant crisp strawberry meringue roll cake, "
     "crunchy meringue shell shards, thick white whipped cream and juicy red strawberry chunks bursting dramatically outward toward the camera with dynamic motion energy, no people at all."),

    ("02", "2 영수증 경악 막내",
     CAFE + f"Close-up front shot: {M} holds a very long blank white paper receipt stretching down to the floor with both hands, his jaw dropped wide open and googly eyes bulging in total shock; "
     f"in the background behind him, {F} cheerfully stuffs an entire {ROLL} into his mouth at once. " + FAT + ONLY),

    ("03", "3 돋보기 막내와 계량 장비",
     FACTORY + f"Dramatic low-angle table shot: {M} holds a big magnifying glass up to one eye with a fierce intense detective glare, slamming a kitchen scale with a blank screen, "
     "a big whisk, and a chunky plastic calculator with blank buttons onto the wooden table. " + FAT + ONLY),

    ("04", "4 탑뷰 머랭롤 분해 수술",
     "Direct 90-degree top-down flat-lay shot over a clean stainless steel tray on the worktable: two chubby clay hands (wearing white coat sleeves) using metal chopsticks to neatly dissect "
     "a meringue roll cake into three separate rows — crunchy baked meringue crust pieces on the left, mounds of white whipped cream in the center, and bright red strawberries on the right. No faces visible."),

    ("05", "5 대리 30구 계란판 돌진",
     FACTORY + f"Dynamic wide shot: {D} bursts into the kitchen sprinting forward while holding a huge cardboard 30-egg carton tray high above his head with both hands, "
     "sweat drops flying, energetic chaotic entrance. " + FAT + ONLY),

    ("06", "6 탑뷰 달걀 5개 연속 깨기",
     "Top-down close-up action shot looking straight into a large shiny steel mixing bowl: five white clay eggs cracking open in mid-air in a row above the bowl, "
     "clear glossy raw egg whites streaming down into the bowl like little waterfalls, broken shells flying outward, no people."),

    ("07", "7 노른자 5개와 공장장 한숨",
     FACTORY + f"Low-angle side shot: in the sharp foreground sits a clear glass bowl holding five huge glossy bright orange-yellow raw egg yolks jiggling lonely together; "
     f"in the background {F} crosses one arm and presses his palm to his forehead letting out a heavy tired sigh. " + FAT + ONLY),

    ("08", "8 막내 계산기 탕탕 클로즈업",
     FACTORY + f"Tight front close-up: {M} aggressively slams the buttons of a chunky gray clay calculator (completely blank buttons and blank screen) with his chubby finger, "
     "a dead-serious intense expression and furrowed eyebrows, tiny plasticine sparks of determination. " + FAT + ONLY),

    ("09", "9 속사포 백설탕 폭포 매크로",
     "Extreme macro close-up action shot: a gleaming waterfall of sparkling white granulated sugar pours rapidly from a scoop into a steel mixing bowl filled with glossy egg whites, "
     "tiny white sugar crystals splashing and catching warm studio light, no people."),

    ("10", "10 속사포 옥수수전분 연기 매크로",
     "Extreme macro close-up action shot: a metal mesh sieve shakes vigorously above a glossy white meringue bowl, sending a dramatic puff and cloud of ultra-fine white cornstarch powder "
     "billowing down like soft white smoke, no people."),

    ("11", "11 속사포 레몬즙 방울 매크로",
     "Extreme macro close-up shot: two chubby clay fingers squeeze a bright yellow cut lemon half directly above fluffy white meringue peaks, three shiny golden lemon juice droplets "
     "falling in mid-air and making tiny ripples on the meringue surface."),

    ("12", "12 머랭 뿔 휘핑과 오븐 굽기",
     FACTORY + "Dynamic angled kitchen shot: in the left foreground a heavy whisk spins fast inside a giant steel bowl creating tall glossy pointed white meringue peaks; "
     "on the right side an open glowing warm cardboard oven shows a thin rectangular meringue sheet puffing up lightly golden brown on parchment paper, no people."),

    ("13", "13 시트 번쩍 막내와 경악 공장장",
     FACTORY + f"Medium two-shot: {M} holds a thin flat golden-brown baked meringue sheet up high with both hands with a stunned deadpan face; "
     f"right beside him {F} stares at the thin sheet with huge popping googly eyes and jaw dropped open in disbelief. " + FAT + ONLY),

    ("14", "14 대리 거대 생크림팩 등장",
     FACTORY + f"Low-angle comedy shot: {D} dramatically struts forward hugging a comically giant white-and-blue striped dairy heavy cream carton (completely blank with no text or logos) "
     f"as tall as his belly; in front of him {M} shakes his head and wags one chubby finger seriously. " + FAT + ONLY),

    ("15", "15 속사포 생크림 콸콸 매크로",
     "Extreme macro close-up shot: thick rich glossy white heavy whipping cream pours heavily in a smooth curling ribbon from a blue-and-white blank carton into a cold steel mixing bowl, "
     "creamy swirls and droplets splashing up, no people."),

    ("16", "16 속사포 마스카포네 스쿱 매크로",
     "Extreme macro close-up shot: a shiny silver spoon drops a thick, velvety ivory-white scoop of rich mascarpone cheese plopping right into a bowl of fluffy white whipped cream, "
     "soft creamy ridges rippling outward, no people."),

    ("17", "17 겨울 딸기 꼭지 핀셋 매크로",
     "Extreme macro close-up shot: bright glossy deep-red winter strawberries sit on a clean white cutting board while silver metal tweezers held by chubby clay fingers "
     "precisely pinch and pluck off the bright green leafy stem of the center strawberry."),

    ("18", "18 속사포 딸기 저울 클로즈업",
     "Low macro close-up shot: three plump glossy bright red hull-removed strawberries land onto the silver pan of a miniature digital kitchen scale (completely blank dark screen, zero numbers), "
     "warm dramatic rim light making the red berries gleam like rubies, no people."),

    ("19", "19 속사포 전기 계량기 매크로",
     "Extreme macro close-up shot of a round vintage clay-and-glass analog electric power meter mounted on a cardboard wall (completely blank dial face, zero numbers or letters), "
     "a metallic spinning disc inside whirling super fast with tiny bright yellow clay lightning sparks around it, no people."),

    ("20", "20 머랭 시트 쩍 갈라짐 경고",
     "Top-down close-up disaster shot on the wooden worktable: chubby clay hands try to roll up a baked meringue sheet filled with whipped cream and red strawberries using parchment paper, "
     "and right across the middle the crisp golden meringue crust splits wide open with a jagged lightning-shaped crack and flying crumbs."),

    ("21", "21 완성 머랭롤 단면 매크로",
     FACTORY + f"Gorgeous cinematic close-up hero shot: on a small white ceramic plate in the sharp foreground sits a perfectly sliced {ROLL} glowing under warm golden spotlight, "
     f"showing the crisp golden crust, fluffy white cream spiral and bright red strawberry center; softly out of focus behind it {M} wipes big sweat drops from his forehead with huge relief. " + FAT + ONLY),

    ("22", "22 포장 박스 쏙 탑뷰",
     "Direct top-down close-up shot: a neat blank kraft brown cardboard dessert takeaway box lined with white parchment paper on the table, "
     f"one perfect {ROLL} nestled snugly inside as chubby clay hands fold the box lid down to close it. Completely blank box with no text or logos."),

    ("23", "23 공장장 기절과 대리 부채질",
     FACTORY + f"Medium wide comedy shot: {F} has fainted flat backward onto the floor with dizzy spinning spiral eyes and legs sticking up in shock; "
     f"kneeling right beside him {D} panics and frantically fans {F}'s face with a small blank cardboard fan. " + FAT + ONLY),

    ("24", "24 엔딩 막내 한입 정색 클로즈업",
     FACTORY + f"Tight straight-on front close-up portrait: {M} takes a huge crunchy bite out of a {ROLL}, a smudge of white whipped cream right on the corner of his mouth, "
     "staring deadpan and completely straight-faced directly into the camera lens. " + FAT + ONLY),
]

out = [{"key": k, "note": n, "prompt": PRE + body + " " + NO_TEXT + POST} for k, n, body in S]
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
jobs = [{"kind": "image", "prompt": o["prompt"], "out": f"{ROOT}/storyboard_v1/scene-{o['key']}.jpeg".replace("\\", "/")} for o in out]
json.dump(jobs, open(os.path.join(HERE, "img_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "prompts written to", HERE)
