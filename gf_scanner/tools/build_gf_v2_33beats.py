"""여친 스캔 안경 편 v2(2안, 60.31s, 1809f @ 30fps) — 레퍼런스 8편 0.01초 분석 법칙 100% 적용 Blender 5.3 Cycles OptiX 시뮬레이터.

핵심 적용 기법:
1. 자막 33개 화면(screens_synced.json)과 0.00초 오차로 1:1 직결되는 33개 리터럴 비주얼 비트(평균 1.82s/컷, 내부 액션 포함 1.1s 주기).
2. Ease-In 0% (100% Linear 즉시 최대속도 카메라 진입) + 전경 물체 와이프 / 눈동자·안경알 관통 / 창틀 후방 관통 심리스 루프.
3. 대사 농담에 맞춘 7종 그림체(Art Style) 급전환:
   - Style 1: 따스한 실사 Cycles 시네마틱 카페 (선글라스 없는 표정 연기형 3D 한국 커플 캐릭터 — 실눈/하트눈/흑화눈/식은땀/손바닥자국!)
   - Style 2: 3D 월드 내장형 다크 인포그래픽 보드('3.0초' 시계 게이지) & 체중계/폴라로이드 비교 보드
   - Style 2b: 불타는 용암 지옥 카페 슬랩스틱
   - Style 3: 다크 사이버 시안 와이어프레임 CAD 광학 도면
   - Style 4(도형 매치모프 급변!): 검은 먹선 외곽선(Solidify Inverted-Hull Toon Outline) 노란 골판지 공작 매트 — 청테이프 & 고무망치 '뚝딱' 안경 제작!
   - Style 5: 청테이프 붙은 안경테 1인칭 투과 AI 스캐너 POV & 500배 나노 현미경(-2.0mm 가위 절단면) & 안경다리 내부 X-Ray 999℃ 단면
   - Style 6: 샤방샤방 순정만화 파스텔 핑크 하트 보케 & 레드카펫 노벨상 시상식 단상
   - Style 7: 암실 취조 핀스포트라이트 윤기 왕족발 99% & 다크 레드 호러 역광 흑화 리액션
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
AUD = EP / "audio_v2"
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
    print("[CYCLES OPTIX V2] Active GPU:", used, flush=True)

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
    cyc.transparent_max_bounces = 8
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
    sc.view_settings.exposure = 0.02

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
            glare.threshold = 1.18
        if hasattr(glare, "size"):
            glare.size = 7
        elif "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.18
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_world_hdri(sc):
    world = bpy.data.worlds.new("GFv2_MultiStyle_World")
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
    mix.inputs["Color2"].default_value = (0.012, 0.018, 0.032, 1.0)
    bg.inputs["Strength"].default_value = 1.15

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env_cafe.inputs["Vector"])
    nt.links.new(env_cafe.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg, mix, mp


# ---------------------------------------------------------------------------
# 2. 다중 그림체 머티리얼 팩토리 (실사 PBR + 카툰 단색/먹선 + 홀로그램 + 푸드 글레이즈)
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


def make_solid_mat(name, rgb, metallic=0.05, roughness=0.35, coat=0.0, transmission=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.48
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.015
    return m


def make_toon_flat_mat(name, rgb, emit_boost=0.55):
    """그림체 4(2.5D 카툰 골판지/인포그래픽 보드)용 평면 고채도 툰 머티리얼 (flat_ratio 극대화)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_boost
    return m


