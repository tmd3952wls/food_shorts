"""점심 메뉴 편 훅 장면 Blender 시험: 회의실, 뚱뚱한 점토 직원 4명이 선풍기처럼 손을 돌리며 가위바위보, 서류가 날아감.
사용: blender -b -P hook_scene.py -- still 12 [scale%]   → renders/still_0012.png
      blender -b -P hook_scene.py -- anim                → renders/f_####.png (12fps, 36장)
"""
import bpy, math, random, sys, os
from mathutils import Vector, Matrix, Euler

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["still", "12"]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "renders")
os.makedirs(OUT, exist_ok=True)
FRAMES = 36            # 12fps × 3초
random.seed(7)

# ---------------------------------------------------------------- 초기화
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 12
sc.frame_start, sc.frame_end = 1, FRAMES
prefs = bpy.context.preferences.edit


def interp(kind):
    prefs.keyframe_new_interpolation_type = kind


# ---------------------------------------------------------------- 재질
def clay(name, color, rough=0.72, sss=0.12, bump=0.45, fp=0.3, shiny=False, dent=0.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    p = N["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = 0.32 if shiny else rough
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
    p.inputs["Subsurface Scale"].default_value = 0.04
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 8
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 45
    try:
        vo.feature = "DISTANCE_TO_EDGE"
    except Exception:
        pass
    b1 = N.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = bump; b1.inputs["Distance"].default_value = 0.02
    b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = fp; b2.inputs["Distance"].default_value = 0.004
    L.new(tc.outputs["Object"], nz.inputs["Vector"]); L.new(tc.outputs["Object"], vo.inputs["Vector"])
    L.new(nz.outputs["Fac"], b1.inputs["Height"])
    L.new(vo.outputs["Distance"], b2.inputs["Height"])
    L.new(b1.outputs["Normal"], b2.inputs["Normal"])
    nd = N.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value = 28; nd.inputs["Detail"].default_value = 3
    b3 = N.new("ShaderNodeBump"); b3.inputs["Strength"].default_value = dent; b3.inputs["Distance"].default_value = 0.008
    L.new(tc.outputs["Object"], nd.inputs["Vector"]); L.new(nd.outputs["Fac"], b3.inputs["Height"])
    L.new(b2.outputs["Normal"], b3.inputs["Normal"])
    L.new(b3.outputs["Normal"], p.inputs["Normal"])
    try:
        p.inputs["Specular IOR Level"].default_value = 0.3
    except Exception:
        pass
    # 살짝 얼룩진 색
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.18
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3
    L.new(tc.outputs["Object"], nz2.inputs["Vector"])
    mix.inputs[6].default_value = (*color, 1)
    L.new(nz2.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], p.inputs["Base Color"])
    return m


def flat(name, color, rough=0.8, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1); p.inputs["Roughness"].default_value = rough
    if emit:
        p.inputs["Emission Color"].default_value = (*color, 1); p.inputs["Emission Strength"].default_value = emit
    return m


def cardboard(name, color):
    m = clay(name, color, rough=0.9, sss=0.0, bump=0.12, fp=0.0, dent=0.1)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    w = N.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 70; w.inputs["Distortion"].default_value = 0.0
    b = N.new("ShaderNodeBump"); b.inputs["Strength"].default_value = 0.7; b.inputs["Distance"].default_value = 0.01
    tc = [n for n in N if n.type == "TEX_COORD"][0]
    L.new(tc.outputs["Object"], w.inputs["Vector"]); L.new(w.outputs["Fac"], b.inputs["Height"])
    L.new([n for n in N if n.type == "BUMP"][-2].outputs["Normal"], b.inputs["Normal"])
    L.new(b.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])
    return m


def wood(name, color):
    m = clay(name, color, rough=0.55, sss=0.0, bump=0.1, fp=0.0)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = 1.2; w.inputs["Distortion"].default_value = 6
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (color[0] * 0.7, color[1] * 0.7, color[2] * 0.7, 1)
    ramp.color_ramp.elements[1].color = (*color, 1)
    tc = [n for n in N if n.type == "TEX_COORD"][0]
    L.new(tc.outputs["Object"], w.inputs["Vector"]); L.new(w.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], N["Principled BSDF"].inputs["Base Color"])
    return m


