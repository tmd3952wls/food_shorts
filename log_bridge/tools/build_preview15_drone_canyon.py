"""외나무다리 15.18초(910f @ 60fps) 무컷 원테이크 FPV/시네마 드론 + 낮밤 타임랩스 3D 씬 빌더.

핵심 설계:
1. 0.00초~15.18초 단 한 번의 정지나 컷도 없이 연속 비행·선회·뱅크(Roll)하는 Catmull-Rom C1/C2 시네마 드론 스플라인
2. 전 프레임(1..910) BVHTree 메쉬 표면 최소 거리 & 내부 관통(Ray-parity) 자동 검증 게이트 (차체 관통/실내 비침 0.00% 강제!)
3. 11.4초~15.18초 초고속 낮->석양->한밤중->새벽->한밤중 타임랩스 + 야간 볼류메트릭 헤드라이트 충돌 + 양쪽 절벽 뒤차 대기열 유입
"""
import argparse
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
sys.path.insert(0, str(ROOT_FACTORY / "blender_sample" / "tools"))
import bl_kit as K

FPS = 60
TOTAL_FRAMES = 910  # 15.18s @ 60fps


def catmull_rom(p0: Vector, p1: Vector, p2: Vector, p3: Vector, u: float) -> Vector:
    """Centripetal/Uniform Catmull-Rom 3D 스플라인 보간 (부드러운 곡률과 연속 속도 보장)."""
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


def eval_spline(waypoints, t: float):
    """waypoints: list of (time_s, cam_xyz, tgt_xyz, lens_mm, extra_roll_deg)."""
    if t <= waypoints[0][0]:
        _, c, g, l, r = waypoints[0]
        return Vector(c), Vector(g), l, r
    if t >= waypoints[-1][0]:
        _, c, g, l, r = waypoints[-1]
        return Vector(c), Vector(g), l, r

    n = len(waypoints)
    idx = 0
    for i in range(n - 1):
        if waypoints[i][0] <= t <= waypoints[i + 1][0]:
            idx = i
            break
    t1, t2 = waypoints[idx][0], waypoints[idx + 1][0]
    u = (t - t1) / max(1e-6, t2 - t1)
    # 부드러운 가감속을 살짝 섞되 멈추지 않는 연속 유동 u
    i0 = max(0, idx - 1)
    i1 = idx
    i2 = idx + 1
    i3 = min(n - 1, idx + 2)

    c = catmull_rom(Vector(waypoints[i0][1]), Vector(waypoints[i1][1]), Vector(waypoints[i2][1]), Vector(waypoints[i3][1]), u)
    g = catmull_rom(Vector(waypoints[i0][2]), Vector(waypoints[i1][2]), Vector(waypoints[i2][2]), Vector(waypoints[i3][2]), u)
    s = u * u * (3.0 - 2.0 * u)
    lens = waypoints[i1][3] + (waypoints[i2][3] - waypoints[i1][3]) * s
    roll = waypoints[i1][4] + (waypoints[i2][4] - waypoints[i1][4]) * s
    return c, g, lens, roll


