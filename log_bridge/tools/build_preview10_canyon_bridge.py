"""외나무다리 오프닝 12.81초 시네마틱 프리뷰 3D 씬 빌더 v2 (Blender 5.3 EEVEE Next 최고 영상미 보정본).
업그레이드 내역:
1. 평면 안개 시트 제거 -> 리얼 EEVEE 3D 볼류메트릭 대기 산란(Principled Volume) + 협곡 에메랄드 강물 + 다층 암벽 & 절벽 소나무 숲
2. make_beam_between(p1, p2) 벡터 정밀 결속 목재 아치 트러스 교각 (공중 부양 막대 0%)
3. BMesh 인셋 일체형 글래스하우스 유선형 세단 (돌출 유리판 0%, 주간 불투명 헤드라이트 원뿔 제거, 랩어라운드 DRL LED)
4. Shot 2 절벽 끝 타이어 오버행 버티고 앵글 -> 1.0cm 매크로 DOF 스플라인 + Shot 3 중앙 코리더 무가림 충돌 스파크
5. 기어박스 실제 3D 입체 'P / R / N / D' 발광 레터링 각인
"""
import argparse
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
sys.path.insert(0, str(ROOT_FACTORY / "blender_sample" / "tools"))
import bl_kit as K

FPS = 60
TOTAL_FRAMES = 769  # 12.81s @ 60fps


def setup_cinematic_world(sc):
    """골든아워 노을 수평선 + 딥 인디고 상공 시네마틱 스카이."""
    world = bpy.data.worlds.new("Canyon_World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"

    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.015, 0.035, 0.058, 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.48
    e1.color = (0.78, 0.32, 0.08, 1.0)
    e2 = ramp.color_ramp.elements.new(0.57)
    e2.color = (0.98, 0.56, 0.18, 1.0)
    e3 = ramp.color_ramp.elements.new(0.73)
    e3.color = (0.07, 0.14, 0.28, 1.0)
    e4 = ramp.color_ramp.elements.new(1.0)
    e4.color = (0.016, 0.028, 0.070, 1.0)

    bg.inputs["Strength"].default_value = 1.4
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def mat_volume_haze():
    """실제 3D 공간 볼류메트릭 협곡 안개 (평면 경계선 없이 깊이에 따라 자연스러운 골든 헤이즈 생성!)."""
    m = bpy.data.materials.new("Mat_CanyonVolumeHaze")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.76, 0.58, 0.46, 1.0)
    vol.inputs["Density"].default_value = 0.0055
    if "Anisotropy" in vol.inputs:
        vol.inputs["Anisotropy"].default_value = 0.55
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_bark(name="Mat_LogBark"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 12.0, 1.6)
    nz1 = nt.nodes.new("ShaderNodeTexNoise")
    nz1.inputs["Scale"].default_value = 5.0
    nz1.inputs["Detail"].default_value = 10.0
    nz1.inputs["Roughness"].default_value = 0.72
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 9.0
    mix_h = nt.nodes.new("ShaderNodeMath")
    mix_h.operation = "MULTIPLY_ADD"
    mix_h.inputs[1].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.065, 0.036, 0.018, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.25, 0.145, 0.072, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.88
    bmp.inputs["Distance"].default_value = 0.06
    bsdf.inputs["Roughness"].default_value = 0.84

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz1.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    nt.links.new(nz1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(nz1.outputs["Fac"], mix_h.inputs[0])
    nt.links.new(vor.outputs["Distance"], mix_h.inputs[2])
    nt.links.new(mix_h.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_cliff_rock():
    m = bpy.data.materials.new("Mat_CliffRock")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.28
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.75
    nz.inputs["Detail"].default_value = 10.0
    nz.inputs["Roughness"].default_value = 0.70
    add_n = nt.nodes.new("ShaderNodeMath")
    add_n.operation = "ADD"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.055, 0.052, 0.058, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.24, 0.18, 0.14, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.95
    bmp.inputs["Distance"].default_value = 0.28
    bsdf.inputs["Roughness"].default_value = 0.84

    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], add_n.inputs[0])
    nt.links.new(nz.outputs["Fac"], add_n.inputs[1])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(add_n.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def build_materials():
    M = {}
    M["bark"] = mat_bark("Mat_LogBark")
    M["wood_cut"] = K.mat_pbr("WoodCutEnd", (0.48, 0.31, 0.15), roughness=0.72, noise_scale=18, bump_strength=0.22)
    M["cliff"] = mat_cliff_rock()
    M["dist_mtn"] = K.mat_pbr("DistMountain", (0.055, 0.075, 0.125), roughness=0.92)
    M["pine"] = K.mat_pbr("PineNeedles", (0.025, 0.075, 0.045), roughness=0.78, noise_scale=25, bump_strength=0.2)
    M["vol_haze"] = mat_volume_haze()
    M["river"] = K.mat_pbr("CanyonRiver", (0.015, 0.11, 0.14), metallic=0.65, roughness=0.07, coat=1.0, noise_scale=3.5, bump_strength=0.22)
    M["foam_water"] = K.mat_pbr("RiverFoam", (0.55, 0.68, 0.72), roughness=0.45, emission=(0.25, 0.35, 0.40), em_strength=0.35)
    M["rusted_iron"] = K.mat_pbr("RustedIron", (0.14, 0.08, 0.05), metallic=0.85, roughness=0.52, noise_scale=28, bump_strength=0.24)
    M["rope"] = K.mat_pbr("HempRope", (0.38, 0.27, 0.14), roughness=0.88, noise_scale=45, bump_strength=0.35)

    # 최고급 클리어코트 자동차 도장
    M["car_blue"] = K.mat_pbr("CarSapphireBlue", (0.018, 0.13, 0.48), metallic=0.84, roughness=0.15, coat=1.0, noise_scale=80, roughness_var=0.02)
    M["car_white"] = K.mat_pbr("CarPearlWhite", (0.86, 0.87, 0.90), metallic=0.42, roughness=0.15, coat=1.0)
    M["car_trim"] = K.mat_pbr("CarGlossBlack", (0.020, 0.022, 0.028), metallic=0.45, roughness=0.12, coat=0.9)
    M["car_glass"] = K.mat_pbr("CarTintedGlass", (0.012, 0.020, 0.034), metallic=0.62, roughness=0.035, coat=1.0)
    M["mirror_glass"] = K.mat_pbr("MirrorChromeGlass", (0.94, 0.96, 0.99), metallic=1.0, roughness=0.015)
    M["alloy"] = K.mat_pbr("AlloyRim", (0.78, 0.81, 0.86), metallic=0.96, roughness=0.15)
    M["tire"] = K.mat_pbr("TireRubber", (0.026, 0.026, 0.030), roughness=0.80, noise_scale=55, bump_strength=0.26)
    M["caliper_red"] = K.mat_pbr("BremboRed", (0.86, 0.025, 0.025), metallic=0.35, roughness=0.22, coat=0.8)

    M["headlight"] = K.mat_pbr("XenonHeadlight", (0.95, 0.98, 1.0), roughness=0.05, emission=(0.90, 0.96, 1.0), em_strength=20.0)
    M["taillight"] = K.mat_pbr("CrimsonBrake", (1.0, 0.02, 0.02), roughness=0.1, emission=(1.0, 0.015, 0.01), em_strength=16.0)
    M["turn_amber"] = K.mat_pbr("TurnAmber", (1.0, 0.45, 0.02), roughness=0.1, emission=(1.0, 0.42, 0.01), em_strength=11.0)
    M["laser_red"] = K.mat_pbr("LaserCaliperRed", (1.0, 0.03, 0.05), roughness=0.1, emission=(1.0, 0.02, 0.04), em_strength=16.0)
    M["spark"] = K.mat_pbr("CollisionSpark", (1.0, 0.62, 0.10), roughness=0.1, emission=(1.0, 0.56, 0.06), em_strength=36.0)
    M["plate_white"] = K.mat_pbr("LicensePlate", (0.90, 0.92, 0.94), roughness=0.35)

    M["leather"] = K.mat_pbr("NappaLeather", (0.042, 0.045, 0.054), roughness=0.40, noise_scale=95, bump_strength=0.14)
    M["brushed_alu"] = K.mat_pbr("BrushedAlu", (0.52, 0.55, 0.60), metallic=0.94, roughness=0.22, noise_scale=65, roughness_var=0.06)
    M["carbon"] = K.mat_pbr("CarbonTrim", (0.055, 0.060, 0.070), metallic=0.45, roughness=0.20, coat=0.85, noise_scale=130, bump_strength=0.10)
    M["ambient_cyan"] = K.mat_pbr("AmbientCyan", (0.04, 0.78, 1.0), roughness=0.1, emission=(0.04, 0.80, 1.0), em_strength=8.5)
    M["gear_dim"] = K.mat_pbr("GearDim", (0.25, 0.28, 0.34), roughness=0.3, emission=(0.25, 0.30, 0.38), em_strength=0.7)
    M["letter_white"] = K.mat_pbr("LetterWhite", (0.96, 0.97, 1.0), roughness=0.2, emission=(0.95, 0.97, 1.0), em_strength=3.5)
    return M


def make_beam_between(name, p1, p2, r, mat, parent=None, vertices=18, collar_mat=None):
    """두 3D 좌표(p1 -> p2)를 밀리미터 오차 없이 정확히 연결하는 통나무 트러스 기둥 빌더!"""
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = diff.length
    mid = (v1 + v2) * 0.5
    quat = diff.to_track_quat("Z", "Y")
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=r, depth=length, location=mid)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = quat.to_euler()
    for poly in o.data.polygons:
        poly.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    if collar_mat:
        for idx, pt in enumerate((v1 + diff * 0.04, v2 - diff * 0.04)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r * 1.14, depth=0.16, location=pt)
            c = bpy.context.active_object
            c.name = f"{name}_Collar{idx}"
            c.rotation_euler = quat.to_euler()
            c.data.materials.append(collar_mat)
            if parent:
                c.parent = parent
    return o


