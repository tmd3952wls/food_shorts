"""양쯔깐루 원가 편: 42개 고유 점토 씬(scene-01~42) + 썸네일 후보 2장 이미지 잡(0크레딧) & Omni 1.2 Flash 3s 영상 잡(378크레딧) 생성."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PRE = (
    "Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
    "with visible fingerprints, bright warm studio lighting. "
)
FACTORY = (
    "Inside a small cardboard dessert factory kitchen: stainless steel mixing bowls, a gas stove, a blender, "
    "a long wooden worktable, cardboard walls. "
)
CAFE = (
    "Inside a cozy miniature cardboard Asian dessert tea shop with warm wooden counter, colorful fruit baskets, "
    "and warm pendant lamps. "
)
FAT = (
    "Every person is VERY FAT and chubby: a huge round potato-shaped belly, short stubby legs, round double-chin face, "
    "googly clay eyes. "
)
M = "the junior (very fat young clay man wearing a white mesh hairnet cap, a white work coat, dark navy work trousers and black shoes)"
F = "the factory chief (very fat bald clay man with a little gray side hair, white work coat over a white shirt, red necktie, dark navy work trousers and black shoes)"
D = "the assistant manager (very fat clay man with neat 2:8 side-parted black hair, white work coat over a white shirt, yellow necktie, dark navy work trousers and black shoes)"

DRINK = (
    "a tall clear plastic dessert cup (completely blank, no logo) filled with colorful three-layered Yangzhi Ganlu "
    "mango pomelo sago — creamy white coconut milk and translucent round sago pearls at the bottom, golden-yellow mango "
    "puree and chunky diced fresh mango cubes in the middle, and sparkling ruby-red grapefruit pulp grains on top"
)
ONLY = "Only the people named in this description appear; there are no other workers or people anywhere in the scene. "
NO_TEXT = (
    "Any digital scale screen, calculator, receipt, sack, carton, cup, jar, notepad, or power meter must be completely "
    "blank with zero numbers, zero letters, and zero logos. "
)
POST = " Absolutely no text, letters, numbers, or logos anywhere. All humans have the same plain peach-beige clay skin."

S = [
    ("01", "훅 양쯔깐루 왕빨대 폭발 매크로",
     "Extreme macro close-up food explosion shot on a wooden studio table: a thick bright yellow straw plunges straight down into "
     + DRINK + ", sending juicy golden mango cubes, thick white coconut cream swirls, translucent glossy sago pearls, and ruby-red grapefruit grains bursting dramatically outward toward the camera with dynamic splash energy, no people at all."),

    ("02", "영수증 경악 막내",
     CAFE + f"Medium close-up shot: {M} holds a very long blank white paper receipt in one hand while staring at {DRINK} on the counter, his jaw dropped wide open and googly eyes bulging in utter shock; "
     f"behind him {F} happily sips another mango drink through a thick yellow straw. " + FAT + ONLY),

    ("03", "막내 돋보기로 투명 펄 관찰",
     FACTORY + f"Tight angled close-up shot: {M} holds a large magnifying glass right up against the side of {DRINK}, squinting fiercely like a detective at the tiny translucent round sago pearls inside. " + FAT + ONLY),

    ("04", "막내 가격 억울 삿대질 정면샷",
     CAFE + f"Tight straight-on front close-up: {M} points an accusing chubby finger directly at {DRINK} sitting on the table in front of him, eyebrows scrunched in indignant disbelief and mouth open complaining. " + FAT + ONLY),

    ("05", "막내 계산기 주먹 탕",
     FACTORY + f"Dramatic low-angle close-up: {M} slams his chubby fist decisively onto a chunky gray clay calculator (completely blank buttons and blank screen) on the wooden worktable with a fierce determined expression. " + FAT + ONLY),

    ("06", "계량 장비 탑뷰 세팅",
     "Direct 90-degree top-down flat-lay shot over a wooden factory worktable: a silver digital kitchen scale (completely blank dark screen), a blank gray clay calculator, silver metal tweezers, and a blank white notepad neatly arranged; two chubby clay hands in white coat sleeves reach in ready to measure."),

    ("07", "대리 양쯔깐루 저울 올리기",
     FACTORY + f"Close-up side table shot: {D} carefully places {DRINK} with a dome lid onto a silver digital kitchen scale (completely blank dark screen, zero numbers) on the worktable, leaning in closely with serious wide eyes. " + FAT + ONLY),

    ("08", "저울 위 3단 양쯔깐루 초근접 매크로",
     "Dramatic low-angle macro close-up shot on the worktable: " + DRINK + " sitting atop a silver kitchen scale pan (completely blank dark screen below), vibrant white coconut, golden mango cubes, and ruby-red grapefruit grains catching warm rim light, no people."),

    ("09", "탑뷰 4구역 수술 분해",
     "Direct 90-degree top-down flat-lay shot over a clean stainless steel tray on the worktable: two chubby clay hands in white coat sleeves using metal chopsticks to arrange Yangzhi Ganlu ingredients into four tidy parallel columns — glistening translucent round sago pearls, creamy white coconut milk in a small bowl, golden diced mango cubes, and ruby-red grapefruit pulp grains. No faces visible."),

    ("10", "분해 사고펄과 빨간 자몽 매크로",
     "Extreme macro close-up shot over a stainless steel tray: glossy translucent round sago pearls and sparkling ruby-red grapefruit pulp grains lined up neatly side by side while silver chopsticks point right at a translucent pearl, no people."),

    ("11", "대리 사고펄 자루와 냄비 돌진",
     FACTORY + f"Dynamic wide action shot: {D} bursts into the kitchen sprinting forward carrying a blank burlap sack overflowing with tiny white dry sago pearls under one arm and a shiny stainless steel pot in the other hand, sweat drops flying. " + FAT + ONLY),

    ("12", "속사포 끓는 냄비 속 투명 사고펄 팽창",
     "Extreme macro close-up action shot inside a bubbling stainless steel pot on a stove: tiny white dry sago pearls pour into simmering water and plump up into glistening crystal-clear translucent pearls bouncing in rising steam, no people."),

    ("13", "속사포 네모 코코넛 젤리 탱글 투하",
     "Extreme macro close-up action shot: dozens of glossy translucent white cube-shaped nata de coco coconut jelly chunks tumble from a silver scoop into a clear glass bowl, bouncing with bouncy jelly texture, no people."),

    ("14", "속사포 진한 코코넛 밀크 콸콸",
     "Extreme macro close-up shot: thick rich snowy-white coconut milk pours in a silky curling ribbon from a split brown-and-white clay coconut shell pitcher into a stainless steel mixing bowl, creamy splashes rising, no people."),

    ("15", "속사포 흰 우유와 꾸덕한 연유 투하",
     "Extreme macro close-up action shot: fresh white milk from a blank glass pitcher and a thick glossy ivory ribbon of sweetened condensed milk from a silver spoon pour together into a white coconut base bowl, no people."),

    ("16", "탑뷰 코코넛 사고 베이스 거품기 휘젓기",
     "Direct top-down extreme macro shot inside a stainless steel bowl: a shiny metal balloon whisk swirls rapidly through creamy white coconut milk filled with translucent sago pearls and white jelly cubes, forming smooth concentric ripples, no people."),

    ("17", "코코넛 베이스 번쩍 든 막내와 놀란 공장장",
     FACTORY + f"Medium two-shot: {M} holds up a clear glass bowl of creamy white coconut sago base with both hands looking deadpan surprised; right beside him {F} leans in with wide shocked googly eyes and mouth agape. " + FAT + ONLY),

    ("18", "공장장 눈알 튀어나온 단독 클로즈업",
     FACTORY + f"Tight straight-on front close-up portrait: {F} alone stares straight into the camera with huge comically popping googly eyeballs and jaw dropped wide open in utter shock, both chubby hands pressed to his cheeks. " + FAT + ONLY),

    ("19", "막내 싸구려 시럽 경고 X표시",
     FACTORY + f"Low-angle comedy close-up: {M} shakes his head firmly with a disgusted frown while crossing both chubby forearms in a big X gesture in front of a dull orange plain plastic syrup bottle (completely blank, zero labels). " + FAT + ONLY),

    ("20", "대리 황금 생망고 상자 메고 등장",
     FACTORY + f"Dynamic low-angle shot: {D} struts proudly forward hoisting a large rustic wooden crate overflowing with plump golden-yellow fresh mangoes (completely blank crate, zero text) high on his shoulder like royal treasure. " + FAT + ONLY),

    ("21", "속사포 진한 황금 망고 퓨레 폭포",
     "Extreme macro close-up shot: a thick velvety golden-orange waterfall of 100-percent pure mango puree pours heavily from a steel pitcher into a glass bowl, rich glossy mango ribbons folding smoothly, no people."),

    ("22", "블렌더 속 황금 망고 고속 소용돌이",
     "Close-up side macro shot of a clear glass blender jar (completely blank base, zero buttons text): thick vibrant golden-yellow fresh mango chunks whirl rapidly into a creamy vortex puree inside the spinning blender, no people."),

    ("23", "대리 도마 위 생망고 바둑판 칼질",
     FACTORY + f"Dynamic action close-up shot: {D} stands over a wooden cutting board slicing a bright golden-yellow mango half into a neat crisscross hedgehog grid with a shiny chef knife, juicy golden mango cubes popping upward. " + FAT + ONLY),

    ("24", "속사포 노란 생망고 큐브 와르르 투하",
     "Extreme macro close-up action shot: dozens of plump juicy golden-yellow diced fresh mango cubes cascade down from a wooden board into a clear cup over creamy white coconut sago, splashing golden droplets, no people."),

    ("25", "막내 핀셋으로 빨간 자몽 알갱이 집기",
     FACTORY + f"Tight dramatic close-up shot: {M} squints with intense concentration holding silver metal tweezers up to his eye, pinching a single sparkling ruby-red teardrop-shaped grapefruit pulp grain under a warm spotlight. " + FAT + ONLY),

    ("26", "홍콩 연두빛 포멜로 과일 클로즈업",
     FACTORY + "Close-up studio table shot: a huge round pale-green Hong Kong pomelo fruit sitting next to a smaller red grapefruit on a wooden cutting board, chubby clay hands comparing their sizes, no faces visible."),

    ("27", "저울 위 빨간 자몽 알갱이 계량 매크로",
     "Low macro close-up shot on the wooden worktable: a small white ceramic dish heaped with sparkling peeled ruby-red grapefruit pulp grains sitting on top of a silver digital kitchen scale (completely blank dark screen, zero numbers), no people."),

    ("28", "속사포 황금 망고 위 빨간 자몽 보석 토핑",
     "Extreme macro close-up action shot: sparkling ruby-red grapefruit pulp grains rain down like tiny jewels onto a thick golden-yellow mango cream layer in a clear cup, creating a vivid red-gold-white contrast, no people."),

    ("29", "흰 속껍질 쓴맛에 얼굴 구겨진 공장장",
     FACTORY + f"Tight front comedy close-up: {F} bites a piece of grapefruit still covered in thick white pith and instantly winces in extreme bitterness, his entire round clay face scrunched tight like a lemon with tongue sticking out. " + FAT + ONLY),

    ("30", "핀셋으로 자몽 까다 손목 떨리는 대리",
     FACTORY + f"Medium close-up comedy shot at the worktable: {D} hunches over a pile of white grapefruit peels holding tiny silver tweezers with a visibly trembling chubby wrist, dark exhausted circles under his dazed googly eyes. " + FAT + ONLY),

    ("31", "막내 30분 사고펄 냄비 땀뻘뻘 젓기",
     FACTORY + f"Medium close-up kitchen shot: {M} stands at the gas stove sweating profusely with big clay sweat drops on his brow, stirring a steaming steel pot of simmering sago pearls non-stop with a long wooden paddle. " + FAT + ONLY),

    ("32", "속사포 파란 가스 불꽃 활활 매크로",
     "Extreme macro close-up kitchen shot: bright blue-and-orange clay gas stove burner flames roar vigorously beneath the bottom of a stainless steel pot with shimmering heat energy, no people."),

    ("33", "양쯔깐루 완성 3단 컵 클로즈업 히어로",
     "Gorgeous cinematic macro hero shot on a wooden coaster under golden spotlight: " + DRINK + " with a thick bright yellow straw, vivid white coconut pearls, golden mango cubes, and ruby-red grapefruit gleaming like jewels, no people."),

    ("34", "막내 계산기 탕 스파크 클로즈업",
     FACTORY + f"Tight front close-up: {M} slams his chubby finger down onto the equals key of a chunky gray clay calculator (completely blank buttons and blank screen), tiny bright yellow plasticine impact sparks flying off the key. " + FAT + ONLY),

    ("35", "투명 컵·돔 뚜껑·왕빨대 포장 탑뷰",
     "Direct 90-degree top-down close-up shot on the wooden table: chubby clay hands snap a clear dome lid onto " + DRINK + " and place a thick bright yellow straw (in a blank clear wrapper) neatly right beside the cup."),

    ("36", "공장장 기절과 대리 부채질 와이드샷",
     FACTORY + f"Medium wide comedy shot: {F} lies flat on his back on the kitchen floor in total shock at the high ingredient ratio; kneeling right beside him {D} panics and frantically fans {F}'s face with a blank cardboard sheet. " + FAT + ONLY),

    ("37", "바닥 공장장 빙글 눈 엄지척 클로즈업",
     FACTORY + f"Tight low-angle close-up shot on the floor: {F} lying on his back with dizzy spiral clay eyes raises one chubby hand high in the foreground giving a huge approving thumbs-up straight toward the camera. " + FAT + ONLY),

    ("38", "3인 나란히 엄지척 인정 샷",
     FACTORY + f"Medium straight-on three-shot behind the worktable: {F} in the center, {D} on the left, and {M} on the right stand side by side next to {DRINK} with dead-serious impressed faces, all three giving big thumbs-up in unison. " + FAT + ONLY),

    ("39", "컵 측면 망고·코코넛·사고 마블링 매크로",
     "Extreme side macro close-up through the clear wall of a dessert cup: thick golden-yellow mango puree, chunky mango cubes, creamy white coconut swirls, translucent sago pearls, and ruby-red grapefruit grains marbling together vividly, no people."),

    ("40", "자몽 껍질 산더미 옆 루비 자몽 알갱이 매크로",
     "Close-up angled table shot: a huge comical mountain of peeled grapefruit rinds and white pith piled high in the background while a small sparkling bowl of pure ruby-red grapefruit pulp grains gleams under spotlight in the sharp foreground, no people."),

    ("41", "막내 왕빨대 한모금 볼빵빵 엄지척",
     FACTORY + f"Tight straight-on front close-up portrait: {M} sucks a big mouthful of {DRINK} through the thick yellow straw, both chubby cheeks puffed out round, eyes wide with sparkling delight while giving an enthusiastic thumbs-up. " + FAT + ONLY),

    ("42", "엔딩 자몽 껍질 옆 손목 붙잡고 뻗은 대리",
     FACTORY + f"Medium close-up comedy shot: {D} slumps exhausted face-down across the wooden worktable buried among mountains of peeled grapefruit rinds, holding up one trembling chubby wrist wrapped in a plain white bandage strip in comical burnout. " + FAT + ONLY),

    ("43", "초근접 한국 생 레드자몽 반갈 과즙 매크로",
     "Ultra-extreme macro close-up studio shot: a shiny chef knife slices cleanly through a plump fresh ruby-red grapefruit right in the center of the frame, revealing glistening jewel-like crimson citrus segments bursting with tiny juice droplets, no people."),

    ("44", "식어서 떡처럼 굳은 사고펄 냄비와 좌절 막내",
     FACTORY + f"Medium side comedy shot: on the table sits a steel pot where cooled white sago pearls have fused into one giant solid sticky white rice-cake blob trapping a wooden paddle upright; beside it {M} clutches his hairnet head in despair. " + FAT + ONLY),

    ("45", "벽면 빈 전기 계량기 스파크 초고속 회전",
     "Extreme macro close-up shot of a round vintage clay-and-glass analog electric power meter mounted on a cardboard wall (completely blank dial face, zero numbers or letters), its metallic disc spinning super fast with yellow clay lightning sparks, no people."),

    ("46", "완성 컵 뒤 땀 닦으며 뿌듯한 막내",
     FACTORY + f"Medium close-up shot: behind a gleaming {DRINK} on the counter, {M} wipes big clay sweat drops off his forehead with the back of his sleeve while smiling proudly in relief. " + FAT + ONLY),

    ("47", "돔 뚜껑 옆 노란 왕빨대 세팅 클로즈업",
     "Low angled macro close-up shot on the wooden counter: a chubby clay hand places a thick bright yellow boba straw neatly right against the clear dome lid of " + DRINK + ", warm studio rim light."),
]

THUMBS = [
    ("cand-1", "썸네일1 공장장 양쯔깐루 폭발 경악",
     CAFE + f"Extreme tight front close-up portrait of {F} alone: his googly eyes pop comically wide and jaw drops in total shock as a tall clear cup of golden mango, white coconut pearls, and ruby-red grapefruit bursts upward right in front of his chin. " + FAT + ONLY),

    ("cand-2", "썸네일2 막내 양쯔깐루 경악",
     CAFE + f"Extreme tight front close-up portrait of {M} alone: both chubby hands pressed to his cheeks with huge bulging googly eyes and wide-open shocked mouth staring down at a glowing tall clear cup of layered mango coconut ruby-grapefruit dessert drink. " + FAT + ONLY),
]

img_jobs = [
    {
        "kind": "image",
        "prompt": PRE + body + " " + NO_TEXT + POST,
        "out": f"{ROOT}/storyboard_v1/scene-{k}.jpeg".replace("\\", "/"),
    }
    for k, _, body in S
] + [
    {
        "kind": "image",
        "prompt": PRE + body + " " + NO_TEXT + POST,
        "out": f"{ROOT}/thumb/{k}.jpeg".replace("\\", "/"),
    }
    for k, _, body in THUMBS
]

with open(os.path.join(HERE, "img_jobs.json"), "w", encoding="utf-8") as f:
    json.dump(img_jobs, f, ensure_ascii=False, indent=1)

# Video prompts for all 42 scenes (Omni 1.2 Flash 720p, 3s x 42 = 378 credits)
VPRE = (
    "Clumsy amateur claymation stop-motion animation, lively 15 frames per second stop-motion movement with natural "
    "tactile energy, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep continuous visible motion "
    "from the very first frame to the very last frame without freezing. Keep every person very fat with a huge round belly, "
    "and keep each person's face, hair, hairnet cap, necktie and trousers exactly as in the first frame. "
)
VPOST = " No music. No speech, no voices. No text, no subtitles."

M_s = "the fat junior in the white hairnet cap"
F_s = "the bald fat factory chief with a red necktie"
D_s = "the fat assistant manager with 2:8 parted hair and a yellow necktie"

VA = {
    1: ("The thick yellow straw plunges deeper into the layered cup as golden mango cubes, white coconut cream swirls, translucent pearls and red grapefruit grains splash dynamically outward.",
        "fast dramatic macro push-in", "juicy tropical splash, thick straw plunge pop"),
    2: (f"{M_s} looks back and forth rapidly between the long blank receipt and the mango cup as his jaw drops lower while {F_s} sips behind him.",
        "snappy medium push-in", "crisp paper rustle, comic straw slurp"),
    3: (f"{M_s} moves the big magnifying glass closer and tilts his head squinting hard at the swirling translucent pearls inside the cup.",
        "tight detective push-in", "glass clink, curious low hum"),
    4: (f"{M_s} jabs his chubby finger repeatedly toward the layered mango cup shaking his head indignantly.",
        "snappy front push-in", "tabletop tap, indignant huff"),
    5: (f"{M_s} slams his chubby fist down decisively onto the blank calculator twice with intense determination.",
        "dynamic low-angle push-in", "heavy plastic calculator thud on wood"),
    6: ("Both chubby clay hands swiftly slide the blank scale and tap firmly onto the blank calculator and tweezers.",
        "snappy top-down push-in", "crisp metallic tweezer click, plastic tap"),
    7: (f"{D_s} sets the tall layered mango cup firmly onto the blank silver kitchen scale and leans in nodding.",
        "smooth side close-up push-in", "solid cup thud on metal scale pan"),
    8: ("Warm studio rim light glides across the glistening white coconut, golden mango cubes and ruby grapefruit layers on the scale.",
        "dramatic low-angle macro orbit", "subtle bright chime hum"),
    9: ("Both chubby hands swiftly use metal chopsticks to line up the translucent pearls, mango cubes and red grapefruit grains neatly on the steel tray.",
        "clean top-down push-in", "rapid metal chopstick clicks on steel tray"),
    10: ("Silver chopsticks gently poke a bouncy translucent sago pearl next to sparkling red grapefruit grains, making it wobble.",
         "extreme macro push-in", "soft bouncy jelly tap, light metal click"),
    11: (f"{D_s} sprints energetically forward into the kitchen hugging the sack of white dry pearls and clanging the steel pot.",
         "dynamic tracking push-in", "hurried footsteps, hollow steel pot clang"),
    12: ("Tiny white dry sago pearls tumble into boiling water, bubbling vigorously and swelling into glossy translucent pearls.",
         "macro downward tilt push-in", "lively water boiling bubbles, gentle steam hiss"),
    13: ("Bouncy translucent white coconut jelly cubes pour from the scoop into the glass bowl, jiggling and bouncing merrily.",
         "fast macro push-in", "wet bouncy jelly plops into glass bowl"),
    14: ("Thick snowy-white coconut milk pours in a heavy glossy ribbon into the steel bowl, making rich creamy splashes.",
         "smooth macro push-in", "rich thick liquid pouring splash"),
    15: ("Fresh white milk and a thick glossy ribbon of condensed milk pour together into the bowl, swirling smoothly.",
         "snappy macro push-in", "smooth milk pour and thick syrup drizzle"),
    16: ("The metal balloon whisk spins rapidly through the white coconut milk and translucent pearls, creating lively concentric ripples.",
         "top-down macro spin push-in", "brisk metallic whisking swirl in liquid"),
    17: (f"{M_s} lifts the glass bowl of white coconut base higher while {F_s} beside him jerks back with wide shocked eyes.",
         "snappy two-shot push-in", "glass bowl lift clink, comic gasp"),
    18: (f"{F_s}'s huge googly eyeballs pop forward comically while he slaps both chubby hands to his cheeks in disbelief.",
         "fast front punch-in", "comic spring boing"),
    19: (f"{M_s} vigorously shakes his head and waves his crossed arms in a big X refusal over the blank plastic syrup bottle.",
         "low-angle comedy push-in", "firm swoosh of arms, plastic bottle rattle"),
    20: (f"{D_s} marches proudly forward bouncing a heavy wooden crate full of golden fresh mangoes high on his shoulder.",
         "heroic low-angle push-in", "heavy wooden crate creak, proud footsteps"),
    21: ("A thick velvety golden mango puree waterfall pours heavily from the steel pitcher into the bowl in glossy folds.",
         "extreme macro push-in", "thick lush fruit puree pouring sound"),
    22: ("Inside the clear glass blender jar, golden fresh mango chunks spin rapidly into a rich swirling yellow vortex.",
         "energetic close-up push-in", "whirring kitchen blender motor hum"),
    23: (f"{D_s} chops rapidly across a golden mango half with the chef knife and flips it inside-out so juicy mango cubes pop up.",
         "fast action close-up push-in", "rapid crisp knife chops on wooden board, juicy pop"),
    24: ("Dozens of plump golden diced mango cubes cascade rapidly into the clear cup, splashing over the white coconut sago layer.",
         "macro action push-in", "juicy fruit cubes tumbling and splashing"),
    25: (f"{M_s} lifts the silver tweezers holding a single sparkling ruby-red grapefruit grain closer to the spotlight beam.",
         "tight dramatic push-in", "delicate metallic tweezer click"),
    26: ("Chubby clay hands tap the huge pale-green pomelo fruit and compare it side-by-side with the bright red grapefruit.",
         "snappy close-up push-in", "hollow fruit knock thud"),
    27: ("More sparkling ruby-red peeled grapefruit grains drop onto the white dish atop the blank silver scale, settling softly.",
         "low macro push-in", "soft juicy fruit grains landing on ceramic"),
    28: ("Sparkling ruby-red grapefruit grains rain down rapidly across the bright golden mango cream top like red jewels.",
         "macro top-angle push-in", "light pattering shower of juicy citrus grains"),
    29: (f"{F_s} chews once, shudders violently from the bitter white pith, and scrunches his whole round face tight sticking his tongue out.",
         "fast comedy front push-in", "sour bitter shudder rattle"),
    30: (f"{D_s} plucks white pith with tiny tweezers while his chubby wrist trembles comically fast in exhaustion.",
         "medium close-up push-in", "rapid tiny tweezer clicks, tired sigh"),
    31: (f"{M_s} stirs the steaming pot of sago pearls non-stop with a wooden paddle while big sweat drops fly off his forehead.",
         "energetic kitchen push-in", "bubbling pot simmer, rapid wooden stirring"),
    32: ("Bright blue-and-orange clay gas burner flames roar and flicker vigorously underneath the steel pot.",
         "fast macro push-in", "lively gas burner flame whoosh"),
    33: ("Golden spotlight shimmers across the vivid white coconut pearls, golden mango cubes and ruby grapefruit layers inside the tall clear cup.",
         "cinematic macro orbit push-in", "warm sparkling chime"),
    34: (f"{M_s} slams his chubby finger onto the blank calculator button, sending tiny yellow clay sparks flying upward.",
         "fast front punch-in", "sharp decisive calculator slam click"),
    35: ("Chubby clay hands snap the clear dome lid crisply onto the layered cup and set the thick yellow straw beside it.",
         "clean top-down push-in", "crisp plastic lid snap click"),
    36: (f"{F_s} topples flat on his back on the floor while {D_s} kneels beside him frantically fanning his face with cardboard.",
         "wide comedy push-in", "soft floor thud, rapid cardboard flapping"),
    37: (f"{F_s} lies on the floor with spinning spiral eyes and thrusts one chubby hand straight up in a big thumbs-up.",
         "tight low-angle push-in", "energetic whoosh pop"),
    38: (f"{F_s}, {D_s} and {M_s} nod seriously together and raise three big synchronized thumbs-up beside the mango cup.",
         "snappy three-shot push-in", "crisp synchronized whoosh"),
    39: ("Inside the clear cup wall, golden mango cubes, white coconut ribbons, translucent pearls and red grapefruit swirl slowly together.",
         "extreme side macro push-in", "rich creamy liquid swirl"),
    40: ("Camera glides past the tall mountain of grapefruit peels toward the gleaming bowl of ruby-red grapefruit grains.",
         "smooth macro rack-focus push-in", "soft citrus rustle"),
    41: (f"{M_s} takes a big slurp through the thick yellow straw, cheeks puffing out happily, and flashes a big thumbs-up.",
         "snappy front portrait push-in", "loud happy straw slurp, cheerful pop"),
    42: (f"{D_s} lies slumped among the mountain of grapefruit peels while his bandaged chubby wrist trembles weakly in the air.",
         "comedy close-up push-in", "soft comic exhausted plop"),
    43: ("The shiny chef knife slices cleanly down through the fresh red grapefruit, splitting it open with a juicy burst of citrus droplets.",
         "ultra-macro push-in", "crisp juicy citrus slice snap"),
    44: (f"{M_s} tugs hard on the wooden paddle stuck fast inside the solid sticky white sago blob, then clutches his head in despair.",
         "comedy side push-in", "thick sticky gluey squelch"),
    45: ("The metallic disc inside the blank wall electric meter spins super fast while tiny yellow clay sparks crackle around the rim.",
         "fast macro push-in", "rapid mechanical meter whir, tiny electric zap"),
    46: (f"{M_s} wipes sweat off his forehead with his sleeve behind the finished layered mango cup and nods with a relieved grin.",
         "warm close-up push-in", "relieved sigh breath, soft cloth wipe"),
    47: ("A chubby clay hand sets the thick bright yellow straw crisply beside the dome-lidded mango pomelo sago cup.",
         "snappy macro push-in", "crisp plastic straw tap on wood"),
}

vid_jobs = [
    {
        "start": f"{ROOT}/storyboard_v1/scene-{i:02d}.jpeg".replace("\\", "/"),
        "prompt": f"{VPRE}Action: {VA[i][0]} Camera: {VA[i][1]}. Sound: {VA[i][2]}.{VPOST}",
        "duration": 3,
        "max_credits": 9,
        "out": f"{ROOT}/vid/scene-{i:02d}.mp4".replace("\\", "/"),
    }
    for i in range(1, 48)
]

with open(os.path.join(HERE, "vid_jobs.json"), "w", encoding="utf-8") as f:
    json.dump(vid_jobs, f, ensure_ascii=False, indent=1)

print(f"Generated {len(img_jobs)} image jobs (47 scenes + 2 thumbs, 0 credits) and {len(vid_jobs)} video jobs (423 credits).")