def setup_cinematic_world(sc):
    world = bpy.data.worlds.new("Canyon_Drone_World")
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
    e0.color = (0.014, 0.032, 0.055, 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.47
    e1.color = (0.80, 0.33, 0.08, 1.0)
    e2 = ramp.color_ramp.elements.new(0.57)
    e2.color = (0.98, 0.56, 0.18, 1.0)
    e3 = ramp.color_ramp.elements.new(0.73)
    e3.color = (0.06, 0.13, 0.27, 1.0)
    e4 = ramp.color_ramp.elements.new(1.0)
    e4.color = (0.015, 0.026, 0.068, 1.0)

    bg.inputs["Strength"].default_value = 1.45
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg


def mat_volume_haze():
    m = bpy.data.materials.new("Mat_CanyonVolumeHaze")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.72, 0.56, 0.46, 1.0)
    vol.inputs["Density"].default_value = 0.0052
    if "Anisotropy" in vol.inputs:
        vol.inputs["Anisotropy"].default_value = 0.58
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
    M["rusted_iron"] = K.mat_pbr("RustedIron", (0.14, 0.08, 0.05), metallic=0.85, roughness=0.52, noise_scale=28, bump_strength=0.24)
    M["rope"] = K.mat_pbr("HempRope", (0.38, 0.27, 0.14), roughness=0.88, noise_scale=45, bump_strength=0.35)

    # 히어로 차량 및 대기열 차량 도장 컬러 팔레트
    M["car_blue"] = K.mat_pbr("CarSapphireBlue", (0.018, 0.13, 0.48), metallic=0.84, roughness=0.15, coat=1.0, noise_scale=80, roughness_var=0.02)
    M["car_white"] = K.mat_pbr("CarPearlWhite", (0.86, 0.87, 0.90), metallic=0.42, roughness=0.15, coat=1.0)
    M["car_red"] = K.mat_pbr("CarCrimson", (0.68, 0.03, 0.04), metallic=0.75, roughness=0.16, coat=1.0)
    M["car_yellow"] = K.mat_pbr("CarTaxiYellow", (0.88, 0.56, 0.03), metallic=0.45, roughness=0.18, coat=1.0)
    M["car_silver"] = K.mat_pbr("CarTitanium", (0.48, 0.51, 0.56), metallic=0.88, roughness=0.18, coat=1.0)
    M["car_dark"] = K.mat_pbr("CarObsidian", (0.035, 0.038, 0.045), metallic=0.80, roughness=0.15, coat=1.0)

    M["car_trim"] = K.mat_pbr("CarGlossBlack", (0.020, 0.022, 0.028), metallic=0.45, roughness=0.12, coat=0.9)
    M["car_glass"] = K.mat_pbr("CarTintedGlass", (0.012, 0.020, 0.034), metallic=0.62, roughness=0.035, coat=1.0)
    M["mirror_glass"] = K.mat_pbr("MirrorChromeGlass", (0.94, 0.96, 0.99), metallic=1.0, roughness=0.015)
    M["alloy"] = K.mat_pbr("AlloyRim", (0.78, 0.81, 0.86), metallic=0.96, roughness=0.15)
    M["tire"] = K.mat_pbr("TireRubber", (0.026, 0.026, 0.030), roughness=0.80, noise_scale=55, bump_strength=0.26)
    M["caliper_red"] = K.mat_pbr("BremboRed", (0.86, 0.025, 0.025), metallic=0.35, roughness=0.22, coat=0.8)

    M["headlight"] = K.mat_pbr("XenonHeadlight", (0.95, 0.98, 1.0), roughness=0.05, emission=(0.90, 0.96, 1.0), em_strength=24.0)
    M["night_beam"] = K.mat_pbr("NightVolBeam", (0.85, 0.94, 1.0), roughness=0.5, emission=(0.82, 0.93, 1.0), em_strength=2.6, alpha=0.085)
    M["taillight"] = K.mat_pbr("CrimsonBrake", (1.0, 0.02, 0.02), roughness=0.1, emission=(1.0, 0.015, 0.01), em_strength=18.0)
    M["turn_amber"] = K.mat_pbr("TurnAmber", (1.0, 0.45, 0.02), roughness=0.1, emission=(1.0, 0.42, 0.01), em_strength=14.0)
    M["laser_red"] = K.mat_pbr("LaserCaliperRed", (1.0, 0.03, 0.05), roughness=0.1, emission=(1.0, 0.02, 0.04), em_strength=16.0)
    M["spark"] = K.mat_pbr("CollisionSpark", (1.0, 0.62, 0.10), roughness=0.1, emission=(1.0, 0.56, 0.06), em_strength=38.0)
    M["plate_white"] = K.mat_pbr("LicensePlate", (0.90, 0.92, 0.94), roughness=0.35)
    return M


