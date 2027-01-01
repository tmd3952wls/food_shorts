"""여친 '나 오늘 뭐 달라진 거 없어?' 3D 레이저 스캐너 안경 편 — 8대 배경 연속 전환(16컷 무빙 카메라) Blender 5.3 Cycles OptiX 시뮬레이터.

8개 완전 독립 3D 월드(X = 0, 500, 1000, 1500, 2000, 2500, 3000, 3500):
  - World 1 (X=0):    햇살 드는 원목 디저트 카페 테이블 & 3초 시한폭탄 경고 레티클 (Cut 1~2)
  - World 2 (X=500):  블루프린트 연구실 — 뿔테 안경 3D 분해도(Exploded View: 금박 PCB + 광학 렌즈 + 회전 군용 LiDAR 코어) (Cut 3~4)
  - World 3 (X=1000): 적외선 레이저 수만 줄기 0.1mm 전신/헤어 실루엣 격자 스캔 챔버 (Cut 5~6)
  - World 4 (X=1500): 집 지하 액체냉각 슈퍼컴퓨터 서버실 — 어제(시안) vs 오늘(골드) 3D 홀로그램 머리카락 10만 가닥 레이저 대조 (Cut 7~8)
  - World 5 (X=2000): 500배 전자현미경 나노 월드 — 앞머리 모발 끝 -2.0mm 레이저 캘리퍼 검출 & 골전도 이어폰 트랜스듀서 (Cut 9~10)
  - World 6 (X=2500): 황금 보케 카페 성공 & 황금 노벨 평화상 메달 후광 (Cut 11)
  - World 7 (X=3000): 안경 리튬 배터리 1200도 적열 과열 스파크 -> 외장 스피커 오작동 -> 카페 전체 붉은 음파 충격파 & 1.8kg 철제 분동 대참사 (Cut 12~14)
  - World 8 (X=3500->0): 박살 나 불꽃 튀는 안경 잔해 -> 햇살 카페 테이블 심리스 무한 루프 복귀 (Cut 15~16)
"""
import argparse
import json
import math
import random
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector, Matrix

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
EP = ROOT_FACTORY / "gf_scanner"
ASSETS = EP / "assets_hq"
MODELS = ASSETS / "models"
PBR_SHARED = ROOT_FACTORY / "narrow_alley" / "assets_pbr"
HQ_SHARED = ROOT_FACTORY / "log_bridge" / "assets_hq"