def make_ink_outline_mat():
    """Cycles 네이티브 Solidify Inverted-Hull 만화 먹선 외곽선 셰이더:
    Geometry.Backfacing == 0(앞면)은 100% Transparent BSDF로 투과하고, Backfacing == 1(외곽 실루엣 뒷면)만 진한 검은 먹선으로 렌더링!"""
    m = bpy.data.materials.new("Toon_BlackInk_Outline")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    ink = nt.nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = (0.01, 0.01, 0.015, 1.0)
    ink.inputs["Strength"].default_value = 0.01
    mix = nt.nodes.new("ShaderNodeMixShader")
    # Flipped-normal Solidify hull: 앞쪽(카메라 정면)은 Backfacing==1 -> Transparent 투과, 뒤쪽 외곽 테두리는 Backfacing==0 -> 검은 먹선!
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(ink.outputs["Emission"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def apply_toon_outline(obj, ink_mat, thickness=0.014):
    """오브젝트에 2.5D 카툰 검은 먹선 외곽선(Solidify Flip Normals) 부여!"""
    if obj.type != "MESH":
        return
    slot_idx = len(obj.data.materials)
    obj.data.materials.append(ink_mat)
    sol = obj.modifiers.new("ToonOutline", "SOLIDIFY")
    sol.thickness = -abs(thickness)
    sol.offset = 1.0
    sol.use_flip_normals = True
    sol.material_offset = slot_idx


def make_emit_mat(name, rgb, strength=26.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def make_hologram_mat(name, rgb, emit_str=8.0):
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
# 3. 도형 / 3D 텍스트 / 표정 연기형 커플 캐릭터 / 청테이프 안경 빌더
# ---------------------------------------------------------------------------
def _link(o, col):
    if col is not None and col != bpy.context.scene.collection:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return o


def add_box(name, loc, size, mat, col=None, rot=(0, 0, 0), bevel=0.0):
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
    return _link(o, col)


def add_cyl(name, loc, radius, depth, mat, col=None, rot=(0, 0, 0), verts=32, clean_caps=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if clean_caps:
        es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.split_angle = math.radians(38)
    o.data.materials.append(mat)
    return _link(o, col)


def add_sphere(name, loc, radius, mat, col=None, scale=(1, 1, 1), segs=28):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    return _link(o, col)


def add_torus(name, loc, maj_r, min_r, mat, col=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj_r, minor_radius=min_r, major_segments=36, minor_segments=16, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    return _link(o, col)


def add_3d_text(name, txt, loc, size, extrude, mat, col=None, rot=(math.radians(90), 0, 0), align="CENTER"):
    """3D 공간 내장형 인포그래픽 보드용 입체 한글/숫자 메쉬 (맑은고딕 Bold 로드)."""
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.body = txt
    o.data.size = size
    o.data.extrude = extrude
    o.data.bevel_depth = extrude * 0.15
    o.data.align_x = align
    o.data.align_y = "CENTER"
    fp = Path(r"C:\Windows\Fonts\malgunbd.ttf")
    if fp.is_file():
        o.data.font = bpy.data.fonts.load(str(fp), check_existing=True)
    o.data.materials.append(mat)
    return _link(o, col)


def add_3d_heart(name, loc, scale_v, mat, col=None, rot=(math.radians(90), 0, 0)):
    """순정만화 하트눈 & 핑크 보케용 입체 3D 하트."""
    root = bpy.data.objects.new(name, None)
    (col or bpy.context.scene.collection).objects.link(root)
    root.location = loc
    root.rotation_euler = rot
    root.scale = (scale_v, scale_v, scale_v)
    l_sp = add_sphere(f"{name}_L", (-0.045, 0.035, 0.0), 0.058, mat, col, scale=(1.0, 1.0, 0.55), segs=20)
    r_sp = add_sphere(f"{name}_R", ( 0.045, 0.035, 0.0), 0.058, mat, col, scale=(1.0, 1.0, 0.55), segs=20)
    tip = add_box(f"{name}_B", (0.0, -0.015, 0.0), (0.105, 0.105, 0.058), mat, col, rot=(0, 0, math.radians(45)), bevel=0.015)
    for p in (l_sp, r_sp, tip):
        p.parent = root
    return root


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


def set_linear_fcurves(obj):
    """레퍼런스 0.01초 법칙: 모든 키프레임에서 Ease-In 정지감을 완전히 제거(LINEAR 보간)."""
    ad = getattr(obj, "animation_data", None)
    if not ad or not ad.action:
        return
    # Blender 5.x Slotted Action 호환
    fcurves = getattr(ad.action, "fcurves", None)
    if fcurves:
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    elif hasattr(ad.action, "layers"):
        for layer in ad.action.layers:
            for strip in getattr(layer, "strips", []):
                for cbag in getattr(strip, "channelbags", []):
                    for fc in getattr(cbag, "fcurves", []):
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"


def build_iced_coffee_cup(name, loc, M, col):
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc
    glass = add_cyl(f"{name}_glass", (0, 0, 0.085), 0.044, 0.17, M["clear_glass"], col)
    coffee = add_cyl(f"{name}_liquid", (0, 0, 0.072), 0.040, 0.135, M["coffee_dark"], col)
    straw = add_cyl(f"{name}_straw", (0.012, 0.0, 0.125), 0.004, 0.22, M["matte_black"], col, rot=(0, math.radians(10), 0))
    for p in (glass, coffee, straw):
        p.parent = root
    return root


def build_expressive_korean_person(name, loc, rot_z, is_gf, M, col, holo_mat=None):
    """SensBlox / Pixar 토이 감성의 표정 연기형 3D 한국 커플 캐릭터!
    - 선글라스 ZERO! 크고 또렷한 눈동자 + 애니메이션 눈꺼풀(실눈 가능!) + 눈썹 + 하트눈/흑화눈 스왑 + 앞머리 7가닥(여친) + 땀방울/빨간 손바닥 자국(남친)!
    - 기본 정면 방향: -Y (rot_z=0 일 때 -Y 응시, rot_z=pi 일 때 +Y 응시). 착석 기준 좌석 높이 맞춰 설계.
    """
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.rotation_mode = "XYZ"
    root.location = loc
    root.rotation_euler = (0.0, 0.0, rot_z)

    skin_m = holo_mat or M["skin_sss"]
    cloth_m = holo_mat or (M["gf_cardigan"] if is_gf else M["bf_sweater"])
    hair_m = holo_mat or (M["hair_choco"] if is_gf else M["hair_black"])
    eye_m = holo_mat or M["matte_black"]
    white_m = holo_mat or M["eye_white"]

    # 착석 상체 & 어깨 & 팔 (테이블 Z=0.75 위로 자연스럽게 올라오는 비율: 골반 Z=0.50, 가슴 Z=0.78, 머리 중심 Z=1.08)
    torso = add_box(f"{name}_Torso", (0.0, 0.02, 0.74), (0.32 if is_gf else 0.37, 0.20, 0.40), cloth_m, col, bevel=0.07)
    torso.parent = root
    neck = add_cyl(f"{name}_Neck", (0.0, 0.0, 0.96), 0.052, 0.10, skin_m, col)
    neck.parent = root
    for sgn in (-1.0, 1.0):
        arm = add_cyl(f"{name}_Arm_{sgn}", (sgn * (0.19 if is_gf else 0.22), -0.04, 0.73), 0.048, 0.34, cloth_m, col, rot=(math.radians(22), sgn * math.radians(-10), 0))
        arm.parent = root
        hand = add_sphere(f"{name}_Hand_{sgn}", (sgn * 0.17, -0.15, 0.58), 0.045, skin_m, col)
        hand.parent = root

    # 머리 그룹 (고개 갸우뚱 / 뺨 맞고 고개 돌아감 키프레임 가능!)
    head_grp = bpy.data.objects.new(f"{name}_HeadGrp", None)
    col.objects.link(head_grp)
    head_grp.rotation_mode = "XYZ"
    head_grp.location = (0.0, 0.0, 1.11)
    head_grp.parent = root

    head = add_sphere(f"{name}_Head", (0.0, 0.0, 0.0), 0.145, skin_m, col, scale=(0.96, 0.92, 1.05))
    head.parent = head_grp
    nose = add_sphere(f"{name}_Nose", (0.0, -0.136, -0.012), 0.018, skin_m, col, scale=(0.85, 1.1, 1.1))
    nose.parent = head_grp

    # 양쪽 귀 (Cut 17 골전도 이어폰 매크로용!)
    for sgn in (-1.0, 1.0):
        ear = add_sphere(f"{name}_Ear_{sgn}", (sgn * 0.142, 0.01, -0.005), 0.032, skin_m, col, scale=(0.55, 0.85, 1.15))
        ear.parent = head_grp

    # 크고 생생한 눈동자(실눈 표정은 Sclera/Pupil Z축 스케일 압축으로 깔끔하게 구현!) + 눈썹 + 핑크 하트눈 + 적안(흑화)
    eye_pairs = []
    brows = []
    heart_eyes = []
    demon_eyes = []
    for sgn in (-1.0, 1.0):
        ex = sgn * 0.052
        scl = add_sphere(f"{name}_Sclera_{sgn}", (ex, -0.125, 0.016), 0.027, white_m, col, scale=(1.0, 0.50, 1.05))
        pup = add_sphere(f"{name}_Pupil_{sgn}", (ex, -0.137, 0.016), 0.017, eye_m, col, scale=(1.0, 0.42, 1.08))
        hi = add_sphere(f"{name}_EyeHi_{sgn}", (ex - 0.006, -0.144, 0.023), 0.0045, M["emit_white"], col)
        lash = add_box(f"{name}_UpperLash_{sgn}", (ex, -0.138, 0.038), (0.056, 0.016, 0.007), hair_m, col, bevel=0.002)
        for ep in (scl, pup, hi, lash):
            ep.parent = head_grp
        eye_pairs.append((scl, pup, hi, lash))

        brw = add_box(f"{name}_Brow_{sgn}", (ex, -0.136, 0.058), (0.054, 0.016, 0.011), hair_m, col, rot=(0, sgn * math.radians(4 if is_gf else -2), 0), bevel=0.004)
        brw.parent = head_grp
        brows.append((sgn, brw))

        if holo_mat is None:
            he = add_3d_heart(f"{name}_HeartEye_{sgn}", (ex, -0.145, 0.018), 0.34, M["emit_pink"], col, rot=(math.radians(90), 0, 0))
            he.parent = head_grp
            he.scale = (0.001, 0.001, 0.001)
            heart_eyes.append(he)

            de = add_sphere(f"{name}_DemonEye_{sgn}", (ex, -0.142, 0.016), 0.025, M["flame_red"], col, scale=(1.08, 0.48, 0.88))
            de.parent = head_grp
            de.scale = (0.001, 0.001, 0.001)
            demon_eyes.append(de)

    # 입술 / 표정
    mouth = add_box(f"{name}_Mouth", (0.0, -0.133, -0.052), (0.044, 0.015, 0.012), holo_mat or M["lip_coral"], col, bevel=0.005)
    mouth.parent = head_grp

    # 헤어스타일: 이마/볼 클리핑 0%가 되도록 HairCrown을 정수리·뒤쪽(Y=+0.038, Z=+0.048)으로 깔끔히 배치!
    crown = add_sphere(f"{name}_HairCrown", (0.0, 0.038, 0.048), 0.148, hair_m, col, scale=(1.04, 1.00, 0.98))
    crown.parent = head_grp
    if is_gf:
        back_h = add_box(f"{name}_HairBack", (0.0, 0.088, -0.07), (0.30, 0.14, 0.28), hair_m, col, bevel=0.06)
        back_h.parent = head_grp
        for sgn in (-1.0, 1.0):
            side_h = add_box(f"{name}_HairSide_{sgn}", (sgn * 0.138, -0.01, -0.06), (0.048, 0.11, 0.25), hair_m, col, bevel=0.02)
            side_h.parent = head_grp
        # 앞머리(Bangs) 7가닥 (이마 위로 깔끔히 내려오며 얼굴 피부를 뚫지 않음!)
        for bi in range(-3, 4):
            bx = bi * 0.027
            blen = 0.074 if bi != -1 else 0.062
            bz = 0.112 - blen * 0.5
            bang = add_cyl(f"{name}_Bang_{bi}", (bx, -0.132 + abs(bi) * 0.005, bz), 0.013, blen, hair_m, col, rot=(math.radians(10), 0, 0), verts=16)
            bang.parent = head_grp
    else:
        top_h = add_box(f"{name}_BFHairTop", (0.0, 0.005, 0.138), (0.25, 0.23, 0.082), hair_m, col, bevel=0.035)
        top_h.parent = head_grp
        for bi in range(-2, 3):
            bng = add_cyl(f"{name}_BFBang_{bi}", (bi * 0.036, -0.130, 0.105), 0.015, 0.062, hair_m, col, rot=(math.radians(12), math.radians(8), 0), verts=14)
            bng.parent = head_grp

    sweat_drops = []
    slap_mark = None
    if not is_gf and holo_mat is None:
        for si, (sx, sz) in enumerate(((-0.112, 0.062), (-0.122, 0.018), (0.114, 0.045))):
            sw = add_sphere(f"{name}_Sweat_{si}", (sx, -0.112, sz), 0.014, M["sweat_cyan"], col, scale=(0.75, 0.75, 1.45))
            sw.parent = head_grp
            sw.scale = (0.001, 0.001, 0.001)
            sweat_drops.append(sw)

        # 정면에서도 한눈에 보이는 선명한 빨간 손바닥 + 손가락 5개 자국!
        slap_mark = bpy.data.objects.new(f"{name}_SlapHandprint", None)
        col.objects.link(slap_mark)
        slap_mark.parent = head_grp
        slap_mark.location = (-0.095, -0.108, -0.018)
        slap_mark.rotation_euler = (math.radians(65), math.radians(-38), math.radians(-15))
        palm = add_sphere(f"{name}_SlapPalm", (0, 0, 0), 0.038, M["slap_red"], col, scale=(1.0, 0.92, 0.16))
        palm.parent = slap_mark
        for fi, fang in enumerate((-38, -16, 4, 24, 52)):
            rd = math.radians(fang)
            fx = math.sin(rd) * 0.050
            fy = math.cos(rd) * 0.054
            fg = add_box(f"{name}_SlapFinger_{fi}", (fx, fy, 0), (0.014, 0.042, 0.008), M["slap_red"], col, rot=(0, 0, -rd), bevel=0.004)
            fg.parent = slap_mark
        slap_mark.scale = (0.001, 0.001, 0.001)

    return {
        "root": root,
        "head_grp": head_grp,
        "eye_pairs": eye_pairs,
        "brows": brows,
        "mouth": mouth,
        "heart_eyes": heart_eyes,
        "demon_eyes": demon_eyes,
        "sweat": sweat_drops,
        "slap_mark": slap_mark,
    }


def build_duct_tape_glasses(name, loc, scale_v, M, col, toon_outline_mat=None, start_messy=True):
    """'그냥 대충 스캔 안경 하나 뚝딱!' — 검은 뿔테 안경 + 은색 청테이프 칭칭 + 빨간 레이저 포인터 + 노출 배터리 + 미니 확성기 스피커!"""
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.rotation_mode = "XYZ"
    root.location = loc
    root.scale = (scale_v, scale_v, scale_v)

    parts_for_toon = []
    for sgn in (-1.0, 1.0):
        rim = add_torus(f"{name}_Rim_{sgn}", (sgn * 0.34, 0.0, 0.0), 0.22, 0.036, M["matte_black"], col, rot=(math.radians(90), 0, 0))
        rim.parent = root
        parts_for_toon.append(rim)
        ln = add_cyl(f"{name}_Lens_{sgn}", (sgn * 0.34, -0.008, 0.0), 0.205, 0.015, M["sapphire_glass"], col, rot=(math.radians(90), 0, 0), verts=40)
        ln.parent = root

    brg = add_box(f"{name}_Bridge", (0.0, 0.0, 0.04), (0.18, 0.05, 0.05), M["matte_black"], col, bevel=0.012)
    arm_l = add_box(f"{name}_ArmL", (-0.60, 0.48, 0.02), (0.05, 0.96, 0.08), M["matte_black"], col, bevel=0.012)
    arm_r = add_box(f"{name}_ArmR", ( 0.60, 0.48, 0.02), (0.05, 0.96, 0.08), M["matte_black"], col, bevel=0.012)
    for p in (brg, arm_l, arm_r):
        p.parent = root
        parts_for_toon.append(p)

    # 덕지덕지 붙인 은색 청테이프 + 빨간 레이저 모듈 + 초록 기판/배터리 + 미니 확성기(Megaphone)!
    tape_grp = bpy.data.objects.new(f"{name}_DuctTapeGrp", None)
    col.objects.link(tape_grp)
    tape_grp.parent = root

    t1 = add_box(f"{name}_TapeBridge1", (0.0, -0.01, 0.13), (0.34, 0.16, 0.035), M["duct_tape"], col, rot=(0, math.radians(14), math.radians(-8)), bevel=0.006)
    t2 = add_box(f"{name}_TapeBridge2", (0.02, 0.01, 0.15), (0.30, 0.15, 0.035), M["duct_tape"], col, rot=(0, math.radians(-18), math.radians(12)), bevel=0.006)
    t3 = add_box(f"{name}_TapeArmR1", (0.63, 0.34, 0.04), (0.14, 0.24, 0.15), M["duct_tape"], col, rot=(math.radians(8), 0, math.radians(5)), bevel=0.008)
    t4 = add_box(f"{name}_TapeArmL1", (-0.63, 0.42, 0.04), (0.13, 0.26, 0.14), M["duct_tape"], col, rot=(math.radians(-6), 0, 0), bevel=0.008)
    laser_body = add_cyl(f"{name}_CheapLaser", (0.0, 0.02, 0.22), 0.085, 0.30, M["toon_red"], col, rot=(math.radians(90), 0, 0))
    laser_tip = add_cyl(f"{name}_LaserTip", (0.0, -0.14, 0.22), 0.055, 0.04, M["emit_emerald"], col, rot=(math.radians(90), 0, 0))
    batt = add_box(f"{name}_ExposedBatt", (-0.66, 0.42, 0.04), (0.08, 0.38, 0.12), M["pcb_green"], col, bevel=0.01)

    # 우측 안경다리에 대충 테이프로 감아놓은 미니 확성기(바깥 스피커!)
    mega_cone = add_cyl(f"{name}_MegaSpeaker", (0.72, 0.22, 0.05), 0.11, 0.18, M["toon_red"], col, rot=(math.radians(82), 0, math.radians(-22)))
    mega_rim = add_torus(f"{name}_MegaRim", (0.76, 0.14, 0.06), 0.115, 0.018, M["chrome"], col, rot=(math.radians(82), 0, math.radians(-22)))

    for tp in (t1, t2, t3, t4, laser_body, laser_tip, batt, mega_cone, mega_rim):
        tp.parent = tape_grp
        parts_for_toon.append(tp)

    if not start_messy:
        tape_grp.scale = (0.001, 0.001, 0.001)

    if toon_outline_mat is not None:
        for po in parts_for_toon:
            apply_toon_outline(po, toon_outline_mat, thickness=0.016)

    return {
        "root": root,
        "tape_grp": tape_grp,
        "battery": batt,
        "megaphone": mega_cone,
    }


def build_jokbal_platter(name, loc, M, col):
    """S26 '어젯밤 야식으로 족발 처먹은 확률 99%' — 윤기 좔좔 흐르는 실사풍 왕족발 나무 도마 한 접시!"""
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc
    board = add_cyl(f"{name}_WoodPlatter", (0, 0, 0.025), 0.48, 0.05, M["wood_warm"], col, verts=40)
    rim = add_torus(f"{name}_PlatterRim", (0, 0, 0.048), 0.47, 0.022, M["wood_warm"], col)
    # 족발 통뼈 + 윤기 흐르는 카라멜 갈색 왕족발 덩어리 + 가지런히 썰린 족발 슬라이스 14점 + 초록 고추/상추 고명!
    bone = add_cyl(f"{name}_HockBone", (-0.12, 0.06, 0.16), 0.055, 0.34, M["bone_ivory"], col, rot=(math.radians(22), math.radians(-48), 0))
    knuckle = add_sphere(f"{name}_BoneTip", (-0.25, 0.11, 0.24), 0.068, M["bone_ivory"], col)
    hock = add_sphere(f"{name}_GlazedHock", (0.02, 0.04, 0.15), 0.20, M["jokbal_glaze"], col, scale=(1.25, 0.95, 0.78))
    for p in (board, rim, bone, knuckle, hock):
        p.parent = root
    for si in range(14):
        ang = -0.9 + (si / 13.0) * 2.3
        rx = math.cos(ang) * 0.27
        ry = math.sin(ang) * 0.24 - 0.05
        sl = add_box(f"{name}_Slice_{si}", (rx, ry, 0.08 + (si % 3) * 0.012), (0.14, 0.085, 0.026), M["jokbal_glaze"], col, rot=(math.radians(16), math.radians(-10), ang), bevel=0.008)
        sl.parent = root
    for gi in range(8):
        ang = (gi / 8.0) * 6.283
        lf = add_sphere(f"{name}_Lettuce_{gi}", (math.cos(ang) * 0.38, math.sin(ang) * 0.38, 0.058), 0.085, M["lettuce_green"], col, scale=(1.2, 1.0, 0.25))
        lf.parent = root
    return root


# ---------------------------------------------------------------------------
# 4. 15개 공간·그림체 스테이지 구축 & 33개 자막 어절 0.01초 동기화 액션
# ---------------------------------------------------------------------------
def build_all_stages(sc, M, T, screens, fps):
    col = sc.collection
    rng = random.Random(20270102)

    def sf0(idx):
        return max(1, screens[idx - 1]["f0"])

    def sf1(idx):
        return max(2, screens[idx - 1]["f1"])

    # =======================================================================
    # STAGE 1 (X = 0): 따스한 햇살 디저트 카페 (S01~S03, S07, S13, S17~S18, S21, S27~S28, S32~S33)
    # =======================================================================
    W1 = 0.0
    add_box("W1_Floor", (W1, 0.0, -0.04), (12.0, 12.0, 0.08), M["concrete_pbr"], col)
    add_box("W1_BrickWall", (W1, 3.2, 1.9), (12.0, 0.25, 4.0), M["brick_pbr"], col)
    for pi in range(-2, 3):
        add_sphere(f"W1_Bulb_{pi}", (W1 + pi * 1.05, 2.2, 2.15), 0.075, M["emit_warm"], col)

    # S32->S33 루프 복귀용 카페 원목 창틀 (B27 하이앵글 카메라와 절대 안 겹치도록 Y=-3.55 에 배치!)
    win_y = -3.55
    add_box("W1_WinFrameTop", (W1, win_y, 2.05), (2.10, 0.14, 0.14), M["wood_warm"], col, bevel=0.02)
    add_box("W1_WinFrameBot", (W1, win_y, 0.72), (2.10, 0.14, 0.14), M["wood_warm"], col, bevel=0.02)
    add_box("W1_WinFrameL",   (W1 - 0.98, win_y, 1.38), (0.14, 0.14, 1.45), M["wood_warm"], col, bevel=0.02)
    add_box("W1_WinFrameR",   (W1 + 0.98, win_y, 1.38), (0.14, 0.14, 1.45), M["wood_warm"], col, bevel=0.02)

    w1_sun = bpy.data.lights.new("W1_SunSpot", type="SPOT")
    w1_sun.energy = 900.0
    w1_sun.color = (1.0, 0.90, 0.76)
    w1_sun.spot_size = math.radians(75)
    w1_so = bpy.data.objects.new("W1_SunSpotObj", w1_sun)
    col.objects.link(w1_so)
    w1_so.location = (W1 - 1.6, -1.6, 2.4)
    w1_so.rotation_euler = (math.radians(48), 0, math.radians(-32))

    # 여친 흑화(S28 '기계가 눈치가 없네 젠장') 전용 강렬한 레드 호러 업라이트!
    horror_l = bpy.data.lights.new("W1_HorrorRedUp", type="POINT")
    horror_l.color = (1.0, 0.02, 0.02)
    horror_l.energy = 0.0
    horror_lo = bpy.data.objects.new("W1_HorrorRedUpObj", horror_l)
    col.objects.link(horror_lo)
    horror_lo.location = (W1, 0.62, 0.82)
    horror_l.keyframe_insert("energy", frame=1)
    horror_l.keyframe_insert("energy", frame=sf0(28) - 1)
    horror_l.energy = 85.0
    horror_l.keyframe_insert("energy", frame=sf0(28))
    horror_l.keyframe_insert("energy", frame=sf1(28))
    horror_l.energy = 0.0
    horror_l.keyframe_insert("energy", frame=sf1(28) + 1)

    if T["table"]:
        spawn_inst("W1_Table", T["table"], col, (W1, 0.0, 0.0), scale=(1.12, 1.12, 1.04))
    else:
        add_cyl("W1_TableFallback", (W1, 0.0, 0.73), 0.55, 0.04, M["wood_warm"], col)
    if T["chair"]:
        spawn_inst("W1_ChairGF", T["chair"], col, (W1, 0.88, 0.0), rot=(0, 0, 0))
        spawn_inst("W1_ChairBF", T["chair"], col, (W1, -0.88, 0.0), rot=(0, 0, math.pi))
    if T["cake"]:
        spawn_inst("W1_Cake", T["cake"], col, (W1 - 0.16, 0.05, 0.75), scale=(1.12, 1.12, 1.12))
    if T["croissant"]:
        spawn_inst("W1_Croissant", T["croissant"], col, (W1 + 0.18, -0.05, 0.75), scale=(1.2, 1.2, 1.2))
    build_iced_coffee_cup("W1_CoffeeGF", (W1 + 0.15, 0.20, 0.75), M, col)
    build_iced_coffee_cup("W1_CoffeeBF", (W1 - 0.15, -0.22, 0.75), M, col)

    # 표정 연기형 여친(Y=+0.82, -Y 응시) & 남친(Y=-0.82, +Y 응시)
    gf1 = build_expressive_korean_person("W1_GF", (W1, 0.82, 0.0), 0.0, True, M, col)
    bf1 = build_expressive_korean_person("W1_BF", (W1, -0.82, 0.0), math.pi, False, M, col)

    # S02 ('갑자기 눈을 가늘게 뜨고' f=47..100): 여친 눈동자 Z-스케일이 0.24로 가늘게 압축되며 날카로운 실눈 표정 연출!
    for scl, pup, hi, lash in gf1["eye_pairs"]:
        for eo in (scl, pup):
            kf_scale(eo, 1, (1.0, 0.48, 1.05))
            kf_scale(eo, sf0(2) - 1, (1.0, 0.48, 1.05))
            kf_scale(eo, sf0(2) + 4, (1.06, 0.48, 0.26))
            kf_scale(eo, sf1(3), (1.06, 0.48, 0.26))
            kf_scale(eo, sf1(3) + 2, (1.0, 0.48, 1.05))
            set_linear_fcurves(eo)
        kf_loc(lash, 1, (lash.location.x, -0.138, 0.038))
        kf_loc(lash, sf0(2) - 1, (lash.location.x, -0.138, 0.038))
        kf_loc(lash, sf0(2) + 4, (lash.location.x, -0.140, 0.022))
        kf_loc(lash, sf1(3), (lash.location.x, -0.140, 0.022))
        kf_loc(lash, sf1(3) + 2, (lash.location.x, -0.138, 0.038))
        set_linear_fcurves(lash)

    # S03 ('오빠 나 오늘 뭐 달라진 거 없어?'): 여친 머리 옆 3D 물음표 '?' 팝업!
    q_mark = add_3d_text("W1_QuestionMark", "?", (W1 - 0.24, 0.75, 1.24), 0.24, 0.03, M["emit_gold"], col)
    kf_scale(q_mark, 1, (0.001, 0.001, 0.001))
    kf_scale(q_mark, sf0(3) - 1, (0.001, 0.001, 0.001))
    kf_scale(q_mark, sf0(3) + 3, (1.0, 1.0, 1.0))
    kf_scale(q_mark, sf1(3), (1.08, 1.08, 1.08))
    kf_scale(q_mark, sf1(3) + 1, (0.001, 0.001, 0.001))

    # S07 ('뭘 맞히라는 거야 ㅅㅂ' f=345..388): 남친 식은땀 3방울 주르륵!
    for si, sw in enumerate(bf1["sweat"]):
        kf_scale(sw, 1, (0.001, 0.001, 0.001))
        kf_scale(sw, sf0(7) - 1, (0.001, 0.001, 0.001))
        kf_scale(sw, sf0(7) + 2, (0.8, 0.8, 1.45))
        kf_scale(sw, sf1(7), (0.85, 0.85, 1.55))
        kf_scale(sw, sf1(7) + 1, (0.001, 0.001, 0.001))

    # S17~S21: 남친 얼굴에 실제로 씌워진 '청테이프 스캔 안경' + 골전도 황금 음파 링!
    bf_glasses = build_duct_tape_glasses("W1_BF_WornGlasses", (0.0, -0.13, 0.022), 0.21, M, col)
    bf_glasses["root"].parent = bf1["head_grp"]
    kf_scale(bf_glasses["root"], 1, (0.001, 0.001, 0.001))
    kf_scale(bf_glasses["root"], sf0(17) - 1, (0.001, 0.001, 0.001))
    kf_scale(bf_glasses["root"], sf0(17), (0.21, 0.21, 0.21))
    kf_scale(bf_glasses["root"], sf1(21), (0.21, 0.21, 0.21))
    kf_scale(bf_glasses["root"], sf1(21) + 1, (0.001, 0.001, 0.001))

    for wi in range(3):
        ew = add_torus(f"W1_EarWave_{wi}", (W1 - 0.22, -0.82, 1.11), 0.04 + wi * 0.035, 0.005, M["emit_gold"], col, rot=(0, math.radians(90), 0))
        kf_scale(ew, 1, (0.001, 0.001, 0.001))
        kf_scale(ew, sf0(17) + wi * 6, (0.4, 0.4, 0.4))
        kf_scale(ew, sf1(17), (1.3, 1.3, 1.3))
        kf_scale(ew, sf1(17) + 1, (0.001, 0.001, 0.001))

    # S13 ('대충 여친 얼굴 한 번 쓱 훑으면' f=624..676): 1인칭 청테이프 안경테 POV 마스크 + 초록 AI 레이저 스캔 바!
    pov_glasses = build_duct_tape_glasses("W1_POV_FrameMask", (W1, -0.34, 1.10), 0.36, M, col)
    kf_scale(pov_glasses["root"], 1, (0.001, 0.001, 0.001))
    kf_scale(pov_glasses["root"], sf0(13) - 1, (0.001, 0.001, 0.001))
    kf_scale(pov_glasses["root"], sf0(13), (0.36, 0.36, 0.36))
    kf_scale(pov_glasses["root"], sf1(13), (0.36, 0.36, 0.36))
    kf_scale(pov_glasses["root"], sf1(13) + 1, (0.001, 0.001, 0.001))

    ai_bar = add_box("W1_AIScanBar", (W1, 0.62, 1.28), (0.42, 0.01, 0.012), M["emit_emerald"], col)
    ai_box = add_torus("W1_AITargetRing", (W1, 0.64, 1.12), 0.19, 0.007, M["emit_cyan"], col, rot=(math.radians(90), 0, 0))
    for ao in (ai_bar, ai_box):
        kf_scale(ao, 1, (0.001, 0.001, 0.001))
        kf_scale(ao, sf0(13) - 1, (0.001, 0.001, 0.001))
        kf_scale(ao, sf0(13), (1.0, 1.0, 1.0))
        kf_scale(ao, sf1(13), (1.0, 1.0, 1.0))
        kf_scale(ao, sf1(13) + 1, (0.001, 0.001, 0.001))
    kf_loc(ai_bar, sf0(13), (W1, 0.62, 1.30))
    kf_loc(ai_bar, sf1(13), (W1, 0.62, 0.92))
    set_linear_fcurves(ai_bar)

    # S27 ('카페 전체에 울려 퍼지죠' f=1420..1470): 주변 테이블 4개 + 손님 4명이 일제히 우리 테이블 쪽으로 고개 확 돌림 + 붉은 음파 확산!
    for idx_g, (gx, gy, face_ang) in enumerate(((-1.85, 0.5, -math.radians(72)), (1.85, 0.5, math.radians(72)), (-1.75, 1.85, -math.radians(48)), (1.75, 1.85, math.radians(48)))):
        if T["table"]:
            spawn_inst(f"W1_SideTbl_{idx_g}", T["table"], col, (W1 + gx, gy, 0.0), scale=(0.95, 0.95, 1.0))
        guest = build_expressive_korean_person(f"W1_Guest_{idx_g}", (W1 + gx, gy + 0.68, 0.0), 0.0, idx_g % 2 == 0, M, col)
        kf_rot(guest["head_grp"], 1, (0, 0, 0))
        kf_rot(guest["head_grp"], sf0(27) - 2, (0, 0, 0))
        kf_rot(guest["head_grp"], sf0(27) + 5, (0, 0, face_ang))
        kf_rot(guest["head_grp"], sf1(28), (0, 0, face_ang))
        kf_rot(guest["head_grp"], sf0(32), (0, 0, 0))

    for ri in range(4):
        sw_ring = add_torus(f"W1_CafeShockRing_{ri}", (W1, -0.4, 1.05), 0.25, 0.018, M["emit_red"], col)
        kf_scale(sw_ring, 1, (0.001, 0.001, 0.001))
        kf_scale(sw_ring, sf0(27) - 1 + ri * 5, (0.5, 0.5, 0.5))
        kf_scale(sw_ring, sf1(27), (10.5 - ri * 1.8, 10.5 - ri * 1.8, 1.5))
        kf_scale(sw_ring, sf1(27) + 1, (0.001, 0.001, 0.001))
        set_linear_fcurves(sw_ring)

    # S28 ('기계가 눈치가 없네 젠장' f=1470..1529): 여친 두 눈 시뻘건 흑화 적안 발광 + 분노 눈썹!
    for de in gf1["demon_eyes"]:
        kf_scale(de, 1, (0.001, 0.001, 0.001))
        kf_scale(de, sf0(28) - 1, (0.001, 0.001, 0.001))
        kf_scale(de, sf0(28), (1.05, 0.55, 0.90))
        kf_scale(de, sf1(28), (1.12, 0.55, 0.95))
        kf_scale(de, sf1(28) + 1, (0.001, 0.001, 0.001))
    for sgn, brw in gf1["brows"]:
        kf_rot(brw, 1, (0, sgn * math.radians(4), 0))
        kf_rot(brw, sf0(28) - 1, (0, sgn * math.radians(4), 0))
        kf_rot(brw, sf0(28) + 2, (0, sgn * math.radians(-26), 0))
        kf_rot(brw, sf1(28), (0, sgn * math.radians(-28), 0))
        kf_rot(brw, sf1(28) + 2, (0, sgn * math.radians(4), 0))

    # =======================================================================
    # STAGE 2 (X = 100): 그림체 2 — 3D 내장형 다크그린 인포그래픽 타이머 보드 '3.0초' (S04, 만궁실 지하철 30초 보드 재현!)
    # =======================================================================
    W2 = 100.0
    add_box("W2_UIBoardBg", (W2, 0.5, 1.15), (2.4, 0.08, 3.8), M["ui_board_dark"], col)
    add_box("W2_UIBarTop", (W2, 0.45, 2.05), (1.9, 0.03, 0.02), M["toon_mint"], col)
    add_3d_text("W2_LblTitle", "생존 제한 시간", (W2, 0.44, 1.78), 0.16, 0.02, M["emit_white"], col)
    add_3d_text("W2_Big3Sec", "3.0초", (W2 + 0.18, 0.43, 1.32), 0.38, 0.035, M["toon_orange"], col)
    # 왼쪽 아날로그 시계 게이지 + 회전 바늘
    add_torus("W2_ClockRim", (W2 - 0.52, 0.43, 1.34), 0.22, 0.018, M["emit_white"], col, rot=(math.radians(90), 0, 0))
    hand_piv = bpy.data.objects.new("W2_ClockHandPiv", None)
    col.objects.link(hand_piv)
    hand_piv.location = (W2 - 0.52, 0.41, 1.34)
    c_hand = add_box("W2_ClockHand", (0.0, 0.0, 0.085), (0.026, 0.02, 0.17), M["emit_red"], col)
    c_hand.parent = hand_piv
    kf_rot(hand_piv, sf0(4), (0, 0, 0))
    kf_rot(hand_piv, sf1(4), (0, math.radians(340), 0))
    set_linear_fcurves(hand_piv)
    # 하단 데이트 생존 노선도 노드(지하철 편 하단 노선도 오마주!)
    for ni in range(-3, 4):
        nd_m = M["emit_red"] if ni >= 1 else M["toon_mint"]
        add_torus(f"W2_Node_{ni}", (W2 + ni * 0.24, 0.43, 0.72), 0.055, 0.016, nd_m, col, rot=(math.radians(90), 0, 0))
    add_box("W2_NodeLine", (W2, 0.44, 0.72), (1.55, 0.015, 0.02), M["toon_mint"], col)

    # =======================================================================
    # STAGE 3 (X = 200): 그림체 2b — 불타는 용암 지옥행 카페 (S05 '그날 데이트는 바로 지옥행입니다')
    # =======================================================================
    W3 = 200.0
    add_box("W3_LavaSea", (W3, 0.0, -0.06), (12.0, 12.0, 0.08), M["flame_orange"], col)
    for rx in (-1.3, 0.0, 1.3):
        add_box(f"W3_BasaltRock_{rx}", (W3 + rx, 0.2, -0.01), (0.95, 1.35, 0.14), M["matte_black"], col, bevel=0.04)
    if T["table"]:
        spawn_inst("W3_HellTable", T["table"], col, (W3, 0.0, 0.05), scale=(1.05, 1.05, 1.0))
    gf_hell = build_expressive_korean_person("W3_HellGF", (W3, 0.78, 0.05), 0.0, True, M, col)
    for de in gf_hell["demon_eyes"]:
        de.scale = (1.05, 0.5, 0.9)
    for fi in range(8):
        ang = (fi / 8.0) * 6.283
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.22, radius2=0.02, depth=1.85, location=(W3 + math.cos(ang) * 1.25, 0.2 + math.sin(ang) * 1.05, 0.90))
        fl = bpy.context.active_object
        fl.name = f"W3_FireCone_{fi}"
        fl.data.materials.append(M["flame_red" if fi % 2 == 0 else "flame_orange"])
        kf_scale(fl, sf0(5), (0.7, 0.7, 0.45))
        kf_scale(fl, sf1(5), (1.15, 1.15, 1.30))
        set_linear_fcurves(fl)

    # =======================================================================
    # STAGE 4 (X = 300): 그림체 2c — '어제 = 오늘' 쌍둥이 폴라로이드 사진 비교 보드 (S06)
    # =======================================================================
    W4 = 300.0
    add_box("W4_SlateWall", (W4, 0.85, 1.15), (3.6, 0.08, 4.2), M["ui_board_dark"], col)
    w4_sp = bpy.data.lights.new("W4_BoardLight", type="AREA")
    w4_sp.energy = 260.0
    w4_so = bpy.data.objects.new("W4_BoardLightObj", w4_sp)
    col.objects.link(w4_so)
    w4_so.location = (W4, -1.2, 1.65)
    w4_so.rotation_euler = (math.radians(72), 0, 0)

    for sgn, lbl in ((-1.0, "어제"), (1.0, "오늘")):
        px = W4 + sgn * 0.56
        add_box(f"W4_PolaroidFrame_{sgn}", (px, 0.72, 1.18), (0.92, 0.04, 1.18), M["eye_white"], col, bevel=0.01)
        add_box(f"W4_PhotoBg_{sgn}", (px, 0.69, 1.26), (0.80, 0.03, 0.86), M["shoujo_pink_bg"], col)
        p_gf = build_expressive_korean_person(f"W4_PhotoGF_{sgn}", (px, 0.62, 0.24), 0.0, True, M, col)
        p_gf["root"].scale = (0.86, 0.35, 0.86)
        add_3d_text(f"W4_Lbl_{sgn}", lbl, (px, 0.68, 0.72), 0.16, 0.02, M["matte_black"], col)
    add_3d_text("W4_EqualSign", "= 100%", (W4, 0.62, 1.78), 0.20, 0.03, M["emit_gold"], col)

    # =======================================================================
    # STAGE 5 (X = 400): 그림체 3 — 다크 사이버 시안 CAD 도면 & 원형 렌즈 홀로그램 (S08~S09)
    # =======================================================================
    W5 = 400.0
    add_box("W5_CyberFloor", (W5, 0.0, -0.5), (12.0, 12.0, 0.08), M["matte_black"], col)
    for gi in range(-5, 6):
        add_box(f"W5_GridX_{gi}", (W5 + gi * 0.55, 0.6, -0.45), (0.01, 6.0, 0.005), M["emit_cyan"], col)
    # S08: 인간의 눈 X 표시 -> S09: 정중앙 원형 시안 홀로그램 광학 렌즈(반지름 0.38m -> S10 골판지 안경알과 도형 매치모프!)
    eye_wire = add_sphere("W5_HumanEyeHolo", (W5 - 0.85, 0.2, 1.15), 0.28, M["holo_cyan"], col)
    add_box("W5_RedX1", (W5 - 0.85, -0.12, 1.15), (0.68, 0.03, 0.045), M["emit_red"], col, rot=(0, math.radians(42), 0))
    add_box("W5_RedX2", (W5 - 0.85, -0.12, 1.15), (0.68, 0.03, 0.045), M["emit_red"], col, rot=(0, math.radians(-42), 0))

    cad_ring = add_torus("W5_CADLensCircle", (W5 + 0.55, 0.2, 1.15), 0.38, 0.022, M["emit_cyan"], col, rot=(math.radians(90), 0, 0))
    cad_inner = add_torus("W5_CADLensInner", (W5 + 0.55, 0.2, 1.15), 0.24, 0.012, M["emit_emerald"], col, rot=(math.radians(90), 0, 0))
    for ai in range(8):
        ang = (ai / 8.0) * 6.283
        sp = add_box(f"W5_CADSpoke_{ai}", (W5 + 0.55 + math.cos(ang) * 0.31, 0.2, 1.15 + math.sin(ang) * 0.31), (0.14, 0.012, 0.012), M["emit_cyan"], col, rot=(0, -ang, 0))
    kf_rot(cad_inner, sf0(9), (math.radians(90), 0, 0))
    kf_rot(cad_inner, sf1(9), (math.radians(90), math.radians(220), 0))
    set_linear_fcurves(cad_inner)

    # =======================================================================
    # STAGE 6 (X = 500): 그림체 4(급변!) — 검은 먹선 카툰 외곽선(Toon Outline) 노란 골판지 공작 작업대! (S10~S12)
    # '아오 복잡한 건 모르겠고 / 그냥 대충 스캔 안경 하나 / 뚝딱 만든다 칩시다'
    # =======================================================================
    W6 = 500.0
    # 피라미드 벽화 그림체처럼 따뜻하고 평탄한 노란 골판지(Craft Cardboard) 배경 + 검은 먹선 격자!
    add_box("W6_CraftMat", (W6, 0.45, 1.10), (4.2, 0.06, 4.8), M["toon_cardboard"], col)
    for gi in range(-4, 5):
        add_box(f"W6_InkLineH_{gi}", (W6, 0.41, 1.10 + gi * 0.38), (3.4, 0.008, 0.012), M["matte_black"], col)
        add_box(f"W6_InkLineV_{gi}", (W6 + gi * 0.38, 0.41, 1.10), (0.012, 0.008, 3.8), M["matte_black"], col)

    # S10 ('아오 복잡한 건 모르겠고'): 구겨진 파란 설계도 종이가 옆으로 휙 치워지며 정중앙에 검은 먹선 외곽선 뿔테 안경 등장!
    scrapped_bp = add_box("W6_ScrappedBlueprint", (W6, 0.28, 1.15), (1.35, 0.03, 0.95), M["toon_blue_bp"], col, rot=(0, 0, math.radians(-12)), bevel=0.02)
    apply_toon_outline(scrapped_bp, M["ink_outline"], thickness=0.016)
    kf_loc(scrapped_bp, sf0(10), (W6, 0.26, 1.15))
    kf_loc(scrapped_bp, sf0(10) + 12, (W6 + 1.95, 0.26, 1.65))
    set_linear_fcurves(scrapped_bp)

    toon_g = build_duct_tape_glasses("W6_ToonGlasses", (W6, 0.22, 1.12), 1.05, M, col, toon_outline_mat=M["ink_outline"], start_messy=False)
    toon_g["root"].rotation_euler = (math.radians(-72), 0, 0)  # 작업대 위 정면으로 큼직하게 보이게 배치!

    # S11 ('그냥 대충 스캔 안경 하나' f=549..587): 은색 청테이프 롤이 구르며 덕지덕지 부품이 팡! 붙음!
    tape_roll = add_torus("W6_DuctTapeRoll", (W6 - 0.95, 0.05, 1.45), 0.24, 0.09, M["duct_tape"], col, rot=(math.radians(90), 0, 0))
    apply_toon_outline(tape_roll, M["ink_outline"], thickness=0.016)
    kf_loc(tape_roll, sf0(11), (W6 - 0.85, 0.02, 1.42))
    kf_loc(tape_roll, sf1(11), (W6 + 0.85, 0.02, 1.28))
    set_linear_fcurves(tape_roll)

    kf_scale(toon_g["tape_grp"], 1, (0.001, 0.001, 0.001))
    kf_scale(toon_g["tape_grp"], sf0(11) + 4, (0.001, 0.001, 0.001))
    kf_scale(toon_g["tape_grp"], sf0(11) + 8, (1.15, 1.15, 1.15))
    kf_scale(toon_g["tape_grp"], sf0(11) + 12, (1.0, 1.0, 1.0))

    # S12 ('뚝딱 만든다 칩시다' f=587..624): 만화 고무망치가 내려치며 '뚝! 딱!' 노란 별 팝업!
    mallet_piv = bpy.data.objects.new("W6_MalletPiv", None)
    col.objects.link(mallet_piv)
    mallet_piv.location = (W6 + 0.65, -0.05, 1.05)
    m_stick = add_cyl("W6_MalletStick", (-0.28, 0, 0.28), 0.035, 0.65, M["toon_wood"], col, rot=(0, math.radians(-45), 0))
    m_head = add_cyl("W6_MalletHead", (-0.52, 0, 0.52), 0.13, 0.30, M["toon_red"], col, rot=(0, math.radians(45), 0))
    apply_toon_outline(m_stick, M["ink_outline"], thickness=0.015)
    apply_toon_outline(m_head, M["ink_outline"], thickness=0.016)
    m_stick.parent = mallet_piv
    m_head.parent = mallet_piv
    kf_scale(mallet_piv, 1, (0.001, 0.001, 0.001))
    kf_scale(mallet_piv, sf0(12) - 1, (0.001, 0.001, 0.001))
    kf_scale(mallet_piv, sf0(12), (1.0, 1.0, 1.0))
    kf_rot(mallet_piv, sf0(12), (0, math.radians(38), 0))
    kf_rot(mallet_piv, sf0(12) + 4, (0, math.radians(-12), 0))
    kf_rot(mallet_piv, sf0(12) + 8, (0, math.radians(30), 0))
    kf_rot(mallet_piv, sf0(12) + 12, (0, math.radians(-14), 0))
    set_linear_fcurves(mallet_piv)

    star_txt = add_3d_text("W6_TukTakTxt", "뚝딱!!", (W6, -0.08, 1.62), 0.28, 0.035, M["toon_orange"], col)
    apply_toon_outline(star_txt, M["ink_outline"], thickness=0.012)
    kf_scale(star_txt, 1, (0.001, 0.001, 0.001))
    kf_scale(star_txt, sf0(12) + 2, (0.001, 0.001, 0.001))
    kf_scale(star_txt, sf0(12) + 5, (1.15, 1.15, 1.15))
    kf_scale(star_txt, sf1(12), (1.0, 1.0, 1.0))

    # =======================================================================
    # STAGE 7 (X = 600): 방구석 자취방 원룸 슈퍼컴퓨터 (S14~S15, S31 불타는 슈퍼컴퓨터 & 청구서!)
    # =======================================================================
    W7 = 600.0
    add_box("W7_RoomFloor", (W7, 0.0, -0.04), (8.0, 9.0, 0.08), M["wood_warm"], col)
    add_box("W7_RoomWall", (W7, 3.2, 1.8), (8.0, 0.2, 3.8), M["concrete_pbr"], col)
    # 좁은 자취방 싱글 침대 & 베개 바로 옆에 우스꽝스럽게 쌓인 슈퍼컴퓨터 서버랙 8대!
    add_box("W7_SingleBed", (W7 - 1.55, 0.5, 0.24), (1.05, 1.95, 0.44), M["toon_blue_bp"], col, bevel=0.05)
    add_box("W7_Pillow", (W7 - 1.55, 1.18, 0.50), (0.65, 0.38, 0.14), M["eye_white"], col, bevel=0.04)
    for side in (-0.35, 1.65):
        for ri in range(3):
            rx = W7 + side
            ry = 0.2 + ri * 0.92
            add_box(f"W7_Rack_{side}_{ri}", (rx, ry, 1.35), (0.78, 0.78, 2.7), M["matte_black"], col, bevel=0.02)
            for li in range(7):
                em = M["emit_cyan"] if (li + ri) % 2 == 0 else M["emit_gold"]
                add_box(f"W7_LED_{side}_{ri}_{li}", (rx, ry - 0.40, 0.35 + li * 0.34), (0.58, 0.02, 0.04), em, col)

    # S15: 중앙 듀얼 홀로그램(어제 시안 vs 오늘 골드) 초고속 회전 대조!
    h_yest = build_expressive_korean_person("W7_HoloYest", (W7 + 0.22, 0.35, 0.25), 0.0, True, M, col, holo_mat=M["holo_cyan"])
    h_tod = build_expressive_korean_person("W7_HoloToday", (W7 + 1.02, 0.35, 0.25), 0.0, True, M, col, holo_mat=M["holo_gold"])
    h_yest["root"].scale = (0.72, 0.72, 0.72)
    h_tod["root"].scale = (0.72, 0.72, 0.72)
    for hi in range(10):
        add_cyl(f"W7_Ray_{hi}", (W7 + 0.62, 0.25, 0.85 + hi * 0.045), 0.005, 0.85, M["emit_emerald"], col, rot=(0, math.radians(90), 0), verts=8)

    # S31 ('내 슈퍼컴퓨터 값 물어내 (삐-)ㅅㄲ야' f=1635..1702): 불타는 서버랙 앞 전경(Y=-1.25)에 선명하게 보이는 '-1억 2,000만 원 청구서'!
    bill_grp = bpy.data.objects.new("W7_BurningBillGrp", None)
    col.objects.link(bill_grp)
    bill_grp.location = (W7 + 0.55, -1.25, 1.06)
    p_paper = add_box("W7_BillPaper", (0, 0, 0), (0.76, 0.02, 0.95), M["eye_white"], col, bevel=0.006)
    p_paper.parent = bill_grp
    p_hdr = add_box("W7_BillRedHdr", (0, -0.012, 0.36), (0.70, 0.01, 0.12), M["slap_red"], col)
    p_hdr.parent = bill_grp
    t_b1 = add_3d_text("W7_BillTitle", "슈퍼컴퓨터 수리 청구서", (0, -0.02, 0.36), 0.064, 0.008, M["emit_white"], col)
    t_b1.parent = bill_grp
    t_b2 = add_3d_text("W7_BillPrice", "120,000,000원", (0, -0.02, 0.06), 0.088, 0.012, M["slap_red"], col)
    t_b2.parent = bill_grp
    t_b3 = add_3d_text("W7_BillSub", "배터리 폭발 전손 처리", (0, -0.02, -0.18), 0.056, 0.008, M["matte_black"], col)
    t_b3.parent = bill_grp
    for fi in range(6):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.18, radius2=0.02, depth=1.6, location=(W7 + 0.05 + fi * 0.28, 0.18, 0.95))
        flm = bpy.context.active_object
        flm.name = f"W7_ServerFire_{fi}"
        flm.data.materials.append(M["flame_orange" if fi % 2 == 0 else "flame_red"])
        kf_scale(flm, 1, (0.001, 0.001, 0.001))
        kf_scale(flm, sf0(31) - 1, (0.001, 0.001, 0.001))
        kf_scale(flm, sf0(31), (1.0, 1.0, 1.0))
    kf_scale(bill_grp, 1, (0.001, 0.001, 0.001))
    kf_scale(bill_grp, sf0(31) - 1, (0.001, 0.001, 0.001))
    kf_scale(bill_grp, sf0(31), (1.0, 1.0, 1.0))

    # =======================================================================
    # STAGE 8 (X = 700): 그림체 5b — 500배 전자현미경 앞머리 -2.0mm 가위 절단면 & 레이저 캘리퍼 (S16)
    # =======================================================================
    W8 = 700.0
    w8_sp = bpy.data.lights.new("W8_NanoSpot", type="SPOT")
    w8_sp.energy = 1300.0
    w8_so = bpy.data.objects.new("W8_NanoSpotObj", w8_sp)
    col.objects.link(w8_so)
    w8_so.location = (W8 - 1.5, -2.2, 2.2)
    w8_so.rotation_euler = (math.radians(52), 0, math.radians(-30))

    for mi in range(-4, 5):
        mx = W8 + mi * 0.36
        is_t = (mi == 0)
        hlen = 2.1 if not is_t else 1.62
        add_cyl(f"W8_BangHair_{mi}", (mx, abs(mi) * 0.14, 1.55 - hlen * 0.5), 0.105, hlen, M["hair_choco"], col, verts=28)
        if is_t:
            add_cyl("W8_Ghost2mm", (mx, 0.0, -0.31), 0.108, 0.48, M["holo_cyan"], col, verts=28)
            add_box("W8_CalTop", (mx, -0.02, -0.07), (0.88, 0.025, 0.022), M["emit_emerald"], col)
            add_box("W8_CalBot", (mx, -0.02, -0.55), (0.88, 0.025, 0.022), M["emit_emerald"], col)
            add_box("W8_CalSide", (mx + 0.40, -0.02, -0.31), (0.025, 0.025, 0.50), M["emit_gold"], col)
            # 미니 미용 가위 날 2개 교차!
            add_box("W8_Scissor1", (mx - 0.32, -0.08, -0.07), (0.55, 0.015, 0.045), M["chrome"], col, rot=(0, math.radians(16), 0))
            add_box("W8_Scissor2", (mx - 0.32, -0.06, -0.07), (0.55, 0.015, 0.045), M["chrome"], col, rot=(0, math.radians(-16), 0))

    # =======================================================================
    # STAGE 9 (X = 800): 그림체 6(급변!) — 순정만화 파스텔 핑크 하트눈 여친 & 노벨 평화상 시상식 무대 (S19~S20)
    # =======================================================================
    W9 = 800.0
    add_box("W9_PinkBgWall", (W9, 1.4, 1.2), (5.0, 0.1, 4.5), M["shoujo_pink_bg"], col)
    w9_l = bpy.data.lights.new("W9_PinkKey", type="AREA")
    w9_l.energy = 320.0
    w9_l.color = (1.0, 0.88, 0.94)
    w9_lo = bpy.data.objects.new("W9_PinkKeyObj", w9_l)
    col.objects.link(w9_lo)
    w9_lo.location = (W9, -1.2, 1.6)
    w9_lo.rotation_euler = (math.radians(72), 0, 0)

    gf_pink = build_expressive_korean_person("W9_ShoujoGF", (W9, 0.45, 0.0), 0.0, True, M, col)
    for he in gf_pink["heart_eyes"]:
        he.scale = (0.42, 0.42, 0.42)  # 두 눈이 큼직한 핑크 하트!
    for hi in range(24):
        hx = W9 + rng.uniform(-1.1, 1.1)
        hy = rng.uniform(-0.1, 1.1)
        hz = rng.uniform(0.65, 1.85)
        if abs(hx - W9) < 0.28 and 0.92 < hz < 1.32:
            hx += 0.48
        add_3d_heart(f"W9_FloatHeart_{hi}", (hx, hy, hz), rng.uniform(0.45, 0.95), M["emit_pink" if hi % 2 == 0 else "emit_gold"], col)

    # S20 (X = 820): 레드카펫 노벨 평화상 시상식 단상 & 황금 메달!
    W10 = 820.0
    add_box("W10_StageBg", (W10, 1.6, 1.4), (5.0, 0.1, 4.5), M["ui_board_dark"], col)
    add_cyl("W10_RedPodium", (W10, 0.35, 0.32), 0.68, 0.64, M["slap_red"], col)
    bf_nobel = build_expressive_korean_person("W10_NobelBF", (W10, 0.35, 0.25), 0.0, False, M, col)
    med = add_cyl("W10_GoldMedal", (W10, 0.12, 1.02), 0.15, 0.032, M["gold_metal"], col, rot=(math.radians(90), 0, 0))
    add_torus("W10_MedalHalo", (W10, 0.12, 1.02), 0.19, 0.012, M["emit_gold"], col, rot=(math.radians(90), 0, 0))
    for ci in range(35):
        add_box(f"W10_Confetti_{ci}", (W10 + rng.uniform(-1.1, 1.1), rng.uniform(-0.3, 1.1), rng.uniform(0.8, 2.2)), (0.04, 0.01, 0.06), M["emit_gold"], col, rot=(rng.uniform(0, 3), 0, rng.uniform(0, 3)))

    # =======================================================================
    # STAGE 11 (X = 900): 그림체 5c — 안경다리 내부 X-Ray 999℃ 배터리 과열 -> 이어폰 단선 -> 외장 확성기 폭발! (S22~S24)
    # =======================================================================
    W11 = 900.0
    add_box("W11_DarkBg", (W11, 1.2, 1.0), (5.0, 0.1, 4.0), M["matte_black"], col)
    # 반투명 X-Ray 안경다리 하우징 + 1200도 적열 배터리 + 끊어진 이어폰 선 + 거대하게 진동하는 빨간 외장 확성기!
    add_box("W11_GlassArmXRay", (W11, 0.2, 1.0), (1.85, 0.28, 0.38), M["sapphire_glass"], col, bevel=0.04)
    hot_batt = add_box("W11_HotBattery", (W11 - 0.48, 0.18, 1.0), (0.62, 0.20, 0.26), M["emit_red"], col, bevel=0.03)
    kf_scale(hot_batt, sf0(22), (1.0, 1.0, 1.0))
    kf_scale(hot_batt, sf1(22), (1.28, 1.28, 1.32))
    set_linear_fcurves(hot_batt)

    # S23: 끊어진 이어폰 전선(X) vs 확성기로 질주하는 붉은 전류 트레이스!
    add_box("W11_EarWireCut", (W11 + 0.05, 0.12, 1.12), (0.35, 0.03, 0.03), M["dark_steel"], col, rot=(0, math.radians(18), 0))
    add_box("W11_SpeakerTrace", (W11 + 0.15, 0.10, 0.94), (0.72, 0.04, 0.045), M["emit_amber"], col)
    for si in range(18):
        ang = (si / 18.0) * 6.283
        sp = add_box(f"W11_Spark_{si}", (W11 - 0.45 + math.cos(ang) * 0.35, 0.02, 1.0 + math.sin(ang) * 0.35), (0.12, 0.012, 0.012), M["emit_amber" if si % 2 == 0 else "emit_cyan"], col, rot=(0, ang, 0))

    # S24: 우측 외장 미니 확성기 콘 진동 & 시뻘건 음파 링 발사!
    mega_big = add_cyl("W11_ExtMegaphone", (W11 + 0.72, 0.05, 0.98), 0.26, 0.42, M["toon_red"], col, rot=(math.radians(78), 0, math.radians(-24)))
    add_torus("W11_MegaRim", (W11 + 0.80, -0.14, 1.02), 0.27, 0.035, M["chrome"], col, rot=(math.radians(78), 0, math.radians(-24)))
    for ri in range(4):
        mr = add_torus(f"W11_Sonic_{ri}", (W11 + 0.85, -0.25, 1.02), 0.22 + ri * 0.22, 0.022, M["emit_red"], col, rot=(math.radians(78), 0, math.radians(-24)))
        kf_scale(mr, sf0(24), (0.4, 0.4, 0.4))
        kf_scale(mr, sf1(24), (1.8, 1.8, 1.8))
        set_linear_fcurves(mr)

    # =======================================================================
    # STAGE 12 (X = 1000): 그림체 2 — '+1.8kg' 체중계 바늘 폭주 & 무쇠 분동 낙하 (S25)
    # =======================================================================
    W12 = 1000.0
    add_box("W12_Floor", (W12, 0.0, -0.04), (6.0, 6.0, 0.08), M["ui_board_dark"], col)
    add_box("W12_ScaleBody", (W12, 0.15, 0.10), (1.25, 1.25, 0.18), M["eye_white"], col, bevel=0.05)
    add_cyl("W12_ScaleDial", (W12, -0.22, 0.20), 0.28, 0.03, M["matte_black"], col)
    s_needle = add_box("W12_ScaleNeedle", (W12, -0.22, 0.23), (0.03, 0.24, 0.02), M["emit_red"], col)
    kf_rot(s_needle, sf0(25), (0, 0, math.radians(40)))
    kf_rot(s_needle, sf0(25) + 10, (0, 0, math.radians(-115)))
    set_linear_fcurves(s_needle)

    iron_wt = add_cyl("W12_Iron18kg", (W12, 0.22, 0.42), 0.28, 0.44, M["dark_steel"], col)
    wt_hdl = add_torus("W12_WtHandle", (0, 0, 0.26), 0.12, 0.035, M["gold_metal"], col, rot=(math.radians(90), 0, 0))
    wt_hdl.parent = iron_wt
    wt_lbl = add_3d_text("W12_Lbl18", "+1.8kg", (0, -0.29, 0.0), 0.16, 0.02, M["emit_gold"], col)
    wt_lbl.parent = iron_wt
    kf_loc(iron_wt, sf0(25), (W12, 0.22, 1.45))
    kf_loc(iron_wt, sf0(25) + 7, (W12, 0.22, 0.41))
    set_linear_fcurves(iron_wt)

    # =======================================================================
    # STAGE 13 (X = 1100): 그림체 7 — 암실 취조 핀스포트라이트 아래 윤기 흐르는 '왕족발 99%' (S26)
    # =======================================================================
    W13 = 1100.0
    add_box("W13_DarkTable", (W13, 0.0, -0.03), (6.0, 6.0, 0.06), M["matte_black"], col)
    jok_sp = bpy.data.lights.new("W13_JokbalPinSpot", type="SPOT")
    jok_sp.energy = 185.0
    jok_sp.color = (1.0, 0.92, 0.78)
    jok_sp.spot_size = math.radians(48)
    jok_so = bpy.data.objects.new("W13_JokbalPinSpotObj", jok_sp)
    col.objects.link(jok_so)
    jok_so.location = (W13 - 0.25, -0.65, 2.05)
    jok_so.rotation_euler = (math.radians(22), 0, math.radians(-10))

    build_jokbal_platter("W13_RoyalJokbal", (W13, 0.05, 0.0), M, col)
    ring_99 = add_torus("W13_Stamp99Ring", (W13, 0.05, 0.06), 0.54, 0.020, M["flame_red"], col)
    txt_99 = add_3d_text("W13_Txt99", "야식 족발 99%", (W13, 0.35, 0.58), 0.19, 0.028, M["toon_orange"], col, rot=(math.radians(78), 0, 0))
    kf_scale(txt_99, sf0(26), (1.6, 1.6, 1.6))
    kf_scale(txt_99, sf0(26) + 8, (1.0, 1.0, 1.0))
    set_linear_fcurves(txt_99)

    # =======================================================================
    # STAGE 14 (X = 1200): 코믹 뺨 타격(빨간 손바닥 자국!) & 박살 난 청테이프 안경 잔해 (S29~S30)
    # =======================================================================
    W14 = 1200.0
    add_box("W14_BgWall", (W14, 1.2, 1.1), (5.0, 0.1, 4.0), M["brick_pbr"], col)
    w14_l = bpy.data.lights.new("W14_SlapKey", type="SPOT")
    w14_l.energy = 800.0
    w14_lo = bpy.data.objects.new("W14_SlapKeyObj", w14_l)
    col.objects.link(w14_lo)
    w14_lo.location = (W14 - 0.8, -1.5, 1.8)
    w14_lo.rotation_euler = (math.radians(52), 0, math.radians(-25))

    bf_slapped = build_expressive_korean_person("W14_SlappedBF", (W14, 0.25, 0.0), math.radians(-18), False, M, col)
    bf_slapped["slap_mark"].scale = (1.35, 1.35, 1.35)  # 볼에 선명한 빨간 5손가락 손바닥 자국!!
    kf_rot(bf_slapped["head_grp"], sf0(29), (0, 0, math.radians(-4)))
    kf_rot(bf_slapped["head_grp"], sf0(29) + 10, (math.radians(6), math.radians(10), math.radians(26)))
    set_linear_fcurves(bf_slapped["head_grp"])
    for sti in range(5):
        ang = (sti / 5.0) * 6.283
        add_sphere(f"W14_DizzyStar_{sti}", (W14 + math.cos(ang) * 0.24, 0.22 + math.sin(ang) * 0.24, 1.36), 0.028, M["emit_gold"], col)

    # S30 (X = 1220): 바닥에 두 동강 나 연기 나는 청테이프 안경 잔해!
    W15 = 1220.0
    add_box("W15_Floor", (W15, 0.0, -0.03), (5.0, 5.0, 0.06), M["concrete_pbr"], col)
    w15_l = bpy.data.lights.new("W15_Spot", type="SPOT")
    w15_l.energy = 600.0
    w15_lo = bpy.data.objects.new("W15_SpotObj", w15_l)
    col.objects.link(w15_lo)
    w15_lo.location = (W15 - 0.6, -1.1, 1.6)
    w15_lo.rotation_euler = (math.radians(46), 0, math.radians(-24))

    brk = build_duct_tape_glasses("W15_BrokenDuctGlasses", (W15, 0.0, 0.08), 0.78, M, col)
    brk["root"].rotation_euler = (math.radians(22), math.radians(-28), math.radians(35))
    for gi in range(16):
        add_box(f"W15_Shard_{gi}", (W15 + rng.uniform(-0.55, 0.55), rng.uniform(-0.45, 0.45), 0.012), (rng.uniform(0.04, 0.11), rng.uniform(0.03, 0.08), 0.008), M["sapphire_glass"], col, rot=(0, 0, rng.uniform(0, 6.28)))


# ---------------------------------------------------------------------------
# 5. 33개 자막 화면 0.00초 칼동기화 Linear 무빙 카메라 스케줄러
# ---------------------------------------------------------------------------
def build_33beat_camera(sc, bg_node, mix_node, mp_node, screens, tot_frames):
    cd = bpy.data.cameras.new("Cam_GFv2_33Beat")
    cd.lens = 30.0
    cd.clip_start = 0.04
    cd.clip_end = 300.0
    cd.dof.use_dof = True
    cam = bpy.data.objects.new("Cam_GFv2_33Beat", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    dof_tgt = bpy.data.objects.new("Cam_GFv2_Focus", None)
    sc.collection.objects.link(dof_tgt)
    cd.dof.focus_object = dof_tgt

    ENV_CAFE   = (0.95, 0.00,  35.0)
    ENV_DARKUI = (0.28, 0.96, 120.0)
    ENV_HELL   = (0.45, 0.88,  15.0)
    ENV_TOON   = (0.72, 0.35,  90.0)
    ENV_PINK   = (0.92, 0.12,  55.0)
    ENV_HORROR = (0.12, 0.98,  35.0)

    W1, W2, W3, W4, W5, W6, W7, W8, W9, W10, W11, W12, W13, W14, W15 = (
        0.0, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0, 700.0, 800.0, 820.0, 900.0, 1000.0, 1100.0, 1200.0, 1220.0
    )

    # 정확히 screens_synced.json 33개 자막 화면 각각의 [f0 .. f1-1] 에 1:1 매칭!
    # 모든 컷은 Linear(Ease-In 0%) 즉시 무빙!
    beat_specs = [
        # S01: 만약 데이트하러 나온 여친이 (남친 뒤통수 가림 없이 디저트 테이블 + 맞은편 여친 클린 줌인!)
        ("B01_CafeHook",       (W1-0.36,-0.68, 1.22), (W1-0.14,-0.42, 1.16), (W1+0.0, 0.58, 0.96), (W1+0.0, 0.76, 1.06), 28.0, 34.0,  1.5, 4.0, ENV_CAFE),
        # S02: 갑자기 눈을 가늘게 뜨고 (여친 실눈 눈매 & 앞머리 극클로즈업 압박 줌인!)
        ("B02_SquintEyes",     (W1+0.08, 0.12, 1.14), (W1+0.02, 0.30, 1.13), (W1+0.0, 0.80, 1.12), (W1+0.0, 0.82, 1.13), 42.0, 52.0, -2.0, 2.8, ENV_CAFE),
        # S03: 오빠 나 오늘 뭐 달라진 거 없어라고 물어본다면 ('?' 팝업 & 테이블 투샷 풀백)
        ("B03_AskQuestion",    (W1-0.38,-0.55, 1.20), (W1-0.62,-1.18, 1.28), (W1-0.08,0.78, 1.16), (W1+0.0, 0.40, 1.04), 32.0, 27.0,  2.0, 4.2, ENV_CAFE),
        # S04: 여기서 3초 안에 정답 못 맞히면 (그림체 2: 3D 내장형 다크그린 인포그래픽 보드 '3.0초' 급속 줌인!)
        ("B04_TimerBoard3s",   (W2+0.0,-1.85, 1.32), (W2+0.0,-1.45, 1.32), (W2+0.0, 0.44, 1.32), (W2+0.0, 0.44, 1.32), 26.0, 30.0,  0.0, 5.6, ENV_DARKUI),
        # S05: 그날 데이트는 바로 지옥행입니다 (그림체 2b: 용암·불기둥 지옥 카페 와이드 풀백!)
        ("B05_HellfireCafe",   (W3-0.35,-1.65, 1.25), (W3+0.45,-2.55, 1.75), (W3+0.0, 0.15, 0.95), (W3+0.0, 0.15, 1.05), 26.0, 22.0, -3.5, 4.5, ENV_HELL),
        # S06: 솔직히 어제랑 ㅈㄴ 똑같은데 (그림체 2c: '어제 = 오늘' 쌍둥이 폴라로이드 액자 패닝!)
        ("B06_TwinPolaroids",  (W4-0.35,-1.55, 1.24), (W4+0.35,-1.55, 1.24), (W4-0.12,0.70, 1.24), (W4+0.12,0.70, 1.24), 27.0, 27.0,  0.0, 5.6, ENV_DARKUI),
        # S07: 뭘 맞히라는 거야 ㅅㅂ (1프레임 칼하드컷 -> 식은땀 주르륵 남친 정면 데드팬 얼빡!)
        ("B07_BFSweatSwear",   (W1-0.06,-0.16, 1.14), (W1+0.02,-0.32, 1.13), (W1+0.0,-0.80, 1.12), (W1+0.0,-0.82, 1.12), 45.0, 54.0,  3.0, 2.8, ENV_CAFE),
        # S08: 인간의 눈으론 어림도 없으니 (그림체 3: 눈동자 관통 -> 사이버 와이어프레임 눈 'X' 판정)
        ("B08_HumanEyeX",      (W5-0.85,-1.35, 1.18), (W5-0.55,-1.75, 1.18), (W5-0.85,0.10, 1.15), (W5-0.45,0.15, 1.15), 30.0, 28.0, -2.5, 4.0, ENV_DARKUI),
        # S09: 과학의 힘을 빌려야 하는데 (정중앙 시안 원형 광학 렌즈 홀로그램 회전 -> S10 도형 매치모프 준비!)
        ("B09_CADLensHolo",    (W5+0.55,-1.55, 1.15), (W5+0.55,-1.25, 1.15), (W5+0.55,0.20, 1.15), (W5+0.55,0.20, 1.15), 30.0, 34.0,  2.0, 4.0, ENV_DARKUI),
        # S10: 아오 복잡한 건 모르겠고 (그림체 4 급변! 노란 골판지 작업대 + 검은 먹선 카툰 외곽선 뿔테 안경 도형 매치모프!)
        ("B10_ToonSkipGroan",  (W6+0.0,-1.55, 1.15), (W6+0.0,-1.85, 1.20), (W6+0.0, 0.22, 1.15), (W6+0.0, 0.22, 1.15), 32.0, 28.0, -2.0, 5.6, ENV_TOON),
        # S11: 그냥 대충 스캔 안경 하나 (은색 청테이프 롤이 굴러가며 빨간 레이저·배터리·확성기 덕지덕지 합체!)
        ("B11_DuctTapeSlap",   (W6-0.35,-1.75, 1.22), (W6+0.25,-1.55, 1.18), (W6+0.0, 0.20, 1.16), (W6+0.0, 0.20, 1.16), 28.0, 31.0,  2.5, 5.6, ENV_TOON),
        # S12: 뚝딱 만든다 칩시다 (만화 고무망치 2연타 '뚝딱!!' 입체 글자 팝업!)
        ("B12_MalletTukTak",   (W6+0.15,-1.65, 1.22), (W6+0.0,-2.05, 1.28), (W6+0.0, 0.15, 1.25), (W6+0.0, 0.15, 1.30), 30.0, 26.0, -3.0, 5.6, ENV_TOON),
        # S13: 대충 여친 얼굴 한 번 쓱 훑으면 (그림체 5: 청테이프 붙은 안경테 1인칭 투과 AI 초록 레이저 스캔 POV!)
        ("B13_POVGlassesScan", (W1+0.0,-0.62, 1.10), (W1+0.0,-0.56, 1.10), (W1+0.0, 0.78, 1.14), (W1+0.0, 0.80, 1.08), 26.0, 29.0,  0.0, 4.8, ENV_CAFE),
        # S14: 집에 있는 슈퍼컴퓨터가 (방구석 원룸 침대 옆 천장까지 쌓인 슈퍼컴퓨터 랙 와이드 풀백!)
        ("B14_StudioSupercomp",(W7-0.25,-1.55, 1.25), (W7-0.45,-2.85, 1.55), (W7+0.35,0.45, 1.05), (W7+0.10,0.55, 1.12), 26.0, 23.0,  2.0, 4.5, ENV_DARKUI),
        # S15: 알아서 다 뒤져주거든요 (어제[시안] vs 오늘[골드] 듀얼 3D 홀로그램 머리카락 레이저 대조 줌인!)
        ("B15_DualHoloCompare",(W7+0.42,-1.55, 1.15), (W7+0.78,-1.25, 1.12), (W7+0.62,0.35, 1.02), (W7+0.62,0.35, 1.05), 28.0, 34.0, -2.0, 3.8, ENV_DARKUI),
        # S16: 앞머리 2mm 다듬었다고 (그림체 5b: 500배 나노 현미경 가위 절단면 & -2.0mm 초록 레이저 캘리퍼!)
        ("B16_NanoBang2mm",    (W8-0.95,-2.15, 0.35), (W8-0.35,-1.45,-0.15), (W8+0.0, 0.00,-0.10), (W8+0.0, 0.00,-0.28), 28.0, 38.0,  2.5, 3.5, ENV_DARKUI),
        # S17: 0.5초 만에 귓속말로 알려줍니다 (남친 귀 & 청테이프 안경다리 골전도 황금 음파 링 극클로즈업!)
        ("B17_BoneEarWhisper", (W1-0.68,-0.52, 1.14), (W1-0.48,-0.62, 1.13), (W1-0.15,-0.82,1.11), (W1-0.12,-0.82,1.11), 40.0, 48.0, -2.0, 3.0, ENV_CAFE),
        # S18: 그대로 읊어주면 여친이 (청테이프 안경 쓴 채 자신만만하게 정답 말하는 남친!)
        ("B18_BFConfident",    (W1+0.38,-0.18, 1.15), (W1+0.22,-0.28, 1.14), (W1+0.0,-0.80, 1.10), (W1+0.0,-0.82, 1.11), 36.0, 42.0,  1.5, 3.2, ENV_CAFE),
        # S19: 어머 오빠 어떻게 알았어 하며 감동받는데 (그림체 6 급변! 순정만화 파스텔 핑크 보케 & 핑크 하트눈 여친!)
        ("B19_ShoujoHeartEyes",(W9-0.25,-0.55, 1.16), (W9+0.15,-0.32, 1.14), (W9+0.0, 0.42, 1.10), (W9+0.0, 0.44, 1.12), 34.0, 42.0, -1.5, 3.2, ENV_PINK),
        # S20: 이 정도면 노벨 평화상 줘야 되는 거 아닙니까 (레드카펫 시상식 단상 & 황금 노벨 메달 풀백!)
        ("B20_NobelStage",     (W10-0.15,-0.85, 1.12),(W10+0.25,-1.65, 1.24),(W10+0.0,0.28, 1.06), (W10+0.0,0.32, 1.04), 34.0, 27.0,  2.0, 3.8, ENV_PINK),
        # S21: 근데 계산량이 너무 많아서 (남친 안경다리로 급속 스냅 줌인!)
        ("B21_GlassesStrain",  (W1+0.42,-0.35, 1.16), (W1+0.26,-0.58, 1.13), (W1+0.12,-0.80,1.12), (W1+0.14,-0.82,1.12), 38.0, 50.0, -3.0, 2.8, ENV_CAFE),
        # S22: 안경 배터리가 과열되더니 (그림체 5c: 안경다리 내부 X-Ray 단면 999℃ 적열 배터리 팽창 & 스파크!)
        ("B22_XRayBatteryHot", (W11-0.55,-1.35, 1.06),(W11-0.35,-1.05, 1.02),(W11-0.48,0.15,1.00), (W11-0.45,0.15,1.00), 34.0, 42.0,  3.0, 3.5, ENV_DARKUI),
        # S23: 마지막 분석 결과가 이어폰 대신 (끊어진 이어폰 단선 -> 외장 스피커 쪽으로 전류 질주 트래킹!)
        ("B23_BypassEarWire",  (W11-0.25,-1.25, 1.04),(W11+0.35,-1.25, 1.02),(W11-0.10,0.12,1.02), (W11+0.35,0.10,0.98), 32.0, 32.0, -2.0, 3.8, ENV_DARKUI),
        # S24: 바깥 스피커로 크게 터져 나와 버립니다 (안경 외장 미니 확성기 콘 진동 & 시뻘건 음파 링 발사!)
        ("B24_MegaphoneBlast", (W11+0.78,-0.95, 1.05),(W11+1.15,-1.55, 1.15),(W11+0.75,0.00,1.00), (W11+0.75,-0.10,1.00),36.0, 26.0,  4.0, 3.8, ENV_HELL),
        # S25: 어제보다 체중 1.8kg 증가 (그림체 2: 체중계 바늘 폭주 & '+1.8kg' 검은 무쇠 분동 쿵 낙하!)
        ("B25_Scale18kgSlam",  (W12-0.45,-1.55, 1.15),(W12+0.25,-1.35, 0.95),(W12+0.0, 0.05, 0.45),(W12+0.0, 0.05, 0.30), 28.0, 32.0, -3.0, 4.2, ENV_HELL),
        # S26: 어젯밤 야식으로 족발 처먹은 확률 99%라고 (그림체 7: 암실 핀스포트라이트 윤기 왕족발 한 접시 & '족발 99%'!)
        ("B26_Jokbal99Spot",   (W13-0.55,-1.45, 1.08),(W13+0.45,-1.25, 0.96),(W13+0.0, 0.05, 0.22),(W13+0.0, 0.05, 0.25), 30.0, 36.0,  2.0, 3.6, ENV_DARKUI),
        # S27: 카페 전체에 울려 퍼지죠 (창틀 가림 0%! 카페 전체 하이앵글 크레인 풀백 — 주변 테이블 손님 전원 고개 돌림!)
        ("B27_CafeEveryoneStare",(W1-0.45,-1.65,1.72),(W1+0.65,-2.75, 2.25), (W1+0.0, 0.45, 0.98), (W1+0.0, 0.65, 0.96), 24.0, 21.0,  2.5, 5.2, ENV_CAFE),
        # S28: 기계가 눈치가 없네 젠장 (그림체 7b: 1프레임 하드컷 -> 붉은 역광 속 눈동자 시뻘겋게 빛나는 흑화 여친!)
        ("B28_DemonGFFury",    (W1-0.10, 0.14, 1.08), (W1+0.04, 0.32, 1.10), (W1+0.0, 0.80, 1.12), (W1+0.0, 0.82, 1.13), 42.0, 52.0, -3.5, 2.8, ENV_HORROR),
        # S29: 결국 앞머리 2mm 맞히고 뺨을 맞았으니 (볼에 선명한 빨간 손바닥 자국 찍힌 채 고개 돌아가는 남친!)
        ("B29_RedHandprintSlap",(W14-0.36,-0.62,1.15),(W14-0.18,-0.46, 1.13),(W14-0.05,0.22,1.10), (W14-0.06,0.24,1.10), 38.0, 46.0,  4.5, 3.0, ENV_CAFE),
        # S30: 본전도 못 찾았네요 (바닥에 두 동강 나 깨진 청테이프 안경 잔해 매크로!)
        ("B30_BrokenGlasses",  (W15-0.65,-0.95, 0.68),(W15+0.45,-0.82, 0.55),(W15+0.0, 0.02, 0.06),(W15+0.0, 0.02, 0.06), 34.0, 38.0, -2.5, 3.2, ENV_DARKUI),
        # S31: 내 슈퍼컴퓨터 값 물어내 (삐-)ㅅㄲ야 (불타는 원룸 슈퍼컴퓨터 앞 전경 '120,000,000원 청구서' 선명 클로즈업!)
        ("B31_BurningInvoice", (W7+0.55,-2.35, 1.10), (W7+0.55,-2.05, 1.08), (W7+0.55,-1.20,1.06), (W7+0.55,-1.20,1.06), 30.0, 34.0,  2.5, 4.2, ENV_HELL),
        # S32: 그러니 애인이 뭐 달라진 거 없냐고 (피라미드 57.34s 기법: 카페 원목 창틀 Y=-3.55 직통 관통 진입!)
        ("B32_WindowPenetrate",(W1-0.20,-4.05, 1.38), (W1-0.38,-2.10, 1.32), (W1+0.0, 0.45, 1.05), (W1+0.0, 0.52, 1.00), 24.0, 26.0,  1.5, 4.5, ENV_CAFE),
        # S33: 물어볼 때면 이런 게 궁금해지죠 (B01 첫 프레임 위치·각도·렌즈와 100.0% 일치하는 심리스 무한 루프!)
        ("B33_SeamlessLoop",   (W1-0.38,-1.85, 1.30), (W1-0.36,-0.68, 1.22), (W1+0.0, 0.52, 1.00), (W1+0.0, 0.58, 0.96), 26.0, 28.0,  1.5, 4.0, ENV_CAFE),
    ]
    assert len(beat_specs) == len(screens), f"Expected {len(screens)} beats, got {len(beat_specs)}"

    bg_str = bg_node.inputs["Strength"]
    mix_fac = mix_node.inputs["Fac"]
    mp_rot = mp_node.inputs["Rotation"]

    rendered_beats = []
    for idx, (sc_item, bspec) in enumerate(zip(screens, beat_specs)):
        bname, cs, ce, ls, le, l0, l1, rdeg, fst, env_p = bspec
        f0 = 1 if idx == 0 else max(1, sc_item["f0"])
        f1 = tot_frames if idx == len(screens) - 1 else max(f0, sc_item["f1"] - 1)
        rendered_beats.append((idx + 1, bname, f0, f1, sc_item["text"]))

        c_s, c_e = Vector(cs), Vector(ce)
        l_s, l_e = Vector(ls), Vector(le)
        span = max(1, f1 - f0)

        for f in range(f0, f1 + 1):
            # ★ 100% LINEAR 카메라 이동 (Ease-In = 0.00%, 컷 첫 0.01초부터 즉시 풀스피드 무빙!) ★
            u = (f - f0) / span
            c_pos = c_s.lerp(c_e, u)
            g_pos = l_s.lerp(l_e, u)
            lens = l0 + (l1 - l0) * u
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

    set_linear_fcurves(cam)
    set_linear_fcurves(dof_tgt)
    return rendered_beats


# ---------------------------------------------------------------------------
# 6. 메인 빌더 & 33개 전 자막 1:1 사전 검수 / 저화질 본편 고속 렌더러
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["build_and_audit33", "render_all"], default="build_and_audit33")
    ap.add_argument("--blend", type=Path, default=EP / "renders_v2" / "gf_v2_33beats.blend")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--res-pct", type=int, default=50)
    args = ap.parse_args(argv)

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    screens = json.loads((AUD / "screens_synced.json").read_text(encoding="utf-8"))
    dur_str = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(AUD / "master_mix.wav")
    ], text=True).strip()
    tot_frames = int(round(float(dur_str) * args.fps))

    if args.mode == "render_all" and args.blend.is_file():
        bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
        sc = bpy.context.scene
        setup_cycles_optix(sc, fps=args.fps, samples=args.samples, res_pct=args.res_pct)
        beats = []
    else:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        setup_cycles_optix(sc, fps=args.fps, samples=args.samples, res_pct=args.res_pct)
        bg_node, mix_node, mp_node = setup_world_hdri(sc)

        template_col = bpy.data.collections.new("Templates_GFv2")
        sc.collection.children.link(template_col)
        template_col.hide_render = True
        template_col.hide_viewport = True
        for vl in sc.view_layers:
            lc = vl.layer_collection.children.get(template_col.name)
            if lc:
                lc.exclude = True

        M = {
            "brick_pbr":       make_pbr_mat("PBR_Brick", PBR_SHARED / "brick", scale=(0.5, 0.5, 0.5), bump_str=0.7),
            "concrete_pbr":    make_pbr_mat("PBR_Concrete", PBR_SHARED / "concrete", scale=(0.35, 0.35, 0.35), bump_str=0.5),
            "wood_warm":       make_solid_mat("Wood_Warm", (0.30, 0.16, 0.06), roughness=0.34, coat=0.4),
            "skin_sss":        make_solid_mat("Skin_KoreanWarm", (0.91, 0.66, 0.52), roughness=0.38, sss=0.14),
            "gf_cardigan":     make_solid_mat("GF_CreamKnit", (0.92, 0.72, 0.68), roughness=0.62),
            "bf_sweater":      make_solid_mat("BF_NavySweater", (0.08, 0.14, 0.26), roughness=0.58),
            "hair_choco":      make_solid_mat("Hair_Choco", (0.075, 0.040, 0.024), metallic=0.18, roughness=0.26, coat=0.65),
            "hair_black":      make_solid_mat("Hair_Black", (0.022, 0.022, 0.026), metallic=0.15, roughness=0.28, coat=0.5),
            "eye_white":       make_solid_mat("Pure_White", (0.96, 0.96, 0.98), roughness=0.15),
            "lip_coral":       make_solid_mat("Lip_Coral", (0.82, 0.28, 0.30), roughness=0.25, coat=0.5),
            "matte_black":     make_solid_mat("Matte_Black", (0.015, 0.016, 0.020), metallic=0.12, roughness=0.24, coat=0.6),
            "dark_steel":      make_solid_mat("Dark_Steel", (0.05, 0.055, 0.068), metallic=0.85, roughness=0.25),
            "chrome":          make_solid_mat("Chrome", (0.82, 0.85, 0.90), metallic=0.96, roughness=0.08),
            "duct_tape":       make_solid_mat("Silver_DuctTape", (0.62, 0.65, 0.68), metallic=0.55, roughness=0.28, coat=0.7),
            "gold_metal":      make_solid_mat("Gold_Medal", (0.94, 0.68, 0.14), metallic=0.96, roughness=0.12),
            "pcb_green":       make_solid_mat("PCB_Green", (0.02, 0.28, 0.11), metallic=0.30, roughness=0.26),
            "clear_glass":     make_solid_mat("Clear_Glass", (0.92, 0.96, 1.0), roughness=0.03, coat=1.0, transmission=0.88),
            "sapphire_glass":  make_solid_mat("Sapphire_Glass", (0.38, 0.76, 1.0), roughness=0.04, coat=1.0, transmission=0.74),
            "coffee_dark":     make_solid_mat("Coffee_Dark", (0.045, 0.018, 0.006), roughness=0.08, coat=1.0),
            "sweat_cyan":      make_solid_mat("Sweat_Drop", (0.45, 0.88, 1.0), roughness=0.02, coat=1.0, transmission=0.65),
            "slap_red":        make_toon_flat_mat("Slap_HandprintRed", (0.92, 0.05, 0.07), emit_boost=0.65),
            "jokbal_glaze":    make_solid_mat("Jokbal_SoyGlaze", (0.22, 0.075, 0.018), roughness=0.14, coat=1.0, sss=0.12),
            "bone_ivory":      make_solid_mat("Jokbal_Bone", (0.88, 0.82, 0.70), roughness=0.35),
            "lettuce_green":   make_solid_mat("Lettuce_Fresh", (0.12, 0.52, 0.09), roughness=0.38),
            # 2.5D 카툰 / 인포그래픽 / 순정만화 전용 머티리얼
            "ui_board_dark":   make_toon_flat_mat("UI_DarkGreenBoard", (0.03, 0.075, 0.068), emit_boost=0.18),
            "toon_mint":       make_toon_flat_mat("UI_MintLine", (0.18, 0.85, 0.62), emit_boost=1.4),
            "toon_orange":     make_toon_flat_mat("UI_OrangeTxt", (1.0, 0.52, 0.08), emit_boost=1.8),
            "toon_cardboard":  make_toon_flat_mat("Toon_CraftCardboard", (0.72, 0.50, 0.22), emit_boost=0.12),
            "toon_blue_bp":    make_toon_flat_mat("Toon_BluePrint", (0.12, 0.42, 0.86), emit_boost=0.25),
            "toon_red":        make_toon_flat_mat("Toon_BrightRed", (0.90, 0.10, 0.08), emit_boost=0.35),
            "toon_wood":       make_toon_flat_mat("Toon_HandleWood", (0.55, 0.32, 0.12), emit_boost=0.20),
            "shoujo_pink_bg":  make_toon_flat_mat("Shoujo_PastelPink", (0.96, 0.56, 0.72), emit_boost=0.32),
            "ink_outline":     make_ink_outline_mat(),
            # 발광 & 홀로그램 & 화염(화이트 클리핑 없는 고채도 불꽃!)
            "flame_red":       make_emit_mat("Flame_Crimson", (1.0, 0.06, 0.02), strength=5.5),
            "flame_orange":    make_emit_mat("Flame_Orange", (1.0, 0.34, 0.02), strength=5.0),
            "holo_cyan":       make_hologram_mat("Holo_Cyan", (0.04, 0.80, 1.0), emit_str=7.5),
            "holo_gold":       make_hologram_mat("Holo_Gold", (1.0, 0.68, 0.10), emit_str=7.5),
            "emit_white":      make_emit_mat("Emit_White", (1.0, 1.0, 1.0), strength=10.0),
            "emit_red":        make_emit_mat("Emit_Red", (1.0, 0.03, 0.03), strength=24.0),
            "emit_emerald":    make_emit_mat("Emit_Emerald", (0.04, 1.0, 0.38), strength=24.0),
            "emit_cyan":       make_emit_mat("Emit_Cyan", (0.05, 0.84, 1.0), strength=22.0),
            "emit_gold":       make_emit_mat("Emit_Gold", (1.0, 0.74, 0.14), strength=20.0),
            "emit_amber":      make_emit_mat("Emit_Amber", (1.0, 0.42, 0.03), strength=24.0),
            "emit_pink":       make_emit_mat("Emit_HeartPink", (1.0, 0.15, 0.52), strength=9.5),
            "emit_warm":       make_emit_mat("Emit_WarmBulb", (1.0, 0.78, 0.45), strength=18.0),
        }

        T = {
            "table":     import_ph_joined("coffee_table_round_01", sc, template_col),
            "chair":     import_ph_joined("dining_chair_02", sc, template_col),
            "cake":      import_ph_joined("carrot_cake", sc, template_col),
            "croissant": import_ph_joined("croissant", sc, template_col),
        }

        build_all_stages(sc, M, T, screens, args.fps)
        beats = build_33beat_camera(sc, bg_node, mix_node, mp_node, screens, tot_frames)

        sc.frame_start = 1
        sc.frame_end = tot_frames
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
        print(f"[GF V2 33-BEAT BUILD OK] Saved {tot_frames}-frame .blend in {time.time()-t0:.1f}s -> {args.blend}", flush=True)

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    if args.mode == "build_and_audit33":
        for idx_b, bname, f0, f1, stxt in beats:
            fm = int(round(f0 + (f1 - f0) * 0.52))
            tf = time.time()
            sc.frame_set(fm)
            fp = out_dir / f"beat_{idx_b:02d}_{bname}_f{fm:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"[AUDIT {idx_b:02d}/33] {bname:22s} (f={fm:04d}) | '{stxt}' in {time.time()-tf:.2f}s", flush=True)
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
            if done_cnt[0] % 60 == 0 or done_cnt[0] == tot_frames:
                el = time.time() - t_all
                print(f"[RENDER V2] {done_cnt[0]}/{tot_frames} (f={scene.frame_current}) | avg={el/done_cnt[0]:.2f}s/f | elapsed={el/60:.1f}m", flush=True)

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