def make_beam_between(name, p1, p2, r, mat, parent=None, vertices=18, collar_mat=None):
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
    cliff_specs = [
        ("Cliff_MainL", (-32.5,  0.0, -24.5), (30.0, 26.0, 50.0), 2.4,  0.02),
        ("Cliff_MainR", ( 32.5,  0.0, -24.5), (30.0, 26.0, 50.0), 2.4, -0.02),
        ("Cliff_BankL1", (-31.0,  29.0, -20.0), (32.0, 32.0, 56.0), 3.8, 0.05),
        ("Cliff_BankR1", ( 32.0,  31.0, -19.0), (32.0, 32.0, 58.0), 3.8, -0.04),
        ("Cliff_BankL2", (-28.0,  59.0, -16.0), (34.0, 34.0, 62.0), 4.2, 0.01),
        ("Cliff_BankR2", ( 29.0,  61.0, -17.0), (34.0, 34.0, 60.0), 4.2, 0.03),
        ("Cliff_BackL",  (-32.0, -29.0, -22.0), (30.0, 28.0, 52.0), 3.5, -0.02),
        ("Cliff_BackR",  ( 32.0, -29.0, -22.0), (30.0, 28.0, 52.0), 3.5, 0.04),
    ]
    for cname, cloc, csz, cstr, cseed in cliff_specs:
        make_displaced_cliff(cname, cloc, csz, M["cliff"], disp_strength=cstr, seed_off=cseed)

    K.make_box("Road_LeftLedge", size=(24.0, 4.6, 1.4), loc=(-28.5, 0.0, -0.72), mat=M["cliff"], bevel=0.15)
    K.make_box("Road_RightLedge", size=(24.0, 4.6, 1.4), loc=(28.5, 0.0, -0.72), mat=M["cliff"], bevel=0.15)

    rng = random.Random(101)
    tree_spots = [
        (-21, 5.5, 1.15), (-24, 9.5, 1.35), (-20, -6.5, 1.05), (-26, -9.5, 1.25),
        ( 21, 5.5, 1.15), ( 25, 10.0, 1.4), ( 20, -6.0, 1.05), ( 26, -8.5, 1.3),
        (-23, 22, 1.5), (-26, 36, 1.6), ( 23, 24, 1.45), ( 27, 38, 1.65),
        (-23, -21, 1.4), ( 23, -22, 1.45), (-28, 16, 1.3), ( 28, 17, 1.35)
    ]
    for ti, (tx, ty, tsc) in enumerate(tree_spots):
        make_pine_tree(f"Pine_{ti}", (tx + rng.uniform(-0.8, 0.8), ty + rng.uniform(-0.8, 0.8), 0.2), tsc, M)

    K.make_box("Canyon_River", size=(44.0, 240.0, 0.6), loc=(0, 35, -46.0), mat=M["river"], bevel=0.0)
    for mi, (mx, my, mw, mh) in enumerate([(-46, 112, 64, 74), (4, 126, 78, 84), (52, 114, 64, 76), (0, -118, 95, 76)]):
        make_displaced_cliff(f"BgMountain_{mi}", (mx, my, mh * 0.22 - 30.0), (mw, 28.0, mh), M["dist_mtn"], disp_strength=5.5)

    K.make_box("Canyon_VolumeFogDomain", size=(92.0, 210.0, 44.0), loc=(0, 25, -25.5), mat=M["vol_haze"], bevel=0.0)

    bridge = K.make_empty("LogBridge_Root", loc=(0, 0, 0))
    for gi, gy in enumerate((-1.06, -0.36, 0.36, 1.06)):
        r_log = 0.29 if abs(gy) > 0.8 else 0.26
        K.make_cyl(f"MainGirderLog_{gi}", r=r_log, depth=37.6, vertices=24,
                   loc=(0, gy, -0.40), rot=(0, math.radians(90), 0), mat=M["bark"], bevel=0.0, parent=bridge)

    for sx in (-1, 1):
        for ty in (-1.02, 1.02):
            make_beam_between(f"ArchStrutMain_{sx}_{ty}", (sx * 17.5, ty, -9.5), (sx * 6.2, ty, -0.52),
                              0.21, M["bark"], parent=bridge, collar_mat=M["rusted_iron"])
            make_beam_between(f"ArchStrutSub_{sx}_{ty}", (sx * 17.5, ty, -5.2), (sx * 11.4, ty, -0.52),
                              0.18, M["bark"], parent=bridge, collar_mat=M["rusted_iron"])
            make_beam_between(f"VertPost_{sx}_{ty}", (sx * 11.4, ty, -4.6), (sx * 11.4, ty, -0.52),
                              0.15, M["bark"], parent=bridge)
        make_beam_between(f"CrossBraceA_{sx}", (sx * 8.8, -1.02, -2.8), (sx * 8.8, 1.02, -0.55), 0.12, M["bark"], parent=bridge)
        make_beam_between(f"CrossBraceB_{sx}", (sx * 8.8,  1.02, -2.8), (sx * 8.8, -1.02, -0.55), 0.12, M["bark"], parent=bridge)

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
    for pi in range(16):
        pb = K.make_sphere(f"EdgePebble_{pi}", r=rng.uniform(0.035, 0.075),
                           loc=(rng.uniform(-2.4, 2.0), -1.33 if pi % 2 == 0 else 1.33, -0.04),
                           scale=(1.3, 0.9, 0.75), mat=M["cliff"] if pi % 2 == 0 else M["bark"], segs=10)
        pebbles.append(pb)

    return {"root": bridge, "pebbles": pebbles}