def make_displaced_cliff(name, loc, size, mat, disp_strength=3.4, seed_off=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sub = o.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 4
    sub.render_levels = 4
    sub.subdivision_type = "SIMPLE"

    tex = bpy.data.textures.new(f"CliffTex_{name}", type="CLOUDS")
    tex.noise_scale = 4.5
    tex.noise_depth = 4
    disp = o.modifiers.new("Displace", "DISPLACE")
    disp.texture = tex
    disp.strength = disp_strength
    disp.mid_level = 0.45 + seed_off
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.data.materials.append(mat)
    return o


def make_pine_tree(name, loc, scale_h, M):
    root = K.make_empty(name, loc=loc)
    K.make_cyl(f"{name}_Trunk", r=0.18 * scale_h, depth=1.8 * scale_h, vertices=10,
               loc=(0, 0, 0.9 * scale_h), mat=M["bark"], bevel=0.0, parent=root)
    for tier, (zr, r1, h) in enumerate(((1.8, 1.15, 2.2), (3.0, 0.90, 2.0), (4.1, 0.62, 1.7))):
        K.make_cone(f"{name}_Crown{tier}", r1=r1 * scale_h, r2=0.05, depth=h * scale_h,
                    loc=(0, 0, zr * scale_h), mat=M["pine"], parent=root)
    return root


def build_canyon_and_log_bridge(M):
    """리얼 3D 볼류메트릭 협곡 + 양안 기암절벽 + 소나무 숲 + 에메랄드 계곡 급류 + 정밀 아치 트러스 외나무다리!"""
    # 다리 교대 양쪽 메인 암벽 (x = -17.2m 및 x = +17.2m 절벽면) + 협곡 양안 연속 바위 절벽들
    cliff_specs = [
        ("Cliff_MainL", (-32.0,  0.0, -24.0), (30.0, 26.0, 50.0), 2.6,  0.02),
        ("Cliff_MainR", ( 32.0,  0.0, -24.0), (30.0, 26.0, 50.0), 2.6, -0.02),
        ("Cliff_BankL1", (-30.0,  28.0, -20.0), (32.0, 32.0, 56.0), 3.8, 0.05),
        ("Cliff_BankR1", ( 31.0,  30.0, -19.0), (32.0, 32.0, 58.0), 3.8, -0.04),
        ("Cliff_BankL2", (-27.0,  58.0, -16.0), (34.0, 34.0, 62.0), 4.2, 0.01),
        ("Cliff_BankR2", ( 28.0,  60.0, -17.0), (34.0, 34.0, 60.0), 4.2, 0.03),
        ("Cliff_BackL",  (-31.0, -28.0, -22.0), (30.0, 28.0, 52.0), 3.5, -0.02),
        ("Cliff_BackR",  ( 31.0, -28.0, -22.0), (30.0, 28.0, 52.0), 3.5, 0.04),
    ]
    for cname, cloc, csz, cstr, cseed in cliff_specs:
        make_displaced_cliff(cname, cloc, csz, M["cliff"], disp_strength=cstr, seed_off=cseed)

    K.make_box("Road_LeftLedge", size=(22.0, 4.6, 1.4), loc=(-27.5, 0.0, -0.72), mat=M["cliff"], bevel=0.15)
    K.make_box("Road_RightLedge", size=(22.0, 4.6, 1.4), loc=(27.5, 0.0, -0.72), mat=M["cliff"], bevel=0.15)

    # 절벽 위 침엽수 소나무 28그루 배치 (배경 깊이감과 스케일감 극대화!)
    rng = random.Random(101)
    tree_spots = [
        (-21, 5, 1.1), (-24, 9, 1.35), (-20, -6, 1.0), (-26, -9, 1.25),
        ( 21, 5, 1.15), ( 25, 10, 1.4), ( 20, -5, 1.05), ( 26, -8, 1.3),
        (-22, 22, 1.5), (-25, 36, 1.6), ( 22, 24, 1.45), ( 26, 38, 1.65),
        (-19, 46, 1.5), ( 20, 48, 1.55), (-28, 16, 1.3), ( 28, 17, 1.35)
    ]
    for ti, (tx, ty, tsc) in enumerate(tree_spots):
        make_pine_tree(f"Pine_{ti}", (tx + rng.uniform(-1, 1), ty + rng.uniform(-1, 1), 0.2), tsc, M)

    # 협곡 바닥 에메랄드 강물 (사각 물거품 박스 없이 프로시저럴 수면 노이즈 반사로 자연스러운 골든아워 물결 연출!)
    K.make_box("Canyon_River", size=(42.0, 220.0, 0.6), loc=(0, 35, -46.0), mat=M["river"], bevel=0.0)

    for mi, (mx, my, mw, mh) in enumerate([(-46, 108, 62, 72), (4, 122, 76, 82), (52, 110, 62, 75)]):
        make_displaced_cliff(f"BgMountain_{mi}", (mx, my, mh * 0.22 - 30.0), (mw, 28.0, mh), M["dist_mtn"], disp_strength=5.5)

    # ★ 평면 시트 대신 협곡 하부 공간 전체를 감싸는 진짜 3D Principled Volume 안개 도메인 (경계선 제로!) ★
    vol_box = K.make_box("Canyon_VolumeFogDomain", size=(86.0, 190.0, 44.0), loc=(0, 30, -25.5), mat=M["vol_haze"], bevel=0.0)

    # === 외나무다리 본체 (총 폭 2.74m, 스팬 35m) ===
    bridge = K.make_empty("LogBridge_Root", loc=(0, 0, 0))
    for gi, gy in enumerate((-1.06, -0.36, 0.36, 1.06)):
        r_log = 0.29 if abs(gy) > 0.8 else 0.26
        K.make_cyl(f"MainGirderLog_{gi}", r=r_log, depth=37.6, vertices=24,
                   loc=(0, gy, -0.40), rot=(0, math.radians(90), 0), mat=M["bark"], bevel=0.0, parent=bridge)

    # ★ make_beam_between 으로 절벽 암벽과 메인 통나무 거더를 100% 빈틈없이 결속하는 아치 트러스! ★
    for sx in (-1, 1):
        for ty in (-1.02, 1.02):
            # 주 대각선 경사 기둥: 절벽 하단(±17.5, ty, -9.5) -> 다리 1/3 지점(±6.2, ty, -0.52)
            make_beam_between(f"ArchStrutMain_{sx}_{ty}", (sx * 17.5, ty, -9.5), (sx * 6.2, ty, -0.52),
                              0.21, M["bark"], parent=bridge, collar_mat=M["rusted_iron"])
            # 보조 경사 기둥: 절벽 중단(±17.5, ty, -5.2) -> 다리 외측(±11.4, ty, -0.52)
            make_beam_between(f"ArchStrutSub_{sx}_{ty}", (sx * 17.5, ty, -5.2), (sx * 11.4, ty, -0.52),
                              0.18, M["bark"], parent=bridge, collar_mat=M["rusted_iron"])
            # 수직 보강 기둥
            make_beam_between(f"VertPost_{sx}_{ty}", (sx * 11.4, ty, -4.6), (sx * 11.4, ty, -0.52),
                              0.15, M["bark"], parent=bridge)
        # 좌우 X자 횡방향 브레이싱
        make_beam_between(f"CrossBraceA_{sx}", (sx * 8.8, -1.02, -2.8), (sx * 8.8, 1.02, -0.55), 0.12, M["bark"], parent=bridge)
        make_beam_between(f"CrossBraceB_{sx}", (sx * 8.8,  1.02, -2.8), (sx * 8.8, -1.02, -0.55), 0.12, M["bark"], parent=bridge)

    # 상판 횡목 통나무 62개 (x = -17.4 .. +17.4)
    for ti in range(62):
        tx = -17.4 + ti * 0.57
        jit_z = rng.uniform(-0.010, 0.010)
        jit_len = 2.74 + rng.uniform(-0.06, 0.06)
        jit_r = 0.145 + rng.uniform(-0.008, 0.010)
        K.make_cyl(f"CrossLog_{ti:02d}", r=jit_r, depth=jit_len, vertices=18,
                   loc=(tx, rng.uniform(-0.02, 0.02), -0.145 + jit_z),
                   rot=(math.radians(90), 0, rng.uniform(-0.010, 0.010)),
                   mat=M["bark"], bevel=0.008, parent=bridge)
        for sgn in (-1, 1):
            K.make_cyl(f"LogCut_{ti}_{sgn}", r=jit_r * 0.92, depth=0.02, vertices=18,
                       loc=(tx, sgn * (jit_len * 0.5), -0.145 + jit_z),
                       rot=(math.radians(90), 0, 0), mat=M["wood_cut"], bevel=0.0, parent=bridge)
        if ti % 2 == 0:
            for ry in (-1.06, 1.06):
                K.make_torus(f"RopeBind_{ti}_{ry}", major_r=0.17, minor_r=0.025,
                             loc=(tx, ry, -0.18), rot=(0, math.radians(90), 0), mat=M["rope"], parent=bridge)
                K.make_cyl(f"IronBolt_{ti}_{ry}", r=0.032, depth=0.08, vertices=6,
                           loc=(tx, ry, -0.01), mat=M["rusted_iron"], bevel=0.004, parent=bridge)

    pebbles = []
    for pi in range(14):
        pb = K.make_sphere(f"EdgePebble_{pi}", r=rng.uniform(0.035, 0.075),
                           loc=(rng.uniform(-2.4, 2.0), -1.33 if pi % 2 == 0 else 1.33, -0.04),
                           scale=(1.3, 0.9, 0.75), mat=M["cliff"] if pi % 2 == 0 else M["bark"], segs=10)
        pebbles.append(pb)

    return {"root": bridge, "pebbles": pebbles}


def build_sculpted_car(name, M, paint_mat, facing_x=1):
    """BMesh 인셋 일체형 글래스하우스(돌출 유리판 0%!) 유선형 스포츠 세단 + 5스포크 알로이 휠 + 정밀 사이드미러."""
    root = K.make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0 if facing_x > 0 else math.pi))
    susp = K.make_empty(f"{name}_Susp", loc=(0, 0, 0.30), parent=root)

    bm = bmesh.new()
    # 9개 정밀 X 단면 프로파일: (x, half_w_low, half_w_belt, half_w_top, z_bot, z_belt, z_top)
    # 하부 바디(z_bot..z_belt)와 상부 캐빈 그린하우스(z_belt..z_top)를 분리해 유리창 면을 정확히 인셋 할당!
    sections = [
        (-1.84, 0.57, 0.61, 0.54, 0.03, 0.42, 0.45),  # 0: 리어 범퍼 끝
        (-1.42, 0.66, 0.67, 0.58, 0.00, 0.48, 0.53),  # 1: 트렁크 리드 후단
        (-1.08, 0.68, 0.67, 0.56, 0.00, 0.50, 0.55),  # 2: 리어 글래스 하단 (C필러 시작)
        (-0.68, 0.68, 0.66, 0.52, 0.00, 0.51, 0.92),  # 3: 루프 후단
        ( 0.14, 0.68, 0.66, 0.51, 0.00, 0.50, 0.94),  # 4: 루프 전단 (A필러 상단)
        ( 0.68, 0.67, 0.66, 0.58, 0.00, 0.48, 0.51),  # 5: 전면 윈드실드 하단 (카울)
        ( 1.25, 0.66, 0.64, 0.58, 0.00, 0.42, 0.44),  # 6: 보닛 중앙
        ( 1.68, 0.63, 0.60, 0.54, 0.01, 0.34, 0.36),  # 7: 프론트 노즈 상단
        ( 1.85, 0.56, 0.54, 0.48, 0.04, 0.24, 0.26),  # 8: 프론트 스플리터 끝
    ]
    ring_verts = []
    for x, wl, wb, wt, zb, zbl, zt in sections:
        # 6 verts per ring:
        # 0: bot-L(-y), 1: bot-R(+y), 2: belt-R(+y), 3: top-R(+y), 4: top-L(-y), 5: belt-L(-y)
        v0 = bm.verts.new((x, -wl, zb))
        v1 = bm.verts.new((x,  wl, zb))
        v2 = bm.verts.new((x,  wb, zbl))
        v3 = bm.verts.new((x,  wt, zt))
        v4 = bm.verts.new((x, -wt, zt))
        v5 = bm.verts.new((x, -wb, zbl))
        ring_verts.append((v0, v1, v2, v3, v4, v5))

    glass_candidates = []
    roof_candidates = []
    for i in range(len(ring_verts) - 1):
        a, b = ring_verts[i], ring_verts[i + 1]
        for k in range(6):
            k2 = (k + 1) % 6
            f = bm.faces.new((a[k], b[k], b[k2], a[k2]))
            # 캐빈 구간(i == 2: 리어글래스, i == 3: 루프/측면창, i == 4: 전면윈드실드/A필러창)
            if i in (2, 3, 4) and k in (2, 4):
                glass_candidates.append(f)  # 좌우 측면 창문
            elif i in (2, 4) and k == 3:
                glass_candidates.append(f)  # 리어 글래스(i=2) & 전면 윈드실드(i=4)
            elif i == 3 and k == 3:
                roof_candidates.append(f)   # 파노라마 글래스 루프
    bm.faces.new(ring_verts[0][::-1])
    bm.faces.new(ring_verts[-1])
    bm.normal_update()

    # 유리창 면들을 차체 안쪽으로 1.4cm 깔끔하게 인셋(Inset)해 필러 프레임과 완벽히 일체화!
    res = bmesh.ops.inset_individual(bm, faces=glass_candidates, thickness=0.032, depth=-0.014)
    for f in glass_candidates:
        if f.is_valid:
            f.material_index = 1  # CarTintedGlass
    for f in roof_candidates:
        if f.is_valid:
            f.material_index = 2  # CarGlossBlack 파노라마 루프

    mesh = bpy.data.meshes.new(f"{name}_BodyMesh")
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new(f"{name}_Body", mesh)
    bpy.context.collection.objects.link(body)
    body.parent = susp
    body.data.materials.append(paint_mat)      # slot 0
    body.data.materials.append(M["car_glass"]) # slot 1
    body.data.materials.append(M["car_trim"])  # slot 2

    bev = body.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.022
    bev.segments = 2
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(28)
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    for poly in body.data.polygons:
        poly.use_smooth = True

    # 하단 에어로 사이드 스커트 & 도어 핸들
    for sy in (-1.0, 1.0):
        K.make_box(f"{name}_Skirt_{sy}", size=(2.18, 0.06, 0.055), loc=(-0.02, sy * 0.675, 0.03),
                   mat=M["car_trim"], bevel=0.01, parent=susp)
        K.make_box(f"{name}_Handle_{sy}", size=(0.16, 0.022, 0.028), loc=(-0.12, sy * 0.675, 0.42),
                   mat=M["car_trim"], bevel=0.005, parent=susp)

    # 프론트 라디에이터 그릴 & 스플리터 & 날렵한 LED DRL 헤드램프 (불투명 주간 원뿔 제거, 리얼 SPOT 조명만 유지!)
    K.make_box(f"{name}_Grille", size=(0.06, 0.78, 0.16), loc=(1.83, 0, 0.15), mat=M["car_trim"], bevel=0.015, parent=susp)
    K.make_box(f"{name}_Splitter", size=(0.14, 1.14, 0.03), loc=(1.81, 0, 0.035), mat=M["car_trim"], bevel=0.008, parent=susp)
    K.make_box(f"{name}_PlateF", size=(0.025, 0.36, 0.085), loc=(1.865, 0, 0.12), mat=M["plate_white"], bevel=0.004, parent=susp)
    for hy in (-0.46, 0.46):
        K.make_box(f"{name}_HL_{hy}", size=(0.11, 0.23, 0.055), loc=(1.77, hy, 0.27),
                   rot=(0, math.radians(10), math.radians(-12 if hy < 0 else 12)), mat=M["headlight"], bevel=0.01, parent=susp)
        sp_d = bpy.data.lights.new(f"{name}_Spot_{hy}", type="SPOT")
        sp_d.energy = 260.0
        sp_d.color = (0.95, 0.98, 1.0)
        sp_d.spot_size = math.radians(36)
        sp_d.spot_blend = 0.5
        sp_o = bpy.data.objects.new(f"{name}_SpotObj_{hy}", sp_d)
        bpy.context.collection.objects.link(sp_o)
        sp_o.parent = susp
        sp_o.location = (1.84, hy, 0.27)
        sp_o.rotation_euler = (0, math.radians(-86), 0)

    # 리어 크림슨 브레이크 바
    brake_bar = K.make_box(f"{name}_BrakeBar", size=(0.06, 1.08, 0.055), loc=(-1.83, 0, 0.38),
                           mat=M["taillight"], bevel=0.01, parent=susp)

    # 초고디테일 사이드미러 2개 (운전석 = 로컬 +Y 쪽, 끝단 로컬 y = +0.855m!)
    mirrors = {}
    for side_key, my_sgn in (("L", 1.0), ("R", -1.0)):
        m_piv = K.make_empty(f"{name}_MirrorPiv_{side_key}", loc=(0.54, my_sgn * 0.65, 0.52), parent=susp)
        K.make_box(f"{name}_MirrorStalk_{side_key}", size=(0.07, 0.10, 0.038),
                   loc=(0.0, my_sgn * 0.04, -0.018), mat=M["car_trim"], bevel=0.008, parent=m_piv)
        K.make_box(f"{name}_MirrorShell_{side_key}", size=(0.13, 0.17, 0.102),
                   loc=(-0.01, my_sgn * 0.125, 0.015), mat=paint_mat, bevel=0.024, parent=m_piv)
        K.make_box(f"{name}_MirrorRim_{side_key}", size=(0.025, 0.155, 0.090),
                   loc=(-0.068, my_sgn * 0.128, 0.015), mat=M["car_trim"], bevel=0.006, parent=m_piv)
        K.make_box(f"{name}_MirrorGlass_{side_key}", size=(0.012, 0.142, 0.078),
                   loc=(-0.076, my_sgn * 0.128, 0.015), mat=M["mirror_glass"], bevel=0.003, parent=m_piv)
        K.make_box(f"{name}_MirrorLED_{side_key}", size=(0.085, 0.13, 0.015),
                   loc=(0.032, my_sgn * 0.138, 0.015), mat=M["turn_amber"], bevel=0.003, parent=m_piv)
        mirrors[side_key] = m_piv

    # 5스포크 알로이 휠 + 브렘보 레드 캘리퍼
    wheels = []
    for wx, wy in ((1.14, 0.66), (1.14, -0.66), (-1.12, 0.66), (-1.12, -0.66)):
        w_piv = K.make_empty(f"{name}_Wheel_{wx}_{wy}", loc=(wx, wy, 0.30), parent=root)
        K.make_cyl(f"{name}_Tire_{wx}_{wy}", r=0.30, depth=0.22, vertices=32,
                   loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["tire"], bevel=0.026, parent=w_piv)
        K.make_cyl(f"{name}_Rim_{wx}_{wy}", r=0.21, depth=0.225, vertices=24,
                   loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["car_trim"], bevel=0.01, parent=w_piv)
        sgn_y = 1.0 if wy > 0 else -1.0
        K.make_cyl(f"{name}_Hub_{wx}_{wy}", r=0.062, depth=0.04, vertices=16,
                   loc=(0, sgn_y * 0.105, 0), rot=(math.radians(90), 0, 0), mat=M["alloy"], bevel=0.008, parent=w_piv)
        for sp_i in range(5):
            ang = sp_i * (2.0 * math.pi / 5.0)
            K.make_box(f"{name}_Spoke_{wx}_{wy}_{sp_i}", size=(0.040, 0.024, 0.185),
                       loc=(0.092 * math.sin(ang), sgn_y * 0.105, 0.092 * math.cos(ang)),
                       rot=(0, ang, 0), mat=M["alloy"], bevel=0.005, parent=w_piv)
        K.make_box(f"{name}_Caliper_{wx}_{wy}", size=(0.09, 0.06, 0.14),
                   loc=(wx - 0.12, wy + sgn_y * 0.06, 0.32), mat=M["caliper_red"], bevel=0.012, parent=root)
        wheels.append(w_piv)

    return {"root": root, "susp": susp, "mirrors": mirrors, "wheels": wheels, "brake_bar": brake_bar}


