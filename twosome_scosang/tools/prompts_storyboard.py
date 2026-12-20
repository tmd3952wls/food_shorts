"""투썸 스초생 원가 편 컷 이미지 24장 + 썸네일 후보 2장 프롬프트 → img_jobs.json (Nano Banana 3, 0크레딧)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, bright warm studio lighting. ")
FACTORY = ("Inside a small cardboard dessert factory kitchen: stainless steel mixing bowls, a cardboard oven, a long wooden worktable, "
           "cardboard walls. ")
CAFE = "Inside a cozy miniature cardboard dessert cafe with a warm glass cake display case and holiday pine branches. "
FAT = "Every person is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, googly clay eyes. "
M = "the junior (very fat young clay man wearing a white mesh hairnet cap, a white work coat, dark navy work trousers and black shoes)"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt, red necktie, dark navy work trousers and black shoes)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt, yellow necktie, dark navy work trousers and black shoes)"
CAKE = ("a round dark chocolate strawberry cream whole cake (rich dark chocolate sponge coated in glossy dark chocolate ganache cream, "
        "packed tightly across the entire top with shiny bright red fresh strawberries, with tiny dark crispy chocolate crunch pearls inside the cream layers)")
ONLY = "Only the people named in this description appear; there are no other workers or people anywhere in the scene. "
NO_TEXT = "Any digital scale screen, calculator, receipt, carton, cake box, or meter must be completely blank with zero numbers, zero letters, and zero logos. "
POST = " Absolutely no text, letters, numbers, or logos anywhere. All humans have the same plain peach-beige clay skin."

S = [
    ("01", "1 훅 스초생 폭발 매크로",
     "Extreme macro close-up food explosion shot on a wooden studio table: a shiny silver cake knife slices right down the center of " + CAKE + ", "
     "juicy bright red strawberries, thick glossy dark chocolate cream swirls, and crunchy dark chocolate pearls bursting dramatically outward toward the camera with dynamic motion energy, no people at all."),

    ("02", "2 영수증 경악 막내",
     CAFE + f"Medium close-up shot: {M} holds a very long blank white paper receipt with both hands, his jaw dropped wide open and googly eyes bulging in total shock; "
     f"in the background behind him, {F} cheerfully takes a huge bite of a chocolate strawberry cake slice. " + FAT + ONLY),

    ("03", "3 막내 돋보기와 계량 장비",
     FACTORY + f"Dramatic low-angle table shot: {M} holds a big magnifying glass up to one eye with a fierce intense detective glare, slamming a kitchen scale with a blank screen, "
     "a big whisk, and a chunky plastic calculator with blank buttons onto the wooden table. " + FAT + ONLY),

    ("04", "4 대리 스초생 저울 726g",
     FACTORY + f"Close-up side table shot: {D} carefully places a whole {CAKE} onto a silver digital kitchen scale (completely blank dark screen, zero numbers) on the worktable, "
     "leaning in closely with wide serious eyes. " + FAT + ONLY),

    ("05", "5 탑뷰 4구역 수술 분해",
     "Direct 90-degree top-down flat-lay shot over a clean stainless steel tray on the worktable: two chubby clay hands (wearing white coat sleeves) using metal chopsticks to neatly dissect "
     "a chocolate strawberry cake into four tidy parallel columns — dark chocolate sponge chunks, rich brown chocolate whipped cream mounds, glossy dark crunchy chocolate pearls, and bright red strawberries. No faces visible."),

    ("06", "6 대리 시트 재료 돌진",
     FACTORY + f"Dynamic wide action shot: {D} bursts into the kitchen sprinting forward clutching a cardboard egg carton, a blank flour sack, and a yellow butter block in his arms, "
     "sweat drops flying, energetic chaotic entrance. " + FAT + ONLY),

    ("07", "7 속사포 계란 2알과 밀가루",
     "Extreme macro close-up action shot: two white clay eggs crack open above a steel mixing bowl while a metal sieve shakes beside them, "
     "sending egg yolk and white splashing down alongside a dramatic puff of fine white flour cloud, no people."),

    ("08", "8 속사포 설탕과 발로나 코코아",
     "Extreme macro close-up action shot: sparkling white granulated sugar and rich velvety deep-brown cocoa powder pour simultaneously into a steel mixing bowl, "
     "creating a dramatic swirling cloud of white and rich dark chocolate dust catching warm studio light, no people."),

    ("09", "9 속사포 버터·우유와 오븐 굽기",
     FACTORY + "Dynamic angled kitchen shot: in the left foreground glossy melted golden butter and white milk pour into a chocolate batter bowl; "
     "on the right side an open warm glowing cardboard oven shows a round dark chocolate sponge cake rising neatly inside a metal cake pan, no people."),

    ("10", "10 초코 시트 번쩍과 공장장 경악",
     FACTORY + f"Medium two-shot: {M} holds a round baked dark chocolate sponge cake layer high with both hands with a deadpan stunned face; "
     f"right beside him {F}'s googly eyeballs pop forward comically in extreme disbelief with his jaw dropped wide open. " + FAT + ONLY),

    ("11", "11 대리 거대 다크 초콜릿 등장",
     FACTORY + f"Low-angle comedy shot: {M} shakes his head and wags one chubby finger seriously in front; beside him {D} dramatically struts forward hoisting a comically giant glossy dark chocolate bar block "
     "(completely blank surface with no text or logos) high on his shoulders like a treasure. " + FAT + ONLY),

    ("12", "12 속사포 동물성 생크림 콸콸",
     "Extreme macro close-up shot: thick rich glossy white heavy whipping cream pours heavily in a smooth curling ribbon from a blank blue-and-white dairy carton into a cold steel mixing bowl, "
     "creamy splashes rising, no people."),

    ("13", "13 속사포 벨기에 다크 커버춰 폭포",
     "Extreme macro close-up shot: a gleaming waterfall of thick molten glossy dark chocolate ganache pours heavily from a steel pot onto fluffy white whipped cream, "
     "rich dark chocolate chips tumbling beside the velvety chocolate cascade, no people."),

    ("14", "14 막내 크런치볼 핀셋 클로즈업",
     FACTORY + f"Tight close-up shot: {M} squints intently holding silver metal tweezers up close to his eye, pinching a single glossy dark round crispy chocolate crunch pearl plucked out of chocolate cream, "
     "a dramatic spotlight illuminating the tiny pearl. " + FAT + ONLY),

    ("15", "15 크런치볼 반갈 매크로",
     "Ultra-extreme macro close-up studio shot: a single large glossy dark chocolate pearl split cleanly in half right in the center of the frame, "
     "revealing the crunchy golden-brown porous biscuit wafer core inside the thick dark chocolate shell, tiny crisp crumbs floating around it, no people."),

    ("16", "16 속사포 발로나 크런치볼 우박",
     "Extreme macro close-up action shot: hundreds of shiny dark round chocolate crunch pearls rain down like hail from a silver scoop onto a smooth dark chocolate cream cake layer, "
     "glossy chocolate balls bouncing and embedding into the rich cream, no people."),

    ("17", "17 속사포 겨울 생딸기 빽빽 토핑",
     "Top-down close-up shot: chubby clay hands rapidly placing dozens of plump glossy bright red winter strawberries upright and packed tightly edge-to-edge "
     "across the entire top of a round dark chocolate ganache cake until zero gaps remain."),

    ("18", "18 물러진 딸기 1알과 공장장 한숨",
     FACTORY + f"Low-angle side shot: in the sharp foreground sits a small white plate with one sad squished bruised dark-red strawberry leaking juice; "
     f"in the background {F} presses his palm to his forehead letting out a heavy defeated sigh next to an untouched cake. " + FAT + ONLY),

    ("19", "19 속사포 전기 계량기 초고속",
     "Extreme macro close-up shot of a round vintage clay-and-glass analog electric power meter mounted on a cardboard wall (completely blank dial face, zero numbers or letters), "
     "a metallic spinning disc inside whirling super fast with tiny bright yellow clay lightning sparks around it, no people."),

    ("20", "20 스초생 완성 히어로 샷",
     FACTORY + f"Gorgeous cinematic close-up hero shot: on a white ceramic cake stand in the sharp foreground sits a pristine gleaming {CAKE} under warm golden holiday spotlight; "
     f"softly out of focus behind it {M} wipes big sweat drops from his forehead with a proud relieved smile. " + FAT + ONLY),

    ("21", "21 막내 계산기 탕 클로즈업",
     FACTORY + f"Tight front close-up: {M} aggressively slams the buttons of a chunky gray clay calculator (completely blank buttons and blank screen) with his chubby finger, "
     "a dead-serious intense expression and tiny bright yellow plasticine impact sparks flying off the button. " + FAT + ONLY),

    ("22", "22 케이크 상자와 초·칼 포장 탑뷰",
     "Direct 90-degree top-down close-up shot: a neat blank white cardboard cake box with a clear window (completely blank, zero text or logos) on the table, "
     f"{CAKE} sitting on a gold round cake board snugly inside, while chubby clay hands place a tiny striped birthday candle and a plastic cake knife right beside it."),

    ("23", "23 공장장 기절 엄지척과 대리 부채질",
     FACTORY + f"Medium wide comedy shot: {F} lies flat on his back on the floor with dizzy spinning spiral eyes in shock, yet raises one chubby hand giving a big approving thumbs-up; "
     f"kneeling right beside him {D} panics and frantically fans {F}'s face with a small blank cardboard fan. " + FAT + ONLY),

    ("24", "24 엔딩 막내 한입 초코크림 엄지척",
     FACTORY + f"Tight straight-on front close-up portrait: {M} takes a huge happy bite out of a dark chocolate strawberry cake slice, a smudge of dark chocolate cream on the corner of his mouth, "
     "eyes wide in genuine impressed approval while giving a big enthusiastic thumbs-up straight to the camera. " + FAT + ONLY),
]

out = [{"key": k, "note": n, "prompt": PRE + body + " " + NO_TEXT + POST} for k, n, body in S]
json.dump(out, open(os.path.join(HERE, "prompts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

R = ROOT.replace("\\", "/")
jobs = [{"kind": "image", "prompt": o["prompt"], "out": f"{R}/storyboard_v1/scene-{o['key']}.jpeg"} for o in out]

# 썸네일 후보 2장도 한 번에 0크레딧 생성
thumb_jobs = [
    {"kind": "image", "out": f"{R}/thumb/cand-1.jpeg",
     "prompt": PRE + f"Tight dramatic front close-up portrait inside a cardboard kitchen, leaving clear cardboard wall space in the upper 25% of the frame: "
               f"{F} holds a gorgeous {CAKE} up close toward the camera with one hand while grabbing his own bald head with the other hand, huge popping googly eyes and jaw dropped wide open in extreme shock. " + FAT + ONLY + POST},
    {"kind": "image", "out": f"{R}/thumb/cand-2.jpeg",
     "prompt": PRE + f"Tight dramatic front close-up portrait inside a cardboard kitchen, leaving clear cardboard wall space in the upper 25% of the frame: "
               f"{M} slices open a giant {CAKE} with both hands as bright red strawberries, chocolate cream and dark crunch pearls burst out, his jaw dropped wide open and googly eyes bulging in total disbelief. " + FAT + ONLY + POST},
]
jobs.extend(thumb_jobs)
json.dump(jobs, open(os.path.join(HERE, "img_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(jobs), "image jobs written (24 scenes + 2 thumbnails)")