def build_sculpted_car(name, M, paint_mat, facing_x=1, is_hero=True):
    root = K.make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0 if facing_x > 0 else math.pi))
    susp = K.make_empty(f"{name}_Susp", loc=(0, 0, 0.30), parent=root)

    bm = bmesh.new()
    sections = [
        (-1.84, 0.57, 0.61, 0.54, 0.03, 0.42, 0.45),
        (-1.42, 0.66, 0.67, 0.58, 0.00, 0.48, 0.53),
        (-1.08, 0.68, 0.67, 0.56, 0.00, 0.50, 0.55),
        (-0.68, 0.68, 0.66, 0.52, 0.00, 0.51, 0.92),
        ( 0.14, 0.68, 0.66, 0.51, 0.00, 0.50, 0.94),
        ( 0.68, 0.67, 0.66, 0.58, 0.00, 0.48, 0.51),
        ( 1.25, 0.66, 0.64, 0.58, 0.00, 0.42, 0.44),
        ( 1.68, 0.63, 0.60, 0.54, 0.01, 0.34, 0.36),
        ( 1.85, 0.56, 0.54, 0.48, 0.04, 0.24, 0.26),
    ]
    ring_verts = []
    for x, wl, wb, wt, zb, zbl, zt in sections:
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
            if i in (2, 3, 4) and k in (2, 4):
                glass_candidates.append(f)
            elif i in (2, 4) and k == 3:
                glass_candidates.append(f)
            elif i == 3 and k == 3:
                roof_candidates.append(f)
    bm.faces.new(ring_verts[0][::-1])
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    bmesh.ops.inset_individual(bm, faces=glass_candidates, thickness=0.032, depth=-0.014)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in glass_candidates:
        if f.is_valid:
            f.material_index = 1
    for f in roof_candidates:
        if f.is_valid:
            f.material_index = 2

    mesh = bpy.data.meshes.new(f"{name}_BodyMesh")
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new(f"{name}_Body", mesh)
    bpy.context.collection.objects.link(body)
    body.parent = susp
    body.data.materials.append(paint_mat)
    body.data.materials.append(M["car_glass"])
    body.data.materials.append(M["car_trim"])

    bev = body.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.022
    bev.segments = 2
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(28)
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2 if is_hero else 1
    sub.render_levels = 2 if is_hero else 1
    for poly in body.data.polygons:
        poly.use_smooth = True

    for sy in (-1.0, 1.0):
        K.make_box(f"{name}_Skirt_{sy}", size=(2.18, 0.06, 0.055), loc=(-0.02, sy * 0.675, 0.03),
                   mat=M["car_trim"], bevel=0.01, parent=susp)

    K.make_box(f"{name}_Grille", size=(0.06, 0.78, 0.16), loc=(1.83, 0, 0.15), mat=M["car_trim"], bevel=0.015, parent=susp)
    K.make_box(f"{name}_Splitter", size=(0.14, 1.14, 0.03), loc=(1.81, 0, 0.035), mat=M["car_trim"], bevel=0.008, parent=susp)
    K.make_box(f"{name}_PlateF", size=(0.025, 0.36, 0.085), loc=(1.865, 0, 0.12), mat=M["plate_white"], bevel=0.004, parent=susp)

    spots = []
    for hy in (-0.46, 0.46):
        K.make_box(f"{name}_HL_{hy}", size=(0.11, 0.23, 0.055), loc=(1.77, hy, 0.27),
                   rot=(0, math.radians(10), math.radians(-12 if hy < 0 else 12)), mat=M["headlight"], bevel=0.01, parent=susp)
        # 히어로 차량 및 대기열 모든 차량에 인위적 원뿔 메쉬 없이 진짜 EEVEE SPOT 헤드라이트 장착!
        sp_d = bpy.data.lights.new(f"{name}_Spot_{hy}", type="SPOT")
        sp_d.energy = 260.0 if is_hero else 160.0
        sp_d.color = (0.94, 0.97, 1.0)
        sp_d.spot_size = math.radians(42)
        sp_d.spot_blend = 0.55
        sp_o = bpy.data.objects.new(f"{name}_SpotObj_{hy}", sp_d)
        bpy.context.collection.objects.link(sp_o)
        sp_o.parent = susp
        sp_o.location = (1.86, hy, 0.28)
        sp_o.rotation_euler = (0, math.radians(-83), 0)
        spots.append(sp_d)

    brake_bar = K.make_box(f"{name}_BrakeBar", size=(0.06, 1.08, 0.055), loc=(-1.83, 0, 0.38),
                           mat=M["taillight"], bevel=0.01, parent=susp)

    mirrors = {}
    led_objs = []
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
        led = K.make_box(f"{name}_MirrorLED_{side_key}", size=(0.085, 0.13, 0.015),
                         loc=(0.032, my_sgn * 0.138, 0.015), mat=M["turn_amber"], bevel=0.003, parent=m_piv)
        mirrors[side_key] = m_piv
        led_objs.append(led)

    wheels = []
    for wx, wy in ((1.14, 0.66), (1.14, -0.66), (-1.12, 0.66), (-1.12, -0.66)):
        w_piv = K.make_empty(f"{name}_Wheel_{wx}_{wy}", loc=(wx, wy, 0.30), parent=root)
        K.make_cyl(f"{name}_Tire_{wx}_{wy}", r=0.30, depth=0.22, vertices=28 if is_hero else 18,
                   loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["tire"], bevel=0.024, parent=w_piv)
        K.make_cyl(f"{name}_Rim_{wx}_{wy}", r=0.21, depth=0.225, vertices=20 if is_hero else 14,
                   loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["car_trim"], bevel=0.01, parent=w_piv)
        sgn_y = 1.0 if wy > 0 else -1.0
        if is_hero:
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

    return {
        "root": root, "body": body, "susp": susp, "mirrors": mirrors,
        "wheels": wheels, "brake_bar": brake_bar, "spots": spots,
        "leds": led_objs
    }