SKIN = clay("skin", (0.62, 0.36, 0.24), sss=0.25)
SKIN_SHINY = clay("skin_shiny", (0.62, 0.36, 0.24), sss=0.25, shiny=True)
CHEEK = clay("cheek", (0.8, 0.22, 0.2), sss=0.2)
SHIRT = clay("shirt", (0.82, 0.82, 0.78), sss=0.05)
SUIT = clay("suit", (0.05, 0.07, 0.16))
BLUESHIRT = clay("blueshirt", (0.42, 0.6, 0.85), sss=0.05)
COAT = clay("coat", (0.88, 0.9, 0.92), sss=0.05)
PANTS = clay("pants", (0.2, 0.22, 0.28))
SHOE = clay("shoe", (0.05, 0.05, 0.05), rough=0.35)
EYEW = clay("eyewhite", (0.97, 0.97, 0.95), rough=0.25, sss=0.0, bump=0.05)
PUPIL = clay("pupil", (0.01, 0.01, 0.01), rough=0.15, sss=0.0, bump=0.0)
BROW = clay("brow", (0.12, 0.08, 0.06))
HAIR = clay("hair", (0.05, 0.04, 0.035), rough=0.45)
MOUTH = clay("mouth", (0.35, 0.08, 0.07))
TIE = {"red": clay("tie_red", (0.75, 0.06, 0.05)), "blue": clay("tie_blue", (0.08, 0.2, 0.65)),
       "yellow": clay("tie_yellow", (0.95, 0.72, 0.05))}
BLACK = clay("glasses", (0.02, 0.02, 0.02), rough=0.3, sss=0.0)
NET = clay("net", (0.98, 0.98, 0.98), sss=0.0, bump=0.0)
PAPER = flat("paper", (0.95, 0.94, 0.9), rough=0.9)
WALL = cardboard("wall", (0.46, 0.3, 0.15))
WALL2 = cardboard("wall2", (0.4, 0.26, 0.13))
FLOORC = cardboard("floorc", (0.36, 0.23, 0.11))
TAPE = clay("tape", (0.75, 0.62, 0.38), rough=0.35, sss=0.0, bump=0.05, fp=0.0, dent=0.05)
SEAM = flat("seam", (0.08, 0.05, 0.03))
FELT = clay("felt", (0.04, 0.22, 0.08), rough=0.95, sss=0.0, bump=0.6, fp=0.0, dent=0.6)
STICK = clay("stick", (0.72, 0.5, 0.28), rough=0.7, sss=0.0, bump=0.2, fp=0.0, dent=0.15)
CAB = cardboard("cab", (0.5, 0.35, 0.2))
PIN = {c: clay("pin" + str(i), c, rough=0.3, sss=0.0, bump=0.0, fp=0.0, dent=0.0) for i, c in enumerate([(0.8, 0.05, 0.05), (0.05, 0.3, 0.8), (0.9, 0.7, 0.05)])}
FLOOR = wood("floor", (0.3, 0.16, 0.07))
TABLEW = wood("table", (0.42, 0.22, 0.1))
SKY = flat("sky", (0.35, 0.6, 0.95), emit=0.7)
BOARD = clay("board", (0.96, 0.96, 0.95), rough=0.3, sss=0.0, bump=0.05)
FRAMEM = clay("frame", (0.55, 0.55, 0.58), rough=0.4)
LEAF = clay("leaf", (0.18, 0.5, 0.15))
POT = clay("pot", (0.7, 0.32, 0.2))


# ---------------------------------------------------------------- 도형 도우미
def lumpy(o, sub=2, amt=0.03, scale=0.4):
    o.modifiers.new("sub", "SUBSURF").levels = sub
    o.modifiers["sub"].render_levels = sub
    if amt:
        t = bpy.data.textures.new(o.name + "_n", "CLOUDS"); t.noise_scale = scale
        d = o.modifiers.new("lump", "DISPLACE"); d.texture = t; d.strength = amt; d.texture_coords = "OBJECT"


