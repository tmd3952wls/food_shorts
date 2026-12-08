"""새 채널 프로필 시안 3종 800x800 (+ 원형 미리보기 시트)."""
import numpy as np, cv2
from PIL import Image, ImageDraw
P = "C:/Users/tmd39/flow-mcp-out/CH3_parts/"
# (파일, 이름, 정사각형 한 변, 얼굴 중심 x, y)
SPEC = [("scene-01.jpeg", "profile_A_yellow_smug", 1720, 765, 1190),
        ("scene-02.jpeg", "profile_B_red_shock", 1780, 765, 1230),
        ("scene-03.jpeg", "profile_C_mint_deadpan", 1700, 765, 1270)]
tiles = []
for f, name, s, cx, cy in SPEC:
    im = Image.open(P + f).convert("RGB")
    a = np.asarray(im)                                             # 가장자리 색을 이어 붙여 여백 확보(이음선 없게)
    rep = cv2.copyMakeBorder(a, 0, 0, 400, 400, cv2.BORDER_REPLICATE)
    soft = cv2.GaussianBlur(rep, (0, 0), 25)
    w = np.zeros(rep.shape[:2], np.float32); w[:, :400] = 1; w[:, -400:] = 1
    w = cv2.GaussianBlur(w, (0, 0), 30)[..., None]
    w[:, 440:-440] = 0
    big = Image.fromarray((soft * w + rep * (1 - w)).astype(np.uint8))
    l = cx + 400 - s // 2; t = max(0, min(im.height - s, cy - s // 2))
    sq = big.crop((l, t, l + s, t + s)).resize((800, 800), Image.LANCZOS)
    sq.save(name + ".png"); sq.save(name + ".jpg", quality=92)
    c = sq.resize((360, 360), Image.LANCZOS)
    m = Image.new("L", c.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 359, 359), fill=255)
    tile = Image.new("RGB", (400, 400), (24, 24, 24)); tile.paste(c, (20, 20), m)
    small = sq.resize((88, 88), Image.LANCZOS)                     # 댓글 크기
    m2 = Image.new("L", small.size, 0); ImageDraw.Draw(m2).ellipse((0, 0, 87, 87), fill=255)
    tile.paste(small, (300, 300), m2)
    tiles.append(tile)
sheet = Image.new("RGB", (1200, 400), (24, 24, 24))
for i, t in enumerate(tiles): sheet.paste(t, (i * 400, 0))
sheet.save("profiles_preview.jpg", quality=90)
print("ok")