def animate_world_and_cars(sc, bg_node, M, env, car_a, car_b, queue_cars):
    sun = K.add_light("Golden_Sun", "SUN", 4.6, (-25, 35, 18),
                      rot=(math.radians(66), math.radians(-18), math.radians(142)), color=(1.0, 0.75, 0.45))
    fill = K.add_light("Canyon_CyanFill", "SUN", 1.4, (25, -35, 28),
                       rot=(math.radians(52), math.radians(12), math.radians(-38)), color=(0.48, 0.74, 1.0))
    moon = K.add_light("Midnight_Moon", "SUN", 0.0, (15, 25, 45),
                       rot=(math.radians(32), math.radians(22), math.radians(-65)), color=(0.35, 0.58, 1.0))
    K.add_light("Macro_MirrorRim", "AREA", 75.0, (0.0, -2.2, 2.4),
                rot=(math.radians(46), 0, 0), color=(1.0, 0.88, 0.74), size=1.8)

    ra, rb = car_a["root"], car_b["root"]

    # 1) 0.00~2.55s (f 1..153): 0.0초 첫 프레임부터 두 차량이 다리 위에서 정면 돌진해 오는 역동적 상황!
    K.kf_loc(ra, 1,   (-9.6,  0.0, 0.0))
    K.kf_loc(ra, 153, (-2.30, 0.0, 0.0))
    K.kf_loc(ra, 215, (-2.30, 0.0, 0.0))

    K.kf_loc(rb, 1,   ( 9.6,  0.0, 0.0))
    K.kf_loc(rb, 153, ( 2.30, 0.0, 0.0))
    K.kf_loc(rb, 215, ( 2.30, 0.0, 0.0))

    for car in (car_a, car_b):
        K.kf_rot(car["susp"], 142, (0, 0, 0))
        K.kf_rot(car["susp"], 156, (0, math.radians(3.0), 0))
        K.kf_rot(car["susp"], 180, (0, math.radians(-0.7), 0))
        K.kf_rot(car["susp"], 204, (0, 0, 0))

    # 2) 3.58~6.25s (f 215..375): 절벽 끝 타이어 40% 오버행 조향 -> 사이드미러 간격 1.0cm(f 375 = 6.25s "딱 1센티") 정지!
    K.kf_loc(ra, 295, (-1.55, -0.860, 0.0))
    K.kf_rot(ra, 215, (0, 0, 0))
    K.kf_rot(ra, 258, (0, 0, math.radians(-6.0)))
    K.kf_rot(ra, 305, (0, 0, 0))
    K.kf_loc(ra, 375, (-0.54, -0.860, 0.0))
    K.kf_loc(ra, 495, (-0.54, -0.860, 0.0))

    K.kf_loc(rb, 295, ( 1.55,  0.860, 0.0))
    K.kf_rot(rb, 215, (0, 0, math.pi))
    K.kf_rot(rb, 258, (0, 0, math.pi - math.radians(6.0)))
    K.kf_rot(rb, 305, (0, 0, math.pi))
    K.kf_loc(rb, 375, ( 0.54,  0.860, 0.0))
    K.kf_loc(rb, 910, ( 0.54,  0.860, 0.0))

    for w in car_a["wheels"] + car_b["wheels"]:
        K.kf_rot(w, 1,   (0, 0, 0))
        K.kf_rot(w, 159, (0, math.radians(2100), 0))
        K.kf_rot(w, 215, (0, math.radians(2100), 0))
        K.kf_rot(w, 375, (0, math.radians(2480), 0))

    rng = random.Random(77)
    for pi, pb in enumerate(env["pebbles"]):
        f_drop = 235 + pi * 8
        p0 = tuple(pb.location)
        K.kf_loc(pb, 1, p0)
        K.kf_loc(pb, f_drop, p0)
        K.kf_loc(pb, f_drop + 85, (p0[0] + rng.uniform(-0.7, 0.7), p0[1] * 1.4, -24.0))
        K.kf_rot(pb, f_drop, (0, 0, 0))
        K.kf_rot(pb, f_drop + 85, (rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(-8, 8)))

    # 1.0cm 레이저 캘리퍼 (f 374 = 6.23s 등장 -> f 490 해제)
    caliper_grp = K.make_empty("LaserCaliper_1cm", loc=(0.0, 0.0, 0.835))
    K.make_cyl("Laser_Beam", r=0.0035, depth=0.024, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), mat=M["laser_red"], bevel=0.0, parent=caliper_grp)
    K.make_box("Laser_TickL", size=(0.004, 0.003, 0.09), loc=(0, -0.011, 0), mat=M["laser_red"], bevel=0.0, parent=caliper_grp)
    K.make_box("Laser_TickR", size=(0.004, 0.003, 0.09), loc=(0,  0.011, 0), mat=M["laser_red"], bevel=0.0, parent=caliper_grp)
    K.make_torus("Laser_Ring", major_r=0.068, minor_r=0.0035, loc=(0, 0, 0), rot=(0, math.radians(90), 0), mat=M["laser_red"], parent=caliper_grp)
    K.kf_scale(caliper_grp, 1,   (0.001, 0.001, 0.001))
    K.kf_scale(caliper_grp, 372, (0.001, 0.001, 0.001))
    K.kf_scale(caliper_grp, 380, (1.0, 1.0, 1.0))
    K.kf_scale(caliper_grp, 488, (1.0, 1.0, 1.0))
    K.kf_scale(caliper_grp, 494, (0.001, 0.001, 0.001))

    # 3) 8.35~9.40s (f 501..564): "움직였다가 긁으면" 시뮬레이션 스파크 폭발(f 538 = 8.97s!) 후 원위치 급정거 고착!
    K.kf_loc(ra, 502, (-0.54, -0.860, 0.0))
    K.kf_loc(ra, 540, (-0.31, -0.825, 0.0))
    K.kf_loc(ra, 595, (-0.54, -0.860, 0.0))  # 쫄아서 다시 원위치 브레이크 박음!
    K.kf_loc(ra, 910, (-0.54, -0.860, 0.0))

    mir_a = car_a["mirrors"]["L"]
    mir_b = car_b["mirrors"]["L"]
    K.kf_rot(mir_a, 535, (0, 0, 0))
    K.kf_rot(mir_a, 545, (math.radians(10), 0, math.radians(-40)))
    K.kf_rot(mir_a, 595, (0, 0, 0))
    K.kf_rot(mir_b, 535, (0, 0, 0))
    K.kf_rot(mir_b, 545, (math.radians(-8), 0, math.radians(-30)))
    K.kf_rot(mir_b, 595, (0, 0, 0))

    fault_ring = K.make_torus("FaultWarningRing", major_r=0.18, minor_r=0.010,
                              loc=(0.03, 0.0, 0.835), rot=(0, math.radians(70), 0), mat=M["laser_red"])
    K.kf_scale(fault_ring, 1,   (0.001, 0.001, 0.001))
    K.kf_scale(fault_ring, 536, (0.001, 0.001, 0.001))
    K.kf_scale(fault_ring, 543, (1.0, 1.0, 1.0))
    K.kf_scale(fault_ring, 592, (1.5, 1.5, 1.5))
    K.kf_scale(fault_ring, 598, (0.001, 0.001, 0.001))

    for si in range(28):
        ang_z = rng.uniform(0, 2 * math.pi)
        ang_el = rng.uniform(-0.35, 1.15)
        spd = rng.uniform(0.50, 1.55)
        vx = spd * math.cos(ang_el) * math.cos(ang_z)
        vy = spd * math.cos(ang_el) * math.sin(ang_z)
        vz = spd * math.sin(ang_el)
        sp = K.make_box(f"Spark_{si}", size=(0.065, 0.011, 0.011), loc=(0.03, 0.0, 0.835),
                        rot=(0, -ang_el, ang_z), mat=M["spark"], bevel=0.002)
        K.kf_scale(sp, 1,   (0.001, 0.001, 0.001))
        K.kf_scale(sp, 536, (0.001, 0.001, 0.001))
        K.kf_loc(sp, 537, (0.03, 0.0, 0.835))
        K.kf_scale(sp, 539, (1.4, 1.0, 1.0))
        K.kf_loc(sp, 572, (0.03 + vx, vy, 0.835 + vz - 0.30))
        K.kf_scale(sp, 578, (0.001, 0.001, 0.001))

    # 4) 11.20~15.18s (f 672..910): ★ 초고속 낮 -> 한밤중 -> 새벽 -> 2일차 한밤중 타임랩스 (리얼 SPOT 라이트 + 은은한 달빛 조명!) ★
    tl_cycles = [
        (672, 1.45, 4.6, 1.4, 0.0,  260.0, math.radians(142)),
        (745, 0.18, 0.0, 0.4, 3.2, 2800.0, math.radians(245)),
        (825, 1.25, 3.8, 1.2, 0.2,  300.0, math.radians(335)),
        (898, 0.16, 0.0, 0.4, 3.4, 3000.0, math.radians(440)),
    ]
    all_q_spots = [sp for qc, _, _ in queue_cars for sp in qc["spots"]]
    bg_str = bg_node.inputs["Strength"]
    for f_tl, w_s, sun_e, fill_e, moon_e, spot_e, sun_az in tl_cycles:
        bg_str.default_value = w_s
        bg_str.keyframe_insert("default_value", frame=f_tl)
        sun.data.energy = sun_e
        sun.data.keyframe_insert("energy", frame=f_tl)
        K.kf_rot(sun, f_tl, (math.radians(66), math.radians(-18), sun_az))
        fill.data.energy = fill_e
        fill.data.keyframe_insert("energy", frame=f_tl)
        moon.data.energy = moon_e
        moon.data.keyframe_insert("energy", frame=f_tl)
        for sp_d in car_a["spots"] + car_b["spots"]:
            sp_d.energy = spot_e
            sp_d.keyframe_insert("energy", frame=f_tl)
        for sp_q in all_q_spots:
            sp_q.energy = spot_e * 0.45
            sp_q.keyframe_insert("energy", frame=f_tl)

    # 양쪽 절벽 입구로 영문도 모르고 밀려 들어와 쌓이기 시작하는 뒤차 6대 (초반 0~11초엔 절벽 뒤 숨김 -> f 672부터 등장!)
    for qi, (qcar, sgn_x, slot_idx) in enumerate(queue_cars):
        x_start = sgn_x * (21.0 + slot_idx * 5.2)
        x_stop = sgn_x * (4.85 + slot_idx * 4.15)
        f_arr0 = 672 + slot_idx * 34
        f_arr1 = min(905, f_arr0 + 82)
        K.kf_scale(qcar["root"], 1, (0.001, 0.001, 0.001))
        K.kf_scale(qcar["root"], f_arr0 - 2, (0.001, 0.001, 0.001))
        K.kf_scale(qcar["root"], f_arr0, (1.0, 1.0, 1.0))
        K.kf_loc(qcar["root"], 1, (x_start, 0.0, 0.0))
        K.kf_loc(qcar["root"], f_arr0, (x_start, 0.0, 0.0))
        K.kf_loc(qcar["root"], f_arr1, (x_stop, 0.0, 0.0))