def make_3d_text(name, text_str, size, extrude, loc, rot, mat):
    cd = bpy.data.curves.new(name=name, type="FONT")
    cd.body = text_str
    cd.size = size
    cd.extrude = extrude
    cd.bevel_depth = 0.0015
    cd.align_x = "CENTER"
    cd.align_y = "CENTER"
    to = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(to)
    to.location = loc
    to.rotation_euler = rot
    if mat:
        to.data.materials.append(mat)
    return to


def build_gearbox_cutaway_stage(M):
    """Shot 4 전용 입체 'P / R / N / D' 발광 각인이 새겨진 럭셔리 센터콘솔 컷어웨이 스테이지."""
    ox, oy, oz = 0.0, -55.0, 15.0
    K.make_box("GB_DashBg", size=(2.8, 0.4, 1.9), loc=(ox, oy + 1.05, oz + 0.5), mat=M["leather"], bevel=0.04)
    K.make_box("GB_BackWallL", size=(0.4, 2.6, 1.9), loc=(ox + 1.2, oy, oz + 0.5), mat=M["leather"], bevel=0.04)
    K.make_box("GB_AmbientStrip", size=(2.5, 0.04, 0.020), loc=(ox, oy + 0.84, oz + 0.48), mat=M["ambient_cyan"], bevel=0.004)

    K.make_box("GB_Tunnel", size=(0.82, 1.45, 0.36), loc=(ox, oy, oz - 0.18), mat=M["leather"], bevel=0.045)
    K.make_box("GB_CarbonDeck", size=(0.58, 1.05, 0.04), loc=(ox, oy, oz + 0.01), mat=M["carbon"], bevel=0.015)
    K.make_box("GB_AluBezel", size=(0.38, 0.74, 0.03), loc=(ox, oy, oz + 0.032), mat=M["brushed_alu"], bevel=0.012)
    K.make_box("GB_SlotChannel", size=(0.085, 0.54, 0.035), loc=(ox - 0.04, oy, oz + 0.034), mat=M["car_trim"], bevel=0.005)

    p_mat = K.mat_pbr("GearP_Glow", (1.0, 0.03, 0.03), roughness=0.15, emission=(1.0, 0.02, 0.02), em_strength=1.2)
    positions_y = [("P", 0.21, p_mat), ("R", 0.07, M["gear_dim"]), ("N", -0.07, M["gear_dim"]), ("D", -0.21, M["ambient_cyan"])]
    for lbl, py, lmat in positions_y:
        K.make_box(f"GB_Ind_{lbl}", size=(0.095, 0.082, 0.014), loc=(ox + 0.095, oy + py, oz + 0.048), mat=M["car_trim"], bevel=0.004)
        K.make_box(f"GB_Bar_{lbl}", size=(0.020, 0.076, 0.018), loc=(ox + 0.162, oy + py, oz + 0.049), mat=lmat, bevel=0.003)
        # ★ 실제 3D 입체 'P', 'R', 'N', 'D' 문자 각인! (카메라가 -X,-Y 에서 바라보므로 Z축 -90도 회전해 정방향 독해!) ★
        t_mat = p_mat if lbl == "P" else M["letter_white"]
        make_3d_text(f"GB_Txt_{lbl}", lbl, size=0.068, extrude=0.006,
                     loc=(ox + 0.095, oy + py, oz + 0.057), rot=(0, 0, -math.radians(90)), mat=t_mat)

    shifter = K.make_empty("GB_ShifterPivot", loc=(ox - 0.04, oy - 0.21, oz + 0.03))
    K.make_cyl("GB_BootRing", r=0.066, depth=0.03, loc=(0, 0, 0.02), mat=M["leather"], bevel=0.008, parent=shifter)
    K.make_cyl("GB_Shaft", r=0.022, depth=0.22, loc=(0, 0, 0.12), mat=M["mirror_glass"], bevel=0.004, parent=shifter)
    K.make_box("GB_KnobCore", size=(0.15, 0.10, 0.085), loc=(0, 0.01, 0.235), mat=M["leather"], bevel=0.024, parent=shifter)
    K.make_box("GB_KnobCap", size=(0.11, 0.085, 0.024), loc=(0, 0.01, 0.275), mat=M["brushed_alu"], bevel=0.008, parent=shifter)
    K.make_box("GB_KnobTrigger", size=(0.02, 0.03, 0.045), loc=(-0.072, 0.01, 0.23), mat=M["caliper_red"], bevel=0.004, parent=shifter)

    K.make_box("GB_RoofShield", size=(5.0, 5.0, 0.2), loc=(ox, oy, oz + 2.8), mat=M["car_trim"], bevel=0.0)
    K.add_light("GB_Key", "AREA", 70.0, (ox - 0.75, oy - 0.8, oz + 1.1), rot=(math.radians(35), math.radians(-22), 0), color=(1.0, 0.94, 0.86), size=0.9)
    K.add_light("GB_Rim", "AREA", 55.0, (ox + 0.85, oy + 0.7, oz + 0.9), rot=(math.radians(-35), math.radians(28), 0), color=(0.45, 0.82, 1.0), size=0.8)

    return {"ox": ox, "oy": oy, "oz": oz, "shifter": shifter, "p_mat": p_mat}