# ---------------------------------------------------------------------------
# 1. Cycles RTX 4060 OptiX & GPU Compositor
# ---------------------------------------------------------------------------
def setup_cycles_optix(sc, fps=30, samples=10, res_pct=50):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    used = []
    for d in prefs.devices:
        use_it = (d.type == "OPTIX" and ("4060" in d.name or "RTX" in d.name or "GeForce" in d.name))
        d.use = use_it
        if use_it:
            used.append(f"{d.name} ({d.type})")
    if not used:
        for d in prefs.devices:
            if d.type in ("OPTIX", "CUDA"):
                d.use = True
                used.append(f"{d.name} ({d.type})")
    print("[CYCLES OPTIX] Active GPU:", used, flush=True)

    cyc = sc.cycles
    cyc.device = "GPU"
    cyc.samples = samples
    cyc.use_adaptive_sampling = True
    cyc.adaptive_threshold = 0.05
    if hasattr(cyc, "adaptive_min_samples"):
        cyc.adaptive_min_samples = max(4, samples // 2)
    cyc.use_denoising = True
    try:
        cyc.denoiser = "OPTIX"
        cyc.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass

    cyc.max_bounces = 3
    cyc.diffuse_bounces = 1
    cyc.glossy_bounces = 2
    cyc.transmission_bounces = 2
    cyc.transparent_max_bounces = 2
    cyc.volume_bounces = 0
    cyc.sample_clamp_direct = 12.0
    cyc.sample_clamp_indirect = 5.5
    sc.render.use_motion_blur = False
    try:
        cyc.use_fast_gi = False
        sc.render.use_persistent_data = True
        if hasattr(sc.render, "compositor_device"):
            sc.render.compositor_device = "GPU"
    except Exception:
        pass

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = res_pct
    sc.render.fps = fps

    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = 0.18

    sc.use_nodes = True
    nt = getattr(sc, "node_tree", None)
    if nt is not None:
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.glare_type = "FOG_GLOW"
        if hasattr(glare, "quality"):
            glare.quality = "MEDIUM"
        if hasattr(glare, "threshold"):
            glare.threshold = 1.15
        if hasattr(glare, "size"):
            glare.size = 7
        elif "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.15
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_world_hdri(sc):
    world = bpy.data.worlds.new("CafeAndTech_World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    env_cafe = nt.nodes.new("ShaderNodeTexEnvironment")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")

    hdri_p = ASSETS / "cafe_indoor_2k.hdr"
    if not hdri_p.is_file():
        hdri_p = HQ_SHARED / "spruit_sunrise_2k.hdr"
    env_cafe.image = bpy.data.images.load(str(hdri_p), check_existing=True)
    mix.inputs["Fac"].default_value = 0.0
    mix.inputs["Color2"].default_value = (0.012, 0.022, 0.045, 1.0)  # 하이테크 다크 사이버 배경색
    bg.inputs["Strength"].default_value = 1.15

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env_cafe.inputs["Vector"])
    nt.links.new(env_cafe.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg, mix, mp


# ---------------------------------------------------------------------------
# 2. PBR / 광학 / 홀로그램 / 금속 머티리얼 팩토리
# ---------------------------------------------------------------------------
def make_pbr_mat(name, folder: Path, scale=(0.4, 0.4, 0.4), rough_mult=1.0, bump_str=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale

    diff = nt.nodes.new("ShaderNodeTexImage")
    diff.image = bpy.data.images.load(str(folder / "Diffuse.jpg"), check_existing=True)
    rough = nt.nodes.new("ShaderNodeTexImage")
    rough.image = bpy.data.images.load(str(folder / "Rough.jpg"), check_existing=True)
    rough.image.colorspace_settings.name = "Non-Color"
    nor = nt.nodes.new("ShaderNodeTexImage")
    nor.image = bpy.data.images.load(str(folder / "nor_gl.jpg"), check_existing=True)
    nor.image.colorspace_settings.name = "Non-Color"

    for tex in (diff, rough, nor):
        tex.projection = "BOX"
        tex.projection_blend = 0.2
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])

    rm = nt.nodes.new("ShaderNodeMath")
    rm.operation = "MULTIPLY"
    rm.inputs[1].default_value = rough_mult
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = bump_str

    nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], rm.inputs[0])
    nt.links.new(rm.outputs["Value"], bsdf.inputs["Roughness"])
    nt.links.new(nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_solid_mat(name, rgb, metallic=0.1, roughness=0.35, coat=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.02
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.50
    return m


def make_emit_mat(name, rgb, strength=30.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def make_hologram_mat(name, rgb, emit_str=8.5):
    """프레넬 림 발광 실사 SF 3D 홀로그램 셰이더."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = emit_str
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    nt.links.new(lw.outputs["Facing"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# 3. 도형 & Poly Haven glTF 임포트 + 하이디테일 뿔테안경/헤어실루엣 생성기
# ---------------------------------------------------------------------------
def add_box(name, loc, size, mat, col=None, rot=(0, 0, 0), bevel=0.0):
    if col is None:
        col = bpy.context.scene.collection
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel
        bv.segments = 3
    o.data.materials.append(mat)
    if col != bpy.context.scene.collection:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return o


def add_cyl(name, loc, radius, depth, mat, col=None, rot=(0, 0, 0), verts=28):
    if col is None:
        col = bpy.context.scene.collection
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    if col != bpy.context.scene.collection:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return o


def add_torus(name, loc, maj_r, min_r, mat, col=None, rot=(0, 0, 0)):
    if col is None:
        col = bpy.context.scene.collection
    bpy.ops.mesh.primitive_torus_add(major_radius=maj_r, minor_radius=min_r, major_segments=36, minor_segments=16, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    if col != bpy.context.scene.collection:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return o


def import_ph_joined(slug: str, sc, template_col):
    gltf_p = MODELS / slug / f"{slug}.gltf"
    if not gltf_p.is_file():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_p))
    imp = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imp if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(mw)
        o.data.update()
        o.matrix_world = Matrix.Identity(4)
    for o in imp:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    if not meshes:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = f"PH_{slug}"
    for c in list(joined.users_collection):
        c.objects.unlink(joined)
    template_col.objects.link(joined)
    return joined.data


def spawn_inst(name, mesh_data, col, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, mesh_data)
    o.rotation_mode = "XYZ"
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    col.objects.link(o)
    return o


def kf_loc(obj, f, loc):
    obj.location = loc
    obj.keyframe_insert("location", frame=f)


def kf_rot(obj, f, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert("rotation_euler", frame=f)


def kf_scale(obj, f, sc_val):
    obj.scale = sc_val
    obj.keyframe_insert("scale", frame=f)


def build_iced_coffee_cup(name, loc, M, col):
    """카페 테이블용 실사 아이스 아메리카노/라떼 유리잔 + 빨대 + 얼음 조각."""
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc
    glass = add_cyl(f"{name}_glass", (0, 0, 0.085), 0.044, 0.17, M["clear_glass"], col)
    coffee = add_cyl(f"{name}_liquid", (0, 0, 0.072), 0.040, 0.135, M["coffee_dark"], col)
    straw = add_cyl(f"{name}_straw", (0.012, 0.0, 0.125), 0.004, 0.22, M["matte_black"], col, rot=(0, math.radians(10), 0))
    for p in (glass, coffee, straw):
        p.parent = root
    for ii in range(4):
        ice = add_box(f"{name}_ice_{ii}", (math.cos(ii*1.5)*0.015, math.sin(ii*1.5)*0.015, 0.115 + ii*0.006), (0.020, 0.020, 0.018), M["clear_glass"], col, rot=(ii*0.4, ii*0.3, ii*0.7), bevel=0.003)
        ice.parent = root
    return root


def build_hologram_inst(name, loc, mat_override, T_mesh, col, scale=1.0):
    """3D 캐릭터 메쉬(Michelle) 복제 및 홀로그램 머티리얼 오버라이드 인스턴서."""
    if T_mesh is None:
        return add_cyl(name, loc, 0.22, 1.4, mat_override, col)
    m_data = T_mesh.copy() if mat_override is not None else T_mesh
    if mat_override is not None:
        m_data.materials.clear()
        m_data.materials.append(mat_override)
    o = bpy.data.objects.new(name, m_data)
    o.rotation_mode = "XYZ"
    o.location = loc
    o.scale = (scale, scale, scale)
    col.objects.link(o)
    return o


def import_michelle_templates(sc, template_col):
    """Michelle.glb(실사 3D 젊은 여성 캐릭터, Ch03 메쉬)를 임포트해
    1) 자연스러운 카페 착석 포즈(gf_seated, 발바닥 Z=0 기준)
    2) 자연스러운 스탠딩 포즈(gf_standing, 발바닥 Z=0 기준)
    두 가지 정적 메쉬 템플릿으로 베이크한다 (배경 테스트용 Icosphere 완벽 제거)."""
    glb_p = ASSETS / "Michelle.glb"
    if not glb_p.is_file():
        return None, None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_p))
    imp = [o for o in bpy.data.objects if o not in before]

    # 불필요한 테스트 Icosphere 즉시 제거
    for o in list(imp):
        if o.type == "MESH" and "icosphere" in o.name.lower():
            imp.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)

    arm = next((o for o in imp if o.type == "ARMATURE"), None)
    ch = next((o for o in imp if o.type == "MESH" and "ch03" in o.name.lower()), None)
    if ch is None:
        ch = next((o for o in imp if o.type == "MESH"), None)
    if ch is None:
        return None, None

    def _reset_pose():
        if arm is None:
            return
        arm.animation_data_clear()
        for pb in arm.pose.bones:
            pb.rotation_mode = "XYZ"
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)

    def _bake_current_pose(tname):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        eo = ch.evaluated_get(dg)
        baked = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=dg)
        baked.transform(eo.matrix_world.copy())
        min_z = min((v.co.z for v in baked.vertices), default=0.0)
        baked.transform(Matrix.Translation((0.0, 0.0, -min_z)))
        for p in baked.polygons:
            p.use_smooth = True
        baked.update()
        tobj = bpy.data.objects.new(tname, baked)
        template_col.objects.link(tobj)
        return baked

    # 1) 스탠딩 포즈 (World 3 적외선 스캔 & World 4 슈퍼컴퓨터 듀얼 홀로그램)
    _reset_pose()
    if arm is not None:
        pb = arm.pose.bones
        if "mixamorig:LeftArm" in pb:
            pb["mixamorig:LeftArm"].rotation_euler = (math.radians(66), 0.0, math.radians(5))
        if "mixamorig:RightArm" in pb:
            pb["mixamorig:RightArm"].rotation_euler = (math.radians(66), 0.0, math.radians(-5))
        if "mixamorig:LeftForeArm" in pb:
            pb["mixamorig:LeftForeArm"].rotation_euler = (0.0, 0.0, math.radians(10))
        if "mixamorig:RightForeArm" in pb:
            pb["mixamorig:RightForeArm"].rotation_euler = (0.0, 0.0, math.radians(-10))
    stand_mesh = _bake_current_pose("Template_GF_Standing")

    # 2) 카페 의자 착석 포즈 (World 1 데이트 테이블 & World 7 스피커 대참사)
    _reset_pose()
    if arm is not None:
        pb = arm.pose.bones
        if "mixamorig:LeftUpLeg" in pb:
            pb["mixamorig:LeftUpLeg"].rotation_euler = (math.radians(88), 0.0, math.radians(4))
        if "mixamorig:RightUpLeg" in pb:
            pb["mixamorig:RightUpLeg"].rotation_euler = (math.radians(88), 0.0, math.radians(-4))
        if "mixamorig:LeftLeg" in pb:
            pb["mixamorig:LeftLeg"].rotation_euler = (math.radians(-86), 0.0, 0.0)
        if "mixamorig:RightLeg" in pb:
            pb["mixamorig:RightLeg"].rotation_euler = (math.radians(-86), 0.0, 0.0)
        if "mixamorig:Spine" in pb:
            pb["mixamorig:Spine"].rotation_euler = (math.radians(3), 0.0, 0.0)
        if "mixamorig:Head" in pb:
            pb["mixamorig:Head"].rotation_euler = (math.radians(-2), 0.0, math.radians(3))
        if "mixamorig:LeftArm" in pb:
            pb["mixamorig:LeftArm"].rotation_euler = (math.radians(70), 0.0, math.radians(15))
        if "mixamorig:RightArm" in pb:
            pb["mixamorig:RightArm"].rotation_euler = (math.radians(70), 0.0, math.radians(-15))
        if "mixamorig:LeftForeArm" in pb:
            pb["mixamorig:LeftForeArm"].rotation_euler = (0.0, 0.0, math.radians(45))
        if "mixamorig:RightForeArm" in pb:
            pb["mixamorig:RightForeArm"].rotation_euler = (0.0, 0.0, math.radians(-45))
    seat_mesh = _bake_current_pose("Template_GF_Seated")

    for o in list(imp):
        bpy.data.objects.remove(o, do_unlink=True)
    return seat_mesh, stand_mesh


def build_spy_glasses_rig(name, loc, scale, M, T_cam, col):
    """분해도(Exploded View) 애니메이션이 가능한 초고디테일 뿔테 안경 + 금박 PCB + 사파이어 렌즈 + 군용 회전 LiDAR 스캐너 모듈!"""
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc
    root.scale = (scale, scale, scale)

    # 1) 전면 블랙 아세테이트 뿔테 프레임 (좌/우 림 + 브릿지)
    frame_grp = bpy.data.objects.new(f"{name}_FrameGrp", None)
    col.objects.link(frame_grp)
    frame_grp.parent = root
    for sgn in (-1.0, 1.0):
        rim = add_torus(f"{name}_Rim_{sgn}", (sgn * 0.36, 0.0, 0.0), 0.24, 0.036, M["matte_black"], col, rot=(math.radians(90), 0, 0))
        rim.scale = (1.15, 1.0, 0.88)
        rim.parent = frame_grp
    brg = add_box(f"{name}_Bridge", (0.0, 0.0, 0.05), (0.20, 0.05, 0.055), M["matte_black"], col, bevel=0.015)
    brg.parent = frame_grp

    # 2) 사파이어 광학 코팅 렌즈 2매 (EdgeSplit 적용으로 평면 삼각 별무늬 아티팩트 0%!)
    lens_grp = bpy.data.objects.new(f"{name}_LensGrp", None)
    col.objects.link(lens_grp)
    lens_grp.parent = root
    for sgn in (-1.0, 1.0):
        ln = add_cyl(f"{name}_Lens_{sgn}", (sgn * 0.36, -0.01, 0.0), 0.225, 0.018, M["sapphire_glass"], col, rot=(math.radians(90), 0, 0), verts=48)
        es = ln.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.split_angle = math.radians(35)
        ln.scale = (1.14, 1.0, 0.87)
        ln.parent = lens_grp

    # 3) 좌/우 안경다리 외장 하우징 + 내부 금박 PCB 기판 + 초소형 리튬 배터리 + 외장 마이크로 스피커 그릴!
    arm_l = add_box(f"{name}_TempleOuterL", (-0.66, 0.55, 0.03), (0.055, 1.12, 0.095), M["matte_black"], col, bevel=0.015)
    arm_r = add_box(f"{name}_TempleOuterR", ( 0.66, 0.55, 0.03), (0.055, 1.12, 0.095), M["matte_black"], col, bevel=0.015)
    arm_l.parent = root
    arm_r.parent = root

    pcb_l = add_box(f"{name}_GoldPCB_L", (-0.62, 0.52, 0.03), (0.022, 0.92, 0.072), M["pcb_green"], col, bevel=0.004)
    pcb_r = add_box(f"{name}_GoldPCB_R", ( 0.62, 0.52, 0.03), (0.022, 0.92, 0.072), M["pcb_green"], col, bevel=0.004)
    pcb_l.parent = root
    pcb_r.parent = root
    for ci in range(6):
        ch1 = add_box(f"{name}_ChipL_{ci}", (-0.60, 0.18 + ci * 0.13, 0.03), (0.028, 0.07, 0.045), M["gold_metal"] if ci % 2 == 0 else M["dark_steel"], col)
        ch1.parent = pcb_l
        ch2 = add_box(f"{name}_ChipR_{ci}", ( 0.60, 0.18 + ci * 0.13, 0.03), (0.028, 0.07, 0.045), M["gold_metal"] if ci % 2 == 1 else M["dark_steel"], col)
        ch2.parent = pcb_r

    # 리튬 배터리 셀 (World 7에서 적열 과열!) & 외장 스피커 메쉬
    batt = add_box(f"{name}_BatteryCell", (0.63, 0.62, 0.03), (0.048, 0.36, 0.078), M["chrome"], col, bevel=0.008)
    batt.parent = root
    spkr = add_cyl(f"{name}_ExtSpeaker", (0.69, 0.32, 0.03), 0.038, 0.025, M["gold_metal"], col, rot=(0, math.radians(90), 0))
    spkr.parent = root

    # 4) 브릿지 중앙 초정밀 군용 3차원 LiDAR 레이저 스캐너 코어 (+ Poly Haven Camera_01 광학 경통 결합!)
    lidar_grp = bpy.data.objects.new(f"{name}_LiDARCore", None)
    col.objects.link(lidar_grp)
    lidar_grp.parent = root
    lc1 = add_cyl(f"{name}_LiDARBarrel", (0.0, 0.06, 0.05), 0.105, 0.22, M["chrome"], col, rot=(math.radians(90), 0, 0))
    lc2 = add_cyl(f"{name}_LiDAREmitter", (0.0, -0.06, 0.05), 0.078, 0.04, M["emit_emerald"], col, rot=(math.radians(90), 0, 0))
    lc3 = add_torus(f"{name}_LiDARRing", (0.0, -0.05, 0.05), 0.095, 0.014, M["gold_metal"], col, rot=(math.radians(90), 0, 0))
    for lp in (lc1, lc2, lc3):
        lp.parent = lidar_grp
    if T_cam is not None:
        cam_inst = spawn_inst(f"{name}_OpticLens", T_cam, col, (0.0, 0.14, -0.02), scale=(1.4, 1.4, 1.4))
        cam_inst.parent = lidar_grp

    return {
        "root": root,
        "frame": frame_grp,
        "lens": lens_grp,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "pcb_l": pcb_l,
        "pcb_r": pcb_r,
        "lidar": lidar_grp,
        "battery": batt,
        "speaker": spkr,
    }


# ---------------------------------------------------------------------------
# 4. 8대 독립 3D 월드 구축 & 타임스탬프 물리/기계 애니메이션
# ---------------------------------------------------------------------------
def build_all_8_worlds(sc, M, T, timing, fps):
    col = sc.collection
    rng = random.Random(202709)

    def fw(ln, sub):
        for t0, t1, w in timing[ln - 1]["words"]:
            if sub in w:
                return t0, t1
        return timing[ln - 1]["start"], timing[ln - 1]["end"]

    # =======================================================================
    # WORLD 1 (X = 0): 햇살 드는 원목 디저트 카페 데이트 테이블 & 3초 시한폭탄 위기 (Lines 1~2)
    # =======================================================================
    W1 = 0.0
    add_box("W1_CafeFloor", (W1, 0.0, -0.04), (10.0, 10.0, 0.08), M["concrete_pbr"], col)
    add_box("W1_BrickBackWall", (W1, 2.8, 1.8), (10.0, 0.25, 3.8), M["brick_pbr"], col)
    # 따뜻한 카페 보케 펜던트 조명 5기
    for pi in range(-2, 3):
        add_box(f"W1_Bulb_{pi}", (W1 + pi * 0.95, 1.85, 2.05), (0.09, 0.09, 0.12), M["emit_warm"], col, bevel=0.03)
    w1_key = bpy.data.lights.new("W1_WarmSunSpot", type="SPOT")
    w1_key.energy = 850.0
    w1_key.color = (1.0, 0.88, 0.72)
    w1_key.spot_size = math.radians(72)
    w1_key_o = bpy.data.objects.new("W1_WarmSunSpotObj", w1_key)
    col.objects.link(w1_key_o)
    w1_key_o.location = (W1 - 1.6, -1.5, 2.3)
    w1_key_o.rotation_euler = (math.radians(48), 0, math.radians(-32))

    if T["table"]:
        spawn_inst("W1_Table", T["table"], col, (W1, 0.0, 0.0), scale=(1.15, 1.15, 1.05))
        table_z = 0.75
    else:
        add_cyl("W1_TableFallback", (W1, 0.0, 0.73), 0.55, 0.04, M["wood_warm"], col)
        table_z = 0.75
    if T["chair"]:
        # dining_chair_02 기본 방향: 등받이 +Y, 좌석 정면 -Y
        spawn_inst("W1_ChairGF", T["chair"], col, (W1, 0.94, 0.0), rot=(0, 0, 0))
        spawn_inst("W1_ChairBF", T["chair"], col, (W1, -0.84, 0.0), rot=(0, 0, math.pi))
    if T["cake"]:
        spawn_inst("W1_Cake", T["cake"], col, (W1 - 0.16, 0.04, table_z), scale=(1.15, 1.15, 1.15))
    if T["croissant"]:
        spawn_inst("W1_Croissant", T["croissant"], col, (W1 + 0.18, -0.06, table_z), scale=(1.25, 1.25, 1.25))

    build_iced_coffee_cup("W1_CoffeeGF", (W1 + 0.14, 0.20, table_z), M, col)
    build_iced_coffee_cup("W1_CoffeeBF", (W1 - 0.14, -0.22, table_z), M, col)
    # 맞은편 3D 젊은 여성 캐릭터(Michelle 착석 포즈: 허벅지가 테이블 상판 Z=0.75 아래에 깔끔히 들어가도록 Z=-0.13 배치)
    w1_fill = bpy.data.lights.new("W1_GFFaceFill", type="POINT")
    w1_fill.energy = 85.0
    w1_fill.color = (1.0, 0.93, 0.84)
    w1_fill.shadow_soft_size = 0.45
    w1_fill_o = bpy.data.objects.new("W1_GFFaceFillObj", w1_fill)
    col.objects.link(w1_fill_o)
    w1_fill_o.location = (W1 + 0.32, -0.45, 1.36)

    build_hologram_inst("W1_GF_Michelle", (W1, 0.90, -0.13), None, T["gf_seated"], col, scale=1.02)
    if T["spectacles"]:
        spawn_inst("W1_TableSpectacles", T["spectacles"], col, (W1 + 0.02, -0.34, table_z + 0.005), rot=(0, 0, math.radians(22)), scale=(1.25, 1.25, 1.25))
    else:
        build_spy_glasses_rig("W1_TableGlasses", (W1 + 0.02, -0.34, table_z + 0.03), 0.22, M, None, col)

    # Line 2 ("여기서 3초 안에 정답 못 맞히면") 붉은 경고 타겟 링 팝업 -> Cut 2 직후 깔끔히 숨김(Cut 16 루프 클린!)
    f_l2_0 = int(round(timing[1]["start"] * fps))
    f_l2_e = int(round(timing[1]["end"] * fps))
    warn_ring = add_torus("W1_DangerReticle", (W1, 0.72, 1.03), 0.22, 0.009, M["emit_red"], col, rot=(math.radians(90), 0, 0))
    kf_scale(warn_ring, 1, (0.001, 0.001, 0.001))
    kf_scale(warn_ring, f_l2_0 - 2, (0.001, 0.001, 0.001))
    kf_scale(warn_ring, f_l2_0 + 4, (1.0, 1.0, 1.0))
    kf_scale(warn_ring, f_l2_e, (1.0, 1.0, 1.0))
    kf_scale(warn_ring, f_l2_e + 2, (0.001, 0.001, 0.001))
    kf_rot(warn_ring, f_l2_0, (math.radians(90), 0, 0))
    kf_rot(warn_ring, f_l2_e, (math.radians(90), math.radians(180), 0))

    # =======================================================================
    # WORLD 2 (X = 500): 블루프린트 연구실 — 뿔테 안경 3D 분해도(Exploded View) & 군용 LiDAR 코어 (Line 3)
    # =======================================================================
    W2 = 500.0
    add_box("W2_LabFloor", (W2, 0.0, -0.85), (16.0, 16.0, 0.1), M["dark_steel"], col)
    for gi in range(-6, 7):
        add_box(f"W2_GridX_{gi}", (W2 + gi * 0.8, 0.0, -0.79), (0.012, 10.0, 0.005), M["emit_cyan"], col)
        add_box(f"W2_GridY_{gi}", (W2, gi * 0.8, -0.79), (10.0, 0.012, 0.005), M["emit_cyan"], col)

    w2_spot = bpy.data.lights.new("W2_KeySpot", type="SPOT")
    w2_spot.energy = 1600.0
    w2_spot.color = (0.88, 0.95, 1.0)
    w2_spot.spot_size = math.radians(75)
    w2_so = bpy.data.objects.new("W2_KeySpotObj", w2_spot)
    col.objects.link(w2_so)
    w2_so.location = (W2 - 2.0, -2.6, 2.8)
    w2_so.rotation_euler = (math.radians(46), 0, math.radians(-35))

    g_rig = build_spy_glasses_rig("W2_ExplodedGlasses", (W2, 0.0, 0.35), 1.85, M, T["camera"], col)
    f_w2_0 = int(round(timing[2]["start"] * fps))
    f_w2_m = int(f_w2_0 + (int(round(timing[2]["end"] * fps)) - f_w2_0) * 0.45)
    f_w2_e = int(round(timing[2]["end"] * fps))

    # 부드러운 3D 분해도(Exploded View) 확장 애니메이션!
    kf_loc(g_rig["lens"], f_w2_0, (0, 0, 0))
    kf_loc(g_rig["lens"], f_w2_m, (0, -0.42, 0))
    kf_loc(g_rig["frame"], f_w2_0, (0, 0, 0))
    kf_loc(g_rig["frame"], f_w2_m, (0, -0.16, 0))
    kf_loc(g_rig["arm_l"], f_w2_0, (-0.66, 0.55, 0.03))
    kf_loc(g_rig["arm_l"], f_w2_m, (-0.98, 0.55, 0.14))
    kf_loc(g_rig["arm_r"], f_w2_0, ( 0.66, 0.55, 0.03))
    kf_loc(g_rig["arm_r"], f_w2_m, ( 0.98, 0.55, 0.14))
    kf_loc(g_rig["lidar"], f_w2_0, (0, 0, 0))
    kf_loc(g_rig["lidar"], f_w2_m, (0, 0.28, 0.22))
    kf_rot(g_rig["lidar"], f_w2_0, (0, 0, 0))
    kf_rot(g_rig["lidar"], f_w2_e, (0, math.radians(360), 0))

    # =======================================================================
    # WORLD 3 (X = 1000): 적외선 수만 줄기 0.1mm 전신/헤어 격자 스캔 챔버 (Line 4)
    # =======================================================================
    W3 = 1000.0
    add_box("W3_ChamberFloor", (W3, 0.0, -0.05), (14.0, 14.0, 0.1), M["matte_black"], col)
    scan_bust = build_hologram_inst("W3_TargetGF", (W3, 0.65, 0.02), M["holo_cyan"], T["gf_standing"], col, scale=0.98)
    scan_glasses = build_spy_glasses_rig("W3_EmitterGlasses", (W3, -1.65, 1.08), 0.75, M, None, col)
    scan_glasses["root"].rotation_euler = (0, 0, math.pi)

    f_w3_0 = int(round(timing[3]["start"] * fps))
    f_w3_e = int(round(timing[3]["end"] * fps))

    # 안경에서 뻗어 나오는 적외선 레이저 빔 32줄기 + 머리부터 발끝까지 훑고 내려가는 수평 레이저 스캔 플레인!
    for bi in range(32):
        tx = W3 + rng.uniform(-0.36, 0.36)
        tz = rng.uniform(0.22, 1.58)
        p1 = Vector((W3, -1.55, 1.10))
        p2 = Vector((tx, 0.60, tz))
        dv = p2 - p1
        bm = add_cyl(f"W3_IRBeam_{bi}", (p1 + p2) * 0.5, 0.0055, dv.length, M["emit_red" if bi % 3 == 0 else "emit_emerald"], col, rot=tuple(dv.to_track_quat("Z", "Y").to_euler()), verts=8)

    scan_ring = add_torus("W3_HorizontalScanPlane", (W3, 0.65, 1.58), 0.58, 0.012, M["emit_emerald"], col)
    scan_disc = add_cyl("W3_ScanSheet", (W3, 0.65, 1.58), 0.56, 0.006, M["sapphire_glass"], col)
    scan_disc.parent = scan_ring
    kf_loc(scan_ring, f_w3_0, (W3, 0.65, 1.60))
    kf_loc(scan_ring, f_w3_e, (W3, 0.65, 0.16))

    # =======================================================================
    # WORLD 4 (X = 1500): 집 지하 슈퍼컴퓨터 서버실 — 어제(시안) vs 오늘(골드) 머리카락 10만 가닥 대조 (Line 5)
    # =======================================================================
    W4 = 1500.0
    add_box("W4_ServerFloor", (W4, 0.0, -0.05), (22.0, 24.0, 0.1), M["dark_steel"], col)
    # 양쪽 액체냉각 슈퍼컴퓨터 서버랙 14기 + 수백 개 LED 상태등
    for side in (-1.0, 1.0):
        for ri in range(-3, 4):
            rx = W4 + side * 3.2
            ry = ri * 2.1
            add_box(f"W4_Rack_{side}_{ri}", (rx, ry, 1.55), (0.95, 1.45, 3.10), M["matte_black"], col, bevel=0.03)
            for li in range(8):
                em = M["emit_cyan"] if (li + ri) % 2 == 0 else M["emit_gold"]
                add_box(f"W4_RackLED_{side}_{ri}_{li}", (rx - side * 0.49, ry, 0.45 + li * 0.32), (0.02, 1.15, 0.045), em, col)

    # 중앙 듀얼 홀로그램 비교 단상: 좌측 = 어제 여친(앞머리 김, 시안), 우측 = 오늘 여친(앞머리 2mm 짧음, 골드)!
    add_cyl("W4_HoloPedestalL", (W4 - 0.85, 0.5, 0.18), 0.58, 0.36, M["dark_steel"], col)
    add_cyl("W4_HoloPedestalR", (W4 + 0.85, 0.5, 0.18), 0.58, 0.36, M["dark_steel"], col)
    add_torus("W4_HoloRingL", (W4 - 0.85, 0.5, 0.37), 0.56, 0.018, M["emit_cyan"], col)
    add_torus("W4_HoloRingR", (W4 + 0.85, 0.5, 0.37), 0.56, 0.018, M["emit_gold"], col)

    b_yest = build_hologram_inst("W4_Holo_Yesterday", (W4 - 0.85, 0.5, 0.37), M["holo_cyan"], T["gf_standing"], col, scale=0.84)
    b_today = build_hologram_inst("W4_Holo_Today", (W4 + 0.85, 0.5, 0.37), M["holo_gold"], T["gf_standing"], col, scale=0.84)

    f_w4_0 = int(round(timing[4]["start"] * fps))
    f_w4_e = int(round(timing[4]["end"] * fps))
    kf_rot(b_yest, f_w4_0, (0, 0, math.radians(-16)))
    kf_rot(b_yest, f_w4_e, (0, 0, math.radians(20)))
    kf_rot(b_today, f_w4_0, (0, 0, math.radians(-16)))
    kf_rot(b_today, f_w4_e, (0, 0, math.radians(20)))

    # 두 홀로그램 머리카락/전신 사이를 실시간 대조하는 수평 레이저 브릿지 18줄기
    for hi in range(18):
        hz = 0.82 + (hi / 18.0) * 0.90
        hy = 0.45 + rng.uniform(-0.15, 0.18)
        add_cyl(f"W4_CompareRay_{hi}", (W4, hy, hz), 0.005, 1.70, M["emit_emerald" if hi % 3 != 0 else "emit_red"], col, rot=(0, math.radians(90), 0), verts=8)

    # =======================================================================
    # WORLD 5 (X = 2000): 500배 전자현미경 나노 월드 — 앞머리 -2.0mm 레이저 캘리퍼 & 골전도 이어폰 (Line 6)
    # =======================================================================
    W5 = 2000.0
    add_box("W5_NanoStage", (W5, 0.0, -1.6), (16.0, 16.0, 0.1), M["dark_steel"], col)
    w5_sp = bpy.data.lights.new("W5_MicroSpot", type="SPOT")
    w5_sp.energy = 1400.0
    w5_sp.color = (0.85, 0.96, 1.0)
    w5_sp.spot_size = math.radians(70)
    w5_so = bpy.data.objects.new("W5_MicroSpotObj", w5_sp)
    col.objects.link(w5_so)
    w5_so.location = (W5 - 1.8, -2.5, 2.5)
    w5_so.rotation_euler = (math.radians(52), 0, math.radians(-30))

    # 500배 확대된 거대 케라틴 앞머리 모발 기둥 11가닥 + 정중앙 가닥 끝 -2.0mm 절단 단면 & 녹색 레이저 캘리퍼!
    for mi in range(-5, 6):
        mx = W5 + mi * 0.42
        my = abs(mi) * 0.18
        is_target = (mi == 0)
        hlen = 2.35 if not is_target else 1.85
        hz_top = 1.65
        add_cyl(f"W5_NanoHair_{mi}", (mx, my, hz_top - hlen * 0.5), 0.115, hlen, M["hair_espresso"], col, verts=32)
        if is_target:
            # 어제 길이(유령 와이어 실린더, -2.0mm 차이 구간!) + 정밀 황금/에메랄드 레이저 캘리퍼 링
            ghost = add_cyl("W5_Trimmed2mmGhost", (mx, my, -0.45), 0.118, 0.50, M["holo_cyan"], col, verts=32)
            cal_top = add_box("W5_CaliperTop", (mx, my, -0.20), (0.95, 0.03, 0.022), M["emit_emerald"], col)
            cal_bot = add_box("W5_CaliperBot", (mx, my, -0.70), (0.95, 0.03, 0.022), M["emit_emerald"], col)
            cal_bar = add_box("W5_CaliperVert", (mx + 0.44, my, -0.45), (0.028, 0.03, 0.52), M["emit_gold"], col)
            ring_2mm = add_torus("W5_DetectRing", (mx, my, -0.20), 0.24, 0.015, M["emit_red"], col)

    # 우측에 떠 있는 3D 골전도 이어폰 트랜스듀서 모듈 & 황금 음파 링 전송!
    ear_mod = add_torus("W5_BoneEarphone", (W5 + 1.55, -0.2, 0.25), 0.34, 0.085, M["matte_black"], col, rot=(math.radians(80), 0, math.radians(-30)))
    ear_core = add_cyl("W5_BoneTransducer", (W5 + 1.55, -0.2, 0.25), 0.22, 0.09, M["gold_metal"], col, rot=(math.radians(80), 0, math.radians(-30)))

    # =======================================================================
    # WORLD 6 (X = 2500): 황금 보케 카페 성공 & 황금 노벨 평화상 트로피 후광 (Line 7)
    # =======================================================================
    W6 = 2500.0
    add_box("W6_Floor", (W6, 0.0, -0.04), (10.0, 10.0, 0.08), M["concrete_pbr"], col)
    if T["table"]:
        spawn_inst("W6_Table", T["table"], col, (W6, 0.0, 0.0), scale=(1.15, 1.15, 1.05))
    build_iced_coffee_cup("W6_Cup1", (W6 - 0.14, -0.08, 0.75), M, col)
    build_iced_coffee_cup("W6_Cup2", (W6 + 0.14,  0.08, 0.75), M, col)
    # 테이블 중앙 찬란하게 회전하는 황금 노벨 평화상 메달 트로피 + 황금 보케 입자 45개!
    ped = add_cyl("W6_TrophyBase", (W6, 0.0, 0.80), 0.12, 0.10, M["matte_black"], col)
    med = add_cyl("W6_NobelMedal", (W6, 0.0, 1.04), 0.18, 0.035, M["gold_metal"], col, rot=(math.radians(90), 0, 0))
    halo = add_torus("W6_NobelHalo", (W6, 0.0, 1.04), 0.24, 0.012, M["emit_gold"], col, rot=(math.radians(90), 0, 0))
    f_w6_0 = int(round(timing[6]["start"] * fps))
    f_w6_e = int(round(timing[6]["end"] * fps))
    kf_rot(med, f_w6_0, (math.radians(90), 0, math.radians(-25)))
    kf_rot(med, f_w6_e, (math.radians(90), 0, math.radians(35)))
    for bi in range(45):
        add_box(f"W6_GoldBokeh_{bi}", (W6 + rng.uniform(-1.4, 1.4), rng.uniform(-0.8, 1.8), rng.uniform(0.85, 2.2)), (0.035, 0.035, 0.035), M["emit_gold"], col, bevel=0.015)

    # =======================================================================
    # WORLD 7 (X = 3000): 안경 배터리 1200도 과열 스파크 -> 외장 스피커 오작동 -> 카페 전체 충격파 & '+1.8kg' 대참사 (Lines 8~9)
    # =======================================================================
    W7 = 3000.0
    add_box("W7_CafeFloor", (W7, 0.0, -0.04), (14.0, 14.0, 0.08), M["concrete_pbr"], col)
    add_box("W7_CafeWall", (W7, 3.2, 1.9), (14.0, 0.25, 4.0), M["brick_pbr"], col)
    if T["table"]:
        spawn_inst("W7_MainTable", T["table"], col, (W7, 0.0, 0.0), scale=(1.2, 1.2, 1.05))
        for side_x in (-1.9, 1.9):
            spawn_inst(f"W7_SideTable_{side_x}", T["table"], col, (W7 + side_x, 1.1, 0.0), scale=(1.05, 1.05, 1.0))
    if T["chair"]:
        spawn_inst("W7_Chair_MainGF", T["chair"], col, (W7, 0.98, 0.0), rot=(0, 0, 0))
        for cx in (-1.9, 1.9):
            spawn_inst(f"W7_Chair_{cx}", T["chair"], col, (W7 + cx, 1.85, 0.0), rot=(0, 0, 0))
    build_hologram_inst("W7_GF_Shocked", (W7, 0.94, -0.13), None, T["gf_seated"], col, scale=1.02)

    # 과열 적열 배터리를 가진 대형 클로즈업용 안경 (테이블 위 Z=0.92 에 부양해 배터리 적열 스파크 -> 외장 스피커 충격파 폭발!)
    hot_g = build_spy_glasses_rig("W7_OverheatGlasses", (W7, -0.10, 0.96), 0.72, M, None, col)
    hot_g["battery"].data = hot_g["battery"].data.copy()
    hot_g["battery"].data.materials.clear()
    hot_g["battery"].data.materials.append(M["emit_red"])
    hot_g["speaker"].data = hot_g["speaker"].data.copy()
    hot_g["speaker"].data.materials.clear()
    hot_g["speaker"].data.materials.append(M["emit_amber"])

    f_w7_0 = int(round(timing[7]["start"] * fps))
    f_outsp = int(round(fw(8, "스피커")[0] * fps))
    f_l9_0 = int(round(timing[8]["start"] * fps))
    f_l9_e = int(round(timing[8]["end"] * fps))

    # 배터리 과열 스파크 24개
    for si in range(24):
        ang = (si / 24.0) * 6.283
        sp = add_box(f"W7_BattSpark_{si}", (W7 + 0.45, 0.34, 0.98), (0.09, 0.008, 0.008), M["emit_amber" if si % 2 == 0 else "emit_cyan"], col, rot=(0, rng.uniform(-0.9, 0.9), ang))
        kf_loc(sp, f_w7_0, (W7 + 0.45, 0.34, 0.98))
        kf_loc(sp, f_outsp, (W7 + 0.45 + math.cos(ang) * 0.55, 0.34 + math.sin(ang) * 0.55, 0.98 + rng.uniform(-0.25, 0.38)))

    # 외장 스피커에서 카페 전체로 퍼져 나가는 붉은 대형 3D 음파 충격파 링 6개 + 쓰러지는 커피잔 + 육중한 철제 분동(1.8kg 상징)!
    for ri in range(6):
        sr_ring = add_torus(f"W7_SonicWave_{ri}", (W7 + 0.48, 0.12, 0.98), 0.18, 0.016, M["emit_red" if ri % 2 == 0 else "emit_amber"], col)
        f_r0 = f_outsp - 2 + ri * 9
        kf_scale(sr_ring, 1, (0.001, 0.001, 0.001))
        kf_scale(sr_ring, f_r0, (0.2, 0.2, 0.2))
        kf_scale(sr_ring, f_r0 + 26, (14.0, 14.0, 2.5))

    cup_a = build_iced_coffee_cup("W7_SpillCup1", (W7 - 0.26, 0.14, 0.76), M, col)
    cup_b = build_iced_coffee_cup("W7_SpillCup2", (W7 + 0.28, 0.22, 0.76), M, col)
    kf_rot(cup_a, f_l9_0, (0, 0, 0))
    kf_rot(cup_a, f_l9_0 + 12, (math.radians(86), math.radians(-25), 0))
    kf_loc(cup_a, f_l9_0, (W7 - 0.26, 0.14, 0.76))
    kf_loc(cup_a, f_l9_0 + 12, (W7 - 0.34, 0.22, 0.79))
    kf_rot(cup_b, f_l9_0 + 4, (0, 0, 0))
    kf_rot(cup_b, f_l9_0 + 16, (math.radians(-84), math.radians(30), 0))

    # 카페 테이블 위에 쿵 떨어지는 검은 무쇠 계량 분동(+1.8kg 상징) & 붉은 경광등!
    wt = add_cyl("W7_HeavyWeight", (W7 - 0.05, 0.25, 0.88), 0.14, 0.22, M["dark_steel"], col)
    wt_top = add_torus("W7_WeightHandle", (W7 - 0.05, 0.25, 1.01), 0.06, 0.018, M["gold_metal"], col, rot=(math.radians(90), 0, 0))
    wt_top.parent = wt
    kf_loc(wt, 1, (W7 - 0.05, 0.25, 2.6))
    kf_loc(wt, f_l9_0 - 2, (W7 - 0.05, 0.25, 2.6))
    kf_loc(wt, f_l9_0 + 7, (W7 - 0.05, 0.25, 0.86))

    # =======================================================================
    # WORLD 8 (X = 3500): 뺨 맞고 박살 나 불꽃 튀는 안경 & 탄 슈퍼컴퓨터 기판 잔해 (Line 10)
    # =======================================================================
    W8 = 3500.0
    add_box("W8_DarkTable", (W8, 0.0, -0.03), (6.0, 6.0, 0.06), M["concrete_pbr"], col)
    w8_sp = bpy.data.lights.new("W8_DramaSpot", type="SPOT")
    w8_sp.energy = 650.0
    w8_sp.color = (1.0, 0.82, 0.72)
    w8_sp.spot_size = math.radians(58)
    w8_so = bpy.data.objects.new("W8_DramaSpotObj", w8_sp)
    col.objects.link(w8_so)
    w8_so.location = (W8 - 0.8, -1.2, 1.8)
    w8_so.rotation_euler = (math.radians(42), 0, math.radians(-28))

    brk_g = build_spy_glasses_rig("W8_ShatteredGlasses", (W8, 0.0, 0.09), 0.95, M, None, col)
    brk_g["root"].rotation_euler = (math.radians(18), math.radians(-24), math.radians(32))
    brk_g["arm_l"].rotation_euler = (math.radians(-35), math.radians(28), math.radians(-42))
    brk_g["lens"].location = (0.12, -0.25, -0.05)
    # 깨진 유리 파편 18개 & 타버린 슈퍼컴퓨터 그래픽카드 기판
    for gi in range(18):
        add_box(f"W8_GlassShard_{gi}", (W8 + rng.uniform(-0.65, 0.65), rng.uniform(-0.55, 0.55), 0.015), (rng.uniform(0.04, 0.12), rng.uniform(0.03, 0.09), 0.008), M["sapphire_glass"], col, rot=(0, 0, rng.uniform(0, 6.28)))
    add_box("W8_FriedSuperGPU", (W8 - 0.55, 0.45, 0.04), (0.65, 0.34, 0.08), M["pcb_green"], col, rot=(0, 0, math.radians(-22)), bevel=0.01)


# ---------------------------------------------------------------------------
# 5. 16개 다이나믹 무빙 카메라 컷 스케줄러
# ---------------------------------------------------------------------------
def build_16cut_camera(sc, bg_node, mix_node, mp_node, timing, fps, tot_frames):
    cd = bpy.data.cameras.new("Cam_GFScanner_16Cut")
    cd.lens = 28.0
    cd.clip_start = 0.05
    cd.clip_end = 400.0
    cd.dof.use_dof = True
    cam = bpy.data.objects.new("Cam_GFScanner_16Cut", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    dof_tgt = bpy.data.objects.new("Cam_GFFocus", None)
    sc.collection.objects.link(dof_tgt)
    cd.dof.focus_object = dof_tgt

    def lf(ln_idx, end=False):
        t = timing[ln_idx]["end" if end else "start"]
        return max(1, min(tot_frames, int(round(t * fps))))

    f1_e  = lf(0, True)
    f2_e  = lf(1, True)
    f3_m  = (lf(2, False) + lf(2, True)) // 2
    f3_e  = lf(2, True)
    f4_m  = (lf(3, False) + lf(3, True)) // 2
    f4_e  = lf(3, True)
    f5_m  = (lf(4, False) + lf(4, True)) // 2
    f5_e  = lf(4, True)
    f6_m  = (lf(5, False) + lf(5, True)) // 2
    f6_e  = lf(5, True)
    f7_e  = lf(6, True)
    f8_m  = (lf(7, False) + lf(7, True)) // 2
    f8_e  = lf(7, True)
    f9_e  = lf(8, True)
    f10_e = lf(9, True)

    W1, W2, W3, W4, W5, W6, W7, W8 = 0.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 3500.0

    # env: (bg_strength, dark_cyber_mix, hdri_rot_deg)
    ENV_CAFE  = (1.18, 0.00,  35.0)
    ENV_ALERT = (0.72, 0.35,  35.0)
    ENV_LAB   = (0.55, 0.88, 120.0)
    ENV_CYBER = (0.42, 0.95, 200.0)
    ENV_GOLD  = (1.42, 0.00,  52.0)

    cuts = [
        # World 1: 카페 테이블 & 3초 시한폭탄 경고 (Cut 1~2)
        ("C01_W1_CafeDate",      1,        f1_e,       (W1-0.58,-1.36, 1.28), (W1-0.20,-1.00, 1.14), (W1+0.0, 0.42, 0.92), (W1+0.0, 0.68, 1.00), 28.0, 34.0,  2.0, 4.0, ENV_CAFE),
        ("C02_W1_Danger3Sec",    f1_e+1,   f2_e,       (W1+0.42,-0.92, 1.12), (W1+0.10,-0.64, 1.10), (W1+0.0, 0.82, 1.02), (W1+0.0, 0.86, 1.04), 34.0, 42.0, -3.0, 3.2, ENV_ALERT),

        # World 2: 뿔테 안경 3D 분해도(Exploded View) & 군용 회전 LiDAR 코어 (Cut 3~4)
        ("C03_W2_GlassesExplode",f2_e+1,   f3_m,       (W2-2.25,-2.55, 1.35), (W2-1.55,-2.05, 1.05), (W2+0.0, 0.10, 0.38), (W2+0.0, 0.15, 0.42), 28.0, 32.0,  3.5, 4.5, ENV_LAB),
        ("C04_W2_LiDARCoreMacro",f3_m+1,   f3_e,       (W2+1.25,-1.45, 0.95), (W2+0.55,-0.92, 0.78), (W2+0.0, 0.25, 0.52), (W2+0.0, 0.28, 0.55), 38.0, 48.0, -2.5, 3.2, ENV_LAB),

        # World 3: 적외선 수만 줄기 0.1mm 전신/헤어 격자 스캔 챔버 (Cut 5~6)
        ("C05_W3_IRLaserFan",    f3_e+1,   f4_m,       (W3-2.35,-1.85, 1.52), (W3-1.65,-0.65, 1.28), (W3+0.0,-0.20, 1.02), (W3+0.0, 0.48, 0.95), 25.0, 28.0,  4.0, 4.5, ENV_CYBER),
        ("C06_W3_Bust01mmGrid",  f4_m+1,   f4_e,       (W3+1.45,-1.15, 1.48), (W3+0.95,-1.35, 0.88), (W3+0.0, 0.65, 1.18), (W3+0.0, 0.65, 0.82), 30.0, 34.0, -3.0, 3.5, ENV_CYBER),

        # World 4: 지하 슈퍼컴퓨터 서버실 — 어제 vs 오늘 3D 홀로그램 머리카락 10만 가닥 대조 (Cut 7~8)
        ("C07_W4_SupercompHall", f4_e+1,   f5_m,       (W4-0.35,-5.80, 2.25), (W4-0.15,-3.25, 1.72), (W4+0.0, 0.50, 1.22), (W4+0.0, 0.50, 1.15), 23.0, 27.0,  2.5, 5.0, ENV_CYBER),
        ("C08_W4_DualHolo100k",  f5_m+1,   f5_e,       (W4-1.35,-3.35, 1.62), (W4+1.35,-3.35, 1.62), (W4+0.0, 0.50, 1.15), (W4+0.0, 0.50, 1.15), 24.0, 26.0, -2.0, 4.5, ENV_CYBER),

        # World 5: 500배 전자현미경 나노 월드 — 앞머리 -2.0mm 레이저 캘리퍼 & 골전도 이어폰 (Cut 9~10)
        ("C09_W5_NanoHair2mm",   f5_e+1,   f6_m,       (W5-1.65,-2.65, 0.65), (W5-0.55,-1.75,-0.15), (W5+0.0, 0.00, 0.05), (W5+0.0, 0.00,-0.42), 28.0, 38.0,  3.0, 3.5, ENV_LAB),
        ("C10_W5_BoneEarphone",  f6_m+1,   f6_e,       (W5+0.35,-2.25, 0.05), (W5+1.15,-1.75, 0.28), (W5+0.95,-0.10, 0.05),(W5+1.48,-0.20, 0.25), 28.0, 34.0, -2.5, 4.0, ENV_LAB),

        # World 6: 황금 보케 카페 성공 & 노벨 평화상 후광 (Cut 11)
        ("C11_W6_NobelVictory",  f6_e+1,   f7_e,       (W6-0.85,-1.45, 1.28), (W6+0.75,-1.35, 1.22), (W6+0.0, 0.00, 0.98), (W6+0.0, 0.00, 1.02), 30.0, 34.0,  2.0, 3.5, ENV_GOLD),

        # World 7: 배터리 1200도 과열 스파크 -> 외장 스피커 오작동 -> 카페 전체 1.8kg/족발 99% 충격파 폭발! (Cut 12~14)
        ("C12_W7_BatterySpark",  f7_e+1,   f8_m,       (W7+0.95,-0.75, 1.28), (W7+0.72,-0.48, 1.15), (W7+0.42,0.32, 0.98), (W7+0.45,0.34, 0.98), 40.0, 50.0,  4.0, 2.8, ENV_ALERT),
        ("C13_W7_SpeakerBlast",  f8_m+1,   f8_e,       (W7+0.88,-0.82, 1.22), (W7+1.35,-1.45, 1.48), (W7+0.46,0.14, 0.98), (W7+0.25,0.12, 0.96), 36.0, 26.0, -4.5, 4.0, ENV_ALERT),
        ("C14_W7_CafeShock18kg", f8_e+1,   f9_e,       (W7-1.15,-1.85, 1.65), (W7+1.45,-2.35, 2.15), (W7+0.0, 0.15, 0.92), (W7+0.0, 0.25, 0.90), 24.0, 22.0,  3.5, 5.6, ENV_ALERT),

        # World 8: 뺨 맞고 박살 나 불꽃 튀는 안경 잔해 -> 햇살 카페 테이블 심리스 루프 복귀 (Cut 15~16)
        ("C15_W8_BrokenGlasses", f9_e+1,   f10_e,      (W8-0.95,-1.25, 0.85), (W8+0.65,-0.95, 0.62), (W8+0.0, 0.05, 0.08), (W8-0.1, 0.10, 0.06), 32.0, 38.0, -3.0, 3.2, ENV_LAB),
        ("C16_W1_SeamlessLoop",  f10_e+1,  tot_frames, (W1-1.35,-2.15, 1.85), (W1-0.58,-1.36, 1.28), (W1+0.0, 0.25, 0.90), (W1+0.0, 0.42, 0.92), 25.0, 28.0,  2.0, 4.0, ENV_CAFE),
    ]

    bg_str = bg_node.inputs["Strength"]
    mix_fac = mix_node.inputs["Fac"]
    mp_rot = mp_node.inputs["Rotation"]

    for cname, f0, f1, cs, ce, ls, le, l0, l1, rdeg, fst, env_p in cuts:
        c_s, c_e = Vector(cs), Vector(ce)
        l_s, l_e = Vector(ls), Vector(le)
        span = max(1, f1 - f0)
        for f in range(f0, f1 + 1):
            u = (f - f0) / span
            s = 0.28 * u + 0.72 * (u * u * (3.0 - 2.0 * u))
            c_pos = c_s.lerp(c_e, s)
            g_pos = l_s.lerp(l_e, s)
            lens = l0 + (l1 - l0) * s
            roll_now = rdeg * (1.0 - 0.5 * u)

            fwd = (g_pos - c_pos).normalized()
            w_up = Vector((0.0, 0.0, 1.0))
            right = fwd.cross(w_up).normalized()
            up = right.cross(fwd).normalized()
            rot_m = Matrix((
                (right.x, up.x, -fwd.x),
                (right.y, up.y, -fwd.y),
                (right.z, up.z, -fwd.z),
            ))
            eul = (rot_m @ Matrix.Rotation(math.radians(roll_now), 3, "Z")).to_euler()

            cam.location = c_pos
            cam.rotation_euler = eul
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)

            dof_tgt.location = g_pos
            dof_tgt.keyframe_insert("location", frame=f)

            cd.lens = lens
            cd.keyframe_insert("lens", frame=f)
            cd.dof.aperture_fstop = fst
            cd.dof.keyframe_insert("aperture_fstop", frame=f)

            if f in (f0, f1):
                b_s, m_f, h_r = env_p
                bg_str.default_value = b_s
                bg_str.keyframe_insert("default_value", frame=f)
                mix_fac.default_value = m_f
                mix_fac.keyframe_insert("default_value", frame=f)
                mp_rot.default_value = (0.0, 0.0, math.radians(h_r))
                mp_rot.keyframe_insert("default_value", frame=f)

    return cuts


# ---------------------------------------------------------------------------
# 6. 메인 빌더 & 16컷 사전 검수 / 저화질 본편 고속 렌더러
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["build_and_audit16", "render_all"], default="build_and_audit16")
    ap.add_argument("--blend", type=Path, default=EP / "renders" / "gf_scanner_8worlds.blend")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--res-pct", type=int, default=50)
    args = ap.parse_args(argv)

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    timing = json.loads((EP / "audio" / "timing.json").read_text(encoding="utf-8"))
    dur_str = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(EP / "audio" / "master_mix.wav")
    ], text=True).strip()
    tot_frames = int(round(float(dur_str) * args.fps))

    if args.mode == "render_all" and args.blend.is_file():
        bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
        sc = bpy.context.scene
        setup_cycles_optix(sc, fps=args.fps, samples=args.samples, res_pct=args.res_pct)
        cuts = []
    else:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        setup_cycles_optix(sc, fps=args.fps, samples=args.samples, res_pct=args.res_pct)
        bg_node, mix_node, mp_node = setup_world_hdri(sc)

        template_col = bpy.data.collections.new("Templates_GF8")
        sc.collection.children.link(template_col)
        template_col.hide_render = True
        template_col.hide_viewport = True
        for vl in sc.view_layers:
            lc = vl.layer_collection.children.get(template_col.name)
            if lc:
                lc.exclude = True

        M = {
            "brick_pbr":       make_pbr_mat("PBR_CafeBrick", PBR_SHARED / "brick", scale=(0.5, 0.5, 0.5), bump_str=0.7),
            "concrete_pbr":    make_pbr_mat("PBR_CafeFloor", PBR_SHARED / "concrete", scale=(0.35, 0.35, 0.35), bump_str=0.5),
            "wood_warm":       make_solid_mat("Wood_Warm", (0.28, 0.15, 0.06), metallic=0.0, roughness=0.35, coat=0.4),
            "matte_black":     make_solid_mat("HornRim_Black", (0.015, 0.016, 0.020), metallic=0.15, roughness=0.20, coat=0.8),
            "dark_steel":      make_solid_mat("Dark_Steel", (0.045, 0.050, 0.062), metallic=0.82, roughness=0.26),
            "chrome":          make_solid_mat("Optic_Chrome", (0.80, 0.83, 0.88), metallic=0.96, roughness=0.07),
            "gold_metal":      make_solid_mat("Circuit_Gold", (0.92, 0.66, 0.14), metallic=0.96, roughness=0.12),
            "pcb_green":       make_solid_mat("PCB_Emerald", (0.015, 0.22, 0.09), metallic=0.35, roughness=0.24, coat=0.6),
            "clear_glass":     make_solid_mat("Cup_ClearGlass", (0.92, 0.96, 1.0), metallic=0.0, roughness=0.03, coat=1.0, transmission=0.88),
            "sapphire_glass":  make_solid_mat("Lens_Sapphire", (0.35, 0.72, 1.0), metallic=0.1, roughness=0.03, coat=1.0, transmission=0.72),
            "coffee_dark":     make_solid_mat("Iced_Coffee", (0.045, 0.018, 0.006), metallic=0.0, roughness=0.08, coat=1.0),
            "mannequin_ivory": make_solid_mat("Sculpt_Ivory", (0.72, 0.60, 0.52), metallic=0.05, roughness=0.38),
            "hair_espresso":   make_solid_mat("Hair_Espresso", (0.028, 0.018, 0.014), metallic=0.25, roughness=0.24, coat=0.7),
            "holo_cyan":       make_hologram_mat("Holo_Cyan", (0.04, 0.78, 1.0), emit_str=7.5),
            "holo_gold":       make_hologram_mat("Holo_Gold", (1.0, 0.65, 0.08), emit_str=7.5),
            "emit_red":        make_emit_mat("Laser_Red", (1.0, 0.03, 0.03), strength=34.0),
            "emit_emerald":    make_emit_mat("Laser_Emerald", (0.04, 1.0, 0.36), strength=30.0),
            "emit_cyan":       make_emit_mat("Cyber_Cyan", (0.05, 0.82, 1.0), strength=24.0),
            "emit_gold":       make_emit_mat("Victory_Gold", (1.0, 0.72, 0.12), strength=26.0),
            "emit_amber":      make_emit_mat("Spark_Amber", (1.0, 0.45, 0.04), strength=36.0),
            "emit_warm":       make_emit_mat("Cafe_BulbWarm", (1.0, 0.76, 0.42), strength=22.0),
        }

        gf_seated, gf_standing = import_michelle_templates(sc, template_col)
        T = {
            "table":       import_ph_joined("coffee_table_round_01", sc, template_col),
            "chair":       import_ph_joined("dining_chair_02", sc, template_col),
            "cake":        import_ph_joined("carrot_cake", sc, template_col),
            "croissant":   import_ph_joined("croissant", sc, template_col),
            "camera":      import_ph_joined("Camera_01", sc, template_col),
            "spectacles":  import_ph_joined("round_spectacles", sc, template_col),
            "gf_seated":   gf_seated,
            "gf_standing": gf_standing,
        }

        build_all_8_worlds(sc, M, T, timing, args.fps)
        cuts = build_16cut_camera(sc, bg_node, mix_node, mp_node, timing, args.fps, tot_frames)

        sc.frame_start = 1
        sc.frame_end = tot_frames
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
        print(f"[GF 8-WORLD BUILD OK] Saved {tot_frames}-frame .blend in {time.time()-t0:.1f}s -> {args.blend}", flush=True)

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    if args.mode == "build_and_audit16":
        for idx, c in enumerate(cuts, 1):
            cname, f0, f1 = c[0], c[1], c[2]
            fm = int(round(f0 + (f1 - f0) * 0.55))
            tf = time.time()
            sc.frame_set(fm)
            fp = out_dir / f"cut_{idx:02d}_{cname}_f{fm:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"[AUDIT {idx:02d}/16] {cname} (f={fm:04d}, {fm/args.fps:.2f}s) in {time.time()-tf:.2f}s", flush=True)
    else:
        t_all = time.time()
        sc.frame_start = 1
        sc.frame_end = tot_frames
        sc.frame_step = 1
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        sc.render.use_file_extension = True
        sc.render.filepath = str(out_dir / "frame_####")
        done_cnt = [0]

        def _on_post(scene, _deps=None):
            done_cnt[0] += 1
            if done_cnt[0] % 50 == 0 or done_cnt[0] == tot_frames:
                el = time.time() - t_all
                print(f"[RENDER] {done_cnt[0]}/{tot_frames} (f={scene.frame_current}) | avg={el/done_cnt[0]:.2f}s/f | elapsed={el/60:.1f}m", flush=True)

        bpy.app.handlers.render_post.append(_on_post)
        bpy.ops.render.render(animation=True)
        bpy.app.handlers.render_post.remove(_on_post)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