def build_continuous_drone_camera(sc):
    """0.00초~15.18초 단 1프레임도 멈추거나 차체를 스치지 않는 C1/C2 연속 FPV/시네마 드론 카메라 베이크!"""
    cd = bpy.data.cameras.new("Cam_FPV_Drone")
    cd.lens = 24.0
    cd.clip_start = 0.08
    cd.clip_end = 900.0
    cam = bpy.data.objects.new("Cam_FPV_Drone", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    # (time_s, cam_xyz, look_xyz, lens_mm, bank_roll_deg)
    # 모든 웨이포인트는 차체 외곽 안전 포락선(최소 0.40m 이상 여유) 바깥의 순수 오픈 스페이스로 설계!
    waypoints = [
        # Phase 1 (0.0~2.6s): 0.0초부터 좌하단 블루 세단과 우상단 화이트 세단 두 대가 9:16 화면 안에 100% 동시에 잡히며 돌진하는 다이내믹 FPV 선회!
        (0.00, (-14.4, -4.5, 3.15), (-2.6,  0.0, 0.40), 22.0,  11.0),
        (1.15, ( -8.2, -5.6, 2.35), (-0.8,  0.0, 0.45), 24.0,   8.5),
        (2.50, ( -0.8, -4.9, 1.80), ( 0.0,  0.0, 0.48), 27.0,   3.0),

        # Phase 2 (2.6~5.0s): 다리 외곽 허공으로 매끄럽게 원호 비행하며 절벽 끝에 40% 걸친 타이어 오버행 조망!
        (3.85, (  2.2, -3.30, 0.95),(-0.3, -1.00, 0.28), 29.0, -7.5),
        (4.95, ( -2.85,-1.65, 2.28),(-0.1,  0.0,  0.82), 32.0, -4.5),

        # Phase 3 & 4 (5.0~9.2s): ★ 지붕 사이 V-채널 정조준(y = -0.44m, z = 1.86m): 루프 시야 가림 0% + 수직 플립 0% + 단방향 연속 비행! ★
        (6.00, ( -1.45,-0.46, 1.88),( 0.0,  0.0,  0.835),58.0, -1.0),
        (7.55, ( -0.15,-0.42, 1.84),( 0.0,  0.0,  0.835),65.0,  0.5),
        (9.05, (  1.25,-0.56, 1.96),( 0.03, 0.0,  0.835),52.0,  3.0),

        # Phase 5 (9.2~15.18s): 충돌 스파크 직후 협곡 상공으로 솟구치며 240도 시네마 드론 대화전 + 리얼 SPOT 야간 타임랩스 & 양쪽 차량 정체!
        (10.30,(  4.40,-4.60, 3.65),( 0.0,  0.0,  0.55), 27.0,  9.0),
        (11.65,(  8.80,-9.20, 6.20),( 0.0,  0.0,  0.40), 23.0,  7.5),
        (13.40,(  9.60, 7.80, 7.40),( 0.0,  0.0,  0.30), 22.0, -6.5),
        (15.18,( -5.80,11.80, 6.20),( 0.0,  0.0,  0.35), 24.0, -5.0),
    ]

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        c_pos, g_pos, lens, roll_deg = eval_spline(waypoints, t)

        # Look-at 회전 행렬 + 드론 뱅크 롤(Roll around local -Z forward axis) 합성
        forward = (g_pos - c_pos).normalized()
        world_up = Vector((0.0, 0.0, 1.0))
        right = forward.cross(world_up).normalized()
        up = right.cross(forward).normalized()

        # Blender 카메라는 로컬 -Z 가 전방, +Y 가 상방, +X 가 우측
        rot_mat = Matrix((
            (right.x, up.x, -forward.x),
            (right.y, up.y, -forward.y),
            (right.z, up.z, -forward.z),
        ))
        roll_mat = Matrix.Rotation(math.radians(roll_deg), 3, "Z")
        final_eul = (rot_mat @ roll_mat).to_euler()

        cam.location = c_pos
        cam.rotation_euler = final_eul
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)
        cd.lens = lens
        cd.keyframe_insert(data_path="lens", frame=f)

    return cam