def animate_scene(sc, M, env, car_a, car_b, gb):
    K.add_light("Golden_Sun", "SUN", 4.5, (-25, 35, 18),
                rot=(math.radians(66), math.radians(-18), math.radians(142)), color=(1.0, 0.75, 0.45))
    K.add_light("Canyon_CyanFill", "SUN", 1.45, (25, -35, 28),
                rot=(math.radians(52), math.radians(12), math.radians(-38)), color=(0.48, 0.74, 1.0))
    K.add_light("Macro_MirrorRim", "AREA", 90.0, (0.0, -2.0, 2.2),
                rot=(math.radians(46), 0, 0), color=(1.0, 0.88, 0.74), size=1.8)

    ra, rb = car_a["root"], car_b["root"]

    # Shot 1 (f 1..258): 첫 프레임부터 양쪽 차가 다리 위에서 마주 달려오는 모습이 한눈에 보이도록 ±9.8m 진입 -> f 165 코앞 급브레이크!
    K.kf_loc(ra, 1,   (-9.8,  0.0, 0.0))
    K.kf_loc(ra, 165, (-2.35, 0.0, 0.0))
    K.kf_loc(ra, 250, (-2.35, 0.0, 0.0))

    K.kf_loc(rb, 1,   ( 9.8,  0.0, 0.0))
    K.kf_loc(rb, 165, ( 2.35, 0.0, 0.0))
    K.kf_loc(rb, 250, ( 2.35, 0.0, 0.0))

    for car in (car_a, car_b):
        K.kf_rot(car["susp"], 155, (0, 0, 0))
        K.kf_rot(car["susp"], 168, (0, math.radians(2.8), 0))
        K.kf_rot(car["susp"], 192, (0, math.radians(-0.6), 0))
        K.kf_rot(car["susp"], 215, (0, 0, 0))

    # Shot 2 (f 258..525): 절벽 끝에 바퀴를 걸친 채 비켜가다 사이드미러 간격 1.0cm(0.010m) 정지!
    K.kf_loc(ra, 315, (-1.65, -0.860, 0.0))
    K.kf_rot(ra, 250, (0, 0, 0))
    K.kf_rot(ra, 290, (0, 0, math.radians(-5.5)))
    K.kf_rot(ra, 330, (0, 0, 0))
    K.kf_loc(ra, 406, (-0.54, -0.860, 0.0))
    K.kf_loc(ra, 525, (-0.54, -0.860, 0.0))

    K.kf_loc(rb, 315, ( 1.65,  0.860, 0.0))
    K.kf_rot(rb, 250, (0, 0, math.pi))
    K.kf_rot(rb, 290, (0, 0, math.pi - math.radians(5.5)))
    K.kf_rot(rb, 330, (0, 0, math.pi))
    K.kf_loc(rb, 406, ( 0.54,  0.860, 0.0))
    K.kf_loc(rb, 525, ( 0.54,  0.860, 0.0))

    for w in car_a["wheels"] + car_b["wheels"]:
        K.kf_rot(w, 1,   (0, 0, 0))
        K.kf_rot(w, 165, (0, math.radians(2050), 0))
        K.kf_rot(w, 250, (0, math.radians(2050), 0))
        K.kf_rot(w, 406, (0, math.radians(2400), 0))

    rng = random.Random(77)
    for pi, pb in enumerate(env["pebbles"]):
        f_drop = 265 + pi * 9
        p0 = tuple(pb.location)
        K.kf_loc(pb, 1, p0)
        K.kf_loc(pb, f_drop, p0)
        K.kf_loc(pb, f_drop + 85, (p0[0] + rng.uniform(-0.7, 0.7), p0[1] * 1.38, -22.0))
        K.kf_rot(pb, f_drop, (0, 0, 0))
        K.kf_rot(pb, f_drop + 85, (rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(-8, 8)))

    # 1.0cm 레이저 캘리퍼 측정 마커 (z = 0.835m 미러 중앙 높이)
    caliper_grp = K.make_empty("LaserCaliper_1cm", loc=(0.0, 0.0, 0.835))
    K.make_cyl("Laser_Beam", r=0.0035, depth=0.024, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["laser_red"], bevel=0.0, parent=caliper_grp)
    K.make_box("Laser_TickL", size=(0.004, 0.003, 0.09), loc=(0, -0.011, 0), mat=M["laser_red"], bevel=0.0, parent=caliper_grp)
    K.make_box("Laser_TickR", size=(0.004, 0.003, 0.09), loc=(0,  0.011, 0), mat=M["laser_red"], bevel=0.0, parent=caliper_grp)
    K.make_torus("Laser_Ring", major_r=0.068, minor_r=0.0035, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=M["laser_red"], parent=caliper_grp)
    K.kf_scale(caliper_grp, 1,   (0.001, 0.001, 0.001))
    K.kf_scale(caliper_grp, 403, (0.001, 0.001, 0.001))
    K.kf_scale(caliper_grp, 410, (1.0, 1.0, 1.0))
    K.kf_scale(caliper_grp, 522, (1.0, 1.0, 1.0))
    K.kf_scale(caliper_grp, 526, (0.001, 0.001, 0.001))

    # Shot 3 (f 525..640): 과실 100:0 접촉 사고 시뮬레이션 (사이드미러 충돌 꺾임 + 불꽃 스파크 26개!)
    K.kf_loc(ra, 540, (-0.54, -0.860, 0.0))
    K.kf_loc(ra, 582, (-0.30, -0.825, 0.0))
    K.kf_loc(ra, 638, (-0.24, -0.825, 0.0))

    mir_a = car_a["mirrors"]["L"]
    mir_b = car_b["mirrors"]["L"]
    K.kf_rot(mir_a, 574, (0, 0, 0))
    K.kf_rot(mir_a, 586, (math.radians(10), 0, math.radians(-42)))
    K.kf_rot(mir_b, 574, (0, 0, 0))
    K.kf_rot(mir_b, 586, (math.radians(-8), 0, math.radians(-32)))

    fault_ring = K.make_torus("FaultWarningRing", major_r=0.18, minor_r=0.010,
                              loc=(0.03, 0.0, 0.835), rot=(0, math.radians(70), 0), mat=M["laser_red"])
    K.kf_scale(fault_ring, 1,   (0.001, 0.001, 0.001))
    K.kf_scale(fault_ring, 576, (0.001, 0.001, 0.001))
    K.kf_scale(fault_ring, 584, (1.0, 1.0, 1.0))
    K.kf_scale(fault_ring, 636, (1.45, 1.45, 1.45))

    for si in range(26):
        ang_z = rng.uniform(0, 2 * math.pi)
        ang_el = rng.uniform(-0.35, 1.15)
        spd = rng.uniform(0.45, 1.45)
        vx = spd * math.cos(ang_el) * math.cos(ang_z)
        vy = spd * math.cos(ang_el) * math.sin(ang_z)
        vz = spd * math.sin(ang_el)
        sp = K.make_box(f"Spark_{si}", size=(0.065, 0.011, 0.011), loc=(0.03, 0.0, 0.835),
                        rot=(0, -ang_el, ang_z), mat=M["spark"], bevel=0.002)
        K.kf_scale(sp, 1,   (0.001, 0.001, 0.001))
        K.kf_scale(sp, 575, (0.001, 0.001, 0.001))
        K.kf_loc(sp, 576, (0.03, 0.0, 0.835))
        K.kf_scale(sp, 578, (1.4, 1.0, 1.0))
        K.kf_loc(sp, 610, (0.03 + vx, vy, 0.835 + vz - 0.30))
        K.kf_scale(sp, 618, (0.001, 0.001, 0.001))

    # Shot 4 (f 640..769): 기어 P 강타 + 0.62s 칼정적!
    ox, oy, oz = gb["ox"], gb["oy"], gb["oz"]
    sh = gb["shifter"]
    K.kf_loc(sh, 640, (ox - 0.04, oy - 0.21, oz + 0.03))
    K.kf_rot(sh, 640, (math.radians(-8), 0, 0))
    K.kf_loc(sh, 666, (ox - 0.04, oy + 0.21, oz + 0.03))
    K.kf_rot(sh, 666, (math.radians(6), 0, 0))
    K.kf_rot(sh, 673, (math.radians(3), 0, 0))

    p_em = gb["p_mat"].node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"]
    p_em.default_value = 1.0
    p_em.keyframe_insert("default_value", frame=663)
    p_em.default_value = 24.0
    p_em.keyframe_insert("default_value", frame=667)