def sph(name, loc, scale, mat, parent=None, rot=(0, 0, 0), amt=0.028, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    lumpy(o, 1, amt)
    if parent:
        o.parent = parent
    return o


def cyl(name, loc, r, depth, mat, parent=None, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    if parent:
        o.parent = parent
    return o


def box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(mat)
    if bevel:
        bm = o.modifiers.new("bev", "BEVEL"); bm.width = bevel; bm.segments = 3
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


# ---------------------------------------------------------------- 방 (골판지 상자 디오라마)
box("floor_back", (0, 0, -0.03), (14, 14, 0.04), SEAM, bevel=0)
for i, (x0, w_) in enumerate([(-3.0, 3.0), (0.03, 3.0), (3.06, 3.0)]):
    box(f"floor{i}", (x0, 0, 0), (w_ - 0.03, 14, 0.02), FLOORC, bevel=0.004)
box("wall_backing", (0, 2.7, 2.5), (9, 0.05, 5), SEAM, bevel=0)
for i, x0 in enumerate([-3.0, 0.0, 3.0]):
    box(f"wall_back{i}", (x0, 2.6, 2.3), (2.97, 0.1, 4.6), WALL if i % 2 == 0 else WALL2, bevel=0.01)
for x0 in (-1.5, 1.5):
    box(f"tape{x0}", (x0, 2.54, 2.3), (0.16, 0.02, 4.6), TAPE, bevel=0.003)
box("ceiling", (0, 0, 4.6), (9, 9, 0.1), WALL2, bevel=0)
box("wall_left", (-3.2, 0, 2.5), (0.1, 9, 5), WALL2, bevel=0)
box("wall_right", (3.2, 0, 2.5), (0.1, 9, 5), WALL2, bevel=0)
# 창문 (골판지 틀)
box("win_frame", (1.55, 2.53, 3.15), (1.2, 0.08, 1.05), CAB, bevel=0.02)
box("win_sky", (1.55, 2.48, 3.15), (1.02, 0.02, 0.87), SKY, bevel=0)
box("win_bar_v", (1.55, 2.46, 3.15), (0.06, 0.04, 0.9), CAB)
box("win_bar_h", (1.55, 2.46, 3.15), (1.05, 0.04, 0.06), CAB)
# 초록 펠트 게시판 + 압정 (글자 없음)
box("cork_frame", (-1.3, 2.52, 3.0), (1.35, 0.08, 0.95), STICK, bevel=0.02)
box("cork", (-1.3, 2.47, 3.0), (1.2, 0.04, 0.8), FELT, bevel=0.01)
for i, (px, pz) in enumerate([(-1.75, 3.25), (-0.95, 3.3), (-1.4, 2.8), (-0.8, 2.75)]):
    sph(f"pin{i}", (px, 2.43, pz), (0.04, 0.03, 0.04), list(PIN.values())[i % 3], amt=0)
box("note", (-1.6, 2.445, 2.95), (0.28, 0.01, 0.34), PAPER, rot=(0, 0.08, 0), bevel=0)
# 시계 (숫자 없음)
cyl("clock", (0.15, 2.5, 3.95), 0.24, 0.06, BOARD, rot=(math.pi / 2, 0, 0))
cyl("clock_rim", (0.15, 2.52, 3.95), 0.28, 0.05, STICK, rot=(math.pi / 2, 0, 0))
box("clock_h", (0.15, 2.45, 4.02), (0.03, 0.02, 0.15), BLACK, bevel=0.005)
box("clock_m", (0.22, 2.45, 3.95), (0.2, 0.02, 0.025), BLACK, bevel=0.005)
# 서류함 (골판지) + 서류 더미
for k, cx in enumerate((2.45,)):
    box("cabinet", (cx, 2.15, 0.75), (0.8, 0.6, 1.5), CAB, bevel=0.03)
    for j in range(3):
        box(f"drawer{j}", (cx, 1.84, 0.3 + j * 0.47), (0.7, 0.03, 0.4), WALL2, bevel=0.015)
        cyl(f"handle{j}", (cx, 1.8, 0.42 + j * 0.47), 0.03, 0.18, BLACK, rot=(0, math.pi / 2, 0))
    for j in range(6):
        box(f"stack{j}", (cx + random.uniform(-0.03, 0.03), 2.15, 1.52 + j * 0.025), (0.42, 0.3, 0.02), PAPER, rot=(0, 0, random.uniform(-0.1, 0.1)), bevel=0)
# 화분
cyl("pot", (-2.6, 2.1, 0.3), 0.28, 0.6, POT)
for i in range(7):
    a = i / 7 * math.tau
    sph(f"leaf{i}", (-2.6 + 0.25 * math.cos(a), 2.1 + 0.25 * math.sin(a), 0.85 + 0.15 * (i % 3)), (0.12, 0.35, 0.05), LEAF,
        rot=(0.6 * math.cos(a), 0.6 * math.sin(a), a))
# 아이스크림 막대 테이블 (직사각형)
TC = Vector((0, 0.25, 0))
TW, TD, TH = 1.7, 1.05, 0.78
n_pl = 9
for i in range(n_pl):
    y = TC.y - TD / 2 + (i + 0.5) * TD / n_pl
    box(f"plank{i}", (TC.x, y, TH), (TW, TD / n_pl - 0.018, 0.06), STICK, rot=(0, 0, random.uniform(-0.01, 0.01)), bevel=0.012)
for sx in (-1, 1):
    box(f"rail{sx}", (TC.x + sx * (TW / 2 - 0.12), TC.y, TH - 0.06), (0.08, TD - 0.05, 0.05), STICK, bevel=0.01)
    for sy in (-1, 1):
        box(f"leg{sx}{sy}", (TC.x + sx * (TW / 2 - 0.12), TC.y + sy * (TD / 2 - 0.1), TH / 2), (0.09, 0.09, TH), STICK, bevel=0.012)
for j in range(5):   # 테이블 위 서류
    box(f"tpaper{j}", (TC.x + random.uniform(-0.6, 0.6), TC.y + random.uniform(-0.3, 0.3), TH + 0.035 + j * 0.003),
        (0.3, 0.4, 0.004), PAPER, rot=(0, 0, random.uniform(-0.6, 0.6)), bevel=0)
for j in range(7):   # 바닥 서류
    box(f"fpaper{j}", (random.uniform(-2.2, 2.2), random.uniform(-1.6, 1.8), 0.02), (0.3, 0.4, 0.004), PAPER,
        rot=(0, 0, random.uniform(0, 3)), bevel=0)

MEET = Vector((TC.x, TC.y, 1.2))   # 손이 모이는 곳


# ---------------------------------------------------------------- 캐릭터
def make_char(name, pos, kind, tie, fat=1.0, outfit=SHIRT, collar=None):
    root = empty(name, pos)
    # 테이블 쪽을 보되 카메라 쪽으로 35% 돌림
    to_t = (TC - Vector(pos)).to_2d().normalized()
    to_c = (Vector((0, -5)) - Vector(pos).to_2d()).normalized()
    d = (to_t * 0.4 + to_c * 0.6).normalized()
    root.rotation_euler.z = math.atan2(d.y, d.x) + math.pi / 2   # 로컬 -Y 가 정면
    f = fat
    P = root
    # 다리·신발
    for sx in (-1, 1):
        sph(f"{name}_leg{sx}", (0.22 * sx, 0, 0.32), (0.17, 0.17, 0.3), PANTS, P)
        sph(f"{name}_shoe{sx}", (0.22 * sx, -0.07, 0.07), (0.18, 0.27, 0.09), SHOE, P)
    # 몸통·배
    sph(f"{name}_hip", (0, 0, 0.6), (0.6 * f, 0.5 * f, 0.3), PANTS, P)
    sph(f"{name}_torso", (0, 0, 1.0), (0.62 * f, 0.54 * f, 0.55), outfit, P)
    sph(f"{name}_belly", (0, -0.2 * f, 0.88), (0.52 * f, 0.44 * f, 0.44), outfit, P)
    # 머리
    H = 1.78
    sph(f"{name}_head", (0, 0, H), (0.43, 0.41, 0.42), SKIN_SHINY if kind == "bujang" else SKIN, P)
    sph(f"{name}_chin", (0, -0.14, H - 0.31), (0.33, 0.27, 0.16), SKIN, P)
    for sx in (-1, 1):
        sph(f"{name}_ear{sx}", (0.42 * sx, 0, H), (0.06, 0.06, 0.11), SKIN, P)
        sph(f"{name}_cheek{sx}", (0.25 * sx, -0.33, H - 0.13), (0.09, 0.04, 0.065), CHEEK, P, amt=0)
        sph(f"{name}_eye{sx}", (0.15 * sx, -0.35, H + 0.08), (0.11, 0.09, 0.12), EYEW, P, amt=0)
        sph(f"{name}_pupil{sx}", (0.13 * sx, -0.445, H + 0.04), (0.04, 0.03, 0.045), PUPIL, P, amt=0)
        lid = sph(f"{name}_lid{sx}", (0.15 * sx, -0.355, H + 0.13), (0.125, 0.1, 0.085), SKIN, P, amt=0)
        lid.rotation_euler = (0, -0.45 * sx, 0)        # 안쪽이 내려온 화난 눈꺼풀
        b = sph(f"{name}_brow{sx}", (0.15 * sx, -0.38, H + 0.22), (0.14, 0.045, 0.04), BROW, P, amt=0)
        b.rotation_euler = (0, -0.6 * sx, 0)           # V자 눈썹
    sph(f"{name}_nose", (0, -0.44, H - 0.04), (0.09, 0.08, 0.075), SKIN, P)
    sph(f"{name}_mouth", (0, -0.37, H - 0.21), (0.15, 0.05, 0.085), MOUTH, P, amt=0)
    sph(f"{name}_teeth", (0, -0.405, H - 0.155), (0.11, 0.02, 0.025), EYEW, P, amt=0)
    sph(f"{name}_teethb", (0, -0.4, H - 0.27), (0.09, 0.02, 0.02), EYEW, P, amt=0)
    # 옷깃·넥타이
    for sx in (-1, 1):
        sph(f"{name}_collar{sx}", (0.1 * sx, -0.3, H - 0.43), (0.12, 0.05, 0.07), collar or outfit, P, rot=(0, 0, 0.5 * sx), amt=0)
    knot_z = H - 0.47
    tie_piv = None
    if tie:
        sph(f"{name}_knot", (0, -0.47, knot_z), (0.07, 0.06, 0.07), TIE[tie], P, amt=0)
        tie_piv = empty(f"{name}_tiepiv", (0, -0.5, knot_z - 0.04), P)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.13, radius2=0.05, depth=0.58, location=(0, 0, -0.29))
        t = bpy.context.object; t.name = f"{name}_tie"; t.scale = (1, 0.25, 1); t.rotation_euler = (0, 0, math.pi / 4)
        t.data.materials.append(TIE[tie]); bpy.ops.object.shade_smooth(); lumpy(t, 1, 0.005)
        t.parent = tie_piv
        tie_piv.rotation_euler = (-0.35, 0, 0)          # 배를 타고 앞으로
    # 머리 모양
    if kind == "bujang":
        for sx in (-1, 1):
            sph(f"{name}_side{sx}", (0.37 * sx, 0.08, H + 0.02), (0.09, 0.22, 0.13), HAIR, P)
    elif kind == "gwajang":
        sph(f"{name}_hair", (0, 0.1, H + 0.13), (0.45, 0.42, 0.3), HAIR, P)
        for sx in (-1, 1):
            cyl(f"{name}_rim{sx}", (0.16 * sx, -0.47, H + 0.07), 0.13, 0.04, BLACK, P, rot=(math.pi / 2, 0, 0))
            cyl(f"{name}_lens{sx}", (0.16 * sx, -0.465, H + 0.07), 0.105, 0.05, flat("lens", (0.9, 0.95, 1.0), rough=0.05), P,
                rot=(math.pi / 2, 0, 0))
        box(f"{name}_bridge", (0, -0.48, H + 0.09), (0.08, 0.03, 0.03), BLACK, bevel=0.005).parent = P
    elif kind == "daeri":
        sph(f"{name}_hair", (0, 0.1, H + 0.14), (0.45, 0.42, 0.3), HAIR, P)
        sph(f"{name}_swoop", (0.08, -0.22, H + 0.3), (0.32, 0.16, 0.1), HAIR, P, rot=(0.3, 0, -0.2))
    elif kind == "maknae":
        sph(f"{name}_hair", (0, 0.08, H + 0.12), (0.44, 0.42, 0.29), HAIR, P)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(0, 0.06, H + 0.14))
        n = bpy.context.object; n.name = f"{name}_net"; n.scale = (0.47, 0.45, 0.34); n.data.materials.append(NET)
        bm = bpy.data.objects[n.name]
        # 윗부분만 남김
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
        for v in n.data.vertices:
            v.select = v.co.z < -0.25
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="VERT"); bpy.ops.object.mode_set(mode="OBJECT")
        w = n.modifiers.new("wire", "WIREFRAME"); w.thickness = 0.02
        n.modifiers.new("sub", "SUBSURF").levels = 1
        n.parent = P
        cyl(f"{name}_band", (0, 0.06, H + 0.06), 0.45, 0.06, NET, P)
    # 팔: 테이블에 가까운 어깨가 돌리는 팔
    bpy.context.view_layer.update()
    shoulders = {sx: root.matrix_world @ Vector((0.58 * f * sx, -0.05, 1.22)) for sx in (-1, 1)}
    act = min(shoulders, key=lambda s: (shoulders[s].to_2d() - TC.to_2d()).length)
    rest = -act
    # 쉬는 팔 (몸 옆으로 내려감)
    sph(f"{name}_restarm", (0.68 * f * rest, -0.05, 0.98), (0.13, 0.13, 0.3), outfit, P, rot=(0, 0.25 * rest, 0))
    sph(f"{name}_resthand", (0.75 * f * rest, -0.08, 0.68), (0.12, 0.12, 0.12), SKIN, P)
    S = shoulders[act]
    sph(f"{name}_shoulder", (0.58 * f * act, -0.05, 1.22), (0.16, 0.16, 0.16), outfit, P)
    # 회전 중심: 어깨에서 손 모이는 곳 쪽으로
    T = MEET + (S - MEET).normalized() * 0.32
    T.z = MEET.z
    C = S.lerp(T, 0.62)
    axis = (T - S).normalized()
    x = axis.cross(Vector((0, 0, 1))).normalized()
    y = axis.cross(x)
    piv = empty(f"{name}_spinbase")
    piv.matrix_world = Matrix((x, y, axis)).transposed().to_4x4()
    piv.location = C
    spin = empty(f"{name}_spin", parent=piv)
    hand = empty(f"{name}_handpos", (0.26, 0, 0), spin)
    fist = sph(f"{name}_fist", (0, 0, 0), (0.17, 0.16, 0.16), SKIN, hand)
    sph(f"{name}_thumb", (0.05, -0.09, 0.06), (0.05, 0.05, 0.07), SKIN, hand)
    # 소매: 어깨 → 손 (Stretch To)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.12, depth=1, location=(0, 0.5, 0), rotation=(math.pi / 2, 0, 0))
    arm = bpy.context.object; arm.name = f"{name}_arm"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    arm.location = S; arm.data.materials.append(outfit); bpy.ops.object.shade_smooth()
    arm.modifiers.new("sub", "SUBSURF").levels = 1
    c = arm.constraints.new("STRETCH_TO"); c.target = hand; c.rest_length = 1.0; c.volume = "NO_VOLUME"
    return dict(root=root, spin=spin, tie=tie_piv)


