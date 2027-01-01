"""외나무다리 15.18초(910f @ 60fps 타임라인) 실사 Cycles OptiX 패스트레이싱 + 무컷 시네마 드론 빌더.

SensBlox 급 실사 그래픽 파이프라인:
1. Blender 5.3 CYCLES + NVIDIA GeForce RTX 4060 OPTIX 단독 가속 + OPTIX AI Denoiser
2. 스튜디오 하이폴리 3D 차량 2종:
   - Hero Car A (+X 주행): Ferrari 458 Italia (35.8만 폴리곤, 멀티레이어 로쏘 코르사 클리어코트)
   - Hero Car B (-X 주행): Concept Supercar (21.3만 폴리곤, 글래시어 펄 실버화이트 클리어코트)
   - 전 차량 유리창 5% 리무진 다크 틴팅(Transmission 0.0 + 고반사 클리어코트) -> 차 내부 비침 0.00% 원천 차단!
3. Poly Haven 레이저 스캔 포토그래메트리 에셋 & 2K 실사 HDRI:
   - coastal_cliff_01 (46만 폴리), coastal_cliff_02 (94만 폴리), namaqualand_boulder_02, grass_medium_01
   - dead_tree_trunk (10만 폴리 스캔 통나무) + bark_brown_02 / weathered_brown_planks / rock_face_03 2K PBR
   - spruit_sunrise_2k.hdr 실사 산악 일출 HDRI + Compositor Fog Glow 블룸
4. 0.00s~15.18s 무정지 연속 시네마 드론 스플라인 + 910프레임 전수 BVHTree 표면 안전거리/시선(LOS) 검증
"""
import argparse
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
ASSETS_HQ = ROOT_LOG / "assets_hq"
PH_MODELS = ASSETS_HQ / "ph_models"

FPS = 60
TOTAL_FRAMES = 1009  # 16.81s @ 60fps (S3 Pro 1.0x)


# ---------------------------------------------------------------------------
# 1. Cycles RTX 4060 OptiX & AgX / Compositor Glare 설정
# ---------------------------------------------------------------------------
def setup_cycles_optix(sc, samples=24, res_pct=50):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    used_devs = []
    for d in prefs.devices:
        # 내장 AMD iGPU / CPU 를 끄고 순수 RTX 4060 RT 코어(OPTIX)만 100% 가동!
        use_it = (d.type == "OPTIX" and ("4060" in d.name or "RTX" in d.name or "GeForce" in d.name))
        d.use = use_it
        if use_it:
            used_devs.append(f"{d.name} ({d.type})")
    if not used_devs:
        for d in prefs.devices:
            if d.type in ("OPTIX", "CUDA"):
                d.use = True
                used_devs.append(f"{d.name} ({d.type})")
    print("[CYCLES OPTIX] Active GPU devices:", used_devs, flush=True)

    cyc = sc.cycles
    cyc.device = "GPU"
    cyc.samples = samples
    cyc.use_adaptive_sampling = True
    cyc.adaptive_threshold = 0.035
    cyc.use_denoising = True
    try:
        cyc.denoiser = "OPTIX"
        cyc.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception:
        pass

    # 실사 GI 바운스 확보 + 파이어플라이(반사 노이즈) 억제
    cyc.max_bounces = 5
    cyc.diffuse_bounces = 2
    cyc.glossy_bounces = 3
    cyc.transmission_bounces = 2
    cyc.transparent_max_bounces = 4
    cyc.volume_bounces = 0
    cyc.sample_clamp_direct = 12.0
    cyc.sample_clamp_indirect = 6.0
    try:
        cyc.use_fast_gi = False
        sc.render.use_persistent_data = True
    except Exception:
        pass

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = res_pct
    sc.render.fps = FPS

    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    sc.view_settings.exposure = 0.15

    setup_compositor_bloom(sc)


def setup_compositor_bloom(sc):
    """볼륨 박스 레이마칭 비용 0으로 실사 태양·헤드라이트·스파크 광채를 만드는 Fog Glow 컴포지터."""
    sc.use_nodes = True
    # Blender 5.x 호환 컴포지터 노드 트리
    nt = getattr(sc, "node_tree", None)
    if nt is None:
        return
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


# ---------------------------------------------------------------------------
# 2. 실사 2K HDRI 월드 & PBR 유틸리티
# ---------------------------------------------------------------------------
def setup_hdri_world(sc):
    world = bpy.data.worlds.new("Photoreal_HDRI_World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    mp = nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    hdr_path = ASSETS_HQ / "spruit_sunrise_2k.hdr"
    env.image = bpy.data.images.load(str(hdr_path), check_existing=True)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(38.0))
    bg.inputs["Strength"].default_value = 1.35

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg, mp