def setup_cameras(sc, gb):
    # Shot 1 (f 1..258): 웅장한 협곡 드론 다이브 -> 두 스포츠 세단 코앞 급브레이크 대치!
    c1, t1 = K.make_aimed_camera("Cam_01_CanyonDive", lens=24.0)
    K.kf_cam(c1, t1, 1,   (-8.5, -15.5, 9.8),  (0.0,  2.0, -3.5), 22.0)
    K.kf_cam(c1, t1, 165, (-3.4, -5.0,  2.05), (0.0,  0.0,  0.42), 28.0)
    K.kf_cam(c1, t1, 258, (-2.6, -3.9,  1.55), (0.0,  0.0,  0.48), 32.0)
    K.bind_camera_at(sc, c1, 1, "S01_CanyonBridgeHook")

    # Shot 2 (f 258..525): ★ 60m 절벽 허공에 40% 걸친 알로이 타이어 버티고 샷 -> 사이드미러 1.0cm 매크로 스플라인! ★
    c2, t2 = K.make_aimed_camera("Cam_02_Mirror1cmMacro", lens=32.0, dof_fstop=2.2)
    K.kf_cam(c2, t2, 258, (-2.95, -2.05, 0.34), (-0.85, -1.25, 0.02), 28.0) # 절벽 끝 허공 타이어 + 돌멩이 추락!
    K.kf_cam(c2, t2, 310, (-2.45, -1.75, 0.52), (-0.55, -0.95, 0.25), 32.0)
    K.kf_cam(c2, t2, 365, (-1.25, -0.10, 0.96), ( 0.0,   0.0,  0.835), 46.0) # 두 차 사이 중앙 코리더 상승 진입!
    K.kf_cam(c2, t2, 408, (-0.58,  0.00, 0.87), ( 0.0,   0.0,  0.835), 68.0) # 1.0cm 초근접 매크로!
    K.kf_cam(c2, t2, 525, (-0.46,  0.00, 0.86), ( 0.0,   0.0,  0.835), 76.0)
    K.bind_camera_at(sc, c2, 258, "S02_Mirror1cmMacro")

    # Shot 3 (f 525..640): ★ 중앙 V자 오픈 코리더(y=0.0, z=1.24) 무가림 100% 시야 — 사이드미러 충돌 & 26개 불꽃 스파크 폭발! ★
    c3, t3 = K.make_aimed_camera("Cam_03_FaultSparkSim", lens=48.0, dof_fstop=2.8)
    K.kf_cam(c3, t3, 525, (-1.08, 0.01, 1.24), (0.02, 0.0, 0.835), 46.0)
    K.kf_cam(c3, t3, 582, (-0.82, 0.00, 1.14), (0.03, 0.0, 0.835), 54.0)
    K.kf_cam(c3, t3, 640, (-0.92, 0.01, 1.18), (0.04, 0.0, 0.835), 50.0)
    K.bind_camera_at(sc, c3, 525, "S03_Fault100to0Sim")

    # Shot 4 (f 640..769): 입체 'P / R / N / D' 기어 레버 'P' 강타 펀치 줌인 + f 714..769 칼정적!
    ox, oy, oz = gb["ox"], gb["oy"], gb["oz"]
    c4, t4 = K.make_aimed_camera("Cam_04_GearParkDeadpan", lens=42.0, dof_fstop=2.6)
    K.kf_cam(c4, t4, 640, (ox - 0.50, oy - 0.56, oz + 0.58), (ox + 0.04, oy + 0.00, oz + 0.09), 38.0)
    K.kf_cam(c4, t4, 672, (ox - 0.34, oy - 0.35, oz + 0.44), (ox + 0.05, oy + 0.18, oz + 0.10), 48.0)
    K.kf_cam(c4, t4, 714, (ox - 0.29, oy - 0.28, oz + 0.40), (ox + 0.06, oy + 0.20, oz + 0.09), 54.0)
    K.kf_cam(c4, t4, 769, (ox - 0.29, oy - 0.28, oz + 0.40), (ox + 0.06, oy + 0.20, oz + 0.09), 54.0)
    K.bind_camera_at(sc, c4, 640, "S04_GearParkDeadpan")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preview", "draft_full"], default="preview")
    ap.add_argument("--res-pct", type=int, default=50)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    sc = K.clear_scene()
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = args.res_pct
    sc.render.fps = FPS
    sc.eevee.taa_render_samples = 12
    sc.eevee.use_shadows = True
    try:
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    setup_cinematic_world(sc)
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES

    M = build_materials()
    env = build_canyon_and_log_bridge(M)
    car_a = build_sculpted_car("MyCar_Blue", M, M["car_blue"], facing_x=1)
    car_b = build_sculpted_car("EnemyCar_White", M, M["car_white"], facing_x=-1)
    gb = build_gearbox_cutaway_stage(M)

    animate_scene(sc, M, env, car_a, car_b, gb)
    setup_cameras(sc, gb)

    out_p = Path(args.out).resolve()
    blend_p = out_p.parent / "log_bridge_preview10.blend"
    blend_p.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_p))
    print("Saved .blend:", blend_p)

    out_p.mkdir(parents=True, exist_ok=True)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    if args.mode == "preview":
        sample_frames = [20, 170, 290, 370, 440, 584, 650, 725]
        for idx, f in enumerate(sample_frames, 1):
            sc.frame_set(f)
            fp = out_p / f"st_{idx:02d}_f{f:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"Still {idx}/8 rendered: f={f} ({f/FPS:.2f}s)", flush=True)
    else:
        sc.render.filepath = str(out_p / "frame_")
        sc.render.use_overwrite = True
        sc.render.use_placeholder = False
        bpy.ops.render.render(animation=True)
        print("DRAFT FULL RENDER COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
