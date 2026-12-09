"""산타 편 컷 이미지 프롬프트 (Flow 이미지, 9:16). python prompts_storyboard.py → prompts.json"""
import json
PRE = ("Vertical portrait 9:16 composition. Handmade claymation diorama photo, lumpy plasticine, felt and cardboard set "
       "with visible fingerprints, warm cozy Christmas night lighting from colorful string lights. ")
POST = (" Absolutely no text, letters or numbers anywhere. All humans have the same plain peach-beige clay skin.")
W = ("a very chubby round-bellied man made of lumpy plasticine with a round chubby face, puffy cheeks, big googly eyes, "
     "pink cheek blush, wearing light-blue striped pajamas and a white mesh hairnet cap")
F = ("a second very chubby round-bellied man made of plasticine, same round chubby face and googly eyes, wearing "
     "mint-green striped pajamas and a white mesh hairnet cap")
S = ("a chubby clay Santa Claus with a bright red suit with white fluffy trim, a big fluffy white cotton-wool beard, "
     "round belly, black belt and black boots, rosy cheeks")
R = "small brown clay reindeer with cardboard antlers"
C = {
 "01_hookA": f"Night sky full of swirling snow. A red wooden clay sleigh pulled by eight {R} dives steeply toward a snowy clay rooftop; {S} plunges head-first into the brick chimney, and a huge explosion of white snow powder bursts out of the chimney toward the camera. Dramatic, dynamic, motion streaks.",
 "02_hookB": f"A bedroom whose walls and ceiling are completely covered with dozens of mirrors. In every mirror the reflection shows {S} frozen mid-step on one leg, arms out, like a statue; dozens of identical frozen Santas fill the frame. Eerie and funny.",
 "03": f"Dark bedroom at night, Christmas tree glowing in the corner. {W} lies in bed under a patchwork quilt pretending to sleep, one eye shut and the other eye open just a sly narrow slit.",
 "04": f"Bedroom doorway at night, door slightly ajar. {S} sneakily peeks his head and beard around the door edge into the dark bedroom.",
 "05": f"Dark bedroom. {W} lies in bed with both eyes tightly closed. In the middle of the room {S} takes a huge exaggerated tiptoe stride toward the bed.",
 "06": f"Dark bedroom. {W} in bed with eyes wide open. In the middle of the room {S} is frozen stiff on one leg mid-step, arms out, eyes fixed, perfectly still like a statue.",
 "07": f"Next to a decorated Christmas tree, {S} stands frozen stiff among many small Santa Claus figurines and ornaments of the same look, blending in perfectly like just another decoration.",
 "08": f"Close-up: {W} lying in bed staring with eyes opened impossibly wide, bulging googly eyes, eyebrows raised, determined not to blink.",
 "09": f"Dark bedroom seen from behind the bed. {W} in bed blinks; {S} is suddenly much closer, frozen one meter from the bed, one foot lifted.",
 "10": f"{W} lies in bed with a small desk fan placed right in front of his face blowing hard; his eyelids, cheeks and hairnet flap in the wind, eyes stubbornly open and watery.",
 "11": f"Close-up: {W} squeezes a small eye-drop bottle over his face, one eye scrunched tightly shut as the drop falls.",
 "12": f"Extreme close-up: {W} in bed opens his eyes and {S}'s face is right in front of his nose, frozen motionless, nose to nose. Funny shock.",
 "13": f"{W} and {F} sit back to back in the middle of the bed, each staring in a different direction, guarding the room like soldiers.",
 "14": f"View out of the bedroom window at night: eight {R} land one after another in a row on the snowy garden, Santa's red sleigh behind them.",
 "15": f"Dark bedroom: {R}s and {S} creep sneakily out of the wardrobe, from behind the curtains and from under the bed, all approaching the bed at once.",
 "16": f"A bedroom where every wall and the ceiling are covered with mirrors of many sizes; {W} and {F} sit on the bed in the center; the mirrors reflect {S} and several {R}s all frozen mid-step like statues.",
 "17": f"Living room at night with a fireplace and Christmas tree. A small clay CCTV security camera hangs from the ceiling corner; below it a desk with six small cardboard TV monitors.",
 "18": f"{W} sits in front of six small cardboard monitors; every screen shows {S} frozen in a strange pose like a doll, a different pose on each screen. The worker frowns, confused.",
 "19": f"A {R} with a glowing bright red nose shines a powerful beam of red light like a spotlight into the bedroom; {W} and {F} on the bed shield their eyes, blinded.",
 "20": f"{W} and {F} sit on the bed side by side wearing huge round black sunglasses, deadpan expressions, arms crossed.",
 "21": f"{S} leans very close and peers into the black sunglasses of {W}, tilting his head, confused, trying to tell whether the eyes behind are open or closed.",
 "22": f"Wide shot of the whole bedroom completely frozen in a standoff: {W} and {F} in sunglasses on the bed, {S} at the foot of the bed, eight {R}s around the room, nobody moving.",
 "23": f"Same frozen bedroom standoff, a round clay wall clock with spinning hands in the foreground, the window behind starting to glow with pale pink dawn light.",
 "24": f"Morning sunlight streams into the living room. {S} sheepishly climbs up into the fireplace chimney, only his boots visible, leaving one wrapped gift box with a red ribbon on the floor.",
 "25": f"Bright snowy Finnish Santa village in daytime: wooden log cabins covered with snow, pine trees, and {S} sitting relaxed on a big wooden chair waving cheerfully.",
 "26": f"Snowy Santa village: {W} and {F}, both wearing big black sunglasses and pajamas in the snow, stand blankly in front of {S} who waves at them; the two men stare with empty stunned faces.",
}
json.dump([{"key": k, "prompt": PRE + v + POST} for k, v in C.items()], open("prompts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(C))