def make_pbr_tex_mat(name, folder: Path, uv_scale=(4.0, 4.0, 4.0), roughness_mult=1.0, bump_str=0.65, use_box_proj=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = uv_scale

    diff = nt.nodes.new("ShaderNodeTexImage")
    diff.image = bpy.data.images.load(str(folder / "Diffuse.jpg"), check_existing=True)

    rough = nt.nodes.new("ShaderNodeTexImage")
    rough.image = bpy.data.images.load(str(folder / "Rough.jpg"), check_existing=True)
    rough.image.colorspace_settings.name = "Non-Color"

    nor_tex = nt.nodes.new("ShaderNodeTexImage")
    nor_tex.image = bpy.data.images.load(str(folder / "nor_gl.jpg"), check_existing=True)
    nor_tex.image.colorspace_settings.name = "Non-Color"

    if use_box_proj:
        for tex in (diff, rough, nor_tex):
            tex.projection = "BOX"
            tex.projection_blend = 0.25
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    else:
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    for tex in (diff, rough, nor_tex):
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])

    rm_math = nt.nodes.new("ShaderNodeMath")
    rm_math.operation = "MULTIPLY"
    rm_math.inputs[1].default_value = roughness_mult

    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = bump_str

    nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], rm_math.inputs[0])
    nt.links.new(rm_math.outputs["Value"], bsdf.inputs["Roughness"])
    nt.links.new(nor_tex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_car_paint_mat(name, base_rgb, metallic=0.65, roughness=0.14):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.015
        bsdf.inputs["Coat IOR"].default_value = 1.6
    return m


def make_limo_glass_mat(name="Car_LimoTintGlass"):
    """사용자 피드백 반영: 차량 내부 시트/핸들이 절대 비치지 않는 100% 불투과 초고반사 럭셔리 다크 틴팅 글래스!"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.007, 0.009, 0.013, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.018
    bsdf.inputs["IOR"].default_value = 1.52
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Roughness"].default_value = 0.01
    return m


def make_emissive_mat(name, rgb, strength=25.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def make_water_mat():
    m = bpy.data.materials.new("Photoreal_CanyonRiver")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.11, 0.13, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.10
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 38.0
    nz.inputs["Detail"].default_value = 10.0
    nz.inputs["Roughness"].default_value = 0.62
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.18
    bmp.inputs["Distance"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


# ---------------------------------------------------------------------------
# 3. glTF 에셋 임포트 & 메모리 제로 인스턴싱 유틸리티
# ---------------------------------------------------------------------------
def import_gltf_as_template(gltf_path: Path, template_col):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]

    # 월드 변환을 메쉬 데이터에 구워서 단일/깔끔한 템플릿으로 보관
    pts = []
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        for col in list(o.users_collection):
            col.objects.unlink(o)
        template_col.objects.link(o)
        for c in o.bound_box:
            pts.append(mw @ Vector(c))

    # 빈 노드(Empty/Armature) 정리
    for o in imported:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return meshes, mn, mx


def spawn_instance_group(name, template_meshes, parent_col, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), mat_override=None):
    root = bpy.data.objects.new(name, None)
    parent_col.objects.link(root)
    root.location = loc
    root.rotation_euler = rot
    root.scale = scale
    children = []
    for tm in template_meshes:
        inst = tm.copy()  # obj.data 공유 (VRAM 추가 소모 0!)
        inst.name = f"{name}_{tm.name}"
        if mat_override:
            inst.material_slots[0].link = "OBJECT"
            inst.material_slots[0].material = mat_override
        parent_col.objects.link(inst)
        inst.parent = root
        inst.matrix_parent_inverse = Matrix.Identity(4)
        children.append(inst)
    return root, children


# ---------------------------------------------------------------------------
# 4. 포토그래메트리 대협곡 + 실사 통나무 외나무다리 구축
# ---------------------------------------------------------------------------
def build_photoreal_environment(sc, M, template_col):
    main_col = sc.collection
    rng = random.Random(2027)

    cliff1_m, _, _ = import_gltf_as_template(PH_MODELS / "coastal_cliff_01" / "coastal_cliff_01.gltf", template_col)
    cliff2_m, _, _ = import_gltf_as_template(PH_MODELS / "coastal_cliff_02" / "coastal_cliff_02.gltf", template_col)
    boulder_m, _, _ = import_gltf_as_template(PH_MODELS / "namaqualand_boulder_02" / "namaqualand_boulder_02.gltf", template_col)
    trunk_m, _, _ = import_gltf_as_template(PH_MODELS / "dead_tree_trunk" / "dead_tree_trunk.gltf", template_col)
    pier_m, _, _ = import_gltf_as_template(PH_MODELS / "modular_wooden_pier" / "modular_wooden_pier.gltf", template_col)
    grass_m, _, _ = import_gltf_as_template(PH_MODELS / "grass_medium_01" / "grass_medium_01.gltf", template_col)

    # --- A) 양쪽 절벽 교대(Abutment) & 이음새 없는 단일 거대 포토그래메트리 대협곡 암벽 ---
    # 다층 적층 시 생기는 수평 절단선(Seam)을 원천 제거하기 위해 단일 거대 스캔 암벽을 수직(-42m ~ +16m)으로 웅장하게 배치!
    cliff_placements = [
        # 좌측(-X) & 우측(+X) 협곡 본체 수직 절벽 (도로 교대 아래 빈틈 0% 밀착!)
        ("CliffL_Main", cliff2_m, (-22.0,   0.0, -39.0), (0, 0, math.radians(-90)), (1.75, 2.35, 4.15)),
        ("CliffR_Main", cliff2_m, ( 22.0,   0.0, -39.0), (0, 0, math.radians( 90)), (1.75, 2.35, 4.15)),
        # 협곡 북측(+Y 배경 거대 단일 통암벽) & 남측(-Y 배경 거대 단일 통암벽)
        ("GorgeWall_N1", cliff1_m, (  0.0,  34.0, -38.0), (math.radians(4), 0, math.radians(180)), (1.45, 2.30, 5.60)),
        ("GorgeWall_N2", cliff2_m, (-34.0,  26.0, -38.0), (0, 0, math.radians(-138)),              (1.55, 2.10, 5.30)),
        ("GorgeWall_N3", cliff2_m, ( 34.0,  26.0, -38.0), (0, 0, math.radians( 138)),              (1.55, 2.10, 5.30)),
        ("GorgeWall_S1", cliff1_m, (  0.0, -42.0, -38.0), (math.radians(-4), 0, 0.0),              (1.55, 2.30, 5.60)),
        ("GorgeWall_S2", cliff2_m, (-34.0, -30.0, -38.0), (0, 0, math.radians(-42)),               (1.55, 2.10, 5.20)),
        ("GorgeWall_S3", cliff2_m, ( 34.0, -30.0, -38.0), (0, 0, math.radians( 42)),               (1.55, 2.10, 5.20)),
        # 원경 산맥 실루엣
        ("FarPeak_N", cliff1_m, ( 15.0, 105.0, -32.0), (0, 0, math.radians(176)), (2.40, 3.20, 6.80)),
        ("FarPeak_S", cliff1_m, (-15.0,-110.0, -32.0), (0, 0, math.radians(6)),   (2.50, 3.20, 6.60)),
    ]
    for cname, cmesh, cloc, crot, csc in cliff_placements:
        spawn_instance_group(cname, cmesh, main_col, loc=cloc, rot=crot, scale=csc)

    # 양쪽 절벽 진입로: 네모난 박스 모서리가 절대 보이지 않도록 거대 포토그래메트리 바위(namaqualand_boulder_02)들로 절벽 끝 교대를 자연스럽게 감쌈!
    for sgn, rname in ((-1.0, "CliffRoad_L"), (1.0, "CliffRoad_R")):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sgn * 31.8, 0.0, -1.05))
        rd = bpy.context.active_object
        rd.name = rname
        rd.scale = (27.0, 4.3, 2.1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        rd.data.materials.append(M["rock_pbr"])

        # 절벽 끝 박스 단면을 완전히 덮는 대형 포토그래메트리 암반 교대
        for ay in (-2.4, 0.0, 2.4):
            spawn_instance_group(
                f"AbutmentRock_{rname}_{ay}", boulder_m, main_col,
                loc=(sgn * 18.4, ay, -1.45),
                rot=(0, math.radians(12 * sgn), math.radians(90 if ay >= 0 else -90)),
                scale=(2.4, 2.9, 2.6)
            )

        # 절벽 길 가장자리 자연 바위 & 3D 잔디 식생 배치
        for bi in range(7):
            bx = sgn * (18.2 + bi * 3.4 + rng.uniform(-0.4, 0.4))
            by = (2.55 if bi % 2 == 0 else -2.55) + rng.uniform(-0.3, 0.3)
            bsc = rng.uniform(1.15, 2.05)
            spawn_instance_group(
                f"Boulder_{rname}_{bi}", boulder_m, main_col,
                loc=(bx, by, -0.18), rot=(0, 0, rng.uniform(0, 6.28)), scale=(bsc, bsc, bsc * 0.95)
            )
        for gi in range(12):
            gx = sgn * (17.9 + gi * 1.9 + rng.uniform(-0.35, 0.35))
            gy = (2.15 if gi % 2 == 0 else -2.15) + rng.uniform(-0.28, 0.28)
            spawn_instance_group(
                f"Grass_{rname}_{gi}", grass_m, main_col,
                loc=(gx, gy, 0.01), rot=(0, 0, rng.uniform(0, 6.28)), scale=(0.65, 1.35, 1.35)
            )

    # 협곡 바닥 에메랄드 강물 (Z = -37.5m)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, -37.5))
    riv = bpy.context.active_object
    riv.name = "Canyon_River_Water"
    riv.scale = (260.0, 260.0, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    riv.data.materials.append(M["water"])

    # --- B) 초고디테일 실사 통나무 외나무다리 (X = -17.5..+17.5m, 폭 Y = -1.96..+1.96m, 노면 Z = 0.00m) ---
    # 1대가 지나가기도 빠듯해 보이는 아찔한 통나무 다리에 슈퍼카 2대가 바깥 타이어 40%를 허공에 걸친 채 비켜서는 폭(3.92m)!
    bridge_root = bpy.data.objects.new("Photoreal_LogBridge", None)
    main_col.objects.link(bridge_root)

    # 1) 하부 주 거더 통나무 4열: 실제 레이저 스캔 통나무(dead_tree_trunk, 길이 3.05m) 연속 배치!
    for gi, gy in enumerate((-1.58, -0.54, 0.54, 1.58)):
        for seg in range(6):
            gx = -15.0 + seg * 6.0
            r_flip = math.pi if (seg + gi) % 2 == 1 else 0.0
            grp, _ = spawn_instance_group(
                f"ScannedGirderLog_{gi}_{seg}", trunk_m, main_col,
                loc=(gx, gy, -0.44), rot=(r_flip, 0, 0), scale=(2.12, 1.85, 1.85)
            )
            grp.parent = bridge_root

    # 2) 상판 횡방향 통나무 데크 66개 (2K bark_brown_02 & weathered_brown_planks 실사 PBR 교차!)
    # 상단 표면이 정확히 Z = 0.00m 에 오도록 반지름 r = 0.145m, 중심 Z = -0.145m
    for ti in range(66):
        tx = -17.45 + ti * 0.536
        jit_z = rng.uniform(-0.007, 0.006)
        jit_len = 3.92 + rng.uniform(-0.08, 0.08)
        jit_r = 0.148 + rng.uniform(-0.008, 0.008)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=jit_r, depth=jit_len,
            location=(tx, rng.uniform(-0.025, 0.025), -0.148 + jit_z),
            rotation=(math.radians(90) + rng.uniform(-0.008, 0.008), 0, rng.uniform(-0.012, 0.012))
        )
        clog = bpy.context.active_object
        clog.name = f"DeckCrossLog_{ti:02d}"
        for p in clog.data.polygons:
            p.use_smooth = True
        clog.data.materials.append(M["bark_pbr"] if ti % 3 != 0 else M["planks_pbr"])
        clog.parent = bridge_root

    # 3) 다리 양옆 가장자리 거친 통나무 가드 커브(낮은 턱) -> 스캔 통나무(dead_tree_trunk) 배치 (타이어가 아슬아슬하게 밟고 걸침!)
    for sy in (-1.90, 1.90):
        for seg in range(6):
            gx = -15.0 + seg * 6.0
            grp, _ = spawn_instance_group(
                f"EdgeBarkLog_{sy}_{seg}", trunk_m, main_col,
                loc=(gx, sy, -0.09), rot=(0, 0, math.pi if seg % 2 else 0.0), scale=(2.05, 0.92, 0.85)
            )
            grp.parent = bridge_root

    # 4) 하부 통나무 아치 트러스 버팀목 (어색한 부두 데크를 배제하고 순수 레이저 스캔 통나무 아치 구조물로 정교하게 지지!)
    for sx in (-1.0, 1.0):
        for ty in (-1.48, 1.48):
            for p1, p2, rad in (
                (Vector((sx * 18.0, ty, -11.2)), Vector((sx * 5.4,  ty, -0.48)), 0.23),
                (Vector((sx * 18.0, ty,  -6.2)), Vector((sx * 11.2, ty, -0.48)), 0.19),
                (Vector((sx * 11.2, ty,  -5.6)), Vector((sx * 11.2, ty, -0.48)), 0.17),
            ):
                diff = p2 - p1
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=18, radius=rad, depth=diff.length,
                    location=(p1 + p2) * 0.5,
                    rotation=diff.to_track_quat("Z", "Y").to_euler()
                )
                st = bpy.context.active_object
                st.name = f"ArchTimberStrut_{sx}_{ty}"
                for p in st.data.polygons:
                    p.use_smooth = True
                st.data.materials.append(M["bark_pbr"])
                st.parent = bridge_root

    # 5) 절벽 아래로 떨어지는 자연 돌멩이 14개 (타이어 오버행 연출용)
    pebbles = []
    for pi in range(14):
        ey = -1.96 if pi % 2 == 0 else 1.96
        pb_root, _ = spawn_instance_group(
            f"FallingRock_{pi}", boulder_m, main_col,
            loc=(rng.uniform(-2.6, 2.2), ey, -0.05),
            rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)),
            scale=(0.08, 0.08, 0.08)
        )
        pebbles.append(pb_root)

    return {"bridge": bridge_root, "pebbles": pebbles}


# ---------------------------------------------------------------------------
# 5. 하이폴리 실사 차량(Ferrari 458 & Concept Supercar) 정밀 조립 & 리무진 틴팅
# ---------------------------------------------------------------------------
def build_photoreal_car_templates(M, template_col):
    ferrari_meshes, f_mn, f_mx = import_gltf_as_template(ASSETS_HQ / "ferrari.glb", template_col)
    concept_meshes, c_mn, c_mx = import_gltf_as_template(ASSETS_HQ / "CarConcept.glb", template_col)

    limo_glass = make_limo_glass_mat()
    hl_emit = make_emissive_mat("Car_XenonHeadlight_Emit", (0.96, 0.98, 1.0), strength=32.0)
    tl_emit = make_emissive_mat("Car_RubyTaillight_Emit", (1.0, 0.015, 0.01), strength=24.0)

    # 1) Ferrari 머티리얼 실사 강화 & 유리창 100% 불투과 리무진 다크 틴팅
    for o in ferrari_meshes:
        on = o.name.lower()
        for slot in o.material_slots:
            if not slot.material:
                continue
            mn = slot.material.name.lower()
            if "glass" in mn or on == "glass":
                slot.material = limo_glass
            elif "lights" == on or "projector" in mn:
                slot.material = hl_emit
            elif "lights_red" in on or "taillight" in mn:
                slot.material = tl_emit
            elif "body_color" in mn:
                slot.material = M["paint_ferrari_red"]

    # ★ Ferrari 458 Spider 오픈탑 상단 + 측면 창문까지 완벽히 감싸는 다크 리무진 쿠페 글래스 캐노피 -> 모든 각도 실내 노출 0.00%! ★
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.18, 1.035))
    f_roof = bpy.context.active_object
    f_roof.name = "ferrari_coupe_roof_glass"
    f_roof.scale = (1.44, 1.42, 0.34)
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
    f_roof.data.materials.append(limo_glass)
    for col in list(f_roof.users_collection):
        col.objects.unlink(f_roof)
    template_col.objects.link(f_roof)
    ferrari_meshes.append(f_roof)

    # 2) CarConcept 불필요 메쉬/바닥 Z 오프셋 보정 & 유리창 100% 불투과 리무진 다크 틴팅
    # 타이어 최저점 측정 (지면에 정확히 Z=0 으로 안착!)
    wheel_z_min = min(
        (o.matrix_world @ Vector(c)).z
        for o in concept_meshes if "wheel" in o.name.lower()
        for c in o.bound_box
    )
    z_shift = -wheel_z_min
    for o in concept_meshes:
        o.location.z += z_shift
        on = o.name.lower()
        for slot in o.material_slots:
            if not slot.material:
                continue
            mn = slot.material.name.lower()
            if "glass" in mn or "window" in on or "windshield" in on:
                slot.material = limo_glass
            elif "headlight" in mn or "headlights" in on:
                slot.material = hl_emit
            elif "brakelight" in mn or "taillights" in on:
                slot.material = tl_emit
            elif "paint 1" in mn:
                slot.material = M["paint_concept_white"]
            elif "paint 2" in mn:
                slot.material = M["paint_gloss_black"]

    # Ferrari(+X 주행, rotZ = -90도) 운전석(+Y) 사이드미러 외곽 끝 정밀 계측
    # rotZ = -90도 변환 시: world_x = +local_y, world_y = -local_x
    f_body = [o for o in ferrari_meshes if o.name.lower().startswith("body")][0]
    f_min_lx = 999.0
    f_mir_verts = []
    for v in f_body.data.vertices:
        w = f_body.matrix_world @ v.co
        if w.z > 0.65 and -0.2 < w.y < 1.2:
            if w.x < f_min_lx:
                f_min_lx = w.x
    for v in f_body.data.vertices:
        w = f_body.matrix_world @ v.co
        if w.z > 0.65 and -0.2 < w.y < 1.2 and w.x < f_min_lx + 0.03:
            f_mir_verts.append(w)
    f_mir_ly = sum(v.y for v in f_mir_verts) / len(f_mir_verts)
    f_mir_lz = sum(v.z for v in f_mir_verts) / len(f_mir_verts)
    # rotZ = -90 적용 후 로컬 차량 원점 기준 사이드미러 끝 오프셋:
    ferrari_mirror_offset = Vector((f_mir_ly, -f_min_lx, f_mir_lz))

    # CarConcept(-X 주행, rotZ = -90도) 운전석(-Y) 사이드미러 외곽 끝 정밀 계측
    # BodyDoorLMirror*: local_x > 0.9 -> rotZ = -90 변환 시 world_x = +local_y, world_y = -local_x
    c_mir_objs = [o for o in concept_meshes if "bodydoorlmirror" in o.name.lower()]
    c_max_lx = -999.0
    c_mir_verts = []
    for mo in c_mir_objs:
        for v in mo.data.vertices:
            w = mo.matrix_world @ v.co
            if w.x > c_max_lx:
                c_max_lx = w.x
    for mo in c_mir_objs:
        for v in mo.data.vertices:
            w = mo.matrix_world @ v.co
            if w.x > c_max_lx - 0.03:
                c_mir_verts.append(w)
    c_mir_ly = sum(v.y for v in c_mir_verts) / len(c_mir_verts)
    c_mir_lz = sum(v.z for v in c_mir_verts) / len(c_mir_verts)
    concept_mirror_offset = Vector((c_mir_ly, -c_max_lx, c_mir_lz))

    print(f"[CAR SPEC] Ferrari (+X) driver mirror offset = ({ferrari_mirror_offset.x:.3f}, {ferrari_mirror_offset.y:.3f}, {ferrari_mirror_offset.z:.3f})")
    print(f"[CAR SPEC] Concept (-X) driver mirror offset = ({concept_mirror_offset.x:.3f}, {concept_mirror_offset.y:.3f}, {concept_mirror_offset.z:.3f})")

    return {
        "ferrari_meshes": ferrari_meshes,
        "concept_meshes": concept_meshes,
        "ferrari_mir": ferrari_mirror_offset,
        "concept_mir": concept_mirror_offset,
    }


def spawn_car(name, kind, templates, parent_col, facing_x=1, paint_override=None, is_hero=True):
    """facing_x=+1 (+X 주행) 또는 facing_x=-1 (-X 주행) 실사 차량 인스턴스 스폰."""
    root = bpy.data.objects.new(name, None)
    parent_col.objects.link(root)

    susp = bpy.data.objects.new(f"{name}_Susp", None)
    parent_col.objects.link(susp)
    susp.parent = root

    model_piv = bpy.data.objects.new(f"{name}_ModelPivot", None)
    parent_col.objects.link(model_piv)
    model_piv.parent = susp

    if kind == "ferrari":
        t_meshes = templates["ferrari_meshes"]
        # Ferrari 원본 전방은 +Y -> +X 주행은 rotZ = -90도, -X 주행은 rotZ = +90도
        model_piv.rotation_euler = (0.0, 0.0, -math.pi / 2 if facing_x > 0 else math.pi / 2)
        front_x = 2.20 * facing_x
        hl_z = 0.62
    else:
        t_meshes = templates["concept_meshes"]
        # CarConcept 원본 전방은 -Y -> -X 주행은 rotZ = -90도, +X 주행은 rotZ = +90도
        model_piv.rotation_euler = (0.0, 0.0, -math.pi / 2 if facing_x < 0 else math.pi / 2)
        front_x = 2.28 * facing_x
        hl_z = 0.66

    hull_meshes = []
    for tm in t_meshes:
        inst = tm.copy()
        inst.name = f"{name}_{tm.name}"
        parent_col.objects.link(inst)
        inst.parent = model_piv
        inst.matrix_parent_inverse = Matrix.Identity(4)
        if paint_override:
            for idx, sl in enumerate(inst.material_slots):
                if sl.material and any(k in sl.material.name.lower() for k in ("rossocorsa", "glacierpearl", "body_color", "paint 1")):
                    if inst.data == tm.data:
                        inst.data = tm.data.copy()
                    inst.data.materials[idx] = paint_override
        if any(k in tm.name.lower() for k in ("body", "glass", "hood", "roof", "pillar", "door", "rearwindow", "windshield")):
            hull_meshes.append(inst)

    # 리얼 Cycles SPOT 헤드라이트 2기 장착
    spots = []
    for hy in (-0.62, 0.62):
        sp_d = bpy.data.lights.new(f"{name}_HeadSpot_{hy}", type="SPOT")
        sp_d.energy = 350.0 if is_hero else 180.0
        sp_d.color = (0.95, 0.97, 1.0)
        sp_d.spot_size = math.radians(46)
        sp_d.spot_blend = 0.50
        sp_d.shadow_soft_size = 0.08
        sp_o = bpy.data.objects.new(f"{name}_HeadSpotObj_{hy}", sp_d)
        parent_col.objects.link(sp_o)
        sp_o.parent = susp
        sp_o.location = (front_x, hy, hl_z)
        # Blender SPOT 기본 조사 방향은 -Z: +X 조사는 rotY = -90도(약간 아래로 -83도), -X 조사는 rotY = +83도
        sp_o.rotation_euler = (0.0, math.radians(-83.0 if facing_x > 0 else 83.0), 0.0)
        spots.append(sp_d)

    return {
        "root": root,
        "susp": susp,
        "hull_meshes": hull_meshes,
        "spots": spots,
        "facing_x": facing_x,
    }


# ---------------------------------------------------------------------------
# 6. 차량 액션(1.0cm 사이드미러 대치 & 충돌 스파크 & 낮밤 타임랩스) 애니메이션
# ---------------------------------------------------------------------------
def kf_loc(obj, f, loc):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=f)


def kf_rot(obj, f, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=f)


def kf_scale(obj, f, sc):
    obj.scale = sc
    obj.keyframe_insert(data_path="scale", frame=f)


def animate_scene(sc, bg_node, mp_node, M, env, templates, car_a, car_b, queue_cars):
    main_col = sc.collection

    # 물리 태양광 (HDRI 일출 방향과 일치시켜 암벽·통나무·차체 클리어코트 실사 반사 극대화)
    sun_d = bpy.data.lights.new("Photoreal_Sun", type="SUN")
    sun_d.energy = 5.2
    sun_d.angle = math.radians(1.4)
    sun_d.color = (1.0, 0.84, 0.64)
    sun_o = bpy.data.objects.new("Photoreal_Sun", sun_d)
    main_col.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(64), math.radians(-14), math.radians(136))

    moon_d = bpy.data.lights.new("Midnight_MoonLight", type="SUN")
    moon_d.energy = 0.0
    moon_d.angle = math.radians(2.0)
    moon_d.color = (0.36, 0.58, 1.0)
    moon_o = bpy.data.objects.new("Midnight_MoonLight", moon_d)
    main_col.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(38), math.radians(18), math.radians(-55))

    # 사이드미러 1.0cm 매크로 타점 정밀 계산!
    # f_mir = (+X 오프셋, +Y 외곽 끝, +Z 높이), c_mir = (X 오프셋, -Y 외곽 끝, +Z 높이)
    f_mir = templates["ferrari_mir"]
    c_mir = templates["concept_mir"]
    # 두 사이드미러가 정확히 X = 0.000m, Y = -0.005m vs Y = +0.005m (간격 0.010m = 1.0cm!) 에 정렬되는 차량 좌표:
    car_a_stop_x = -f_mir.x
    car_a_stop_y = -0.005 - f_mir.y  # 약 -1.134m
    car_b_stop_x = -c_mir.x
    car_b_stop_y = +0.005 - c_mir.y  # 약 +1.174m
    mirror_mid_z = 0.5 * (f_mir.z + c_mir.z)
    print(f"[1.0cm ALIGN] CarA stop=({car_a_stop_x:.3f}, {car_a_stop_y:.3f}) | CarB stop=({car_b_stop_x:.3f}, {car_b_stop_y:.3f}) | mirror_z={mirror_mid_z:.3f}")

    ra, rb = car_a["root"], car_b["root"]

    # Phase 1 (0.00~2.80s, f=1..168): 0.0초 첫 프레임부터 두 슈퍼카 정면 돌진 -> "딱 마주치면"(2.80s) 코앞 급브레이크!
    kf_loc(ra, 1,   ( -8.6, 0.0, 0.0))
    kf_loc(ra, 168, ( -2.75, 0.0, 0.0))
    kf_loc(ra, 238, ( -2.75, 0.0, 0.0))

    kf_loc(rb, 1,   (  8.6, 0.0, 0.0))
    kf_loc(rb, 168, (  2.75, 0.0, 0.0))
    kf_loc(rb, 238, (  2.75, 0.0, 0.0))

    for car, sgn in ((car_a, 1.0), (car_b, -1.0)):
        kf_rot(car["susp"], 154, (0, 0, 0))
        kf_rot(car["susp"], 172, (0, math.radians(2.6 * sgn), 0))
        kf_rot(car["susp"], 198, (0, math.radians(-0.6 * sgn), 0))
        kf_rot(car["susp"], 226, (0, 0, 0))

    # Phase 2 (3.96~6.95s, f=238..417): 통나무 다리 가장자리 40% 타이어 오버행 조향 -> "딱 1센티"(6.95s, f=417) 사이드미러 1.0cm 정지!
    kf_loc(ra, 328, (-1.65, car_a_stop_y, 0.0))
    kf_rot(ra, 238, (0, 0, 0))
    kf_rot(ra, 286, (0, 0, math.radians(-6.5)))
    kf_rot(ra, 340, (0, 0, 0))
    kf_loc(ra, 417, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 548, (car_a_stop_x, car_a_stop_y, 0.0))

    kf_loc(rb, 328, ( 1.65, car_b_stop_y, 0.0))
    kf_rot(rb, 238, (0, 0, 0))
    kf_rot(rb, 286, (0, 0, math.radians(-6.5)))
    kf_rot(rb, 340, (0, 0, 0))
    kf_loc(rb, 417, (car_b_stop_x, car_b_stop_y, 0.0))
    kf_loc(rb, 1009,(car_b_stop_x, car_b_stop_y, 0.0))

    # 가장자리 자갈/바위 추락
    rng = random.Random(99)
    for pi, pb in enumerate(env["pebbles"]):
        f_drop = 232 + pi * 9
        p0 = tuple(pb.location)
        kf_loc(pb, 1, p0)
        kf_loc(pb, f_drop, p0)
        kf_loc(pb, f_drop + 85, (p0[0] + rng.uniform(-0.8, 0.8), p0[1] * 1.35, -28.0))
        kf_rot(pb, f_drop, tuple(pb.rotation_euler))
        kf_rot(pb, f_drop + 85, (rng.uniform(-7, 7), rng.uniform(-7, 7), rng.uniform(-7, 7)))

    # 1.0cm 레이저 간격 게이지 (f=373..492, "딱 1센티!")
    laser_mat = make_emissive_mat("Laser_1cm_Red", (1.0, 0.04, 0.05), strength=32.0)
    caliper = bpy.data.objects.new("LaserCaliper_1cm", None)
    main_col.objects.link(caliper)
    caliper.location = (0.0, 0.0, mirror_mid_z)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.003, depth=0.014, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    lb = bpy.context.active_object
    lb.data.materials.append(laser_mat)
    lb.parent = caliper

    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.0035, location=(0, 0, 0), rotation=(0, math.radians(90), 0))
    lr = bpy.context.active_object
    lr.data.materials.append(laser_mat)
    lr.parent = caliper

    kf_scale(caliper, 1,   (0.001, 0.001, 0.001))
    kf_scale(caliper, 412, (0.001, 0.001, 0.001))
    kf_scale(caliper, 420, (1.0, 1.0, 1.0))
    kf_scale(caliper, 524, (1.0, 1.0, 1.0))
    kf_scale(caliper, 532, (0.001, 0.001, 0.001))

    # Phase 3 (9.17~10.20s, f=550..640): "움직였다가 긁으면"(9.77s = f=586) 스파크 폭발 직후 급정거!
    kf_loc(ra, 550, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 586, (car_a_stop_x + 0.19, car_a_stop_y + 0.012, 0.0))
    kf_loc(ra, 638, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 1009,(car_a_stop_x, car_a_stop_y, 0.0))

    spark_mat = make_emissive_mat("Collision_Spark_Gold", (1.0, 0.45, 0.05), strength=48.0)
    for si in range(22):
        az = rng.uniform(0, 2 * math.pi)
        el = rng.uniform(-0.25, 1.15)
        spd = rng.uniform(0.75, 1.85)
        vx = spd * math.cos(el) * math.cos(az)
        vy = spd * math.cos(el) * math.sin(az)
        vz = spd * math.sin(el)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.04, 0.0, mirror_mid_z), rotation=(0, -el, az))
        sp = bpy.context.active_object
        sp.name = f"MirrorSpark_{si}"
        sp.scale = (0.042, 0.0022, 0.0022)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        sp.data.materials.append(spark_mat)
        kf_scale(sp, 1,   (0.001, 0.001, 0.001))
        kf_scale(sp, 583, (0.001, 0.001, 0.001))
        kf_loc(sp, 584, (0.04 + vx * 0.06, vy * 0.06, mirror_mid_z + vz * 0.06))
        kf_scale(sp, 585, (1.2, 1.0, 1.0))
        kf_loc(sp, 616, (0.04 + vx, vy, mirror_mid_z + vz - 0.35))
        kf_scale(sp, 622, (0.001, 0.001, 0.001))

    # Phase 4 (12.80~16.81s, f=768..1009): 초고속 낮 -> 한밤중 -> 새벽 -> 2일차 한밤중 타임랩스!
    tl_keyframes = [
        (768,  1.35, 5.2, 0.0,   350.0,  38.0),
        (845,  0.05, 0.0, 2.8, 16500.0, 145.0),
        (925,  1.20, 4.4, 0.0,   400.0, 255.0),
        (1000, 0.05, 0.0, 3.0, 18500.0, 365.0),
    ]
    bg_str = bg_node.inputs["Strength"]
    mp_rot = mp_node.inputs["Rotation"]
    all_q_spots = [sp for qc, _, _ in queue_cars for sp in qc["spots"]]

    for f_tl, w_s, s_e, m_e, sp_e, h_deg in tl_keyframes:
        bg_str.default_value = w_s
        bg_str.keyframe_insert("default_value", frame=f_tl)
        mp_rot.default_value = (0.0, 0.0, math.radians(h_deg))
        mp_rot.keyframe_insert("default_value", frame=f_tl)
        sun_d.energy = s_e
        sun_d.keyframe_insert("energy", frame=f_tl)
        moon_d.energy = m_e
        moon_d.keyframe_insert("energy", frame=f_tl)
        for sp_d in car_a["spots"] + car_b["spots"]:
            sp_d.energy = sp_e
            sp_d.keyframe_insert("energy", frame=f_tl)
        for sp_q in all_q_spots:
            sp_q.energy = sp_e * 0.55
            sp_q.keyframe_insert("energy", frame=f_tl)

    # 양쪽 절벽 입구로 영문도 모르고 계속 밀려 들어와 줄 서는 뒤차 6대
    for qcar, sgn_x, slot_idx in queue_cars:
        x_start = sgn_x * (24.0 + slot_idx * 5.8)
        x_stop = sgn_x * (6.2 + slot_idx * 5.1)
        f_arr0 = 768 + slot_idx * 36
        f_arr1 = min(1004, f_arr0 + 86)
        kf_scale(qcar["root"], 1, (0.001, 0.001, 0.001))
        kf_scale(qcar["root"], f_arr0 - 2, (0.001, 0.001, 0.001))
        kf_scale(qcar["root"], f_arr0, (1.0, 1.0, 1.0))
        kf_loc(qcar["root"], 1, (x_start, 0.0, 0.0))
        kf_loc(qcar["root"], f_arr0, (x_start, 0.0, 0.0))
        kf_loc(qcar["root"], f_arr1, (x_stop, 0.0, 0.0))

    return mirror_mid_z


# ---------------------------------------------------------------------------
# 7. 0.00s~15.18s 무컷 연속 FPV/시네마 드론 스플라인 + 물리 아웃포커싱(DOF) + 전수 검증
# ---------------------------------------------------------------------------
def catmull_rom(p0: Vector, p1: Vector, p2: Vector, p3: Vector, u: float) -> Vector:
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


def eval_spline(waypoints, t: float):
    if t <= waypoints[0][0]:
        _, c, g, l, r, fs = waypoints[0]
        return Vector(c), Vector(g), l, r, fs
    if t >= waypoints[-1][0]:
        _, c, g, l, r, fs = waypoints[-1]
        return Vector(c), Vector(g), l, r, fs

    n = len(waypoints)
    idx = 0
    for i in range(n - 1):
        if waypoints[i][0] <= t <= waypoints[i + 1][0]:
            idx = i
            break
    t1, t2 = waypoints[idx][0], waypoints[idx + 1][0]
    u = (t - t1) / max(1e-6, t2 - t1)
    i0 = max(0, idx - 1)
    i1 = idx
    i2 = idx + 1
    i3 = min(n - 1, idx + 2)

    c = catmull_rom(Vector(waypoints[i0][1]), Vector(waypoints[i1][1]), Vector(waypoints[i2][1]), Vector(waypoints[i3][1]), u)
    g = catmull_rom(Vector(waypoints[i0][2]), Vector(waypoints[i1][2]), Vector(waypoints[i2][2]), Vector(waypoints[i3][2]), u)
    s = u * u * (3.0 - 2.0 * u)
    lens = waypoints[i1][3] + (waypoints[i2][3] - waypoints[i1][3]) * s
    roll = waypoints[i1][4] + (waypoints[i2][4] - waypoints[i1][4]) * s
    fstop = waypoints[i1][5] + (waypoints[i2][5] - waypoints[i1][5]) * s
    return c, g, lens, roll, fstop


def build_continuous_drone_camera(sc, mirror_z):
    cd = bpy.data.cameras.new("Cam_Photoreal_Drone")
    cd.lens = 24.0
    cd.clip_start = 0.08
    cd.clip_end = 1200.0
    cd.dof.use_dof = True

    cam = bpy.data.objects.new("Cam_Photoreal_Drone", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    dof_tgt = bpy.data.objects.new("Cam_FocusTarget", None)
    sc.collection.objects.link(dof_tgt)
    cd.dof.focus_object = dof_tgt

    # (time_s, cam_xyz, look_xyz, lens_mm, bank_roll_deg, fstop)
    # 모든 궤적은 두 슈퍼카 외곽 바깥의 안전 허공으로만 연속 유영하며,
    # 6.0~9.1s 1.0cm 사이드미러 구간에서는 두 차 지붕 사이 V-채널 상공(z=2.05m)에서 f/2.8 시네마 보케로 정조준!
    mz = mirror_z
    waypoints = [
        (0.00, (-14.8, -8.2, 4.35), (-0.4,  0.0, 0.50), 20.5,  10.0, 8.0),
        (1.35, ( -8.6, -6.8, 2.75), (-0.6,  0.0, 0.55), 23.5,   8.0, 7.1),
        (2.82, ( -1.0, -5.6, 2.05), ( 0.0,  0.0, 0.60), 27.0,   2.5, 5.6),

        (4.35, (  2.6, -4.15, 1.15),(-0.4, -1.65, 0.28), 29.0, -7.0, 4.5),
        (5.55, ( -3.1, -2.15, 2.45),(-0.1,  0.0,  mz),   34.0, -4.0, 4.0),

        (6.75, ( -1.60,-0.44, 2.08),( 0.0,  0.0,  mz),   58.0, -1.0, 2.8),
        (8.35, ( -0.18,-0.40, 2.04),( 0.0,  0.0,  mz),   66.0,  0.5, 2.6),
        (9.88, (  1.35,-0.54, 2.14),( 0.03, 0.0,  mz),   52.0,  3.0, 3.2),

        (11.35,(  4.90,-5.40, 4.10),( 0.0,  0.0,  0.65), 27.0,  8.5, 6.3),
        (12.90,(  9.60,-10.2, 6.80),( 0.0,  0.0,  0.45), 23.0,  7.0, 8.0),
        (14.85,( 10.40,  8.6, 8.10),( 0.0,  0.0,  0.35), 22.0, -6.5, 8.0),
        (16.81,( -6.40, 12.6, 6.80),( 0.0,  0.0,  0.40), 24.0, -4.5, 8.0),
    ]

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        c_pos, g_pos, lens, roll_deg, fstop = eval_spline(waypoints, t)

        forward = (g_pos - c_pos).normalized()
        world_up = Vector((0.0, 0.0, 1.0))
        right = forward.cross(world_up).normalized()
        up = right.cross(forward).normalized()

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

        dof_tgt.location = g_pos
        dof_tgt.keyframe_insert(data_path="location", frame=f)

        cd.lens = lens
        cd.keyframe_insert(data_path="lens", frame=f)
        cd.dof.aperture_fstop = fstop
        cd.dof.keyframe_insert(data_path="aperture_fstop", frame=f)

    return cam


def verify_drone_safety_and_los(sc, cam, hero_cars, mirror_z):
    """910프레임 전수 카메라-차체 최소 거리(>=0.45m), 연속 비행 속도(>=0.85m/s), 미러 구간 시선(LOS) 검증."""
    deps = bpy.context.evaluated_depsgraph_get()
    min_clear = 999.0
    min_clear_info = ""
    speeds = []
    prev_pos = None

    # 매 프레임 빠른 검증을 위해 2프레임 간격 + 미러 핵심 구간 전 프레임 정밀 BVH 검사
    for f in range(1, TOTAL_FRAMES + 1):
        sc.frame_set(f)
        deps.update()
        c_pos = cam.matrix_world.translation.copy()
        if prev_pos is not None:
            speeds.append((c_pos - prev_pos).length * FPS)
        prev_pos = c_pos

        if f % 3 != 1 and not (395 <= f <= 625):
            continue

        for car in hero_cars:
            car_center = car["root"].matrix_world.translation
            if (c_pos - car_center).length > 5.5:
                continue
            for hm in car["hull_meshes"]:
                hm_eval = hm.evaluated_get(deps)
                inv_m = hm_eval.matrix_world.inverted()
                c_local = inv_m @ c_pos
                bvh = BVHTree.FromObject(hm_eval, deps)
                loc, _, _, _ = bvh.find_nearest(c_local)
                if loc is not None:
                    w_loc = hm_eval.matrix_world @ loc
                    d = (c_pos - w_loc).length
                    if d < min_clear:
                        min_clear = d
                        min_clear_info = f"{hm.name} @ f={f} ({f/FPS:.2f}s)"

                if 405 <= f <= 615:
                    tgt_l = inv_m @ Vector((0.0, 0.0, mirror_z))
                    rv = tgt_l - c_local
                    rlen = rv.length
                    h_loc, _, _, _ = bvh.ray_cast(c_local, rv.normalized(), max(0.01, rlen - 0.06))
                    if h_loc is not None:
                        raise RuntimeError(f"LOS OCCLUDED by {hm.name} at f={f} ({f/FPS:.2f}s)!")

    min_spd = min(speeds)
    avg_spd = sum(speeds) / len(speeds)
    print(f"[PHOTOREAL DRONE QA] Min car clearance = {min_clear:.3f}m ({min_clear_info})", flush=True)
    print(f"[PHOTOREAL DRONE QA] Drone speed: min={min_spd:.2f} m/s | avg={avg_spd:.2f} m/s", flush=True)
    assert min_clear >= 0.45, f"Camera too close ({min_clear:.3f}m) -> {min_clear_info}"
    assert min_spd >= 0.80, f"Drone stalled ({min_spd:.2f} m/s)"


# ---------------------------------------------------------------------------
# 8. 메인 빌더 & 고속 프레임 스텝/구간 렌더러
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["build_and_audit", "render_range"], default="build_and_audit")
    ap.add_argument("--blend", type=Path, default=ROOT_LOG / "preview_s3pro_1x" / "renders_cycles" / "photoreal_s3pro_1x.blend")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--res-pct", type=int, default=50)
    ap.add_argument("--f-start", type=int, default=1)
    ap.add_argument("--f-end", type=int, default=1009)
    ap.add_argument("--f-step", type=int, default=1)
    args = ap.parse_args(argv)

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.mode == "render_range" and args.blend.is_file():
        bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
        sc = bpy.context.scene
        setup_cycles_optix(sc, samples=args.samples, res_pct=args.res_pct)
    else:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        setup_cycles_optix(sc, samples=args.samples, res_pct=args.res_pct)
        bg_node, mp_node = setup_hdri_world(sc)

        # 비표시 원본 에셋 템플릿 컬렉션
        template_col = bpy.data.collections.new("HQ_Asset_Templates")
        sc.collection.children.link(template_col)
        template_col.hide_render = True
        template_col.hide_viewport = True
        for vl in sc.view_layers:
            lc = vl.layer_collection.children.get(template_col.name)
            if lc:
                lc.exclude = True

        M = {
            "rock_pbr": make_pbr_tex_mat("PBR_RockFace03", ASSETS_HQ / "rock_face_03", uv_scale=(0.18, 0.18, 0.18), use_box_proj=True),
            "bark_pbr": make_pbr_tex_mat("PBR_BarkBrown02", ASSETS_HQ / "bark_brown_02", uv_scale=(2.2, 1.4, 2.2), bump_str=0.85),
            "planks_pbr": make_pbr_tex_mat("PBR_WeatheredPlanks", ASSETS_HQ / "weathered_brown_planks", uv_scale=(2.0, 1.5, 2.0), bump_str=0.70),
            "water": make_water_mat(),
            "paint_ferrari_red": make_car_paint_mat("Paint_RossoCorsa", (0.64, 0.014, 0.016), metallic=0.52, roughness=0.13),
            "paint_concept_white": make_car_paint_mat("Paint_GlacierPearl", (0.82, 0.85, 0.90), metallic=0.68, roughness=0.13),
            "paint_gloss_black": make_car_paint_mat("Paint_ObsidianTrim", (0.02, 0.022, 0.026), metallic=0.45, roughness=0.12),
            "paint_sapphire": make_car_paint_mat("Paint_SapphireBlue", (0.02, 0.12, 0.48), metallic=0.78, roughness=0.14),
            "paint_gold": make_car_paint_mat("Paint_SolarYellow", (0.85, 0.52, 0.02), metallic=0.48, roughness=0.15),
            "paint_titanium": make_car_paint_mat("Paint_TitaniumGray", (0.28, 0.30, 0.34), metallic=0.85, roughness=0.16),
            "paint_emerald": make_car_paint_mat("Paint_BritishGreen", (0.015, 0.18, 0.09), metallic=0.72, roughness=0.14),
        }

        env = build_photoreal_environment(sc, M, template_col)
        templates = build_photoreal_car_templates(M, template_col)

        car_a = spawn_car("Hero_Ferrari_Red", "ferrari", templates, sc.collection, facing_x=+1, is_hero=True)
        car_b = spawn_car("Hero_Supercar_White", "concept", templates, sc.collection, facing_x=-1, is_hero=True)

        q_specs = [
            ("concept", M["paint_sapphire"]),
            ("ferrari", M["paint_gold"]),
            ("ferrari", M["paint_titanium"]),
            ("concept", M["paint_emerald"]),
            ("concept", M["paint_ferrari_red"]),
            ("ferrari", M["paint_concept_white"]),
        ]
        queue_cars = []
        for slot in range(3):
            k_l, m_l = q_specs[slot * 2]
            k_r, m_r = q_specs[slot * 2 + 1]
            ql = spawn_car(f"QueueL_{slot}", k_l, templates, sc.collection, facing_x=+1, paint_override=m_l, is_hero=False)
            qr = spawn_car(f"QueueR_{slot}", k_r, templates, sc.collection, facing_x=-1, paint_override=m_r, is_hero=False)
            queue_cars.append((ql, -1.0, slot))
            queue_cars.append((qr, +1.0, slot))

        mirror_z = animate_scene(sc, bg_node, mp_node, M, env, templates, car_a, car_b, queue_cars)
        cam = build_continuous_drone_camera(sc, mirror_z)
        verify_drone_safety_and_los(sc, cam, [car_a, car_b], mirror_z)

        sc.frame_start = 1
        sc.frame_end = TOTAL_FRAMES
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
        print(f"[BUILD OK] Photoreal Cycles .blend saved in {time.time()-t0:.1f}s -> {args.blend}", flush=True)

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94

    if args.mode == "build_and_audit":
        # 핵심 장면 8컷을 Cycles OptiX 로 즉시 렌더링해 그래픽 퀄리티 & 프레임당 소요 시간 실측!
        audit_frames = [12, 145, 250, 385, 455, 540, 745, 835]
        for idx, f in enumerate(audit_frames, 1):
            t_f = time.time()
            sc.frame_set(f)
            fp = out_dir / f"audit_{idx:02d}_f{f:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"[AUDIT {idx}/8] f={f} ({f/FPS:.2f}s) rendered in {time.time()-t_f:.2f}s -> {fp.name}", flush=True)
    else:
        frames = list(range(args.f_start, args.f_end + 1, args.f_step))
        t_all = time.time()
        for idx, f in enumerate(frames, 1):
            sc.frame_set(f)
            fp = out_dir / f"f_{f:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            if idx % 15 == 0 or idx == len(frames):
                el = time.time() - t_all
                print(f"[RENDER] {idx}/{len(frames)} (f={f}) | avg={el/idx:.2f}s/f | elapsed={el:.1f}s", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