def verify_zero_clipping_and_motion(sc, cam, all_cars):
    """★ 전 프레임(1..910) 카메라-차체 표면 최소 거리(>=0.28m), 내부 관통(Ray-parity), 드론 비행 속도를 전수 검증! ★"""
    deps = bpy.context.evaluated_depsgraph_get()
    min_clear = 999.0
    min_clear_f = -1
    min_clear_car = ""
    speeds = []
    prev_pos = None

    for f in range(1, TOTAL_FRAMES + 1):
        sc.frame_set(f)
        deps.update()
        c_pos = cam.matrix_world.translation.copy()
        if prev_pos is not None:
            speeds.append((c_pos - prev_pos).length * FPS)
        prev_pos = c_pos

        for car in all_cars:
            body_eval = car["body"].evaluated_get(deps)
            inv_m = body_eval.matrix_world.inverted()
            c_local = inv_m @ c_pos

            # 로컬 바운딩 박스(길이 -1.95..1.95, 폭 -0.92..0.92, 높이 -0.05..1.05) 내부 진입 즉시 검출
            if (-1.92 <= c_local.x <= 1.92) and (-0.88 <= c_local.y <= 0.88) and (-0.05 <= c_local.z <= 1.00):
                bvh = BVHTree.FromObject(body_eval, deps)
                # +Z 방향 다중 레이캐스트 홀짝(Parity) 판정으로 실제 메쉬 내부 여부 100% 정확 판별
                hits = 0
                orig = c_local.copy()
                for _ in range(8):
                    h_loc, _, _, _ = bvh.ray_cast(orig, Vector((0, 0, 1)), 10.0)
                    if h_loc is None:
                        break
                    hits += 1
                    orig = h_loc + Vector((0, 0, 0.005))
                if hits % 2 == 1:
                    raise RuntimeError(f"FATAL CLIPPING: Camera INSIDE {car['body'].name} at frame {f} ({f/FPS:.2f}s)! local={tuple(round(v,3) for v in c_local)}")

            # 최근접 표면 물리 여유 거리 측정
            if abs(c_local.x) < 4.5 and abs(c_local.y) < 3.5 and abs(c_local.z) < 3.5:
                bvh = BVHTree.FromObject(body_eval, deps)
                loc, _, _, _ = bvh.find_nearest(c_local)
                if loc is not None:
                    w_loc = body_eval.matrix_world @ loc
                    dist = (c_pos - w_loc).length
                    if dist < min_clear:
                        min_clear = dist
                        min_clear_f = f
                        min_clear_car = car["body"].name

            # ★ 사이드미러 1.0cm & 충돌 스파크 핵심 구간(f=362..565, 6.03s..9.42s) 카메라 -> 미러 중심(0,0,0.84) 시선(LOS) 루프 가림 0% 검증! ★
            if 362 <= f <= 565 and car["body"].name in ("MyCar_Blue_Body", "EnemyCar_White_Body"):
                bvh = BVHTree.FromObject(body_eval, deps)
                tgt_w = Vector((0.0, 0.0, 0.845))
                tgt_l = inv_m @ tgt_w
                ray_vec = tgt_l - c_local
                ray_len = ray_vec.length
                h_loc, _, _, _ = bvh.ray_cast(c_local, ray_vec.normalized(), ray_len - 0.03)
                if h_loc is not None:
                    raise RuntimeError(f"LOS OCCLUDED: {car['body'].name} blocks mirror view at frame {f} ({f/FPS:.2f}s)!")

    min_spd = min(speeds)
    avg_spd = sum(speeds) / len(speeds)
    max_spd = max(speeds)
    print(f"[DRONE QA] 910/910 frames verified! Min car clearance = {min_clear:.3f}m ({min_clear_car} at f={min_clear_f}, {min_clear_f/FPS:.2f}s)")
    print(f"[DRONE QA] Drone speed: min={min_spd:.2f} m/s | avg={avg_spd:.2f} m/s | peak={max_spd:.2f} m/s")
    assert min_clear >= 0.45, f"Camera came too close ({min_clear:.3f}m) to {min_clear_car} at frame {min_clear_f}!"
    assert min_spd >= 0.80, f"Drone stalled ({min_spd:.2f} m/s) — must keep moving continuously!"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["audit30", "draft_full"], default="audit30")
    ap.add_argument("--res-pct", type=int, default=50)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    sc = K.clear_scene()
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = args.res_pct
    sc.render.fps = FPS
    sc.eevee.taa_render_samples = 10
    sc.eevee.use_shadows = True
    try:
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    bg_node = setup_cinematic_world(sc)
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES

    M = build_materials()
    env = build_canyon_and_log_bridge(M)
    car_a = build_sculpted_car("MyCar_Blue", M, M["car_blue"], facing_x=1, is_hero=True)
    car_b = build_sculpted_car("EnemyCar_White", M, M["car_white"], facing_x=-1, is_hero=True)

    q_mats = [M["car_red"], M["car_yellow"], M["car_silver"], M["car_dark"], M["car_silver"], M["car_red"]]
    queue_cars = []
    for slot in range(3):
        ql = build_sculpted_car(f"QueueL_{slot}", M, q_mats[slot * 2], facing_x=1, is_hero=False)
        qr = build_sculpted_car(f"QueueR_{slot}", M, q_mats[slot * 2 + 1], facing_x=-1, is_hero=False)
        queue_cars.append((ql, -1.0, slot))
        queue_cars.append((qr, +1.0, slot))

    animate_world_and_cars(sc, bg_node, M, env, car_a, car_b, queue_cars)
    cam = build_continuous_drone_camera(sc)
    verify_zero_clipping_and_motion(sc, cam, [car_a, car_b] + [q[0] for q in queue_cars])

    out_p = Path(args.out).resolve()
    blend_p = out_p.parent / "log_bridge_drone15.blend"
    blend_p.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_p))
    print("Saved .blend:", blend_p)

    out_p.mkdir(parents=True, exist_ok=True)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    if args.mode == "audit30":
        # 0.5초 간격(30프레임 간격) 30컷 전수 정밀 검수 스틸 추출!
        frames_30 = [min(TOTAL_FRAMES, 1 + i * 31) for i in range(30)]
        for idx, f in enumerate(frames_30, 1):
            sc.frame_set(f)
            fp = out_p / f"au_{idx:02d}_f{f:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"Audit {idx}/30 rendered: f={f} ({f/FPS:.2f}s)", flush=True)
    else:
        sc.render.filepath = str(out_p / "frame_")
        sc.render.use_overwrite = True
        sc.render.use_placeholder = False
        bpy.ops.render.render(animation=True)
        print("15S DRONE DRAFT RENDER COMPLETE!", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        import traceback
        traceback.print_exc()
        sys.exit(1)
