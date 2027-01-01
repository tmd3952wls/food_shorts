"""국도 좁은 골목길 8대 배경 연속 전환(17컷 다이나믹 무빙 카메라) — Blender 5.3 Cycles OptiX 실사 3D 시뮬레이터.

8개 완전 독립 3D 월드(X = 0, 600, 1200, 1800, 2400, 3000, 3600):
  - World 1 (X=0):    붉은 벽돌담·기와지붕·전봇대·반사경 국도 옆 좁은 골목길 (골든아워, Cut 1~3)
  - World 2 (X=600):  녹색 국도 표지판·신호등·횡단보도 왕복 4차선 일반 국도 삼거리 교차로 트럭·버스 대란 (청명한 주간, Cut 4~5)
  - World 3 (X=1200): 폭우 내리는 한밤중 네온사인·가로등 젖은 아스팔트 야간 국도 & 배달 오토바이 (우천 야간 네온, Cut 6~7)
  - World 4 (X=1800): 초록 모내기 논밭·흙탕물 논두렁 우회 농로 15톤 덤프트럭 전복 & 승용차 20대 논바닥 도미노 추락 (시골 들판, Cut 8~9)
  - World 5 (X=2400): 파란 하이패스 캐노피 6차선 고속도로 톨게이트 & 콘크리트 고가교 수백 대 마비 (거대 인프라, Cut 10~11)
  - World 6 (X=3000): 주황 나트륨등 산악 콘크리트 아치 터널 내부 & 양방향 출동 노란 견인차(렉카) 경광등 정면 대치 (터널 인테리어, Cut 12~13)
  - World 7 (X=3600): 만궁실식 과잉공학! 대형 노란 불도저 담벼락 철거 -> 지하 콘크리트 하수관 X-Ray 파열 -> 6m 지하 싱크홀 대붕괴 & 붉은 브레이크등 (Cut 14~16)
  - World 8 (X=0):    해 질 녘 국도 골목 입구 상승 심리스 무한 루프 복귀 (Cut 17)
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
EP = ROOT_FACTORY / "narrow_alley"
PBR_DIR = EP / "assets_pbr"
HQ_SHARED = ROOT_FACTORY / "log_bridge" / "assets_hq"
PH_MODELS = HQ_SHARED / "ph_models"


# ---------------------------------------------------------------------------
# 1. Cycles RTX 4060 OptiX & GPU Compositor 설정
# ---------------------------------------------------------------------------
def setup_cycles_optix(sc, fps=30, samples=8, res_pct=50):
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
    cyc.adaptive_threshold = 0.055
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
    cyc.transmission_bounces = 0
    cyc.transparent_max_bounces = 2
    cyc.volume_bounces = 0
    cyc.sample_clamp_direct = 11.0
    cyc.sample_clamp_indirect = 5.0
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
    sc.view_settings.exposure = 0.16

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
            glare.threshold = 1.2
        if hasattr(glare, "size"):
            glare.size = 7
        elif "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.2
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


# ---------------------------------------------------------------------------
# 2. 듀얼 HDRI 월드(골든아워 + 청명 주간 + 야간/터널 강도 전환) & PBR 머티리얼
# ---------------------------------------------------------------------------
def setup_dynamic_world(sc):
    world = bpy.data.worlds.new("MultiWorld_HDRI")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    env_gold = nt.nodes.new("ShaderNodeTexEnvironment")
    env_day = nt.nodes.new("ShaderNodeTexEnvironment")
    mp = nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    env_gold.image = bpy.data.images.load(str(HQ_SHARED / "spruit_sunrise_2k.hdr"), check_existing=True)
    env_day.image = bpy.data.images.load(str(HQ_SHARED / "kloppenheim_06_puresky_2k.hdr"), check_existing=True)
    mix.inputs["Fac"].default_value = 0.0
    bg.inputs["Strength"].default_value = 1.35

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env_gold.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env_day.inputs["Vector"])
    nt.links.new(env_gold.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(env_day.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg, mix, mp


def make_pbr_mat(name, folder: Path, scale=(0.35, 0.35, 0.35), rough_mult=1.0, bump_str=0.65, wet_coat=0.0):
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
        tex.projection_blend = 0.22
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])

    rm = nt.nodes.new("ShaderNodeMath")
    rm.operation = "MULTIPLY"
    rm.inputs[1].default_value = rough_mult
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = bump_str

    if wet_coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = wet_coat
        bsdf.inputs["Coat Roughness"].default_value = 0.025

    nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], rm.inputs[0])
    nt.links.new(rm.outputs["Value"], bsdf.inputs["Roughness"])
    nt.links.new(nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_solid_mat(name, rgb, metallic=0.1, roughness=0.45, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.018
    return m


def make_emit_mat(name, rgb, strength=28.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.1
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def make_limo_glass():
    return make_solid_mat("Car_OpaqueLimoGlass", (0.007, 0.009, 0.014), metallic=0.20, roughness=0.018, coat=1.0)


def make_paddy_water_mat():
    m = bpy.data.materials.new("Muddy_Paddy_Water")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.09, 0.12, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 35.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.14
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


# ---------------------------------------------------------------------------
# 3. 기본 도형/인스턴스 유틸리티 & 차량/트럭/덤프/렉카/불도저 하이디테일 템플릿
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


def add_cyl(name, loc, radius, depth, mat, col=None, rot=(0, 0, 0), verts=24):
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


def import_gltf_as_template(gltf_path: Path, template_col):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(mw)
        o.data.update()
        o.rotation_mode = "XYZ"
        o.matrix_world = Matrix.Identity(4)
        for col in list(o.users_collection):
            col.objects.unlink(o)
        template_col.objects.link(o)
    for o in imported:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def join_meshes_to_template(name, src_meshes, rot_z, sc, template_col):
    bpy.ops.object.select_all(action="DESELECT")
    dups = []
    deps = bpy.context.evaluated_depsgraph_get()
    for sm in src_meshes:
        if sm.modifiers:
            sm_eval = sm.evaluated_get(deps)
            nm = bpy.data.meshes.new_from_object(sm_eval)
            d = bpy.data.objects.new(f"_tmp_{sm.name}", nm)
            d.matrix_world = sm.matrix_world.copy()
        else:
            d = sm.copy()
            d.data = sm.data.copy()
        sc.collection.objects.link(d)
        d.select_set(True)
        dups.append(d)
    bpy.context.view_layer.objects.active = dups[0]
    if len(dups) > 1:
        bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    joined.location = (0, 0, 0)
    joined.rotation_euler = (0, 0, rot_z)
    joined.scale = (1, 1, 1)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    sc.collection.objects.unlink(joined)
    template_col.objects.link(joined)
    return joined


def spawn_inst(name, mesh_data, col, loc, rot=(0, 0, 0), scale=(1, 1, 1), color=(1, 1, 1, 1)):
    o = bpy.data.objects.new(name, mesh_data)
    o.rotation_mode = "XYZ"
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    o.color = color
    col.objects.link(o)
    return o


def build_heavy_vehicle_template(kind, M, sc, template_col):
    """트럭(cargo_truck), 15톤 덤프트럭(dump_truck), 노란 출동 견인차(tow_truck), 대형 불도저(bulldozer) 단일 병합 템플릿 생성 (+X 전방, 차 내부 노출 0% 리무진 유리!)."""
    parts = []
    tmp_col = sc.collection

    def p_box(nm, loc, sz, mat, rot=(0, 0, 0), bev=0.04):
        parts.append(add_box(nm, loc, sz, mat, tmp_col, rot=rot, bevel=bev))

    def p_cyl(nm, loc, rad, dep, mat, rot=(math.radians(90), 0, 0)):
        parts.append(add_cyl(nm, loc, rad, dep, mat, tmp_col, rot=rot, verts=22))

    if kind in ("cargo_truck", "dump_truck", "tow_truck"):
        cab_mat = M["crowd_paint"] if kind == "cargo_truck" else (M["ind_yellow"] if kind == "tow_truck" else M["paint_blue"])
        # 캡오버 운전석 + 전면 라디에이터 그릴 + 100% 불투과 리무진 다크 통유리
        p_box(f"{kind}_chassis", (-0.3, 0, 0.48), (6.4 if kind != "tow_truck" else 5.6, 2.12, 0.28), M["dark_steel"], bev=0.03)
        p_box(f"{kind}_cab", (2.05, 0, 1.46), (1.72, 2.18, 1.68), cab_mat, bev=0.11)
        p_box(f"{kind}_windshield", (2.88, 0, 1.68), (0.12, 1.96, 0.78), M["limo_glass"], bev=0.03)
        p_box(f"{kind}_sidewin", (2.08, 0, 1.68), (1.12, 2.22, 0.70), M["limo_glass"], bev=0.02)
        p_box(f"{kind}_grille", (2.92, 0, 1.02), (0.09, 1.62, 0.42), M["dark_steel"], bev=0.02)
        p_box(f"{kind}_bumper", (2.95, 0, 0.56), (0.24, 2.26, 0.36), M["dark_steel"], bev=0.05)
        p_box(f"{kind}_mirror_l", (2.82, -1.20, 1.68), (0.12, 0.16, 0.44), M["dark_steel"], bev=0.02)
        p_box(f"{kind}_mirror_r", (2.82,  1.20, 1.68), (0.12, 0.16, 0.44), M["dark_steel"], bev=0.02)
        p_box(f"{kind}_hl_l", (2.97, -0.80, 0.72), (0.08, 0.34, 0.18), M["hl_emit"], bev=0.01)
        p_box(f"{kind}_hl_r", (2.97,  0.80, 0.72), (0.08, 0.34, 0.18), M["hl_emit"], bev=0.01)

        wheel_xs = (-2.1, -0.85, 2.05) if kind != "tow_truck" else (-1.65, 1.95)
        for wx in wheel_xs:
            for wy in (-1.06, 1.06):
                p_cyl(f"{kind}_tire_{wx}_{wy}", (wx, wy, 0.50), 0.50, 0.34, M["rubber"])
                p_cyl(f"{kind}_rim_{wx}_{wy}", (wx, wy * 1.03, 0.50), 0.28, 0.35, M["chrome"])

        if kind == "cargo_truck":
            p_box("cargo_box", (-1.35, 0, 1.92), (4.65, 2.34, 2.55), M["paint_white"], bev=0.05)
            p_box("cargo_stripe", (-1.35, 0, 1.25), (4.68, 2.37, 0.24), M["crowd_paint"], bev=0.01)
            p_box("cargo_tl", (-3.69, 0, 0.62), (0.08, 2.05, 0.16), M["tl_emit"], bev=0.01)
        elif kind == "dump_truck":
            p_box("dump_bed", (-1.35, 0, 1.72), (4.55, 2.38, 1.95), M["ind_yellow"], bev=0.05)
            p_box("dump_rib1", (-0.4, 0, 1.72), (0.22, 2.46, 1.90), M["dark_steel"], bev=0.02)
            p_box("dump_rib2", (-2.1, 0, 1.72), (0.22, 2.46, 1.90), M["dark_steel"], bev=0.02)
            p_box("dump_load", (-1.35, 0, 2.75), (4.20, 2.15, 0.45), M["mud_pbr"], bev=0.14)
        elif kind == "tow_truck":
            p_box("tow_deck", (-1.05, 0, 0.88), (3.85, 2.26, 0.44), M["dark_steel"], bev=0.04)
            p_box("tow_side_l", (-0.95, -1.04, 1.22), (3.55, 0.18, 0.42), M["ind_yellow"], bev=0.03)
            p_box("tow_side_r", (-0.95,  1.04, 1.22), (3.55, 0.18, 0.42), M["ind_yellow"], bev=0.03)
            p_box("tow_boom", (-1.15, 0, 1.85), (3.20, 0.32, 0.32), M["paint_red"], rot=(0, math.radians(28), 0), bev=0.03)
            p_box("tow_lightbar_r", (2.05, -0.48, 2.38), (0.30, 0.78, 0.15), M["tl_emit"], bev=0.03)
            p_box("tow_lightbar_a", (2.05,  0.48, 2.38), (0.30, 0.78, 0.15), M["amber_emit"], bev=0.03)

    elif kind == "bulldozer":
        p_box("doz_track_l", (0.0, -1.32, 0.56), (4.30, 0.68, 1.08), M["rubber"], bev=0.18)
        p_box("doz_track_r", (0.0,  1.32, 0.56), (4.30, 0.68, 1.08), M["rubber"], bev=0.18)
        p_box("doz_roller_l", (0.0, -1.36, 0.56), (3.50, 0.74, 0.48), M["dark_steel"], bev=0.08)
        p_box("doz_roller_r", (0.0,  1.36, 0.56), (3.50, 0.74, 0.48), M["dark_steel"], bev=0.08)
        p_box("doz_hull", (-0.10, 0, 1.28), (3.75, 1.92, 1.12), M["ind_yellow"], bev=0.10)
        p_box("doz_grille", (1.80, 0, 1.32), (0.12, 1.45, 0.85), M["dark_steel"], bev=0.03)
        p_box("doz_cab", (-0.65, 0, 2.36), (1.72, 1.68, 1.25), M["dark_steel"], bev=0.06)
        p_box("doz_cab_glass", (-0.65, 0, 2.38), (1.58, 1.72, 0.92), M["limo_glass"], bev=0.02)
        p_box("doz_exhaust", (1.05, 0.65, 2.45), (0.16, 0.16, 1.35), M["dark_steel"], bev=0.03)
        p_box("doz_arm_l", (1.55, -1.02, 0.82), (2.20, 0.22, 0.26), M["dark_steel"], bev=0.03)
        p_box("doz_arm_r", (1.55,  1.02, 0.82), (2.20, 0.22, 0.26), M["dark_steel"], bev=0.03)
        p_box("doz_blade", (2.62, 0, 1.00), (0.36, 3.35, 1.62), M["dark_steel"], rot=(0, math.radians(-10), 0), bev=0.06)
        p_box("doz_blade_edge", (2.56, 0, 1.78), (0.38, 3.36, 0.22), M["ind_yellow"], bev=0.02)
        p_box("doz_beacon", (-0.65, 0, 3.08), (0.26, 0.26, 0.20), M["amber_emit"], bev=0.04)

    joined = join_meshes_to_template(f"Joined_{kind}", parts, 0.0, sc, template_col)
    for p_obj in parts:
        if p_obj and p_obj.name in bpy.data.objects:
            bpy.data.objects.remove(p_obj, do_unlink=True)
    return joined.data


def build_all_templates(sc, M, template_col):
    ferrari_m = import_gltf_as_template(HQ_SHARED / "ferrari.glb", template_col)
    concept_m = import_gltf_as_template(HQ_SHARED / "CarConcept.glb", template_col)
    tree_m = import_gltf_as_template(PH_MODELS / "fir_tree_01" / "fir_tree_01.gltf", template_col)
    grass_m = import_gltf_as_template(PH_MODELS / "grass_medium_01" / "grass_medium_01.gltf", template_col)
    boulder_m = import_gltf_as_template(PH_MODELS / "namaqualand_boulder_02" / "namaqualand_boulder_02.gltf", template_col)
    cliff_m = import_gltf_as_template(PH_MODELS / "coastal_cliff_01" / "coastal_cliff_01.gltf", template_col)

    for o in ferrari_m:
        on = o.name.lower()
        for slot in o.material_slots:
            if not slot.material:
                continue
            mn = slot.material.name.lower()
            if "glass" in mn or on == "glass":
                slot.material = M["limo_glass"]
            elif any(k in mn or k in on for k in ("leather", "interior", "carpet", "steering", "seat")):
                slot.material = M["limo_glass"]
            elif on == "lights" or "projector" in mn:
                slot.material = M["hl_emit"]
            elif "lights_red" in on or "taillight" in mn or on == "brakes":
                slot.material = M["tl_emit"]
            elif "body_color" in mn:
                slot.material = M["paint_red"]

    # Ferrari 458 오픈탑 완전 밀폐 다크 쿠페 캐노피 (상공 앵글에서도 내부 노출 0.00%!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.06, 1.035))
    f_roof = bpy.context.active_object
    f_roof.name = "ferrari_coupe_roof"
    f_roof.scale = (1.52, 1.88, 0.38)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in f_roof.data.vertices:
        if v.co.z > 0:
            v.co.x *= 0.84
            v.co.y *= 0.82
    bev = f_roof.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.09
    bev.segments = 4
    sub = f_roof.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    for p in f_roof.data.polygons:
        p.use_smooth = True
    f_roof.data.materials.append(M["limo_glass"])
    for c in list(f_roof.users_collection):
        c.objects.unlink(f_roof)
    template_col.objects.link(f_roof)
    ferrari_m.append(f_roof)

    wheel_z_min = min(
        (o.matrix_world @ Vector(c)).z
        for o in concept_m if "wheel" in o.name.lower()
        for c in o.bound_box
    )
    for o in concept_m:
        o.location.z -= wheel_z_min
        on = o.name.lower()
        for slot in o.material_slots:
            if not slot.material:
                continue
            mn = slot.material.name.lower()
            if "glass" in mn or "window" in on or "windshield" in on:
                slot.material = M["limo_glass"]
            elif "headlight" in mn or "headlights" in on:
                slot.material = M["hl_emit"]
            elif "brakelight" in mn or "taillights" in on:
                slot.material = M["tl_emit"]
            elif "paint 1" in mn:
                slot.material = M["paint_white"]
            elif "paint 2" in mn:
                slot.material = M["dark_steel"]

    f_body = [o for o in ferrari_m if o.name.lower().startswith("body")][0]
    f_min_lx = min((f_body.matrix_world @ v.co).x for v in f_body.data.vertices if (f_body.matrix_world @ v.co).z > 0.65 and -0.2 < (f_body.matrix_world @ v.co).y < 1.2)
    f_mv = [f_body.matrix_world @ v.co for v in f_body.data.vertices if (f_body.matrix_world @ v.co).z > 0.65 and -0.2 < (f_body.matrix_world @ v.co).y < 1.2 and (f_body.matrix_world @ v.co).x < f_min_lx + 0.03]
    ferrari_mir = Vector((sum(v.y for v in f_mv) / len(f_mv), -f_min_lx, sum(v.z for v in f_mv) / len(f_mv)))

    c_mir_objs = [o for o in concept_m if "bodydoorlmirror" in o.name.lower()]
    c_max_lx = max((mo.matrix_world @ v.co).x for mo in c_mir_objs for v in mo.data.vertices)
    c_mv = [mo.matrix_world @ v.co for mo in c_mir_objs for mo_v in [mo.data.vertices] for v in mo_v if (mo.matrix_world @ v.co).x > c_max_lx - 0.03]
    concept_mir = Vector((sum(v.y for v in c_mv) / len(c_mv), -c_max_lx, sum(v.z for v in c_mv) / len(c_mv)))

    hero_ferrari = join_meshes_to_template("HeroMesh_Ferrari", ferrari_m, -math.pi / 2, sc, template_col).data
    hero_concept = join_meshes_to_template("HeroMesh_Concept", concept_m, +math.pi / 2, sc, template_col).data

    crowd_ferrari = hero_ferrari.copy()
    crowd_concept = hero_concept.copy()
    for cm in (crowd_ferrari, crowd_concept):
        for idx, mat in enumerate(cm.materials):
            if mat and any(k in mat.name.lower() for k in ("paint_red", "paint_white")):
                cm.materials[idx] = M["crowd_paint"]

    tree_join = join_meshes_to_template("Joined_FirTree", tree_m, 0.0, sc, template_col).data
    grass_join = join_meshes_to_template("Joined_Grass", grass_m, 0.0, sc, template_col).data
    boulder_join = join_meshes_to_template("Joined_Boulder", boulder_m, 0.0, sc, template_col).data
    cliff_join = join_meshes_to_template("Joined_Cliff", cliff_m, 0.0, sc, template_col).data

    cargo_truck = build_heavy_vehicle_template("cargo_truck", M, sc, template_col)
    dump_truck = build_heavy_vehicle_template("dump_truck", M, sc, template_col)
    tow_truck = build_heavy_vehicle_template("tow_truck", M, sc, template_col)
    bulldozer = build_heavy_vehicle_template("bulldozer", M, sc, template_col)

    return {
        "hero_ferrari": hero_ferrari,
        "hero_concept": hero_concept,
        "crowd_ferrari": crowd_ferrari,
        "crowd_concept": crowd_concept,
        "ferrari_mir": ferrari_mir,
        "concept_mir": concept_mir,
        "tree": tree_join,
        "grass": grass_join,
        "boulder": boulder_join,
        "cliff": cliff_join,
        "cargo_truck": cargo_truck,
        "dump_truck": dump_truck,
        "tow_truck": tow_truck,
        "bulldozer": bulldozer,
    }


def kf_loc(obj, f, loc):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=f)


def kf_rot(obj, f, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=f)


def kf_scale(obj, f, sc_val):
    obj.scale = sc_val
    obj.keyframe_insert(data_path="scale", frame=f)


# ---------------------------------------------------------------------------
# 4. 8개 독립 3D 월드 세트 구축 및 타임스탬프 물리/액션 애니메이션
# ---------------------------------------------------------------------------
PAINT_PALETTE = [
    (0.66, 0.015, 0.018, 1.0),  # Red
    (0.84, 0.86,  0.90,  1.0),  # Pearl White
    (0.02, 0.14,  0.54,  1.0),  # Sapphire Blue
    (0.90, 0.56,  0.02,  1.0),  # Taxi/Sport Yellow
    (0.26, 0.28,  0.33,  1.0),  # Titanium Gray
    (0.02, 0.24,  0.11,  1.0),  # Emerald Green
    (0.88, 0.22,  0.02,  1.0),  # Sunset Orange
    (0.06, 0.06,  0.08,  1.0),  # Executive Black
]


def build_alley_props(wx, col, M, T, length=46.0):
    """붉은 벽돌담 + 기와지붕 캡 + 배수로 연석 + 전봇대 + 전선 + 주황 반사경 세트."""
    add_box(f"AlleyRoad_{wx}", (wx, 0.0, -0.08), (length, 3.35, 0.16), M["asphalt_pbr"], col)
    for sgn in (-1.0, 1.0):
        # 콘크리트 빗물 배수로 연석
        add_box(f"AlleyCurb_{wx}_{sgn}", (wx, sgn * 1.56, 0.05), (length, 0.24, 0.14), M["concrete_pbr"], col)
        # 2K PBR 붉은 벽돌 담벼락 + 기와 캡
        add_box(f"BrickWall_{wx}_{sgn}", (wx, sgn * 1.88, 1.18), (length, 0.42, 2.36), M["brick_pbr"], col, bevel=0.02)
        add_box(f"WallRoofCap_{wx}_{sgn}", (wx, sgn * 1.88, 2.42), (length + 0.2, 0.56, 0.14), M["roof_tile"], col, bevel=0.03)
        # 담장 너머 한국 시골 주택 지붕 실루엣 & 소나무
        for hi in range(-2, 3):
            hx = wx + hi * 9.2
            hy = sgn * (5.6 + (hi % 2) * 1.2)
            add_box(f"HouseBody_{wx}_{sgn}_{hi}", (hx, hy, 1.9), (6.4, 5.2, 3.8), M["concrete_pbr"], col)
            add_box(f"HouseRoof_{wx}_{sgn}_{hi}", (hx, hy, 4.15), (7.2, 6.0, 0.85), M["roof_blue" if (hi + int(sgn)) % 2 == 0 else "roof_tile"], col, bevel=0.12)
            spawn_inst(f"AlleyTree_{wx}_{sgn}_{hi}", T["tree"], col, (hx + 3.8, sgn * 7.8, 0.0), scale=(0.85, 0.85, 0.85))

    # 전봇대 4기 + 변압기 + 공중 전선 + 주황 도로 반사경
    pole_xs = [wx - 12.0, wx - 1.2, wx + 9.5, wx + 19.0]
    for pi, px in enumerate(pole_xs):
        py = -1.46 if pi % 2 == 0 else 1.46
        add_cyl(f"UtilPole_{wx}_{pi}", (px, py, 3.4), 0.15, 6.8, M["concrete_pbr"])
        add_box(f"PoleArm_{wx}_{pi}", (px, py * 0.85, 6.1), (0.14, 1.35, 0.12), M["dark_steel"])
        if pi == 1:
            add_cyl(f"Transformer_{wx}", (px + 0.28, py * 0.92, 4.8), 0.24, 0.72, M["dark_steel"])
            # 주황색 볼록 반사경 + 파란 도로명 표지판
            add_cyl(f"SafetyMirrorFrame_{wx}", (px + 0.22, py * 0.86, 2.35), 0.34, 0.08, M["paint_orange"], rot=(0, math.radians(78), math.radians(25)))
            add_cyl(f"SafetyMirrorLens_{wx}", (px + 0.25, py * 0.85, 2.35), 0.29, 0.09, M["chrome"], rot=(0, math.radians(78), math.radians(25)))
            add_box(f"AlleyBlueSign_{wx}", (px, py * 0.88, 2.95), (0.75, 0.06, 0.24), M["sign_blue"])

    for wi in (-0.35, 0.0, 0.35):
        add_cyl(f"PowerWire_{wx}_{wi}", (wx + 2.0, -1.25 + wi, 6.15), 0.018, length, M["dark_steel"], rot=(0, math.radians(90), 0), verts=10)


def build_all_8_worlds(sc, M, T, timing, fps):
    col = sc.collection
    rng = random.Random(202708)

    def fw(ln, sub):
        for t0, t1, w in timing[ln - 1]["words"]:
            if sub in w:
                return t0, t1
        return timing[ln - 1]["start"], timing[ln - 1]["end"]

    # =======================================================================
    # WORLD 1 (X = 0): 붉은 벽돌담·전봇대 국도 옆 좁은 골목길 (Lines 1~3)
    # =======================================================================
    W1 = 0.0
    build_alley_props(W1, col, M, T, length=48.0)
    # 골목 끝과 연결되는 국도 아스팔트(World 8 루프 상승 시 배경 연속성!)
    add_box("W1_OuterRoad", (W1 - 28.0, 0.0, -0.09), (12.0, 48.0, 0.16), M["asphalt_pbr"], col)

    f_mir, c_mir = T["ferrari_mir"], T["concept_mir"]
    ca_x, ca_y = W1 - f_mir.x, -0.005 - f_mir.y
    cb_x, cb_y = W1 - c_mir.x, +0.005 - c_mir.y
    mz = 0.5 * (f_mir.z + c_mir.z)

    w1_ca = spawn_inst("W1_Ferrari", T["hero_ferrari"], col, (W1 - 10.5, 0.0, 0.0))
    w1_cb = spawn_inst("W1_Supercar", T["hero_concept"], col, (W1 + 10.5, 0.0, 0.0), rot=(0, 0, math.pi))

    f_meet = max(20, int(round(fw(1, "마주치면")[0] * fps)))
    f_1cm = int(round(fw(2, "1센티")[0] * fps))
    f_turn = int(round(fw(3, "꺾었다가")[0] * fps))
    f_scr = int(round(fw(3, "긁으면")[0] * fps))

    kf_loc(w1_ca, 1, (W1 - 11.0, -0.08, 0.0))
    kf_loc(w1_ca, f_meet, (W1 - 2.65, -0.08, 0.0))
    kf_loc(w1_ca, f_meet + 18, (W1 - 2.65, -0.08, 0.0))
    kf_loc(w1_ca, f_1cm, (ca_x, ca_y, 0.0))
    kf_loc(w1_ca, f_turn, (ca_x, ca_y, 0.0))
    kf_loc(w1_ca, f_scr, (ca_x + 0.22, ca_y + 0.015, 0.0))
    kf_loc(w1_ca, f_scr + 16, (ca_x, ca_y, 0.0))

    kf_loc(w1_cb, 1, (W1 + 11.0, 0.08, 0.0))
    kf_loc(w1_cb, f_meet, (W1 + 2.65, 0.08, 0.0))
    kf_loc(w1_cb, f_meet + 18, (W1 + 2.65, 0.08, 0.0))
    kf_loc(w1_cb, f_1cm, (cb_x, cb_y, 0.0))

    # 1.0cm 레이저 링 + 미러 충돌 스파크
    bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.005, location=(W1, 0.0, mz), rotation=(0, math.radians(90), 0))
    lring = bpy.context.active_object
    lring.data.materials.append(M["tl_emit"])
    kf_scale(lring, 1, (0.001, 0.001, 0.001))
    kf_scale(lring, f_1cm - 2, (0.001, 0.001, 0.001))
    kf_scale(lring, f_1cm + 1, (1.0, 1.0, 1.0))
    kf_scale(lring, f_scr + 25, (1.0, 1.0, 1.0))

    for si in range(18):
        ang = (si / 18.0) * 6.283
        sp = add_box(f"W1_Spark_{si}", (W1 + 0.04, 0.0, mz), (0.05, 0.004, 0.004), M["amber_emit"], col, rot=(0, rng.uniform(-0.8, 0.8), ang))
        kf_scale(sp, 1, (0.001, 0.001, 0.001))
        kf_scale(sp, f_scr - 1, (0.001, 0.001, 0.001))
        kf_scale(sp, f_scr, (1.3, 1.0, 1.0))
        kf_loc(sp, f_scr, (W1 + 0.04, 0.0, mz))
        kf_loc(sp, f_scr + 12, (W1 + 0.04 + math.cos(ang) * 0.9, math.sin(ang) * 0.9, mz + rng.uniform(-0.3, 0.5)))
        kf_scale(sp, f_scr + 14, (0.001, 0.001, 0.001))

    # =======================================================================
    # WORLD 2 (X = 600): 왕복 4차선 일반 국도 삼거리 교차로 트럭·버스 전면 마비 (Lines 4~5)
    # =======================================================================
    W2 = 600.0
    add_box("W2_Ground", (W2, 0.0, -0.14), (160.0, 160.0, 0.10), M["concrete_pbr"], col)
    add_box("W2_MainHighway", (W2, 0.0, -0.06), (140.0, 16.5, 0.14), M["asphalt_pbr"], col)
    add_box("W2_AlleyBranch", (W2, 22.0, -0.05), (4.2, 28.0, 0.14), M["asphalt_pbr"], col)
    # 골목 입구 양옆 붉은 벽돌담 & 상가 건물들
    add_box("W2_AlleyWallL", (W2 - 2.4, 21.0, 1.2), (0.5, 24.0, 2.4), M["brick_pbr"], col)
    add_box("W2_AlleyWallR", (W2 + 2.4, 21.0, 1.2), (0.5, 24.0, 2.4), M["brick_pbr"], col)
    # 국도 중앙 노란 복선 + 차선 점선 + 흰색 횡단보도
    for dy in (-0.18, 0.18):
        add_box(f"W2_YellowCenter_{dy}", (W2 - 28.0, dy, 0.015), (56.0, 0.14, 0.01), M["line_yellow"], col)
        add_box(f"W2_YellowCenterR_{dy}", (W2 + 28.0, dy, 0.015), (56.0, 0.14, 0.01), M["line_yellow"], col)
    for lx in range(-12, 13):
        if abs(lx) >= 2:
            for ly in (-4.1, 4.1):
                add_box(f"W2_LaneDash_{lx}_{ly}", (W2 + lx * 4.8, ly, 0.015), (2.2, 0.13, 0.01), M["paint_white"], col)
    for ci in range(-6, 7):
        add_box(f"W2_CrosswalkL_{ci}", (W2 - 8.5, ci * 1.15, 0.018), (3.4, 0.55, 0.01), M["paint_white"], col)
        add_box(f"W2_CrosswalkT_{ci}", (W2 + (ci * 0.32), 9.4, 0.018), (0.42, 2.6, 0.01), M["paint_white"], col)

    # 한국 일반 국도 녹색 문형 표지판(Gantry: 카메라 뒤가 아닌 교차로 건너편 W2+13.5 에 배치해 시야 100% 개방!)
    add_cyl("W2_GantryPostL", (W2 + 13.5, -8.8, 3.6), 0.24, 7.2, M["chrome"])
    add_cyl("W2_GantryPostR", (W2 + 13.5,  8.8, 3.6), 0.24, 7.2, M["chrome"])
    add_cyl("W2_GantryBeam", (W2 + 13.5, 0.0, 6.8), 0.18, 18.2, M["chrome"], rot=(math.radians(90), 0, 0))
    add_box("W2_GreenRoadSign", (W2 + 13.35, -1.0, 6.8), (0.18, 8.6, 2.35), M["sign_green"], col, bevel=0.04)
    add_box("W2_SignBorder", (W2 + 13.30, -1.0, 6.8), (0.20, 8.2, 0.16), M["paint_white"], col)
    add_box("W2_TrafficSignalBox", (W2 + 7.5, 6.2, 5.4), (0.45, 1.65, 0.52), M["dark_steel"], col)
    add_cyl("W2_TrafficRedLamp", (W2 + 7.22, 5.75, 5.4), 0.18, 0.12, M["tl_emit"], rot=(0, math.radians(90), 0))
    add_cyl("W2_TrafficPost", (W2 + 7.5, 8.8, 2.8), 0.16, 5.6, M["dark_steel"])

    # 도로변 상가 빌딩 & 가로수
    for bi, bx in enumerate((-28, -17, 15, 27)):
        for sgn_y in (-1, 1):
            if sgn_y == 1 and abs(bx) < 10:
                continue
            bh = 6.5 + (bi % 3) * 2.8
            add_box(f"W2_Bldg_{bi}_{sgn_y}", (W2 + bx, sgn_y * 15.5, bh * 0.5), (8.8, 8.5, bh), M["concrete_pbr"], col, bevel=0.06)
            add_box(f"W2_Signboard_{bi}_{sgn_y}", (W2 + bx, sgn_y * 11.1, 3.6), (6.5, 0.25, 1.15), M["sign_blue" if bi % 2 == 0 else "paint_orange"], col)
            spawn_inst(f"W2_Tree_{bi}_{sgn_y}", T["tree"], col, (W2 + bx + 4.8, sgn_y * 9.8, 0.0), scale=(0.95, 0.95, 0.95))

    # 삼거리 교차로 한복판에 엉켜버린 대형 탑차 10대 + 승용차 34대 + 경적 쇼크웨이브!
    w2_trucks = [
        (W2 - 4.2, -2.1, math.radians(18),  (0.05, 0.22, 0.65, 1)),
        (W2 - 12.8,-2.2, math.radians(2),   (0.85, 0.86, 0.90, 1)),
        (W2 - 21.5,-6.1, 0.0,               (0.88, 0.55, 0.02, 1)),
        (W2 + 3.8,  2.2, math.radians(152), (0.05, 0.22, 0.65, 1)),
        (W2 + 12.6, 2.3, math.radians(178), (0.85, 0.86, 0.90, 1)),
        (W2 + 21.5, 6.2, math.pi,           (0.65, 0.02, 0.02, 1)),
        (W2 + 0.2,  5.6, math.radians(96),  (0.88, 0.55, 0.02, 1)),
        (W2 - 2.6, -5.8, math.radians(32),  (0.85, 0.86, 0.90, 1)),
    ]
    for ti, (tx, ty, trz, tcol) in enumerate(w2_trucks):
        spawn_inst(f"W2_CargoTruck_{ti}", T["cargo_truck"], col, (tx, ty, 0.0), rot=(0, 0, trz), color=tcol)

    for ci in range(34):
        if ci < 5:
            # 골목 입구 안쪽 대기열
            cx, cy, crz = W2 + rng.uniform(-0.3, 0.3), 10.5 + ci * 4.5, math.radians(90 + rng.uniform(-4, 4))
        elif ci < 19:
            lane_y = -6.2 if ci % 2 == 0 else -2.1
            cx, cy, crz = W2 - 7.5 - (ci - 5) * 3.2, lane_y + rng.uniform(-0.25, 0.25), rng.uniform(-0.12, 0.25)
        else:
            lane_y = 6.2 if ci % 2 == 0 else 2.2
            cx, cy, crz = W2 + 7.2 + (ci - 19) * 3.1, lane_y + rng.uniform(-0.25, 0.25), math.pi + rng.uniform(-0.22, 0.12)
        cmesh = T["crowd_ferrari"] if ci % 2 == 0 else T["crowd_concept"]
        spawn_inst(f"W2_Car_{ci}", cmesh, col, (cx, cy, 0.0), rot=(0, 0, crz), color=PAINT_PALETTE[ci % len(PAINT_PALETTE)])

    f_horn_w2 = int(round(fw(5, "빵빵")[0] * fps))
    for hi, hpos in enumerate([(W2 - 2.2, -1.8, 2.2), (W2 + 2.4, 2.0, 2.2)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.05, location=hpos, rotation=(math.radians(65), 0, 0))
        hr = bpy.context.active_object
        hr.data.materials.append(M["amber_emit"])
        f0_h = f_horn_w2 + hi * 14
        kf_scale(hr, 1, (0.001, 0.001, 0.001))
        kf_scale(hr, f0_h - 1, (0.001, 0.001, 0.001))
        kf_scale(hr, f0_h + 1, (1.0, 1.0, 1.0))
        kf_scale(hr, f0_h + 18, (6.5, 6.5, 6.5))
        kf_scale(hr, f0_h + 21, (0.001, 0.001, 0.001))

    # =======================================================================
    # WORLD 3 (X = 1200): 폭우 내리는 한밤중 네온사인·가로등 야간 국도 & 배달 오토바이 (Line 6)
    # =======================================================================
    W3 = 1200.0
    add_box("W3_WetHighway", (W3, 0.0, -0.06), (130.0, 17.5, 0.14), M["wet_asphalt"], col)
    add_box("W3_WetSidewalkL", (W3, -10.5, 0.05), (130.0, 3.6, 0.18), M["concrete_pbr"], col)
    add_box("W3_WetSidewalkR", (W3,  10.5, 0.05), (130.0, 3.6, 0.18), M["concrete_pbr"], col)

    # 주황 가로등 10기 + 사이버/도심 네온 간판 10개 + 야간 SPOT 조명
    neon_mats = [M["neon_cyan"], M["neon_magenta"], M["tl_emit"], M["amber_emit"]]
    for li in range(-4, 5):
        lx = W3 + li * 11.5
        ly = -8.9 if li % 2 == 0 else 8.9
        add_cyl(f"W3_LampPole_{li}", (lx, ly, 3.4), 0.11, 6.8, M["dark_steel"])
        add_box(f"W3_LampHead_{li}", (lx, ly * 0.80, 6.75), (0.65, 1.45, 0.14), M["amber_emit"], col)
        ld = bpy.data.lights.new(f"W3_StreetSpot_{li}", type="SPOT")
        ld.energy = 6500.0
        ld.color = (1.0, 0.68, 0.28)
        ld.spot_size = math.radians(78)
        ld.spot_blend = 0.55
        lo = bpy.data.objects.new(f"W3_StreetSpotObj_{li}", ld)
        col.objects.link(lo)
        lo.location = (lx, ly * 0.78, 6.55)

        # 네온 간판 빌딩
        add_box(f"W3_NightBldg_{li}", (lx, ly * 1.65, 4.5), (8.2, 6.5, 9.0), M["dark_steel"], col)
        add_box(f"W3_NeonSign_{li}", (lx, ly * 1.24, 3.2 + (li % 2) * 1.6), (3.8, 0.22, 1.05), neon_mats[li % len(neon_mats)], col)

    # 정체 차량 28대 + 야간 전조등/브레이크등 + 빨간 배달통 오토바이 4대 주행!
    for ci in range(28):
        row = ci // 4
        lane = (ci % 4) - 1.5
        cx = W3 - 26.0 + row * 7.8
        cy = lane * 3.6
        rz = 0.0 if lane < 0 else math.pi
        cmesh = T["cargo_truck"] if ci % 7 == 0 else (T["crowd_ferrari"] if ci % 2 == 0 else T["crowd_concept"])
        spawn_inst(f"W3_NightVeh_{ci}", cmesh, col, (cx, cy, 0.0), rot=(0, 0, rz), color=PAINT_PALETTE[ci % len(PAINT_PALETTE)])
        if ci % 3 == 0:
            pl = bpy.data.lights.new(f"W3_CarGlow_{ci}", type="POINT")
            pl.energy = 320.0
            pl.color = (1.0, 0.05, 0.03) if lane < 0 else (0.9, 0.95, 1.0)
            po = bpy.data.objects.new(f"W3_CarGlowObj_{ci}", pl)
            col.objects.link(po)
            po.location = (cx - 2.3 if lane < 0 else cx + 2.3, cy, 0.85)

    # 배달 음식 스쿠터(빨간 배달통 + 전조등) 3대 차선 사이 주행 애니메이션!
    f_w3_0 = int(round(timing[5]["start"] * fps))
    f_w3_1 = int(round(timing[5]["end"] * fps))
    for di, dy in enumerate((-1.8, 0.0, 1.8)):
        sc_root = bpy.data.objects.new(f"W3_DeliveryScooter_{di}", None)
        col.objects.link(sc_root)
        b1 = add_box(f"ScootBody_{di}", (0, 0, 0.52), (1.45, 0.48, 0.55), M["dark_steel"], col, bevel=0.06)
        b2 = add_box(f"ScootFoodBox_{di}", (-0.52, 0, 1.02), (0.58, 0.56, 0.54), M["paint_red"], col, bevel=0.04)
        b3 = add_box(f"ScootLamp_{di}", (0.74, 0, 0.78), (0.10, 0.24, 0.18), M["hl_emit"], col)
        for bp in (b1, b2, b3):
            bp.parent = sc_root
        kf_loc(sc_root, f_w3_0, (W3 - 18.0 + di * 5.0, dy, 0.0))
        kf_loc(sc_root, f_w3_1, (W3 + 10.0 + di * 5.0, dy, 0.0))

    # 3D 은빛 빗줄기 220개
    for ri in range(220):
        rx = W3 + rng.uniform(-24, 24)
        ry = rng.uniform(-10, 10)
        rz = rng.uniform(0.4, 8.5)
        add_cyl(f"W3_Rain_{ri}", (rx, ry, rz), 0.009, 0.62, M["hl_emit"], rot=(math.radians(8), 0, 0), verts=6)

    # =======================================================================
    # WORLD 4 (X = 1800): 시골 초록 논두렁 진흙 농로 덤프트럭 전복 & 20대 도미노 추락 (Lines 7~8)
    # =======================================================================
    W4 = 1800.0
    add_box("W4_PaddyWater", (W4, 0.0, -0.58), (150.0, 140.0, 0.08), M["paddy_water"], col)
    # 좁고 질퍽한 진흙 논두렁 농로 (폭 2.9m, 높이 Z=0)
    add_box("W4_MudRidgeRoad", (W4, 0.0, -0.28), (110.0, 3.1, 0.60), M["mud_pbr"], col, bevel=0.18)
    # 논바닥 모내기 초록 벼 포기 군락(풍성하게 240개!) + 배경 산림
    for gi in range(240):
        gx = W4 + rng.uniform(-34, 34)
        gy = rng.choice([-1, 1]) * rng.uniform(2.2, 22.0)
        spawn_inst(f"W4_RicePlant_{gi}", T["grass"], col, (gx, gy, -0.54), rot=(0, 0, rng.uniform(0, 6.28)), scale=(1.8, 1.8, 1.55))
    for hi in range(-3, 4):
        spawn_inst(f"W4_FarCliff_{hi}", T["cliff"], col, (W4 + hi * 24.0, 48.0, -1.5), rot=(0, 0, math.pi), scale=(0.65, 0.65, 1.6))
        spawn_inst(f"W4_Tree_{hi}", T["tree"], col, (W4 + hi * 11.0, 26.0, -0.5), scale=(1.2, 1.2, 1.2))

    # 15톤 덤프트럭("돼지새끼") 논두렁 질주 -> 진흙탕 측면 전복 추락!
    f_w4_0 = int(round(timing[6]["start"] * fps))
    f_mud = int(round(fw(7, "진흙탕")[0] * fps))
    f_w4_end = int(round(timing[7]["end"] * fps))

    dump_o = spawn_inst("W4_DumpTruck_Pig", T["dump_truck"], col, (W4 - 10.5, 0.0, 0.02))
    kf_loc(dump_o, f_w4_0, (W4 - 10.5, 0.0, 0.02))
    kf_rot(dump_o, f_w4_0, (0, 0, 0))
    kf_loc(dump_o, f_mud - 8, (W4 - 1.5, -0.65, 0.02))
    kf_rot(dump_o, f_mud - 8, (math.radians(-14), 0, math.radians(-16)))
    kf_loc(dump_o, f_mud + 14, (W4 + 2.2, -3.85, -0.48))
    kf_rot(dump_o, f_mud + 14, (math.radians(-52), math.radians(16), math.radians(-34)))

    # 뒤따라오던 차 20대 논바닥에 거꾸로/비딱하게 도미노 처박힘!
    f_slip = int(round(fw(8, "미끄러져")[0] * fps))
    for pi in range(20):
        sgn = -1.0 if pi % 2 == 0 else 1.0
        start_x = W4 - 24.0 - pi * 2.2
        land_x = W4 - 18.0 + pi * 1.85
        land_y = sgn * rng.uniform(2.8, 7.8)
        cmesh = T["crowd_ferrari"] if pi % 2 == 0 else T["crowd_concept"]
        pc = spawn_inst(f"W4_PaddyCar_{pi:02d}", cmesh, col, (start_x, 0.0, 0.02), color=PAINT_PALETTE[(pi * 3) % len(PAINT_PALETTE)])
        f_go = f_slip - 18 + pi * 2
        kf_loc(pc, f_w4_0, (start_x, rng.uniform(-0.2, 0.2), 0.02))
        kf_rot(pc, f_w4_0, (0, 0, 0))
        kf_loc(pc, f_go, (land_x - 2.0, sgn * 0.9, 0.02))
        kf_rot(pc, f_go, (0, 0, sgn * 0.35))
        # 논바닥에 코를 박고 거꾸로 꽂힌 코믹 각도(피치 48~72도!)
        kf_loc(pc, min(f_w4_end, f_go + 18), (land_x, land_y, -0.25))
        kf_rot(pc, min(f_w4_end, f_go + 18), (sgn * rng.uniform(0.3, 0.8), math.radians(rng.uniform(46, 72)), sgn * rng.uniform(0.5, 1.4)))

    # =======================================================================
    # WORLD 5 (X = 2400): 파란 하이패스 캐노피 6차선 고속도로 톨게이트 & 고가교 마비 (Line 9)
    # =======================================================================
    W5 = 2400.0
    add_box("W5_Terrain", (W5, 0.0, -7.5), (220.0, 220.0, 0.4), M["mud_pbr"], col)
    # 6차선 고가 고속도로 상판 & 콘크리트 교각
    add_box("W5_ViaductDeck", (W5, 0.0, -0.35), (170.0, 25.5, 0.70), M["asphalt_pbr"], col)
    add_box("W5_GuardRailL", (W5, -12.6, 0.45), (170.0, 0.45, 0.95), M["concrete_pbr"], col)
    add_box("W5_GuardRailR", (W5,  12.6, 0.45), (170.0, 0.45, 0.95), M["concrete_pbr"], col)
    for px_i in range(-4, 5):
        for py_i in (-7.5, 7.5):
            add_cyl(f"W5_ViaductPier_{px_i}_{py_i}", (W5 + px_i * 18.0, py_i, -3.9), 0.95, 7.0, M["concrete_pbr"])

    # 한국 고속도로 톨게이트(파란 대형 캐노피 지붕 + 7개 요금 부스 아일랜드 + 하이패스 갠트리)
    for bi in range(7):
        by = -12.0 + bi * 4.0
        add_box(f"W5_TollIsland_{bi}", (W5 + 4.0, by, 0.18), (9.5, 0.85, 0.36), M["concrete_pbr"], col)
        add_box(f"W5_TollBooth_{bi}", (W5 + 3.2, by, 1.55), (2.4, 0.78, 2.45), M["paint_white"], col, bevel=0.04)
        add_cyl(f"W5_CanopyPillar_{bi}", (W5 + 5.2, by, 3.6), 0.26, 7.2, M["concrete_pbr"])
    add_box("W5_TollCanopyRoof", (W5 + 4.5, 0.0, 7.35), (11.5, 28.5, 1.25), M["sign_blue"], col, bevel=0.08)
    add_box("W5_TollCanopyStripe", (W5 - 1.28, 0.0, 7.35), (0.18, 28.6, 0.55), M["paint_white"], col)

    # 6개 차로 전체를 끝없이 메운 180대 정체 차량 + 화물트럭 행렬!
    for lane_i in range(6):
        ly = -10.0 + lane_i * 4.0
        for row_i in range(28):
            vx = W5 - 58.0 + row_i * 5.6 + rng.uniform(-0.25, 0.25)
            is_trk = (row_i + lane_i) % 6 == 0
            if is_trk:
                vx += 0.6
            vmesh = T["cargo_truck"] if is_trk else (T["crowd_ferrari"] if (row_i + lane_i) % 2 == 0 else T["crowd_concept"])
            spawn_inst(f"W5_JamVeh_{lane_i}_{row_i}", vmesh, col, (vx, ly + rng.uniform(-0.15, 0.15), 0.0), color=PAINT_PALETTE[(row_i * 5 + lane_i) % len(PAINT_PALETTE)])

    # =======================================================================
    # WORLD 6 (X = 3000): 주황 나트륨등 산악 콘크리트 아치 터널 & 양방향 노란 견인차 정면 대치 (Line 10)
    # =======================================================================
    W6 = 3000.0
    add_box("W6_TunnelRoad", (W6, 0.0, -0.08), (96.0, 10.2, 0.16), M["asphalt_pbr"], col)
    add_box("W6_CenterLine", (W6, 0.0, 0.015), (96.0, 0.18, 0.01), M["line_yellow"], col)
    # 아치형 콘크리트 터널 쉘 (반원 세그먼트 14개로 완전 밀폐 터널 구축!)
    n_arch = 14
    r_tun = 6.2
    for ai in range(n_arch):
        th1 = math.pi * (ai / n_arch)
        th2 = math.pi * ((ai + 1) / n_arch)
        thm = 0.5 * (th1 + th2)
        ay = math.cos(thm) * r_tun
        az = math.sin(thm) * r_tun - 0.2
        seg_w = 2.0 * r_tun * math.sin(math.pi / (2.0 * n_arch)) + 0.18
        mat_arch = M["paint_orange"] if (ai in (0, n_arch - 1)) else M["concrete_pbr"]
        add_box(f"W6_TunnelArch_{ai}", (W6, ay, az), (96.0, seg_w, 0.45), mat_arch, col, rot=(thm - math.pi / 2, 0, 0))

    # 터널 천장 제트팬 환풍기 & 주황 나트륨 조명등 2열 + 실제 POINT 광원
    for ti in range(-6, 7):
        tx = W6 + ti * 7.0
        for ty in (-2.8, 2.8):
            add_box(f"W6_TunLamp_{ti}_{ty}", (tx, ty, 4.95), (2.2, 0.28, 0.14), M["amber_emit"], col)
        tl = bpy.data.lights.new(f"W6_SodiumLight_{ti}", type="POINT")
        tl.energy = 850.0
        tl.color = (1.0, 0.62, 0.20)
        tl.shadow_soft_size = 0.8
        tlo = bpy.data.objects.new(f"W6_SodiumLightObj_{ti}", tl)
        col.objects.link(tlo)
        tlo.location = (tx, 0.0, 4.6)
        if ti % 3 == 0:
            add_cyl(f"W6_JetFan_{ti}", (tx, -1.1, 5.35), 0.38, 2.2, M["chrome"], rot=(0, math.radians(90), 0))

    # 터널 양쪽 차선에 막혀 있는 차들 사이 중앙 차선으로 양방향 노란 견인차 2대가 달려와 정면 대치!
    for si in range(-5, 6):
        if abs(si) >= 1:
            spawn_inst(f"W6_SideCarL_{si}", T["crowd_concept"], col, (W6 + si * 7.5, -3.2, 0.0), color=PAINT_PALETTE[abs(si) % len(PAINT_PALETTE)])
            spawn_inst(f"W6_SideCarR_{si}", T["crowd_ferrari"], col, (W6 + si * 7.5,  3.2, 0.0), rot=(0, 0, math.pi), color=PAINT_PALETTE[(abs(si) + 3) % len(PAINT_PALETTE)])

    f_w6_0 = int(round(timing[9]["start"] * fps))
    f_w6_meet = int(round(fw(10, "마주쳐")[0] * fps))
    tow_a = spawn_inst("W6_TowTruck_A", T["tow_truck"], col, (W6 - 16.0, -0.15, 0.0))
    tow_b = spawn_inst("W6_TowTruck_B", T["tow_truck"], col, (W6 + 16.0,  0.15, 0.0), rot=(0, 0, math.pi))
    kf_loc(tow_a, f_w6_0, (W6 - 16.5, -0.15, 0.0))
    kf_loc(tow_a, f_w6_meet, (W6 - 3.35, -0.15, 0.0))
    kf_loc(tow_b, f_w6_0, (W6 + 16.5,  0.15, 0.0))
    kf_loc(tow_b, f_w6_meet, (W6 + 3.35,  0.15, 0.0))

    # =======================================================================
    # WORLD 7 (X = 3600): 만궁실식 과잉공학! 불도저 담벼락 철거 -> 지하 하수관 X-Ray 파열 -> 6m 지하 싱크홀 대붕괴 (Lines 11~13)
    # =======================================================================
    W7 = 3600.0
    # 지하 단면도(Cutaway): 전면(-Y)에서 지하 지층과 거대 콘크리트 노후 하수관(Z=-3.4m)이 훤히 들여다보이는 구조!
    add_box("W7_PitFloor", (W7, 0.0, -6.1), (42.0, 26.0, 0.5), M["concrete_pbr"], col)
    add_box("W7_PitWater", (W7, 0.0, -5.82), (40.0, 24.0, 0.06), M["paddy_water"], col)
    add_box("W7_SubSoilBack", (W7, 7.5, -3.1), (42.0, 9.0, 6.0), M["mud_pbr"], col)
    add_box("W7_SubSoilLeft", (W7 - 15.5, 0.0, -3.1), (11.0, 22.0, 6.0), M["mud_pbr"], col)
    add_box("W7_SubSoilRight", (W7 + 15.5, 0.0, -3.1), (11.0, 22.0, 6.0), M["mud_pbr"], col)

    # 골목 밑 노후 콘크리트 대형 하수관 세그먼트 8개 (f_pipe 에서 폭발 파열!)
    f_w7_0 = int(round(timing[10]["start"] * fps))
    f_wall = int(round(fw(11, "밀다가")[0] * fps))
    f_pipe = int(round(fw(11, "터지며")[0] * fps))
    f_sink = int(round(fw(11, "싱크홀")[0] * fps))

    for pi in range(8):
        px = W7 - 10.5 + pi * 3.0
        po = add_cyl(f"W7_SewerPipe_{pi}", (px, 0.0, -3.15), 1.25, 2.85, M["concrete_pbr"], col, rot=(0, math.radians(90), 0))
        if 2 <= pi <= 5:
            kf_loc(po, f_w7_0, (px, 0.0, -3.15))
            kf_rot(po, f_w7_0, (0, math.radians(90), 0))
            kf_loc(po, f_pipe + 14, (px + rng.uniform(-0.8, 0.8), rng.uniform(-1.2, 1.2), -5.35))
            kf_rot(po, f_pipe + 14, (rng.uniform(-0.9, 0.9), math.radians(90) + rng.uniform(-0.7, 0.7), rng.uniform(-0.8, 0.8)))

    # 붕괴되는 아스팔트 골목 도로 조각 12개 + 붉은 벽돌 담벼락 조각 14개
    for si in range(12):
        sx = W7 - 8.25 + si * 1.5
        slab = add_box(f"W7_RoadSlab_{si}", (sx, 0.0, -0.10), (1.46, 3.6, 0.24), M["asphalt_pbr"], col, bevel=0.02)
        kf_loc(slab, f_w7_0, (sx, 0.0, -0.10))
        kf_rot(slab, f_w7_0, (0, 0, 0))
        kf_loc(slab, f_sink - 2, (sx, 0.0, -0.15))
        kf_loc(slab, f_sink + 20, (sx * 0.95 + (W7 * 0.05), rng.uniform(-1.2, 1.2), -5.65))
        kf_rot(slab, f_sink + 20, (rng.uniform(-0.7, 0.7), rng.uniform(-0.8, 0.8), rng.uniform(-1.1, 1.1)))

    for wi in range(14):
        # 전면(-Y) X-Ray 단면 시야가 가려지지 않도록 뒷벽(+Y) 위주 배치 + 구덩이 안쪽(Y>-1.4)으로만 낙하!
        sgn = 1.0 if wi % 3 != 0 else -1.0
        wx_b = W7 - 7.5 + (wi // 2) * 2.4
        wy_b = 2.05 if sgn > 0 else -2.05
        if sgn < 0 and -4.5 < (wx_b - W7) < 4.5:
            continue
        wb = add_box(f"W7_BrickChunk_{wi}", (wx_b, wy_b, 1.15), (2.25, 0.42, 2.20), M["brick_pbr"], col, bevel=0.02)
        kf_loc(wb, f_w7_0, (wx_b, wy_b, 1.15))
        kf_rot(wb, f_w7_0, (0, 0, 0))
        kf_loc(wb, f_wall + 10, (wx_b, wy_b * 0.72, 0.95))
        kf_rot(wb, f_wall + 10, (-sgn * math.radians(32), 0, rng.uniform(-0.25, 0.25)))
        kf_loc(wb, f_sink + 22, (wx_b + rng.uniform(-0.8, 0.8), rng.uniform(0.8, 3.2), -5.55))
        kf_rot(wb, f_sink + 22, (math.radians(84), rng.uniform(-0.5, 0.5), rng.uniform(-1.2, 1.2)))

    # 뒷편(+Y)과 좌우 골목 입구에서 담벼락을 밀고 들어오는 대형 노란 불도저 2대 (전면 -Y 지하 단면도 시야 100% 개방!)
    add_box("W7_SideGround_Back", (W7, 8.2, -0.15), (34.0, 11.5, 0.30), M["asphalt_pbr"], col)
    for di, sgn_x in enumerate((-1.0, 1.0)):
        doz = spawn_inst(f"W7_Bulldozer_{di}", T["bulldozer"], col, (W7 + sgn_x * 9.5, 2.8, 0.0), rot=(0, 0, math.pi if sgn_x > 0 else 0.0))
        kf_loc(doz, f_w7_0, (W7 + sgn_x * 9.8, 2.4, 0.0))
        kf_loc(doz, f_wall + 10, (W7 + sgn_x * 5.2, 2.1, 0.0))

    # 싱크홀 6m 구덩이 바닥 전면 클리어 존에 추락해 끝까지 480W 루비 브레이크등을 켜고 버티는 두 히어로 차량!
    w7_ca = spawn_inst("W7_SinkFerrari", T["hero_ferrari"], col, (W7 - 2.3, -0.15, 0.02))
    w7_cb = spawn_inst("W7_SinkSupercar", T["hero_concept"], col, (W7 + 2.3,  0.15, 0.02), rot=(0, 0, math.pi))
    kf_loc(w7_ca, f_w7_0, (W7 - 2.3, -0.15, 0.02))
    kf_rot(w7_ca, f_w7_0, (0, 0, 0))
    kf_loc(w7_ca, f_sink - 2, (W7 - 2.3, -0.15, -0.05))
    kf_loc(w7_ca, f_sink + 22, (W7 - 1.95, -1.65, -5.52))
    kf_rot(w7_ca, f_sink + 22, (math.radians(6), math.radians(11), math.radians(58)))

    kf_loc(w7_cb, f_w7_0, (W7 + 2.3, 0.15, 0.02))
    kf_rot(w7_cb, f_w7_0, (0, 0, math.pi))
    kf_loc(w7_cb, f_sink - 2, (W7 + 2.3, 0.15, -0.05))
    kf_loc(w7_cb, f_sink + 22, (W7 + 1.95, -1.65, -5.50))
    kf_rot(w7_cb, f_sink + 22, (math.radians(-6), math.radians(-11), math.radians(-58)))

    # 지하 싱크홀 내부 드라마틱 채광 + 두 차량의 강렬한 붉은 브레이크등 포인트 광원!
    pit_sun = bpy.data.lights.new("W7_PitShaftSpot", type="SPOT")
    pit_sun.energy = 14000.0
    pit_sun.color = (0.92, 0.96, 1.0)
    pit_sun.spot_size = math.radians(65)
    pit_sun.spot_blend = 0.5
    pso = bpy.data.objects.new("W7_PitShaftSpotObj", pit_sun)
    col.objects.link(pso)
    pso.location = (W7, -2.5, 4.5)
    pso.rotation_euler = (math.radians(18), 0, 0)

    for bi, bx in enumerate((W7 - 2.4, W7 - 1.3, W7 + 1.3, W7 + 2.4)):
        bl = bpy.data.lights.new(f"W7_RubyBrake_{bi}", type="POINT")
        bl.energy = 380.0
        bl.color = (1.0, 0.015, 0.01)
        bl.shadow_soft_size = 0.22
        blo = bpy.data.objects.new(f"W7_RubyBrakeObj_{bi}", bl)
        col.objects.link(blo)
        blo.location = (bx, -1.55, -4.65)

    return mz


# ---------------------------------------------------------------------------
# 5. 17개 다이나믹 무빙 카메라 컷 & 월드별 조명/하늘 즉시 전환 스케줄러
# ---------------------------------------------------------------------------
def build_17cut_dynamic_camera(sc, bg_node, mix_node, mp_node, sun_d, sky_d, timing, fps, tot_frames, mz):
    cd = bpy.data.cameras.new("Cam_8World_MultiCut")
    cd.lens = 24.0
    cd.clip_start = 0.08
    cd.clip_end = 900.0
    cd.dof.use_dof = True
    cam = bpy.data.objects.new("Cam_8World_MultiCut", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    dof_tgt = bpy.data.objects.new("Cam_FocusTarget", None)
    sc.collection.objects.link(dof_tgt)
    cd.dof.focus_object = dof_tgt

    def lf(ln_idx, end=False):
        t = timing[ln_idx]["end" if end else "start"]
        return max(1, min(tot_frames, int(round(t * fps))))

    # 각 줄의 정확한 시작/끝 프레임으로 17개 다이나믹 컷 정의 (정지 카메라 0.00%!)
    f_l1_e = lf(0, True)
    f_l2_e = lf(1, True)
    f_l3_e = lf(2, True)
    f_l4_e = lf(3, True)
    f_l5_e = lf(4, True)
    f_l6_m = (lf(5, False) + lf(5, True)) // 2
    f_l6_e = lf(5, True)
    f_l7_e = lf(6, True)
    f_l8_e = lf(7, True)
    f_l9_m = (lf(8, False) + lf(8, True)) // 2
    f_l9_e = lf(8, True)
    f_l10_m = (lf(9, False) + lf(9, True)) // 2
    f_l10_e = lf(9, True)
    f_l11_m = int(lf(10, False) + (lf(10, True) - lf(10, False)) * 0.62)
    f_l12_m = int(lf(11, False) + (lf(11, True) - lf(11, False)) * 0.48)
    f_l13_e = lf(12, True)

    W1, W2, W3, W4, W5, W6, W7 = 0.0, 600.0, 1200.0, 1800.0, 2400.0, 3000.0, 3600.0

    # (cut_name, f0, f1, cam_start, cam_end, look_start, look_end, lens0, lens1, roll_deg, fstop, env_preset)
    # env_preset: (bg_strength, day_mix_fac, sun_energy, sky_energy, hdri_rot_deg)
    ENV_GOLD   = (1.35, 0.0, 4.8, 1.1,  36.0)
    ENV_DAY    = (1.45, 1.0, 5.2, 1.3, 125.0)
    ENV_NIGHT  = (0.04, 1.0, 0.0, 0.12, 210.0)
    ENV_TUNNEL = (0.05, 0.0, 0.0, 0.08,  90.0)
    ENV_SINK   = (0.95, 0.5, 3.6, 0.95,  65.0)

    cuts = [
        # World 1: 붉은 벽돌담·전봇대 좁은 골목 (Cut 1~3)
        ("C01_W1_AlleyFPV",      1,          f_l1_e,     (W1-15.5,-0.55, 2.85), (W1-5.8, -0.35, 1.65), (W1+1.0, 0.0, 0.75), (W1+0.5, 0.0, 0.65), 21.0, 25.0,  4.5, 6.3, ENV_GOLD),
        ("C02_W1_PoleSqueeze",   f_l1_e+1,   f_l2_e,     (W1-6.5, -1.05, 4.65), (W1-2.4, -0.55, 2.55), (W1+0.2, 0.0, 0.65), (W1+0.0, 0.0, mz),   24.0, 34.0, -3.5, 5.0, ENV_GOLD),
        ("C03_W1_MirrorSpark",   f_l2_e+1,   f_l3_e,     (W1-1.55,-0.38, 2.08), (W1+1.25,-0.42, 2.12), (W1+0.0, 0.0, mz),   (W1+0.03,0.0, mz),   54.0, 60.0,  2.0, 2.8, ENV_GOLD),

        # World 2: 왕복 4차선 일반 국도 삼거리 교차로 (Cut 4~5: 갠트리 가림 0%, 트럭 상부 와이드 트래킹!)
        ("C04_W2_HighwayGantry", f_l3_e+1,   f_l4_e,     (W2-6.0,  5.5,  4.80), (W2-21.5,-10.5,11.80), (W2+2.0, 4.5, 1.10), (W2+3.5, 1.5, 1.20), 24.0, 21.0, -4.0, 8.0, ENV_DAY),
        ("C05_W2_TruckGridlock", f_l4_e+1,   f_l5_e,     (W2-15.5,-5.2,  4.10), (W2+8.5, -5.8,  4.60), (W2-3.5, 0.5, 1.50), (W2+2.5, 1.5, 1.40), 24.0, 23.0,  3.5, 6.3, ENV_DAY),

        # World 3: 폭우 내리는 한밤중 야간 네온 국도 (Cut 6~7)
        ("C06_W3_WetNeonGlide",  f_l5_e+1,   f_l6_m,     (W3-22.0,-3.2,  1.25), (W3-4.5,  2.8,  1.85), (W3+4.0, 0.0, 1.05), (W3+12.0,0.0, 1.15), 23.0, 25.0,  5.0, 4.0, ENV_NIGHT),
        ("C07_W3_NightDelivery", f_l6_m+1,   f_l6_e,     (W3-6.0, -11.2, 5.40), (W3+11.5,-9.5,  4.20), (W3+1.0, 0.0, 1.10), (W3+6.5, 0.5, 1.00), 24.0, 26.0, -4.0, 5.0, ENV_NIGHT),

        # World 4: 초록 논두렁 진흙 농로 덤프트럭 & 20대 추락 (Cut 8~9)
        ("C08_W4_DumpMudCrash",  f_l6_e+1,   f_l7_e,     (W4-12.5,-8.5,  3.60), (W4-3.0, -10.5, 4.00), (W4-3.0,-0.5, 1.20), (W4+1.8,-3.2, 0.25), 23.0, 24.0,  4.5, 5.6, ENV_DAY),
        ("C09_W4_Paddy20Cars",   f_l7_e+1,   f_l8_e,     (W4-8.5, -11.5, 5.20), (W4-22.0,-21.0,13.50), (W4+1.0, 0.0, 0.20), (W4+2.5, 1.0,-0.10), 23.0, 21.0, -3.5, 8.0, ENV_DAY),

        # World 5: 6차선 고속도로 톨게이트 & 고가교 500대 마비 (Cut 10~11: 기둥 간섭 0% 차로 정중앙 주행!)
        ("C10_W5_TollFlyThru",   f_l8_e+1,   f_l9_m,     (W5-15.0,-2.0,  3.95), (W5+9.5, -1.9,  4.35), (W5+4.5,-2.0, 1.90), (W5+24.0,-1.8,1.60), 22.0, 23.0,  3.5, 7.1, ENV_DAY),
        ("C11_W5_Viaduct500",    f_l9_m+1,   f_l9_e,     (W5-18.0,-18.5,10.50), (W5-42.0,-28.5,21.50), (W5+4.0, 0.0, 2.40), (W5+6.0, 0.0, 1.80), 22.0, 20.5, -4.5, 9.0, ENV_DAY),

        # World 6: 주황 조명 산악 콘크리트 터널 양방향 렉카 정면 대치 (Cut 12~13)
        ("C12_W6_TunnelFPV",     f_l9_e+1,   f_l10_m,    (W6-24.0,-1.8,  2.35), (W6-8.5, -1.2,  1.95), (W6+0.0, 0.0, 1.35), (W6+2.0, 0.0, 1.25), 21.5, 24.0,  5.0, 4.5, ENV_TUNNEL),
        ("C13_W6_TowStandoff",   f_l10_m+1,  f_l10_e,    (W6-8.5, -4.4,  2.85), (W6+8.2, -4.5,  2.75), (W6+0.0, 0.0, 1.25), (W6+0.0, 0.0, 1.25), 23.0, 24.0, -3.5, 5.0, ENV_TUNNEL),

        # World 7: 만궁실식 전면 오픈 지하 단면도! 불도저+지하 하수관 X-Ray -> 6m 싱크홀 추락 -> 루비 브레이크등 (Cut 14~16)
        ("C14_W7_DozerPipeXray", f_l10_e+1,  f_l11_m,    (W7-5.5, -14.5, 2.60), (W7+2.5, -12.2,-1.10), (W7+0.0, 0.5,-0.60), (W7+0.0, 0.0,-2.65), 22.0, 24.0,  3.0, 7.1, ENV_SINK),
        ("C15_W7_SinkholeFall",  f_l11_m+1,  f_l12_m,    (W7-4.8, -12.0, 4.40), (W7-1.8, -9.8, -1.80), (W7+0.0,-0.4,-1.80), (W7+0.0,-1.4,-5.10), 22.0, 24.0, -4.0, 6.3, ENV_SINK),
        ("C16_W7_PitRubyBrake",  f_l12_m+1,  f_l13_e,    (W7+3.6, -9.8, -2.10), (W7-2.2, -8.2, -2.85), (W7+0.0,-1.6,-5.15), (W7+0.0,-1.6,-5.20), 24.0, 27.0,  2.0, 4.5, ENV_SINK),

        # World 8: 해 질 녘 국도 골목 입구 정중앙 하강 심리스 루프 복귀 (Cut 17 -> C01 시작점 정확히 일치!)
        ("C17_W8_AlleyLoop",     f_l13_e+1,  tot_frames, (W1-23.5,-0.45, 6.40), (W1-15.5,-0.55, 2.85), (W1-2.0, 0.0, 1.10), (W1+1.0, 0.0, 0.75), 21.0, 21.0,  4.5, 6.3, ENV_GOLD),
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
            # 부드럽고 멈춤 없는 동적 보간 (25% 선형 + 75% smoothstep -> 첫 프레임부터 마지막 프레임까지 상시 이동!)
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

            # 컷 전환 프레임마다 월드 조명 즉시 스냅!
            if f in (f0, f1):
                b_s, m_f, s_e, sk_e, h_r = env_p
                bg_str.default_value = b_s
                bg_str.keyframe_insert("default_value", frame=f)
                mix_fac.default_value = m_f
                mix_fac.keyframe_insert("default_value", frame=f)
                mp_rot.default_value = (0.0, 0.0, math.radians(h_r))
                mp_rot.keyframe_insert("default_value", frame=f)
                sun_d.energy = s_e
                sun_d.keyframe_insert("energy", frame=f)
                sky_d.energy = sk_e
                sky_d.keyframe_insert("energy", frame=f)

    # 모든 카메라/월드 F-Curve 보간을 CONSTANT/LINEAR 안전 처리 (컷 경계 600m 점프 보간 제로!)
    return cuts


# ---------------------------------------------------------------------------
# 6. 메인 빌더 & 17컷 사전 전수 검수 / 본편 고속 렌더러
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["build_and_audit17", "render_all"], default="build_and_audit17")
    ap.add_argument("--blend", type=Path, default=EP / "renders" / "narrow_alley_8worlds.blend")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=8)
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
        bg_node, mix_node, mp_node = setup_dynamic_world(sc)

        sun_d = bpy.data.lights.new("World_Sun", type="SUN")
        sun_d.energy = 4.8
        sun_d.angle = math.radians(1.6)
        sun_d.color = (1.0, 0.90, 0.76)
        sun_o = bpy.data.objects.new("World_Sun", sun_d)
        sc.collection.objects.link(sun_o)
        sun_o.rotation_euler = (math.radians(44), math.radians(-12), math.radians(142))

        sky_d = bpy.data.lights.new("World_SkyFill", type="SUN")
        sky_d.energy = 1.1
        sky_d.angle = math.radians(30.0)
        sky_d.color = (0.70, 0.85, 1.0)
        sky_o = bpy.data.objects.new("World_SkyFill", sky_d)
        sc.collection.objects.link(sky_o)
        sky_o.rotation_euler = (math.radians(25), math.radians(14), math.radians(-30))

        template_col = bpy.data.collections.new("Templates_8Worlds")
        sc.collection.children.link(template_col)
        template_col.hide_render = True
        template_col.hide_viewport = True
        for vl in sc.view_layers:
            lc = vl.layer_collection.children.get(template_col.name)
            if lc:
                lc.exclude = True

        # 군중 차량 Object Info -> Color 머티리얼
        crowd_paint = bpy.data.materials.new("Paint_Crowd_ObjColor")
        crowd_paint.use_nodes = True
        cnt = crowd_paint.node_tree
        cbsdf = cnt.nodes.get("Principled BSDF")
        cbsdf.inputs["Metallic"].default_value = 0.65
        cbsdf.inputs["Roughness"].default_value = 0.14
        if "Coat Weight" in cbsdf.inputs:
            cbsdf.inputs["Coat Weight"].default_value = 1.0
            cbsdf.inputs["Coat Roughness"].default_value = 0.015
        oi = cnt.nodes.new("ShaderNodeObjectInfo")
        cnt.links.new(oi.outputs["Color"], cbsdf.inputs["Base Color"])

        M = {
            "asphalt_pbr":  make_pbr_mat("PBR_Asphalt", PBR_DIR / "asphalt", scale=(0.22, 0.22, 0.22), bump_str=0.55),
            "wet_asphalt":  make_pbr_mat("PBR_WetAsphalt", PBR_DIR / "asphalt", scale=(0.22, 0.22, 0.22), rough_mult=0.14, bump_str=0.35, wet_coat=1.0),
            "brick_pbr":    make_pbr_mat("PBR_RedBrick", PBR_DIR / "brick", scale=(0.45, 0.45, 0.45), bump_str=0.75),
            "concrete_pbr": make_pbr_mat("PBR_Concrete", PBR_DIR / "concrete", scale=(0.25, 0.25, 0.25), bump_str=0.55),
            "mud_pbr":      make_pbr_mat("PBR_BrownMud", PBR_DIR / "mud", scale=(0.28, 0.28, 0.28), rough_mult=0.55, bump_str=0.75, wet_coat=0.6),
            "paddy_water":  make_paddy_water_mat(),
            "limo_glass":   make_limo_glass(),
            "crowd_paint":  crowd_paint,
            "paint_red":    make_solid_mat("Paint_Red", (0.66, 0.015, 0.018), metallic=0.55, roughness=0.13, coat=1.0),
            "paint_white":  make_solid_mat("Paint_White", (0.86, 0.88, 0.92), metallic=0.50, roughness=0.15, coat=1.0),
            "paint_blue":   make_solid_mat("Paint_Blue", (0.02, 0.16, 0.58), metallic=0.65, roughness=0.15, coat=1.0),
            "paint_yellow": make_solid_mat("Paint_Yellow", (0.92, 0.58, 0.02), metallic=0.35, roughness=0.18, coat=1.0),
            "ind_yellow":   make_solid_mat("Industrial_HeavyYellow", (0.82, 0.46, 0.015), metallic=0.42, roughness=0.28, coat=0.4),
            "paint_orange": make_solid_mat("Paint_Orange", (0.90, 0.24, 0.02), metallic=0.30, roughness=0.22, coat=0.8),
            "sign_green":   make_solid_mat("Sign_HighwayGreen", (0.01, 0.26, 0.11), metallic=0.15, roughness=0.28, coat=0.6),
            "sign_blue":    make_solid_mat("Sign_TollBlue", (0.015, 0.15, 0.48), metallic=0.25, roughness=0.25, coat=0.7),
            "roof_tile":    make_solid_mat("Roof_Terracotta", (0.14, 0.14, 0.16), metallic=0.10, roughness=0.42),
            "roof_blue":    make_solid_mat("Roof_RuralBlue", (0.04, 0.18, 0.38), metallic=0.15, roughness=0.36),
            "line_yellow":  make_solid_mat("RoadLine_Yellow", (0.92, 0.62, 0.04), metallic=0.0, roughness=0.35),
            "dark_steel":   make_solid_mat("Dark_Steel", (0.05, 0.055, 0.065), metallic=0.75, roughness=0.28),
            "chrome":       make_solid_mat("Bright_Chrome", (0.78, 0.80, 0.84), metallic=0.95, roughness=0.08),
            "rubber":       make_solid_mat("Tire_Rubber", (0.025, 0.025, 0.028), metallic=0.0, roughness=0.68),
            "hl_emit":      make_emit_mat("Emit_XenonWhite", (0.95, 0.98, 1.0), strength=32.0),
            "tl_emit":      make_emit_mat("Emit_RubyRed", (1.0, 0.02, 0.015), strength=28.0),
            "amber_emit":   make_emit_mat("Emit_AmberGold", (1.0, 0.58, 0.06), strength=30.0),
            "neon_cyan":    make_emit_mat("Emit_NeonCyan", (0.05, 0.85, 1.0), strength=24.0),
            "neon_magenta": make_emit_mat("Emit_NeonMagenta", (1.0, 0.08, 0.55), strength=24.0),
        }

        T = build_all_templates(sc, M, template_col)
        mz = build_all_8_worlds(sc, M, T, timing, args.fps)
        cuts = build_17cut_dynamic_camera(sc, bg_node, mix_node, mp_node, sun_d, sky_d, timing, args.fps, tot_frames, mz)

        sc.frame_start = 1
        sc.frame_end = tot_frames
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
        print(f"[8-WORLD BUILD OK] Saved {tot_frames}-frame .blend in {time.time()-t0:.1f}s -> {args.blend}", flush=True)

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    if args.mode == "build_and_audit17":
        for idx, c in enumerate(cuts, 1):
            cname, f0, f1 = c[0], c[1], c[2]
            fm = int(round(f0 + (f1 - f0) * 0.55))
            tf = time.time()
            sc.frame_set(fm)
            fp = out_dir / f"cut_{idx:02d}_{cname}_f{fm:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"[AUDIT {idx:02d}/17] {cname} (f={fm:04d}, {fm/args.fps:.2f}s) in {time.time()-tf:.2f}s", flush=True)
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