# 뒤 두 명(정면), 앞 두 명(옆모습 3/4)
chars = [
    make_char("bujang", (-0.5, 1.15, 0), "bujang", "red", fat=1.15, outfit=SUIT, collar=SHIRT),
    make_char("gwajang", (0.6, 1.2, 0), "gwajang", "blue"),
    make_char("daeri", (-1.2, -0.35, 0), "daeri", "yellow", outfit=BLUESHIRT),
    make_char("maknae", (1.2, -0.35, 0), "maknae", None, outfit=COAT),
]

# ---------------------------------------------------------------- 서류
papers = []
for i in range(16):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    p = bpy.context.object; p.name = f"paper{i}"; p.scale = (0.21, 0.29, 1); p.data.materials.append(PAPER)
    p.modifiers.new("solid", "SOLIDIFY").thickness = 0.004
    papers.append(p)

# ---------------------------------------------------------------- 애니메이션
interp("LINEAR")
for k, ch in enumerate(chars):
    sp = ch["spin"]; d = 1 if k % 2 else -1
    sp.rotation_euler = (0, 0, 0); sp.keyframe_insert("rotation_euler", frame=1)
    sp.rotation_euler = (0, 0, d * math.radians(95) * (FRAMES + 1)); sp.keyframe_insert("rotation_euler", frame=FRAMES + 2)

