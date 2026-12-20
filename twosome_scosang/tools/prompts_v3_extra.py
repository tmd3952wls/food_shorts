"""투썸 스초생 원가 편 v3: 연속 중복 0%를 위한 신규 18개 점토 씬(scene-25 ~ scene-42) 이미지(0크레딧) + 영상(162크레딧) 잡 생성."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, bright warm studio lighting. ")
FACTORY = ("Inside a small cardboard dessert factory kitchen: stainless steel mixing bowls, a cardboard oven, a long wooden worktable, "
           "cardboard walls. ")
CAFE = "Inside a cozy miniature cardboard dessert cafe with warm holiday pine branches and glass display case. "
FAT = "Every person is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, googly clay eyes. "
M = "the junior (very fat young clay man wearing a white mesh hairnet cap, a white work coat, dark navy work trousers and black shoes)"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt, red necktie, dark navy work trousers and black shoes)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt, yellow necktie, dark navy work trousers and black shoes)"
CAKE = ("a round dark chocolate strawberry cream whole cake (rich dark chocolate sponge coated in glossy dark chocolate ganache cream, "
        "packed tightly across the entire top with shiny bright red fresh strawberries, with tiny dark crispy chocolate crunch pearls inside)")
ONLY = "Only the people named in this description appear; there are no other workers or people anywhere in the scene. "
NO_TEXT = "Any digital scale screen, calculator, receipt, sack, bag, notepad, or cake box must be completely blank with zero numbers, zero letters, and zero logos. "
POST = " Absolutely no text, letters, numbers, or logos anywhere. All humans have the same plain peach-beige clay skin."

S = [
    ("25", "막내 가격 억울 손가락 정면샷",
     CAFE + f"Tight straight-on front close-up: {M} points an accusing chubby finger directly toward a small slice of chocolate strawberry cake on a plate in front of him, "
     "eyebrows scrunched in indignant disbelief and mouth open complaining. " + FAT + ONLY),

    ("26", "계량 장비 탑뷰 클로즈업",
     "Direct 90-degree top-down flat-lay shot over a wooden factory worktable: a silver digital kitchen scale (completely blank dark screen), a gray clay calculator (completely blank buttons), "
     "a metal whisk, and a blank white notepad arranged neatly; two chubby clay hands in white coat sleeves reach in and firmly grab the calculator."),

    ("27", "저울 위 스초생 초근접 매크로",
     "Dramatic low-angle macro close-up shot on the worktable: " + CAKE + " sitting right on top of a silver kitchen scale pan (completely blank screen below), "
     "glistening red strawberries and glossy dark chocolate drip catching bright studio rim light, no people."),

    ("28", "분해 딸기·크런치볼 매크로",
     "Extreme macro close-up shot over a stainless steel tray: shiny dark round chocolate crunch pearls and halved bright red fresh strawberries neatly lined up side by side, "
     "metal chopsticks pointing right at a crunchy dark pearl, no people."),

    ("29", "박력분 포대와 밀가루 스쿱 전용",
     "Extreme macro close-up action shot: a silver metal scoop lifts a heaping mound of soft fine white cake flour out of an open blank brown paper flour sack "
     "and dumps it into a mixing bowl with a dramatic burst of white flour dust, no people."),

    ("30", "발로나 코코아파우더 체 전용",
     "Extreme macro close-up action shot: a shiny silver spoon taps rich velvety dark-brown premium cocoa powder through a fine metal mesh sieve, "
     "sending a lush fragrant cloud of deep dark chocolate powder cascading downward into a bowl, no people."),

    ("31", "초코 반죽 거품기 휘젓기 탑뷰",
     "Direct top-down extreme macro shot inside a stainless steel mixing bowl: a shiny metal balloon whisk swirls rapidly through thick glossy dark chocolate cake batter, "
     "creating rich silky concentric ripples and glossy ribbons, no people."),

    ("32", "오븐에서 초코시트 꺼내기",
     FACTORY + f"Medium side shot: {M} wearing thick red clay oven mitts pulls a round metal cake pan holding a freshly baked steaming dark chocolate sponge cake "
     "out of the glowing open cardboard oven, warm steam curls rising. " + FAT + ONLY),

    ("33", "공장장 눈알 경악 단독 클로즈업",
     FACTORY + f"Tight straight-on front close-up portrait: {F} alone stares straight forward with huge comically popping googly eyeballs and jaw dropped wide open in utter shock, "
     "both chubby hands raised near his cheeks. " + FAT + ONLY),

    ("34", "대리 다크초콜릿 도마 칼질",
     FACTORY + f"Dynamic action close-up shot: {D} stands over a thick wooden cutting board vigorously chopping a huge glossy dark chocolate block with a big silver chef knife, "
     "dark chocolate chunks and shavings flying outward in mid-air. " + FAT + ONLY),

    ("35", "생크림 고속 휘핑 탑뷰 매크로",
     "Direct top-down extreme macro shot inside a cold stainless steel bowl: an electric metal whisk whips snow-white heavy whipping cream at high speed, "
     "fluffy stiff glossy white cream waves and soft peaks swirling dramatically outward, no people."),

    ("36", "초코 가나슈 크림 소용돌이 매크로",
     "Extreme macro close-up shot inside a mixing bowl: a wide silicone spatula folds glossy melted dark chocolate ganache into fluffy white whipped cream, "
     "creating gorgeous thick marbled brown-and-white chocolate cream swirls, no people."),

    ("37", "막내 크런치볼 씹고 감탄 클로즈업",
     FACTORY + f"Tight front close-up portrait: {M} pops a single glossy dark chocolate crunch pearl into his mouth and crunches down, "
     "his googly eyes widening wide with sparkling impressed amazement and raised eyebrows. " + FAT + ONLY),

    ("38", "케이크 단면 크런치볼 샌딩 매크로",
     "Extreme side macro close-up shot of a dark chocolate layer cake cross-section: thick layers of moist dark chocolate sponge and smooth rich chocolate ganache cream "
     "packed visibly with dozens of glossy round dark chocolate crunch pearls nestled inside the cream, no people."),

    ("39", "겨울 생딸기 한 바구니 저울 계량",
     "Low macro close-up shot on the wooden worktable: a small rustic cardboard basket overflowing with plump glistening bright red winter strawberries "
     "sitting heavily on top of a silver kitchen scale pan (completely blank dark screen, zero numbers), no people."),

    ("40", "물러진 딸기 보고 좌절 막내",
     FACTORY + f"Medium side shot next to a cardboard kitchen trash bin: {M} holds a small white plate with one sad squished bruised strawberry in one hand "
     "while clutching the top of his hairnet head with the other hand in dramatic despair. " + FAT + ONLY),

    ("41", "공장장 바닥 엄지척 타이트 클로즈업",
     FACTORY + f"Tight low-angle close-up shot on the floor: {F} lying on his back with dizzy spinning spiral eyes raises one chubby hand right in the foreground "
     "giving an emphatic approving thumbs-up straight toward the camera. " + FAT + ONLY),

    ("42", "3인 나란히 엄지척 인정 샷",
     FACTORY + f"Medium straight-on three-shot behind the worktable: {F} in the center, {D} on the left, and {M} on the right stand side by side with dead-serious impressed faces, "
     "all three raising big approving thumbs-up in unison beside a chocolate strawberry cake. " + FAT + ONLY),
]

img_jobs = [
    {"kind": "image", "prompt": PRE + body + " " + NO_TEXT + POST,
     "out": f"{ROOT}/storyboard_v1/scene-{k}.jpeg".replace("\\", "/")}
    for k, _, body in S
]
json.dump(img_jobs, open(os.path.join(HERE, "img_v3_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Video prompts for scene-25 ~ scene-42 (Omni 1.2 Flash 720p, 3s x 18 = 162 credits)
VPRE = ("Clumsy amateur claymation stop-motion animation, lively 15 frames per second stop-motion movement with natural "
        "tactile energy, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep continuous visible motion "
        "from the very first frame to the very last frame without freezing. Keep every person very fat with a huge round belly, "
        "and keep each person's face, hair, hairnet cap, necktie and trousers exactly as in the first frame. ")
VPOST = " No music. No speech, no voices. No text, no subtitles."

M_s = "the fat junior in the white hairnet cap"
F_s = "the bald fat factory chief with a red necktie"
D_s = "the fat assistant manager with 2:8 parted hair and a yellow necktie"

VA = {
    25: (f"{M_s} jabs his accusing finger repeatedly toward the cake slice shaking his head indignantly.",
         "snappy front push-in", "a light tabletop tap, indignant hmph"),
    26: ("Both chubby clay hands swiftly tap the whisk and slam firmly onto the blank calculator on the worktable.",
         "snappy top-down push-in", "metallic whisk tap, chunky plastic calculator click"),
    27: ("Bright warm rim light glides dynamically across the glistening red strawberries and glossy chocolate drip on the cake atop the scale.",
         "smooth dramatic low-angle orbit push-in", "a soft digital scale beep, subtle sparkle hum"),
    28: ("The metal chopsticks swiftly tap and lift a glossy dark chocolate crunch pearl up off the tray next to the bright red strawberries.",
         "snappy macro push-in", "crisp metal chopstick clink, tiny crunchy rattle"),
    29: ("The silver scoop vigorously dumps the heaping white cake flour into the bowl sending a big bright puff of flour dust billowing upward.",
         "fast macro push-in", "a crisp powdery swoosh and soft poof"),
    30: ("The silver spoon taps rapidly against the mesh sieve sending a rich dark cloud of cocoa powder cascading continuously down into the bowl.",
         "fast macro push-in", "rapid metallic sieve taps, soft dusty waterfall"),
    31: ("The shiny metal whisk spins rapidly through the glossy dark chocolate batter creating lush swirling chocolate waves and splashes.",
         "fast top-down push-in", "vigorous wet batter whisking swoosh"),
    32: (f"{M_s} pulls the steaming round chocolate sponge cake pan smoothly out of the glowing oven and lifts it proudly as warm steam rises.",
         "snappy side pull-back", "an oven rack slide, warm oven ding, soft steam hiss"),
    33: (f"{F_s}'s googly eyeballs pop forward and wobble wildly while his jaw drops wider and both hands shake by his cheeks in shock.",
         "fast comic snap push-in", "a loud cartoon eyeball boing and shocked gasp"),
    34: (f"{D_s} chops rapidly down through the giant dark chocolate block with the big chef knife, glossy chocolate shards bursting outward with every chop.",
         "fast punchy push-in with slight shake", "rapid crisp loud chocolate chopping snaps"),
    35: ("The electric whisk spins furiously inside the cold steel bowl whipping the snow-white heavy cream into rising glossy peaks and splashes.",
         "fast top-down push-in", "fast electric mixer whir, creamy whipping swoosh"),
    36: ("The silicone spatula sweeps dynamically through the bowl folding glossy dark chocolate ganache into white whipped cream in rich swirling ribbons.",
         "smooth fast macro push-in", "thick velvety creamy folding squelch"),
    37: (f"{M_s} crunches enthusiastically on the chocolate pearl, his googly eyes popping wide with sparkling amazement as he nods fast.",
         "snappy front push-in", "a loud crisp crunchy snap-crunch, impressed pop"),
    38: ("Warm light glides tightly across the moist dark chocolate cake layers revealing dozens of glossy dark crunch pearls embedded in rich chocolate cream.",
         "smooth close-up lateral slide and push-in", "soft crispy crunch shimmer"),
    39: ("The basket overflowing with plump glossy red strawberries drops solidly onto the silver kitchen scale pan with a little fruity bounce.",
         "snappy low-angle push-in", "a solid thud on metal, crisp scale beep"),
    40: (f"{M_s} clutches his head with one hand and shakes the plate with the sad squished strawberry helplessly in dramatic despair.",
         "quick side push-in", "a sad comic droop whistle, soft plate rattle"),
    41: (f"{F_s}'s dizzy spiral eyes keep spinning while he firmly pumps his chubby approving thumbs-up hand up and down toward the camera.",
         "snappy low-angle push-in", "a comic dizzy wobble, cheerful thumbs-up pop"),
    42: (f"{F_s}, {D_s}, and {M_s} all nod solemnly together in unison and thrust their big approving thumbs-up forward toward the camera.",
         "snappy front push-in", "a triple thumbs-up pop chime"),
}

vid_jobs = [
    {
        "start": f"{ROOT}/storyboard_v1/scene-{k:02d}.jpeg".replace("\\", "/"),
        "prompt": VPRE + f"Action: {a} Camera: {c}. Sound: {s}." + VPOST,
        "duration": 3,
        "max_credits": 9,
        "out": f"{ROOT}/vid/scene-{k:02d}.mp4".replace("\\", "/"),
    }
    for k, (a, c, s) in VA.items()
]
json.dump(vid_jobs, open(os.path.join(HERE, "vid_v3_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"v3 extra written: {len(img_jobs)} images (0 credits) + {len(vid_jobs)} videos ({len(vid_jobs)*9} credits)")
