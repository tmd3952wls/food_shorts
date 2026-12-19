"""머랭롤 원가 편 24개 씬 영상 프롬프트 → vid_jobs.json (Omni 1.2 Flash 720p, 3초 x 24 = 216크레딧)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PRE = ("Clumsy amateur claymation stop-motion animation, choppy 12 frames per second stop-motion movement with slight "
       "frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. Keep every person very fat "
       "with a huge round belly, and keep each person's face, hair, hairnet cap, and necktie exactly as in the first frame. ")
POST = " No music. No speech, no voices. No text, no subtitles."

M = "the fat junior in the white hairnet cap"
F = "the bald fat factory chief with a red necktie"
D = "the fat assistant manager with 2:8 parted hair and a yellow necktie"

A = {
    1: ("From the very first frame the bread knife slices forcefully down through the giant meringue roll cake, crunchy meringue shards and whipped cream burst outward toward the camera.",
        "fast punchy push-in with snappy camera shake", "a loud crisp meringue crunch, knife slice, creamy pop"),
    2: (f"{M}'s jaw drops wider and his googly eyes pop forward shaking the long blank receipt in shock; behind him {F} chomps happily on the meringue roll.",
        "quick snap push-in toward the junior's shocked face", "a paper receipt flutter, cartoon jaw-drop boing, happy chomp"),
    3: (f"{M} peers intensely through the magnifying glass squinting his eye, then slams the whisk and blank calculator firmly onto the table.",
        "snappy low-angle push-in", "a heavy wooden table thud, sharp metallic clink"),
    4: ("The two chubby clay hands swiftly separate the meringue crust, whipped cream and strawberries into three neat parallel rows on the steel tray using metal chopsticks.",
        "static top-down shot with quick stop-motion snaps", "quick chopstick clicks, crisp crust crunch, soft squishy plops"),
    5: (f"{D} sprints rapidly forward into the kitchen wobbling with the giant 30-egg carton held high overhead, sweat drops flying.",
        "fast tracking pull-back ahead of him", "hurried clay footsteps, rattling cardboard egg carton"),
    6: ("All five white clay eggs crack open in quick succession above the steel bowl, clear egg whites pouring down like glossy waterfalls as shells fly out.",
        "quick top-down push-in", "five rapid crisp egg cracks, glossy liquid splashing into metal bowl"),
    7: (f"The five bright orange-yellow egg yolks jiggle and wobble prominently in the foreground glass bowl; behind them {F} shakes his head slowly and slumps with a heavy sigh.",
        "slow lateral slide across the yolks", "soft gloopy jiggle, a heavy tired exhale"),
    8: (f"{M} rapidly mashes the blank calculator buttons with furious determination, his eyebrows furrowing tighter with each slam.",
        "tight punchy push-in with slight camera bounce", "rapid chunky plastic calculator button clicks"),
    9: ("Sparkling white granulated sugar pours down rapidly like a waterfall into the steel bowl of egg whites, tiny sugar grains bouncing and glittering.",
        "fast macro push-in", "crisp dry sugar pouring swoosh, light metallic shimmer"),
    10: ("The metal sieve shakes rapidly back and forth, releasing a dramatic puff and billowing cloud of fine white cornstarch powder onto the meringue.",
         "snappy macro push-in", "metallic sieve rattle, soft powdery poof"),
    11: ("The chubby fingers squeeze the yellow lemon half harder, three bright golden drops falling sharply onto the white meringue and sending tiny ripples across it.",
         "macro slow-motion drop focus", "a bright juicy squeeze, three crisp liquid plop drops"),
    12: ("The heavy whisk spins furiously in the left bowl whipping stiff white meringue peaks upward while the golden meringue sheet inside the glowing oven on the right puffs higher.",
         "quick horizontal whip-pan from bowl to oven", "fast electric mixer whir, warm oven timer hum"),
    13: (f"{M} thrusts the thin golden meringue sheet forward with a deadpan blink; beside him {F}'s googly eyes spin and pop out in total disbelief.",
         "quick snap push-in", "a crisp paper-like sheet rustle, cartoon shock pop"),
    14: (f"{M} wags his finger firmly shaking his head, then {D} steps boldly forward hugging the comically huge blank cream carton like a trophy.",
         "low-angle dynamic tilt up", "a heavy thud of a giant carton, proud rustle"),
    15: ("Thick rich glossy white heavy cream pours continuously in a smooth heavy ribbon from the carton into the steel bowl, forming lush swirling waves.",
         "fast macro push-in", "thick rich liquid pouring glug-glug into a steel bowl"),
    16: ("The silver spoon tilts down and drops the thick velvety scoop of mascarpone cheese plopping right into the whipped cream with a soft creamy splash.",
         "tight macro push-in", "a soft thick creamy plop and gentle squelch"),
    17: ("The silver tweezers precisely grip the green stem of the bright red center strawberry and snap it cleanly off with a sharp crisp flick.",
         "tight macro push-in", "metallic tweezer click, crisp fresh leaf snap"),
    18: ("Three plump glossy red strawberries bounce down onto the silver pan of the blank kitchen scale one-two-three, gleaming brightly under warm light.",
         "snappy low-angle push-in", "three soft fruity thuds, a bright digital scale beep"),
    19: ("The metallic disc inside the glass analog electric meter whirls furiously faster and faster while bright yellow clay sparks pop around the rim.",
         "fast macro push-in with electric jitter", "rapid electric meter whirring, sharp electrical zaps"),
    20: ("As the chubby hands roll up the parchment paper, a huge jagged lightning crack snaps wide open across the golden meringue crust with dry crumbs flying outward.",
         "quick top-down snap zoom onto the crack", "a loud dramatic crisp crack-snap, dry crumbs scattering"),
    21: (f"Warm golden light shimmers gently across the freshly sliced strawberry meringue roll hero slice in front; blurred in the background {M} wipes sweat from his brow with relief.",
         "slow smooth cinematic macro push-in", "a sparkling chime hum, soft relieved exhale"),
    22: ("The chubby hands neatly fold the kraft cardboard box lid down over the meringue roll slice and snap the tab shut cleanly.",
         "snappy top-down push-in", "crisp cardboard folding rustle, clean box snap shut"),
    23: (f"{F} lies flat on the floor with dizzy spiral eyes wobbling and legs kicking faintly while {D} frantically flaps the cardboard fan back and forth beside him.",
         "quick comic push-in", "a cartoon dizzy wobble, rapid paper fan whooshes"),
    24: (f"{M} takes a big crunchy bite of the strawberry meringue roll, chews once with whipped cream smudged on his lip, and locks deadpan eyes straight into the camera.",
         "slow deadpan push-in straight to his face", "a big loud crisp meringue crunch, soft chewing"),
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