interp("CONSTANT")
for fr in range(1, FRAMES + 2):
    for ch in chars:   # 스톱모션 흔들림
        r = ch["root"]; base = r.get("base")
        if base is None:
            r["base"] = list(r.location) + [r.rotation_euler.z]; base = r["base"]
        r.location = (base[0] + random.uniform(-0.006, 0.006), base[1] + random.uniform(-0.006, 0.006), 0)
        r.rotation_euler.z = base[3] + math.radians(random.uniform(-0.8, 0.8))
        r.keyframe_insert("location", frame=fr); r.keyframe_insert("rotation_euler", frame=fr)
        if ch["tie"]:
            t = ch["tie"]
            t.rotation_euler = (-random.uniform(0.5, 1.3), random.uniform(-0.3, 0.3), random.uniform(-0.6, 0.6))
            t.keyframe_insert("rotation_euler", frame=fr)
    for i, p in enumerate(papers):
        t0 = (i * 37) % FRAMES - 12                  # 시작 시점을 흩어서 늘 날아다니게
        t = (fr - t0) % 30
        rnd = random.Random(i)
        a = rnd.uniform(0, math.tau); sp = rnd.uniform(0.07, 0.13)
        start = Vector((TC.x + rnd.uniform(-0.3, 0.3), TC.y + rnd.uniform(-0.3, 0.3), 0.82))
        pos = start + Vector((math.cos(a) * sp * t, math.sin(a) * sp * t * 0.6 - 0.02 * t, 0.16 * t - 0.0035 * t * t))
        p.location = pos
        p.rotation_euler = (rnd.uniform(0.3, 1) * t * 0.5, rnd.uniform(-1, 1) * t * 0.4, a + t * 0.3)
        p.keyframe_insert("location", frame=fr); p.keyframe_insert("rotation_euler", frame=fr)

