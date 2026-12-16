# 자막 화면별 싱크 대조: cd <편>/full/audio && python <이 파일> [총길이초]. 화면 창마다 받아써서 대본과 비교(0.8 미만 확인)
import sys, json, re, subprocess, difflib, numpy as np
sys.path.insert(0, 'C:/Users/tmd39/Desktop/factory_shorts/bmat/tools')
import make_typo_subs as m
from pathlib import Path
from faster_whisper import WhisperModel
scr = m.build_screens(Path('.'), int(float(sys.argv[1])*30) if len(sys.argv)>1 else 1300)
print('screens', len(scr), 'lint', m.lint(scr))
pcm = subprocess.run(["ffmpeg","-v","error","-i","narration.wav","-f","f32le","-ac","1","-ar","16000","-"],capture_output=True,check=True).stdout
a = np.frombuffer(pcm, dtype=np.float32)
mdl = WhisperModel("medium", device="cpu", compute_type="int8")
N2K = {"40":"마흔","3":"세","10":"십","100":"백","5":"다섯"}
bad = 0
for k, s in enumerate(scr, 1):
    t0, t1 = s['start']/30, s['end']/30
    seg = a[int(t0*16000):int(t1*16000)].copy()
    segs, _ = mdl.transcribe(seg, language="ko", beam_size=5, vad_filter=False, condition_on_previous_text=False)
    hyp = "".join(x.text for x in segs)
    ref = re.sub(r"[^가-힣0-9]", "", s['text']); h = re.sub(r"[^가-힣0-9]", "", hyp)
    for d_, kr in N2K.items(): h = re.sub(r"(?<!\d)"+d_+r"(?=[가-힣]|$)", kr, h) if d_ not in ("24","11","1") else h
    r = difflib.SequenceMatcher(None, ref, h).ratio()
    flag = "" if r >= 0.8 else "  <<< 확인"
    if flag: bad += 1
    print(f"{k:2d} {t0:5.2f}-{t1:5.2f} ({t1-t0:.2f}s) {s['text']} | {hyp.strip()} | {r:.2f}{flag}")
print("확인 필요", bad)
