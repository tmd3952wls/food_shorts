"""컷별 영상 프롬프트 (Omni 1.2 Flash 720p, first_frame = storyboard 이미지)."""
import json
PRE = ("NO SUBTITLES, NO CAPTIONS, NO TEXT OF ANY KIND ON SCREEN. Clumsy amateur claymation stop-motion animation, choppy 12 frames per second "
       "stop-motion movement with slight frame-to-frame jitter, lumpy plasticine, felt and cardboard set exactly as in the first frame. ")
POST = (" No music. No speech, no voices. NO TEXT ON SCREEN: never add subtitles, captions, titles, speech transcripts, words or letters "
        "anywhere in the picture, at any moment; any speech is heard only, never written.")
A = {  # cut: (action, camera, sound)
 1: ("From the very first frame the sleigh swoops down and Santa slams head-first into the chimney; a huge burst of snow powder EXPLODES out of the chimney toward the camera, reindeer fly past overhead.", "fast dramatic push-in toward the chimney with a hard shake on impact", "a whooshing sleigh dive, jingling sleigh bells, a big soft snowy THUMP and burst"),
 2: ("The chubby man in bed keeps one eye tightly shut and slowly opens the other eye to a sly narrow slit, glancing around; his belly rises and falls as he fakes sleep.", "slow push-in toward his face", "quiet room tone, fake soft snoring"),
 3: ("Santa slowly and sneakily slides his head around the door edge, eyes darting left and right, beard swaying.", "static, slight slow push-in", "a soft door creak"),
 4: ("With the man's eyes shut, Santa takes one big exaggerated tiptoe stride toward the bed, arms raised sneakily.", "static wide shot", "one soft tiptoe step on wooden floor"),
 5: ("Santa freezes completely stiff on one leg mid-step like a statue; only the man's googly eyes in bed move, darting suspiciously.", "static, tiny push-in", "a sudden silence, a single tiny squeak"),
 6: ("Everything stays still; Santa stands frozen among the figurine Santas, then only his eyeballs slowly slide sideways and back, perfectly blending in.", "slow sideways dolly along the shelf of figurines", "faint twinkling Christmas lights hum"),
 7: ("The man in bed opens his eyes impossibly wide and holds them open, eyelids trembling with effort, eyes starting to water.", "slow push-in to his eyes", "a tense rising hum"),
 8: ("The man blinks once quickly; in a jump-cut Santa is suddenly much closer to the bed, frozen with one foot lifted.", "static with a small snap zoom on the blink", "a quick whoosh on the blink"),
 9: ("The desk fan blows hard into the man's face: his cheeks ripple, hairnet flutters, eyes stay stubbornly open and watery.", "static close shot with slight shake", "a loud whirring fan"),
 10: ("He squeezes the eye-drop bottle, a drop falls, and he squeezes his eye shut with a big wince.", "close-up, static", "a tiny squeeze and plip of the drop"),
 11: ("He opens his eyes and Santa's face is right at his nose, both frozen; the man's mouth slowly drops open in shock.", "extreme close-up, slight snap zoom", "a comic dramatic sting of surprise"),
 12: ("The two chubby men on the bed turn their heads in different directions like guards, then stiffly switch directions.", "static medium shot", "creaking bed springs"),
 13: ("Eight reindeer land one by one in a row on the snowy garden outside the window, snow puffing up at each landing; the sleigh slides in behind.", "static through the window", "soft hoof thumps in snow, sleigh bells"),
 14: ("Reindeer and Santa creep sneakily out of the wardrobe, from behind the curtains and from under the bed, all moving toward the bed at once.", "slow push-in from the bed's point of view", "sneaky creaking floorboards"),
 15: ("In every mirror Santa and the reindeer stay frozen mid-step; the two men on the bed slowly turn their heads, eyeing all the mirrors.", "slow orbit around the bed", "a faint mirror shimmer"),
 16: ("The CCTV camera on the ceiling slowly pans side to side; the monitors flicker on one by one.", "slow tilt down from the camera to the monitors", "a small motor whir, monitor buzz"),
 17: ("The man leans toward the monitors squinting; on every screen Santa stays frozen in a different doll-like pose; he presses rewind and the screens flicker but Santa never moves.", "slow push-in over his shoulder", "VCR rewind whir, button clicks"),
 18: ("The reindeer's red nose blazes brighter and brighter like a spotlight; the two men flinch and shield their eyes.", "static with a bright light bloom", "an electric hum rising"),
 19: ("The two men slowly put on their huge black sunglasses in perfect sync, then sit motionless with arms crossed.", "static medium shot, tiny push-in", "a cool click"),
 20: ("Santa leans in closer and closer to the sunglasses, tilts his head left, then right, squinting, completely puzzled.", "slow push-in", "a puzzled hmm-like squeak of clay, no voice"),
 21: ("The whole room stays frozen in the standoff; only tiny breathing motions; dust floats in the light.", "very slow wide push-in", "deep silence, a ticking clock"),
 22: ("The clock hands spin around fast while the window behind brightens from night to pink dawn.", "static, time-lapse feel", "fast ticking clock"),
 23: ("Santa sheepishly climbs up into the chimney until only his boots dangle, then they disappear upward; the gift box stays on the floor.", "static medium shot", "scrambling and a soft sooty puff"),
 24: ("Santa on the big chair waves cheerfully, snow gently falling over the log cabins.", "slow push-in", "gentle sleigh bells, light wind"),
 25: ("The two men in sunglasses and pajamas stand motionless in the snow staring blankly at the waving Santa; a single snowflake lands on one man's sunglasses.", "slow push-in, then hold still", "quiet wind, one faint jingle"),
}
json.dump({str(k): PRE + f"Action: {a} Camera: {c}. Sound: {s}." + POST for k, (a, c, s) in A.items()}, open("prompts_video.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(A))