# ---------------------------------------------------------------- 카메라·조명
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam)
sc.camera = cam
cam_d.lens = 34
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 1.1
focus = empty("focus", (TC.x, TC.y + 0.3, 1.5)); cam_d.dof.focus_object = focus
for fr in range(1, FRAMES + 2):
    u = (fr - 1) / FRAMES
    cam.location = Vector((0.0, -5.6 + 0.4 * u, 2.5 - 0.1 * u)) + Vector([random.uniform(-0.004, 0.004) for _ in range(3)])
    dirv = Vector((TC.x, TC.y + 0.2, 1.55)) - cam.location
    cam.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_euler", frame=fr)


def area(name, loc, size, energy, color):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0.3, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area("key", (-2.6, -3.3, 4.2), 2.2, 850, (1.0, 0.85, 0.66))
area("fill", (3.5, -3.0, 2.5), 4.0, 90, (0.85, 0.9, 1.0))
area("rim", (0.5, 1.9, 4.2), 3.0, 350, (1.0, 0.85, 0.65))
area("top", (0, 0.3, 4.35), 2.5, 150, (1.0, 0.95, 0.85))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.48, 0.4, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15

# ---------------------------------------------------------------- 렌더 설정
r = sc.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = 1080, 1920
r.use_motion_blur = True; r.motion_blur_shutter = 0.5
cy = sc.cycles
cprefs = bpy.context.preferences.addons["cycles"].preferences
for dev in ("OPTIX", "CUDA"):
    try:
        cprefs.compute_device_type = dev; cprefs.get_devices()
        for dv in cprefs.devices:
            dv.use = True
        cy.device = "GPU"; break
    except Exception:
        continue
cy.samples = 64; cy.use_adaptive_sampling = True; cy.use_denoising = True
try:
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
except Exception:
    pass

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "hook_scene.blend"))
if ARGS[0] == "still":
    fr = int(ARGS[1]); pct = int(ARGS[2]) if len(ARGS) > 2 else 50
    r.resolution_percentage = pct; cy.samples = 48
    sc.frame_set(fr)
    r.filepath = os.path.join(OUT, f"still_{fr:04d}.png")
    bpy.ops.render.render(write_still=True)
else:
    r.filepath = os.path.join(OUT, "f_")
    r.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
print("DONE")
