"""투썸 스초생 원가 편 24개 씬 영상 프롬프트 → vid_jobs.json (Omni 1.2 Flash 720p, 3초 x 24 = 216크레딧)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every person very fat "
       "with a huge round belly, and keep each person's face, hair, hairnet cap, necktie and trousers exactly as in the first frame. ")
POST = " No music. No speech, no voices. No text, no subtitles."

M = "the fat junior in the white hairnet cap"
F = "the bald fat factory chief with a red necktie"
D = "the fat assistant manager with 2:8 parted hair and a yellow necktie"

A = {
    1: ("From the very first frame the silver cake knife slices powerfully down through the giant chocolate strawberry cake, glossy red strawberries, thick chocolate cream and dark crunch pearls burst outward toward the camera.",
        "fast punchy push-in with snappy camera shake", "a rich creamy slice, crunchy chocolate pop, juicy berry splash"),
    2: (f"{M}'s jaw drops wider and his googly eyes pop forward shaking the long blank receipt in shock; behind him {F} chomps happily on the chocolate strawberry cake.",
        "quick snap push-in toward the junior's shocked face", "a paper receipt flutter, cartoon jaw-drop boing, happy chomp"),
    3: (f"{M} peers intensely through the magnifying glass squinting his eye, then slams the whisk and blank calculator firmly onto the table.",
        "snappy low-angle push-in", "a heavy wooden table thud, sharp metallic clink"),
    4: (f"{D} sets the whole chocolate strawberry cake down onto the silver kitchen scale pan with a little bounce, leaning in closely with wide eyes.",
        "snappy side push-in", "a soft heavy cake thud on metal, crisp scale beep"),
    5: ("The two chubby clay hands swiftly arrange the chocolate sponge, chocolate cream, dark crunch pearls and red strawberries into four neat parallel columns on the steel tray using chopsticks.",
        "static top-down shot with quick stop-motion snaps", "quick chopstick clicks, soft creamy plops, crisp pearl taps"),
    6: (f"{D} sprints rapidly forward into the kitchen wobbling with the egg carton, flour sack and butter block in his arms, sweat drops flying.",
        "fast tracking pull-back ahead of him", "hurried clay footsteps, rattling cardboard egg carton"),
    7: ("Both white eggs crack sharply dropping yolks and whites into the bowl while the sieve shakes rapidly releasing a big cloud of white flour.",
        "fast macro push-in", "two crisp egg cracks, liquid splash, powdery sieve poof"),
    8: ("Sparkling white sugar and rich dark cocoa powder pour rapidly together into the steel bowl, swirling clouds of cocoa dust puffing upward.",
        "fast macro push-in", "crisp dry sugar pour swoosh, soft powdery poof"),
    9: ("Golden melted butter and milk pour smoothly into the chocolate batter on the left, then the camera whips right to the glowing oven where the dark chocolate cake rises taller.",
        "quick horizontal whip-pan from bowl to oven", "thick liquid pouring, warm oven timer hum"),
    10: (f"{M} thrusts the round dark chocolate sponge layer forward with a deadpan blink; beside him {F}'s googly eyeballs pop forward comically on stalks in extreme disbelief.",
         "quick snap push-in", "a soft sponge whoosh, cartoon eyeball spring boing"),
    11: (f"{M} wags his finger firmly shaking his head, then {D} steps boldly forward hoisting the giant glossy dark chocolate block high on his shoulders.",
         "low-angle dynamic tilt up", "a heavy thud of a giant chocolate block, proud stomp"),
    12: ("Thick rich glossy white heavy cream pours continuously in a smooth heavy ribbon from the carton into the steel bowl, forming lush swirling waves.",
         "fast macro push-in", "thick rich liquid pouring glug-glug into a steel bowl"),
    13: ("Thick glossy molten dark chocolate ganache cascades heavily like a velvet waterfall onto the white whipped cream as dark chocolate chips tumble alongside.",
         "fast macro push-in", "rich thick glossy chocolate pouring swoosh"),
    14: (f"{M} holds the tiny glossy dark crunch pearl in silver tweezers closer to his squinting eyes, turning it slightly under the spotlight.",
         "tight macro push-in", "metallic tweezer click, curious hum"),
    15: ("The giant glossy dark chocolate pearl splits sharply in half right in front of the camera, crisp golden biscuit wafer crumbs flying outward.",
         "fast snap macro push-in", "a loud crisp crunchy chocolate snap and crackle"),
    16: ("Hundreds of shiny dark chocolate crunch pearls rain down rapidly like hail onto the dark chocolate cream cake layer, bouncing and sparkling.",
         "snappy macro push-in", "rapid crisp rattling hail of chocolate balls"),
    17: ("Chubby clay hands swiftly place shiny red winter strawberries upright one after another onto the chocolate cake top until the entire top is packed solid.",
         "snappy top-down push-in", "rapid soft fruity plop-plop-plop taps"),
    18: (f"The bruised squished strawberry in the foreground droops sadly leaking a tiny red drop; behind it {F} shakes his head slowly and slumps with a heavy tired sigh.",
         "slow lateral slide across the plate", "a soft sad squish, heavy tired exhale"),
    19: ("The metallic disc inside the glass analog electric meter whirls furiously faster and faster while bright yellow clay sparks pop around the rim.",
         "fast macro push-in with electric jitter", "rapid electric meter whirring, sharp electrical zaps"),
    20: (f"Warm golden holiday spotlight shimmers across the pristine strawberry chocolate cake hero in front; blurred behind it {M} wipes sweat from his brow smiling proudly.",
         "slow smooth cinematic macro push-in", "a sparkling chime hum, soft relieved exhale"),
    21: (f"{M} rapidly mashes the blank calculator buttons with furious determination, bright yellow impact sparks popping off each press.",
         "tight punchy push-in with slight camera bounce", "rapid chunky plastic calculator button clicks"),
    22: ("Chubby clay hands place the tiny birthday candle and plastic knife neatly beside the cake inside the white window cake box and start folding the lid.",
         "snappy top-down push-in", "crisp cardboard rustle, light plastic clink"),
    23: (f"{F} lies flat on the floor with dizzy spiral eyes wobbling while firmly raising one approving thumbs-up hand; beside him {D} frantically flaps the cardboard fan.",
         "quick comic push-in", "a cartoon dizzy wobble, rapid paper fan whooshes"),
    24: (f"{M} takes a big happy bite of the chocolate strawberry cake, chews with dark chocolate cream smudged on his lip, nods impressed and raises a big thumbs-up to the camera.",
         "smooth push-in straight to his approving face", "a rich creamy bite, happy crunch, crisp thumbs-up pop"),
}

prompts = {str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()}
json.dump(prompts, open(os.path.join(HERE, "prompts_video.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

R = ROOT.replace("\\", "/")
jobs = [
    {
        "start": f"{R}/storyboard_v1/scene-{k:02d}.jpeg",
        "prompt": prompts[str(k)],
        "duration": 3,
        "max_credits": 9,
        "out": f"{R}/vid/scene-{k:02d}.mp4",
    }
    for k in range(1, 25)
]
json.dump(jobs, open(os.path.join(HERE, "vid_jobs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"24 video jobs written ({len(jobs)*9} credits total)")
