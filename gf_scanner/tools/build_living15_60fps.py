"""16초(961프레임 @ 60.0fps) 초고생동감(Living World + Full Mocap + ARKit 표정/립싱크 + Bullet Rigid Body 물리 + 정밀 치차 맞물림 + 3D 셔터 모션블러) 벤치마크 빌더 (v2 검수 보완판).

도형 마네킹 0%! 모든 인물·배경·기계·물리 파편이 매 1/60초 프레임마다 실제로 살아 움직인다:
  - 주연 여친(brunette.glb, 73개 ARKit 안면 근육 + F_Talk1 실사 모션캡처 순환 구동 + 정면 아이컨택 시선 보정)
  - 주연 남친(avatarsdk.glb, 52개 ARKit 안면 근육 + 전완 트위스트 본 포함 M_Expr4 실사 모션캡처 순환 구동)
  - 배경 카페 손님 2팀(avaturn.glb, rpm_male.glb 프레임 좌우 후경에 명확히 배치되어 쉼 없이 대화·손짓!) + 햇살 비치는 창밖 거리 직립 보행자(F_Walk1 제자리 트레드밀 보정 보행) + 주행 슈퍼카(ferrari.glb) + 흔들리는 펜던트 조명(barn_lamp.glb) + 반투명 커피 김
  - S04(3초 시한폭탄): 실사 rolex.glb 다이얼(bg 보존, 반사 유리 제거) 초침·분침·크로노그래프 서브핸즈 3종 초고속 회전 + 실제 톱니끼리 맞물려 역회전하는 8개 황동·강철·구리 정밀 스퍼 기어!
  - S05(지옥행): 실제 Blender Bullet Rigid Body 물리 엔진 베이크 — 암석 동굴 용암 균열 위에서 카페 테이블·나무 조각·바닥 타일·화산암 파편 38개가 실제 중력·충돌로 공중 폭발 비산!
  - S08~S09(과학의 힘 기계실): PrimaryIonDrive(내장 터빈 애니메이션) + 실제 치차가 맞물려 돌아가는 10개 정밀 스퍼 기어 트레인 + steampunk_camera 광학 경통 회전!
  - sc.render.use_motion_blur = True (shutter = 0.48) 실제 3D 물리 잔상 활성화!
"""
import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, Matrix

ROOT_FACTORY = Path(r"C:\Users\tmd39\Desktop\factory_shorts")
EP = ROOT_FACTORY / "gf_scanner"
AUD = EP / "audio_v2"
ASSETS_HQ = EP / "assets_hq"
MODELS_PH = ASSETS_HQ / "models"
LIV = EP / "assets_living"
PBR_SHARED = ROOT_FACTORY / "narrow_alley" / "assets_pbr"
HQ_SHARED = ROOT_FACTORY / "log_bridge" / "assets_hq"

TEST_DUR_S = 16.02  # S01 ~ S09 ('과학의 힘을 빌려야 하는데' 문장 끝까지 완결)


# ---------------------------------------------------------------------------
# 1. Cycles RTX 4060 OptiX + 60.0fps + 실제 3D 셔터 모션블러(Motion Blur ON!)
# ---------------------------------------------------------------------------
def setup_cycles_60fps_mblur(sc, fps=60, samples=10, res_pct=50):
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
    print("[CYCLES 60FPS LIVING] Active GPU:", used, flush=True)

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
    cyc.transparent_max_bounces = 6
    cyc.volume_bounces = 0
    cyc.sample_clamp_direct = 10.0
    cyc.sample_clamp_indirect = 4.5

    # ★ 실제 3D 물리 셔터 모션블러 활성화! ★
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.48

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
    sc.view_settings.exposure = 0.08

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
            glare.threshold = 1.45
        if hasattr(glare, "size"):
            glare.size = 6
        elif "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.45
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_world_hdri(sc):
    world = bpy.data.worlds.new("Living_World")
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

    hdri_p = ASSETS_HQ / "cafe_indoor_2k.hdr"
    if not hdri_p.is_file():
        hdri_p = HQ_SHARED / "spruit_sunrise_2k.hdr"
    env_cafe.image = bpy.data.images.load(str(hdri_p), check_existing=True)
    mix.inputs["Fac"].default_value = 0.0
    mix.inputs["Color2"].default_value = (0.012, 0.015, 0.024, 1.0)
    bg.inputs["Strength"].default_value = 1.05

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env_cafe.inputs["Vector"])
    nt.links.new(env_cafe.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return bg, mix, mp


# ---------------------------------------------------------------------------
# 2. 머티리얼 & 정밀 금속 스퍼 기어(Spur Gear) 메쉬 생성기
# ---------------------------------------------------------------------------
def make_pbr_mat(name, folder: Path, scale=(0.4, 0.4, 0.4), bump_str=0.6):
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
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = bump_str
    nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def make_solid_mat(name, rgb, metallic=0.1, roughness=0.35, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    return m


def make_emit_mat(name, rgb, strength=4.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def iter_action_fcurves(act):
    fcs = list(getattr(act, "fcurves", []))
    if not fcs and hasattr(act, "layers"):
        for layer in act.layers:
            for strip in getattr(layer, "strips", []):
                for cbag in getattr(strip, "channelbags", []):
                    fcs.extend(getattr(cbag, "fcurves", []))
    return fcs


def set_linear_fcurves(obj_or_act):
    act = obj_or_act if isinstance(obj_or_act, bpy.types.Action) else getattr(getattr(obj_or_act, "animation_data", None), "action", None)
    if not act:
        return
    for fc in iter_action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def make_action_cyclic(act, time_offset=0.0, lock_hips_inplace=False):
    """모션캡처 액션이 끝나는 프레임 없이 무한 순환되도록 CYCLES 모디파이어 적용 (보행 시 Hips 수평 전진 드리프트 제거 지원)."""
    if not act:
        return
    for fc in iter_action_fcurves(act):
        dp = getattr(fc, "data_path", "")
        # F_Walk1 등 보행 모션에서 Hips가 앞으로 4.3m 달아나 몸이 기울어지는 현상을 막기 위해 전진축(Z in glTF joint space)을 제자리 고정!
        if lock_hips_inplace and "location" in dp and ("Hips" in dp or dp == "location"):
            if fc.array_index in (0, 2) and len(fc.keyframe_points) > 1:
                v0 = fc.keyframe_points[0].co.y
                for kp in fc.keyframe_points:
                    kp.co.y = v0
                    kp.handle_left.y = v0
                    kp.handle_right.y = v0
                fc.update()
        if time_offset != 0.0:
            for kp in fc.keyframe_points:
                kp.co.x += time_offset
                kp.handle_left.x += time_offset
                kp.handle_right.x += time_offset
            fc.update()
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new(type="CYCLES")


def add_box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel
        bv.segments = 2
    o.data.materials.append(mat)
    return o


def add_precision_spur_gear(name, loc, pitch_r, teeth, thickness, mat, hub_mat=None, face_y=True, phase_deg=0.0):
    """카메라 정면(-Y)을 향해 실제 인볼류트 사다리꼴 치차가 맞물려 돌아가는 정밀 금속 스퍼 기어(림+허브+축 볼트) 생성!"""
    bm = bmesh.new()
    addendum = pitch_r * (1.05 / teeth) * 1.15
    dedendum = pitch_r * (1.25 / teeth) * 1.15
    r_out = pitch_r + addendum
    r_root = max(0.02, pitch_r - dedendum)
    r_inner = r_root * 0.42

    n_seg = teeth * 4
    d_ang = (2.0 * math.pi) / n_seg
    ph = math.radians(phase_deg)
    half_t = thickness * 0.5

    outer_front, outer_back = [], []
    inner_front, inner_back = [], []

    for i in range(n_seg):
        sub = i % 4
        # 0,1: 톱니 산(사다리꼴 테이퍼), 2,3: 톱니 골
        if sub == 0:
            ang = i * d_ang + d_ang * 0.14 + ph
            rr = r_out
        elif sub == 1:
            ang = i * d_ang + d_ang * 0.86 + ph
            rr = r_out
        elif sub == 2:
            ang = i * d_ang + d_ang * 0.12 + ph
            rr = r_root
        else:
            ang = i * d_ang + d_ang * 0.88 + ph
            rr = r_root

        ca, sa = math.cos(ang), math.sin(ang)
        ia = i * d_ang + ph
        ci, si = math.cos(ia), math.sin(ia)

        if face_y:
            # 기어 원판이 X-Z 평면에 놓이고 회전축이 Y축 (카메라 Y=-2에서 톱니 정면이 완벽히 보임!)
            outer_front.append(bm.verts.new((rr * ca, -half_t, rr * sa)))
            outer_back.append(bm.verts.new((rr * ca,  half_t, rr * sa)))
            inner_front.append(bm.verts.new((r_inner * ci, -half_t * 0.75, r_inner * si)))
            inner_back.append(bm.verts.new((r_inner * ci,  half_t * 0.75, r_inner * si)))
        else:
            outer_front.append(bm.verts.new((rr * ca, rr * sa,  half_t)))
            outer_back.append(bm.verts.new((rr * ca, rr * sa, -half_t)))
            inner_front.append(bm.verts.new((r_inner * ci, r_inner * si,  half_t * 0.75)))
            inner_back.append(bm.verts.new((r_inner * ci, r_inner * si, -half_t * 0.75)))

    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((outer_front[i], outer_front[j], inner_front[j], inner_front[i]))
        bm.faces.new((inner_back[i], inner_back[j], outer_back[j], outer_back[i]))
        bm.faces.new((outer_back[i], outer_back[j], outer_front[j], outer_front[i]))
        bm.faces.new((inner_front[i], inner_front[j], inner_back[j], inner_back[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_mode = "XYZ"
    obj.location = loc
    me.materials.append(mat)

    bv = obj.modifiers.new("GearBevel", "BEVEL")
    bv.width = min(0.004, thickness * 0.12)
    bv.segments = 2

    # 중앙 허브 캡 + 축 샤프트 자식 추가
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=20,
        radius=r_inner * 1.15,
        depth=thickness * 1.45,
        location=(0, 0, 0),
        rotation=(math.radians(90), 0, 0) if face_y else (0, 0, 0),
    )
    hub = bpy.context.active_object
    hub.name = f"{name}_Hub"
    hub.data.materials.append(hub_mat if hub_mat else mat)
    hub.parent = obj

    return obj


# ---------------------------------------------------------------------------
# 3. 풀 리깅 3D 인간 캐릭터 + 실사 모션캡처(Mocap) 순환 바인딩 + 정면 시선 보정 + ARKit 안면 근육
# ---------------------------------------------------------------------------
UPPER_MOCAP_PAIRS = [
    ("Spine", "Spine1", 0.88), ("Spine1", "Spine2", 0.88), ("Spine2", "Neck", 0.88),
    ("Neck", "Head", 0.65), ("Neck1", "Head", 0.65), ("Neck2", "Head", 0.65),
    # Head -> HeadTop_End 영향도를 0.42로 조율하여 모션캡처 고개 끄덕임·회전은 살리되 턱이 천장으로 들리지 않고 정면 아이컨택 유지!
    ("Head", "HeadTop_End", 0.42),
    ("LeftShoulder", "LeftArm", 1.0), ("LeftArm", "LeftForeArm", 1.0),
    ("LeftForeArm", "LeftHand", 1.0), ("LeftForeArm1", "LeftHand", 1.0), ("LeftForeArm2", "LeftHand", 1.0),
    ("LeftHand", "LeftHandMiddle1", 1.0),
    ("RightShoulder", "RightArm", 1.0), ("RightArm", "RightForeArm", 1.0),
    ("RightForeArm", "RightHand", 1.0), ("RightForeArm1", "RightHand", 1.0), ("RightForeArm2", "RightHand", 1.0),
    ("RightHand", "RightHandMiddle1", 1.0),
    ("LeftHandIndex1", "LeftHandIndex2", 1.0), ("LeftHandIndex2", "LeftHandIndex3", 1.0),
    ("LeftHandMiddle1", "LeftHandMiddle2", 1.0), ("LeftHandMiddle2", "LeftHandMiddle3", 1.0),
    ("LeftHandRing1", "LeftHandRing2", 1.0), ("LeftHandThumb1", "LeftHandThumb2", 1.0),
    ("RightHandIndex1", "RightHandIndex2", 1.0), ("RightHandIndex2", "RightHandIndex3", 1.0),
    ("RightHandMiddle1", "RightHandMiddle2", 1.0), ("RightHandMiddle2", "RightHandMiddle3", 1.0),
    ("RightHandRing1", "RightHandRing2", 1.0), ("RightHandThumb1", "RightHandThumb2", 1.0),
]

FULL_LEG_PAIRS = [
    ("LeftUpLeg", "LeftLeg", 1.0), ("LeftLeg", "LeftFoot", 1.0), ("LeftFoot", "LeftToeBase", 1.0),
    ("RightUpLeg", "RightLeg", 1.0), ("RightLeg", "RightFoot", 1.0), ("RightFoot", "RightToeBase", 1.0),
]


def spawn_living_human(tag, char_glb, mocap_glb, loc, rot_z, seated=True, frame_offset=0, sweater_mat=None, walk_inplace=False):
    """실제 풀 리깅 3D 인간 캐릭터 소환 + 실사 모션캡처 전 관절(전완 트위스트·손가락 포함) 순환 바인딩."""
    b0 = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LIV / char_glb))
    c_objs = [o for o in bpy.data.objects if o not in b0]

    for o in list(c_objs):
        if o.type == "MESH" and "glasses" in o.name.lower():
            c_objs.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)

    if sweater_mat is not None:
        for o in c_objs:
            if o.type == "MESH" and "outfit_top" in o.name.lower():
                o.data.materials.clear()
                o.data.materials.append(sweater_mat)

    # rpm_male.glb 베이지색 바지가 테이블과 겹쳐 맨다리처럼 보이지 않도록 짙은 차콜 슬랙스로 교체
    if char_glb == "rpm_male.glb":
        slacks_m = bpy.data.materials.get("Dark_Steel")
        if slacks_m:
            for o in c_objs:
                if o.type == "MESH" and "outfit_bottom" in o.name.lower():
                    o.data.materials.clear()
                    o.data.materials.append(slacks_m)

    arm = next(o for o in c_objs if o.type == "ARMATURE")
    arm.name = f"Arm_{tag}"
    arm.rotation_mode = "XYZ"

    z_off = -0.42 if seated else 0.0
    arm.location = (loc[0], loc[1], loc[2] + z_off)
    arm.rotation_euler = (0.0, 0.0, rot_z)

    if seated:
        for bname, rx, rz in (("LeftUpLeg", 86, 5), ("RightUpLeg", 86, -5), ("LeftLeg", -85, 0), ("RightLeg", -85, 0)):
            pb = arm.pose.bones.get(bname)
            if pb:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (math.radians(rx), 0.0, math.radians(rz))

    b1 = set(bpy.data.objects)
    acts_before = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(LIV / mocap_glb))
    m_new = [o for o in bpy.data.objects if o not in b1]
    new_acts = [a for a in bpy.data.actions if a not in acts_before]
    for a in new_acts:
        make_action_cyclic(a, time_offset=float(frame_offset), lock_hips_inplace=walk_inplace)

    m_map = {}
    m_roots = []
    for o in m_new:
        base_nm = o.name.split(".")[0]
        m_map[base_nm] = o
        o.name = f"Mocap_{tag}_{base_nm}"
        if o.parent is None:
            m_roots.append(o)

    # 보행 시 Hips 오브젝트 자체의 액션도 수평 전진 드리프트가 있으면 제자리 고정!
    if walk_inplace and "Hips" in m_map:
        h_act = getattr(getattr(m_map["Hips"], "animation_data", None), "action", None)
        if h_act:
            make_action_cyclic(h_act, time_offset=0.0, lock_hips_inplace=True)

    loc_holder = bpy.data.objects.new(f"MocapHolder_{tag}", None)
    bpy.context.scene.collection.objects.link(loc_holder)
    loc_holder.rotation_mode = "XYZ"
    loc_holder.location = (loc[0], loc[1], loc[2] + z_off)
    loc_holder.rotation_euler = (0.0, 0.0, rot_z)
    for mr in m_roots:
        mr.parent = loc_holder

    pairs = UPPER_MOCAP_PAIRS if seated else (UPPER_MOCAP_PAIRS + FULL_LEG_PAIRS)
    for bname, cname, inf in pairs:
        pb = arm.pose.bones.get(bname)
        tgt = m_map.get(cname)
        if pb and tgt:
            con = pb.constraints.new("DAMPED_TRACK")
            con.target = tgt
            con.track_axis = "TRACK_Y"
            con.influence = inf

    # 직립/보행 캐릭터는 Hips가 모션캡처 Hips 위치를 100% 따라가야 몸이 절대 기울어지지 않는다!
    if not seated and "Hips" in m_map and "Hips" in arm.pose.bones:
        cl = arm.pose.bones["Hips"].constraints.new("COPY_LOCATION")
        cl.target = m_map["Hips"]
        cl.influence = 1.0

    sk_meshes = [o for o in c_objs if o.type == "MESH" and getattr(o.data, "shape_keys", None)]
    return {
        "arm": arm,
        "meshes": c_objs,
        "sk_meshes": sk_meshes,
        "holder": loc_holder,
    }


def kf_shape(char_dict, key_name, frame, val):
    for mo in char_dict["sk_meshes"]:
        kb = mo.data.shape_keys.key_blocks
        if key_name in kb:
            kb[key_name].value = float(val)
            kb[key_name].keyframe_insert("value", frame=frame)


def add_natural_blinks_and_talk(char_dict, f_start, f_end, fps=60, talk_ranges=(), squint_range=None, panic_range=None, seed=1):
    rng = random.Random(seed)
    f_cur = f_start + rng.randint(14, 48)
    while f_cur < f_end - 12:
        for k in ("eyeBlinkLeft", "eyeBlinkRight"):
            kf_shape(char_dict, k, f_cur - 4, 0.0)
            kf_shape(char_dict, k, f_cur, 0.95)
            kf_shape(char_dict, k, f_cur + 5, 0.0)
        f_cur += rng.randint(int(1.5 * fps), int(2.5 * fps))

    for t0_f, t1_f in talk_ranges:
        ff = t0_f
        while ff < t1_f - 4:
            amp = rng.uniform(0.30, 0.64)
            for k in ("mouthOpen", "jawOpen"):
                kf_shape(char_dict, k, ff, 0.05)
                kf_shape(char_dict, k, ff + 4, amp)
                kf_shape(char_dict, k, ff + 9, 0.07)
            if rng.random() < 0.5:
                kf_shape(char_dict, "viseme_O", ff + 4, amp * 0.5)
                kf_shape(char_dict, "viseme_O", ff + 9, 0.0)
            ff += rng.randint(8, 12)

    if squint_range:
        s0, s1 = squint_range
        for k, v in (("eyeSquintLeft", 0.92), ("eyeSquintRight", 0.92), ("browDownLeft", 0.88), ("browDownRight", 0.88), ("cheekSquintLeft", 0.58), ("cheekSquintRight", 0.58)):
            kf_shape(char_dict, k, max(1, s0 - 6), 0.0)
            kf_shape(char_dict, k, s0 + 10, v)
            kf_shape(char_dict, k, s1, v)
            kf_shape(char_dict, k, s1 + 12, 0.0)

    if panic_range:
        p0, p1 = panic_range
        for k, v in (("eyeWideLeft", 0.92), ("eyeWideRight", 0.92), ("browInnerUp", 0.95), ("mouthFrownLeft", 0.82), ("mouthFrownRight", 0.82)):
            kf_shape(char_dict, k, max(1, p0 - 4), 0.0)
            kf_shape(char_dict, k, p0 + 6, v)
            kf_shape(char_dict, k, p1, v)


# ---------------------------------------------------------------------------
# 4. 전 공간 구축: 살아 숨 쉬는 카페 & 햇살 거리 + 롤렉스 기어 무브먼트 + Bullet 강체 지옥 폭발 + 다중 기어 기계실
# ---------------------------------------------------------------------------
def import_ph_prop(slug, loc, scale=(1, 1, 1), rot=(0, 0, 0)):
    gp = MODELS_PH / slug / f"{slug}.gltf"
    if not gp.is_file():
        return None
    b0 = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gp))
    news = [o for o in bpy.data.objects if o not in b0]
    root = bpy.data.objects.new(f"PH_{slug}_{loc[0]:.1f}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    root.rotation_euler = rot
    root.scale = scale
    for o in news:
        if o.parent is None:
            o.parent = root
    return root


def import_living_glb(fname, loc, scale=(1, 1, 1), rot=(0, 0, 0), drop_names=()):
    b0 = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LIV / fname))
    news = [o for o in bpy.data.objects if o not in b0]
    for o in list(news):
        low = o.name.lower()
        if any(low == dn or low.startswith(dn + ".") for dn in drop_names):
            news.remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.objects.new(f"GLB_{fname}_{loc[0]:.1f}", None)
    bpy.context.scene.collection.objects.link(root)
    root.rotation_mode = "XYZ"
    root.location = loc
    root.rotation_euler = rot
    root.scale = scale
    for o in news:
        if o.parent is None:
            o.parent = root
    return root, news


def build_living_16s_worlds(sc, M, screens, fps, tot_frames):
    rng = random.Random(202777)

    def sf0(idx):
        return max(1, int(round(screens[idx - 1]["t0"] * fps)))

    def sf1(idx):
        return min(tot_frames, max(2, int(round(screens[idx - 1]["t1"] * fps))))

    # =======================================================================
    # WORLD A (X = 0): 살아 움직이는 햇살 디저트 카페 & 통유리 창밖 대낮 거리 (S01~S03, S07)
    # =======================================================================
    WA = 0.0
    add_box("WA_CafeFloor", (WA, 0.0, -0.04), (11.0, 7.0, 0.08), M["concrete_pbr"])
    # 통유리 창문 프레임 (중앙 3.8m 개방 -> 창밖 대낮 거리·보행자·슈퍼카가 환하게 보임!)
    add_box("WA_WallLeft",   (WA - 3.7, 3.1, 1.8), (3.6, 0.24, 3.8), M["brick_pbr"])
    add_box("WA_WallRight",  (WA + 3.7, 3.1, 1.8), (3.6, 0.24, 3.8), M["brick_pbr"])
    add_box("WA_WallLow",    (WA, 3.1, 0.36), (3.8, 0.24, 0.80), M["brick_pbr"])
    add_box("WA_WallTop",    (WA, 3.1, 3.25), (3.8, 0.24, 0.90), M["brick_pbr"])
    # 남친 뒤편(Y = -2.8) 따뜻한 카페 벽면
    add_box("WA_BackWallBF", (WA, -2.8, 1.8), (11.0, 0.24, 3.8), M["brick_pbr"])

    # ★ 창밖 화창한 대낮 보도블록 + 왕복 차선 도로 + 건너편 유럽풍 상점가 건물 & 어닝 + 맑은 하늘 배경판! ★
    add_box("WA_Sidewalk",   (WA, 3.85, -0.02), (20.0, 1.3, 0.08), M["cream_wall"])
    add_box("WA_StreetRoad", (WA, 5.55, -0.06), (24.0, 2.4, 0.08), M["asphalt"])
    for lx in range(-8, 9, 2):
        add_box(f"WA_LaneDash_{lx}", (WA + lx, 5.55, -0.015), (0.85, 0.10, 0.01), M["cream_wall"])
    # 건너편 화사한 건물 파사드 & 상점 쇼윈도 & 어닝
    for bx, col_m, aw_m in ((-3.2, M["cream_wall"], M["terracotta"]), (0.0, M["sage_wall"], M["wood_warm"]), (3.2, M["cream_wall"], M["navy_knit"])):
        add_box(f"WA_Shop_{bx}", (WA + bx, 7.6, 2.0), (3.0, 0.5, 4.2), col_m)
        add_box(f"WA_Awning_{bx}", (WA + bx, 7.05, 2.15), (2.6, 0.8, 0.12), aw_m, rot=(math.radians(18), 0, 0))
        add_box(f"WA_ShopWin_{bx}", (WA + bx, 7.33, 1.15), (2.1, 0.05, 1.4), M["warm_win_glow"])
    add_box("WA_DaySky", (WA, 9.5, 3.2), (24.0, 0.1, 8.0), M["day_sky_emit"])

    # 창밖 대낮 햇살 조명 + 실내 따뜻한 인물 조명
    ext_sun = bpy.data.lights.new("WA_StreetDaylight", "AREA")
    ext_sun.energy = 2600.0
    ext_sun.color = (1.0, 0.97, 0.90)
    ext_sun.size = 6.0
    ext_so = bpy.data.objects.new("WA_StreetDaylight", ext_sun)
    sc.collection.objects.link(ext_so)
    ext_so.location = (WA, 4.8, 4.8)
    ext_so.rotation_euler = (math.radians(-18), 0, 0)

    sun = bpy.data.lights.new("WA_WarmSun", "SPOT")
    sun.energy = 950.0
    sun.color = (1.0, 0.92, 0.80)
    sun.spot_size = math.radians(80)
    sun_o = bpy.data.objects.new("WA_WarmSun", sun)
    sc.collection.objects.link(sun_o)
    sun_o.location = (WA - 1.4, -1.7, 2.5)
    sun_o.rotation_euler = (math.radians(52), 0, math.radians(-26))

    fill = bpy.data.lights.new("WA_FaceFill", "AREA")
    fill.energy = 160.0
    fill.color = (1.0, 0.95, 0.89)
    fill_o = bpy.data.objects.new("WA_FaceFill", fill)
    sc.collection.objects.link(fill_o)
    fill_o.location = (WA + 0.35, -1.45, 1.45)
    fill_o.rotation_euler = (math.radians(78), 0, math.radians(14))

    bf_fill = bpy.data.lights.new("WA_BFFaceFill", "AREA")
    bf_fill.energy = 180.0
    bf_fill.color = (1.0, 0.95, 0.89)
    bf_fo = bpy.data.objects.new("WA_BFFaceFill", bf_fill)
    sc.collection.objects.link(bf_fo)
    bf_fo.location = (WA - 0.35, 0.45, 1.45)
    bf_fo.rotation_euler = (math.radians(-78), 0, math.radians(14))

    # 천장에서 실제로 진자 운동하며 흔들리는 실사 펜던트 램프 3개 (barn_lamp.glb)!
    for li, lx in enumerate((-0.95, 0.0, 0.95)):
        l_root, _ = import_living_glb("barn_lamp.glb", (WA + lx, 1.45, 2.18), scale=(2.2, 2.2, 2.2))
        for f in range(1, tot_frames + 1, 12):
            ang = math.radians(5.5) * math.sin(f * 0.075 + li * 1.7)
            l_root.rotation_euler = (ang * 0.6, ang, 0.0)
            l_root.keyframe_insert("rotation_euler", frame=f)

    # 메인 원형 카페 테이블 + 의자 + 디저트 + 머그잔
    import_ph_prop("coffee_table_round_01", (WA, 0.0, 0.0), scale=(1.10, 1.10, 1.04))
    import_ph_prop("dining_chair_02", (WA, 0.86, 0.0), rot=(0, 0, 0))
    import_ph_prop("dining_chair_02", (WA, -0.86, 0.0), rot=(0, 0, math.pi))
    import_ph_prop("carrot_cake", (WA - 0.16, 0.06, 0.75), scale=(1.12, 1.12, 1.12))
    import_ph_prop("croissant", (WA + 0.18, -0.05, 0.75), scale=(1.18, 1.18, 1.18))
    import_living_glb("coffeeMug.glb", (WA + 0.16, 0.24, 0.77), scale=(0.018, 0.018, 0.018))
    import_living_glb("coffeeMug.glb", (WA - 0.16, -0.24, 0.77), scale=(0.018, 0.018, 0.018))

    # ★ 주연 여친(brunette.glb + F_Talk1 모션캡처) & 주연 남친(avatarsdk.glb + M_Expr4 모션캡처) ★
    gf_main = spawn_living_human("WA_GF", "brunette.glb", "F_Talk1.glb", (WA, 0.84, 0.0), 0.0, seated=True, frame_offset=0)
    bf_main = spawn_living_human("WA_BF", "avatarsdk.glb", "M_Expr4.glb", (WA, -0.84, 0.0), math.pi, seated=True, frame_offset=18, sweater_mat=M["navy_knit"])

    add_natural_blinks_and_talk(
        gf_main, 1, tot_frames, fps=fps,
        talk_ranges=[(sf0(1), sf1(3))],
        squint_range=(sf0(2), sf1(3)),
        seed=101,
    )
    add_natural_blinks_and_talk(
        bf_main, 1, tot_frames, fps=fps,
        talk_ranges=[(sf0(7), sf1(7))],
        panic_range=(sf0(7), sf1(7)),
        seed=202,
    )

    # ★ 배경 카페 손님 2팀 — 의자와 테이블 간격을 0.84m 확보하여 무릎이 테이블 아래로 자연스럽게 들어가도록 배치! ★
    import_ph_prop("coffee_table_round_01", (WA - 0.82, 1.48, 0.0), scale=(0.76, 0.76, 0.96))
    import_ph_prop("dining_chair_02", (WA - 0.82, 2.32, 0.0), rot=(0, 0, math.radians(-22)))
    import_living_glb("coffeeMug.glb", (WA - 0.78, 1.54, 0.73), scale=(0.016, 0.016, 0.016))
    bg_woman = spawn_living_human("WA_BgWoman", "avaturn.glb", "F_Talk2.glb", (WA - 0.82, 2.28, 0.0), math.radians(-22), seated=True, frame_offset=35)
    add_natural_blinks_and_talk(bg_woman, 1, tot_frames, fps=fps, talk_ranges=[(1, tot_frames)], seed=303)

    import_ph_prop("coffee_table_round_01", (WA + 0.82, 1.48, 0.0), scale=(0.76, 0.76, 0.96))
    import_ph_prop("dining_chair_02", (WA + 0.82, 2.32, 0.0), rot=(0, 0, math.radians(22)))
    import_living_glb("coffeeMug.glb", (WA + 0.78, 1.54, 0.73), scale=(0.016, 0.016, 0.016))
    bg_gent = spawn_living_human("WA_BgGent", "rpm_male.glb", "M_Talk2.glb", (WA + 0.82, 2.28, 0.0), math.radians(22), seated=True, frame_offset=50)
    add_natural_blinks_and_talk(bg_gent, 1, tot_frames, fps=fps, talk_ranges=[(1, tot_frames)], seed=309)

    # ★ 통유리 창밖 대낮 보도블록: 100% 똑바로 서서 걸어가는 보행자(walk_inplace=True 보정!) + 주행하는 빨간 페라리! ★
    walker = spawn_living_human("WA_Walker", "brunette.glb", "F_Walk1.glb", (WA - 2.3, 3.82, 0.0), math.pi / 2, seated=False, frame_offset=5, walk_inplace=True)
    for obj_w in (walker["arm"], walker["holder"]):
        obj_w.location = (WA - 2.3, 3.82, 0.0)
        obj_w.keyframe_insert("location", frame=1)
        obj_w.location = (WA + 2.5, 3.82, 0.0)
        obj_w.keyframe_insert("location", frame=360)
        set_linear_fcurves(obj_w)

    fer_p = HQ_SHARED / "ferrari.glb"
    if fer_p.is_file():
        b_f = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(fer_p))
        f_objs = [o for o in bpy.data.objects if o not in b_f]
        car_root = bpy.data.objects.new("WA_StreetFerrari", None)
        sc.collection.objects.link(car_root)
        car_root.rotation_euler = (0, 0, math.pi / 2)
        for o in f_objs:
            if o.parent is None:
                o.parent = car_root
        for f0_c, f1_c, x_s, x_e in ((8, 165, 5.2, -5.2), (175, 345, -5.2, 5.2)):
            car_root.location = (WA + x_s, 5.25, 0.0)
            car_root.keyframe_insert("location", frame=f0_c)
            car_root.location = (WA + x_e, 5.25, 0.0)
            car_root.keyframe_insert("location", frame=f1_c)
        set_linear_fcurves(car_root)

    # =======================================================================
    # WORLD B (X = 80): S04 ('여기서 3초 안에 정답 못 맞히면')
    # — 다이얼(bg) 보존·유리 반사 제거한 선명한 롤렉스 크로노그래프 + 실제 톱니가 맞물려 돌아가는 8개 황동·강철·구리 정밀 스퍼 기어!
    # =======================================================================
    WB = 80.0
    add_box("WB_DarkWall", (WB, 0.85, 0.95), (6.0, 0.12, 5.0), M["dark_steel"])
    add_box("WB_DarkBench", (WB, 0.0, -0.45), (6.0, 4.0, 0.1), M["dark_steel"])

    # 유리 난반사 없이 시계 다이얼과 황동 톱니 에지를 선명하게 살리는 좌우 사선 소프트박스 조명!
    for lx, col, eng in ((-1.35, (1.0, 0.92, 0.78), 420.0), (1.35, (0.82, 0.92, 1.0), 360.0)):
        wl = bpy.data.lights.new(f"WB_Key_{lx}", "AREA")
        wl.energy = eng
        wl.color = col
        wl.size = 1.4
        wlo = bpy.data.objects.new(f"WB_Key_{lx}", wl)
        sc.collection.objects.link(wlo)
        wlo.location = (WB + lx, -1.55, 1.45)
        wlo.rotation_euler = (math.radians(62), 0, math.radians(-32 if lx < 0 else 32))

    # ★ bg(시계 문자판 다이얼)는 반드시 유지하고, 난반사 glass·받침대 base·바닥 floor만 제거! ★
    w_root, w_objs = import_living_glb(
        "rolex.glb",
        (WB, 0.0, 0.95),
        scale=(1.42, 1.42, 1.42),
        rot=(math.radians(90), 0, 0),
        drop_names=("floor", "base", "glass"),
    )
    for o in w_objs:
        nm = o.name.lower()
        if any(k in nm for k in ("second", "minute", "hour", "cylinder01", "cylinder02", "cylinder03", "wheel_01", "wheel_02", "wheel_03")):
            if "second" in nm:
                spd = 18.0
            elif "minute" in nm:
                spd = 4.5
            elif "cylinder" in nm:
                spd = -22.0
            elif "wheel_02" in nm:
                spd = -14.0
            else:
                spd = 11.0
            o.rotation_mode = "XYZ"
            o.rotation_euler = (0, 0, 0)
            o.keyframe_insert("rotation_euler", frame=1)
            o.rotation_euler = (0, 0, -spd * math.pi * 2)
            o.keyframe_insert("rotation_euler", frame=tot_frames)
            set_linear_fcurves(o)

    # 롤렉스 본체 둘레에서 실제로 치차(Teeth)가 빈틈없이 맞물려 역회전하는 8개 정밀 스퍼 기어 체인!
    # 인접 기어 중심 거리 = R_i + R_{i+1} 로 설계하여 물리적으로 톱니가 정확히 맞물린다!
    wb_gears = [
        # (x, y, z, pitch_r, teeth, mat_key, speed_rps, phase_deg)
        (-0.46, 0.06, 1.28, 0.19, 18, "brass_gold",   1.30,  0.0),
        (-0.14, 0.08, 1.46, 0.18, 17, "steel_bright",-1.38, 10.5),
        ( 0.20, 0.06, 1.46, 0.16, 15, "copper_metal", 1.56,  4.0),
        ( 0.48, 0.08, 1.26, 0.19, 18, "brass_gold",  -1.30,  9.0),
        (-0.52, 0.08, 0.90, 0.20, 20, "steel_bright",-1.17,  7.0),
        (-0.38, 0.06, 0.56, 0.17, 16, "copper_metal", 1.46, 11.0),
        ( 0.52, 0.06, 0.90, 0.20, 20, "copper_metal", 1.17,  6.0),
        ( 0.38, 0.08, 0.56, 0.17, 16, "steel_bright",-1.46, 11.0),
    ]
    for gi, (gx, gy, gz, pr, nth, mk, rps, phd) in enumerate(wb_gears):
        g_obj = add_precision_spur_gear(
            f"WB_MeshGear_{gi}",
            (WB + gx, gy, gz),
            pitch_r=pr, teeth=nth, thickness=0.055,
            mat=M[mk], hub_mat=M["dark_steel"], face_y=True, phase_deg=phd,
        )
        g_obj.rotation_euler = (0.0, 0.0, 0.0)
        g_obj.keyframe_insert("rotation_euler", frame=1)
        g_obj.rotation_euler = (0.0, rps * TEST_DUR_S * 2.0 * math.pi, 0.0)
        g_obj.keyframe_insert("rotation_euler", frame=tot_frames)
        set_linear_fcurves(g_obj)

    # =======================================================================
    # WORLD C (X = 160): S05 ('그날 데이트는 바로 지옥행입니다')
    # — 암흑 현무암 동굴 + 시뻘건 마그마 균열 + Bullet Rigid Body로 실제 공중 폭발하는 카페 테이블·의자·타일·화산암!
    # =======================================================================
    WC = 160.0
    if sc.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    rbw = sc.rigidbody_world
    rbw.point_cache.frame_start = 1
    rbw.point_cache.frame_end = tot_frames
    if hasattr(rbw, "substeps_per_frame"):
        rbw.substeps_per_frame = 10

    # HDRI 카페 배경이 절대 비치지 않도록 거대한 암흑 화산암 동굴 벽으로 완전 차폐!
    add_box("WC_CaveBack",  (WC, 3.6, 2.2), (14.0, 0.35, 8.0), M["basalt_dark"])
    add_box("WC_CaveLeft",  (WC - 4.5, 0.5, 2.2), (0.35, 8.0, 8.0), M["basalt_dark"])
    add_box("WC_CaveRight", (WC + 4.5, 0.5, 2.2), (0.35, 8.0, 8.0), M["basalt_dark"])

    # 하얀 과노출 바닥 대신 어두운 현무암 바닥 사이로 시뻘건 용암 균열(Magma Fissures)이 빛나게 설계!
    cave_fl = add_box("WC_BasaltFloor", (WC, 0.0, -0.45), (10.0, 8.0, 0.14), M["basalt_dark"])
    bpy.context.view_layer.objects.active = cave_fl
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    for fi_k, fx in enumerate((-1.4, -0.65, 0.0, 0.72, 1.45)):
        add_box(f"WC_MagmaCrack_{fi_k}", (WC + fx, 0.2, -0.37), (0.14, 4.5, 0.03), M["flame_orange" if fi_k % 2 == 0 else "flame_red"], rot=(0, 0, math.radians(fi_k * 9 - 16)))

    wc_sp = bpy.data.lights.new("WC_HellLight", "POINT")
    wc_sp.energy = 850.0
    wc_sp.color = (1.0, 0.34, 0.06)
    wc_so = bpy.data.objects.new("WC_HellLight", wc_sp)
    sc.collection.objects.link(wc_so)
    wc_so.location = (WC - 0.6, -1.1, 1.9)

    wc_rim = bpy.data.lights.new("WC_HellRim", "SPOT")
    wc_rim.energy = 700.0
    wc_rim.color = (1.0, 0.18, 0.04)
    wc_ro = bpy.data.objects.new("WC_HellRim", wc_rim)
    sc.collection.objects.link(wc_ro)
    wc_ro.location = (WC + 1.2, 0.5, 2.4)
    wc_ro.rotation_euler = (math.radians(38), 0, math.radians(145))

    # f_boom (7.73초 '지옥행' 시작 직전) 강하게 솟구쳐 바닥 타일·데이트 테이블 상판·의자·화산암을 사방으로 폭파시키는 지진 피스톤!
    piston = add_box("WC_SeismicPiston", (WC, 0.05, -0.32), (2.1, 1.8, 0.24), M["basalt_dark"])
    bpy.context.view_layer.objects.active = piston
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    piston.rigid_body.kinematic = True
    f_boom = sf0(5)
    piston.location = (WC, 0.05, -0.32)
    piston.rotation_euler = (0, 0, 0)
    piston.keyframe_insert("location", frame=1)
    piston.keyframe_insert("location", frame=max(2, f_boom - 4))
    piston.keyframe_insert("rotation_euler", frame=max(2, f_boom - 4))
    piston.location = (WC, 0.05, 0.52)
    piston.rotation_euler = (math.radians(-15), math.radians(11), 0)
    piston.keyframe_insert("location", frame=f_boom + 5)
    piston.keyframe_insert("rotation_euler", frame=f_boom + 5)
    piston.location = (WC, 0.05, -0.36)
    piston.keyframe_insert("location", frame=f_boom + 20)
    set_linear_fcurves(piston)

    # 지진판 위에서 실제로 산산조각 나며 공중 회전 비산하는 카페 바닥 타일 + 나무 테이블 조각 + 불타는 화산암!
    for tx in range(-2, 3):
        for ty in range(-1, 2):
            tile = add_box(
                f"WC_FracTile_{tx}_{ty}",
                (WC + tx * 0.40 + rng.uniform(-0.02, 0.02), ty * 0.40, -0.10 + abs(tx) * 0.01),
                (0.36, 0.36, 0.07),
                M["concrete_pbr"] if (tx + ty) % 2 == 0 else M["wood_warm"],
                bevel=0.01,
            )
            bpy.context.view_layer.objects.active = tile
            bpy.ops.rigidbody.object_add(type="ACTIVE")
            tile.rigid_body.mass = 1.1
            tile.rigid_body.restitution = 0.48

    # 부서진 원형 나무 카페 테이블 반쪽 2개도 ACTIVE 강체로 공중 회전 비산!
    for sgn_t in (-1, 1):
        plank = add_box(f"WC_TableShard_{sgn_t}", (WC + sgn_t * 0.24, 0.05, 0.08), (0.44, 0.72, 0.05), M["wood_warm"], bevel=0.008)
        bpy.context.view_layer.objects.active = plank
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        plank.rigid_body.mass = 0.9
        plank.rigid_body.restitution = 0.52

    for bi in range(16):
        ang = (bi / 16.0) * 6.283
        rad = rng.uniform(0.15, 0.78)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(0.07, 0.14), location=(WC + math.cos(ang) * rad, 0.05 + math.sin(ang) * rad, 0.12 + (bi % 3) * 0.12))
        rk = bpy.context.active_object
        rk.name = f"WC_HellDebris_{bi}"
        rk.data.materials.append(M["flame_red" if bi % 3 == 0 else "basalt_dark"])
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        rk.rigid_body.mass = 0.55
        rk.rigid_body.restitution = 0.65

    # 폭발 뒤에서 실제로 양팔을 크게 휘저으며 멘붕에 빠진 남친(F_Talk1 양손 제스처 모션캡처 적용으로 역동적인 팔 움직임 보장!)
    hell_bf = spawn_living_human("WC_PanicBF", "avatarsdk.glb", "F_Talk1.glb", (WC, 1.45, 0.0), 0.0, seated=False, frame_offset=110, sweater_mat=M["navy_knit"])
    add_natural_blinks_and_talk(hell_bf, 1, tot_frames, fps=fps, talk_ranges=[(f_boom, sf1(5))], panic_range=(f_boom, sf1(5)), seed=404)

    # =======================================================================
    # WORLD D (X = 240): S06 ('솔직히 어제랑 ㅈㄴ 똑같은데')
    # — 서로 다른 실사 모션캡처(F_Talk1 vs F_Talk2)로 활발히 손짓·표정 짓는 '어제 여친 vs 오늘 여친' + 고채도 네온 듀얼 레이저 스캔!
    # =======================================================================
    WD = 240.0
    add_box("WD_BackWall", (WD, 2.2, 1.5), (8.0, 0.15, 5.0), M["dark_steel"])
    add_box("WD_Floor", (WD, 0.0, -0.04), (8.0, 6.0, 0.08), M["dark_steel"])
    wd_l = bpy.data.lights.new("WD_Key", "AREA")
    wd_l.energy = 380.0
    wd_lo = bpy.data.objects.new("WD_Key", wd_l)
    sc.collection.objects.link(wd_lo)
    wd_lo.location = (WD, -2.0, 1.85)
    wd_lo.rotation_euler = (math.radians(72), 0, 0)

    gf_yest = spawn_living_human("WD_GF_Yest",  "brunette.glb", "F_Talk1.glb", (WD - 0.56, 0.35, 0.0), 0.0, seated=False, frame_offset=22)
    gf_tod  = spawn_living_human("WD_GF_Today", "brunette.glb", "F_Talk2.glb", (WD + 0.56, 0.35, 0.0), 0.0, seated=False, frame_offset=68)
    add_natural_blinks_and_talk(gf_yest, 1, tot_frames, fps=fps, talk_ranges=[(sf0(6), sf1(6))], seed=505)
    add_natural_blinks_and_talk(gf_tod,  1, tot_frames, fps=fps, talk_ranges=[(sf0(6), sf1(6))], squint_range=(sf0(6), sf1(6)), seed=509)

    # AgX에서도 하얗게 날아가지 않고 선명한 시안/에메랄드 네온 빛을 유지하는 듀얼 스캔 링 + 바닥 회전 기어 플랫폼!
    for sgn, em_m, g_m in ((-1.0, M["emit_cyan"], M["steel_bright"]), (1.0, M["emit_emerald"], M["brass_gold"])):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.46, minor_radius=0.015, location=(WD + sgn * 0.56, 0.35, 1.60))
        sr = bpy.context.active_object
        sr.name = f"WD_ScanRing_{sgn}"
        sr.data.materials.append(em_m)
        sr.location = (WD + sgn * 0.56, 0.35, 1.64)
        sr.keyframe_insert("location", frame=sf0(6))
        sr.location = (WD + sgn * 0.56, 0.35, 0.18)
        sr.keyframe_insert("location", frame=sf1(6))
        set_linear_fcurves(sr)

        plat_g = add_precision_spur_gear(
            f"WD_PlatGear_{sgn}",
            (WD + sgn * 0.56, 0.35, 0.02),
            pitch_r=0.48, teeth=24, thickness=0.04,
            mat=g_m, hub_mat=M["dark_steel"], face_y=False,
        )
        plat_g.rotation_euler = (0, 0, 0)
        plat_g.keyframe_insert("rotation_euler", frame=1)
        plat_g.rotation_euler = (0, 0, sgn * math.pi * 8.0)
        plat_g.keyframe_insert("rotation_euler", frame=tot_frames)
        set_linear_fcurves(plat_g)

    # =======================================================================
    # WORLD E (X = 320): S08~S09 ('인간의 눈으론 어림도 없으니 과학의 힘을 빌려야 하는데')
    # — PrimaryIonDrive 터빈 + 회전하는 steampunk_camera 광학 경통 + 좌우에서 실제로 맞물려 돌아가는 10개 황동·강철 정밀 스퍼 기어!
    # =======================================================================
    WE = 320.0
    add_box("WE_BackWall", (WE, 1.8, 1.2), (10.0, 0.15, 6.0), M["dark_steel"])
    add_box("WE_LabFloor", (WE, 0.0, -0.85), (12.0, 8.0, 0.08), M["dark_steel"])
    for lx, col, eng in ((-1.6, (0.85, 0.95, 1.0), 850.0), (1.5, (1.0, 0.90, 0.76), 720.0)):
        we_sp = bpy.data.lights.new(f"WE_LabLight_{lx}", "AREA")
        we_sp.energy = eng
        we_sp.color = col
        we_sp.size = 1.8
        we_so = bpy.data.objects.new(f"WE_LabLight_{lx}", we_sp)
        sc.collection.objects.link(we_so)
        we_so.location = (WE + lx, -2.1, 2.0)
        we_so.rotation_euler = (math.radians(56), 0, math.radians(-28 if lx < 0 else 28))

    acts_b = set(bpy.data.actions)
    ion_root, _ = import_living_glb("ion_drive.glb", (WE, 0.55, 0.88), scale=(0.56, 0.56, 0.56))
    for a in (set(bpy.data.actions) - acts_b):
        make_action_cyclic(a)

    cam_root, _ = import_living_glb("steampunk_camera.glb", (WE, -0.38, 0.86), scale=(0.38, 0.38, 0.38), rot=(0, math.radians(180), 0))
    cam_root.rotation_euler = (0, 0, 0)
    cam_root.keyframe_insert("rotation_euler", frame=sf0(8))
    cam_root.rotation_euler = (0, math.radians(420), 0)
    cam_root.keyframe_insert("rotation_euler", frame=tot_frames)
    set_linear_fcurves(cam_root)

    # 좌우 양쪽에서 실제 치차(Teeth)가 줄줄이 맞물려 역회전하는 10개의 대형 황동·강철·구리 기어 트레인!
    for sgn in (-1.0, 1.0):
        chain_centers = [
            (0.54, 0.42, 0.19, 18, "brass_gold",    1.45),
            (0.76, 0.72, 0.19, 18, "steel_bright", -1.45),
            (0.54, 1.02, 0.19, 18, "copper_metal",  1.45),
            (0.76, 1.32, 0.19, 18, "brass_gold",   -1.45),
            (1.10, 0.98, 0.25, 24, "steel_bright",  1.08),
        ]
        for gi, (dx, gz, pr, nth, mk, rps) in enumerate(chain_centers):
            g_obj = add_precision_spur_gear(
                f"WE_ChainGear_{int(sgn)}_{gi}",
                (WE + sgn * dx, -0.15, gz),
                pitch_r=pr, teeth=nth, thickness=0.065,
                mat=M[mk], hub_mat=M["dark_steel"], face_y=True,
                phase_deg=(10.0 if gi % 2 == 1 else 0.0),
            )
            g_obj.rotation_euler = (0.0, 0.0, 0.0)
            g_obj.keyframe_insert("rotation_euler", frame=1)
            g_obj.rotation_euler = (0.0, sgn * rps * TEST_DUR_S * 2.0 * math.pi, 0.0)
            g_obj.keyframe_insert("rotation_euler", frame=tot_frames)
            set_linear_fcurves(g_obj)

    # ★ 실제 Bullet Rigid Body 물리 시뮬레이션 전 프레임 베이크! ★
    print("[RIGID BODY PHYSICS] Baking 961-frame Bullet collision & explosion physics...", flush=True)
    bpy.ops.ptcache.free_bake_all()
    bpy.ops.ptcache.bake_all(bake=True)
    print("[RIGID BODY PHYSICS] Bake complete!", flush=True)


# ---------------------------------------------------------------------------
# 5. 9개 어절 1:1 Linear 무빙 카메라 (S01 ~ S09, 0.00s ~ 16.02s @ 60fps)
# ---------------------------------------------------------------------------
def build_camera_16s(sc, bg_node, mix_node, mp_node, screens, fps, tot_frames):
    cd = bpy.data.cameras.new("Cam_Living16s")
    cd.lens = 32.0
    cd.clip_start = 0.05
    cd.clip_end = 250.0
    cd.dof.use_dof = True
    cam = bpy.data.objects.new("Cam_Living16s", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    dof_tgt = bpy.data.objects.new("Cam_LivingFocus", None)
    sc.collection.objects.link(dof_tgt)
    cd.dof.focus_object = dof_tgt

    WA, WB, WC, WD, WE = 0.0, 80.0, 160.0, 240.0, 320.0
    ENV_CAFE = (1.05, 0.00, 35.0)
    ENV_DARK = (0.28, 1.00, 120.0)
    ENV_HELL = (0.35, 1.00, 15.0)

    specs = [
        # S01: 만약 데이트하러 나온 여친이 (손짓·대화 중인 여친 + 좌우 뒤편 대화 손님 2팀 + 햇살 창밖 직립 보행자/주행 페라리 + 흔들리는 펜던트 조명!)
        ("S01_LivingCafeHook",   (WA-0.36,-0.62, 1.22), (WA-0.12,-0.36, 1.17), (WA+0.0, 0.76, 1.06), (WA+0.0, 0.80, 1.10), 27.0, 33.0,  1.2, 4.8, ENV_CAFE),
        # S02: 갑자기 눈을 가늘게 뜨고 (여친 눈동자 정밀 초점 f/5.6 + 실제 ARKit 실눈·미간 찌푸림 + 창밖 지나가는 빨간 페라리!)
        ("S02_RealARKitSquint",  (WA+0.08, 0.10, 1.15), (WA+0.02, 0.28, 1.14), (WA+0.0, 0.74, 1.13), (WA+0.0, 0.74, 1.14), 40.0, 47.0, -1.5, 5.6, ENV_CAFE),
        # S03: 오빠 나 오늘 뭐 달라진 거 없어라고 물어본다면 (실제 음절 립싱크 + 양손 제스처 & 뒤편 손님들 대화 & 창밖 거리!)
        ("S03_LipSyncGesture",   (WA-0.28,-0.18, 1.18), (WA-0.46,-0.62, 1.22), (WA+0.0, 0.76, 1.10), (WA+0.0, 0.74, 1.05), 33.0, 27.0,  1.6, 4.8, ENV_CAFE),
        # S04: 여기서 3초 안에 정답 못 맞히면 (선명한 롤렉스 다이얼 초침·서브핸즈 초고속 회전 + 치차가 맞물려 역회전하는 8개 황동·강철 스퍼 기어!)
        ("S04_RolexGearBomb",    (WB-0.36,-1.65, 1.06), (WB+0.24,-1.28, 0.98), (WB+0.0, 0.02, 0.98), (WB+0.0, 0.02, 0.96), 30.0, 36.0, -2.5, 5.0, ENV_DARK),
        # S05: 그날 데이트는 바로 지옥행입니다 (용암 균열 현무암 동굴에서 실제 Bullet 물리 폭발로 비산하는 테이블·타일·화산암 + 양팔 휘젓는 패닉 남친!)
        ("S05_RigidBodyHell",    (WC-0.52,-1.95, 1.16), (WC+0.62,-2.45, 1.44), (WC+0.0, 0.35, 0.76), (WC+0.0, 0.45, 0.88), 26.0, 23.0,  3.2, 4.5, ENV_HELL),
        # S06: 솔직히 어제랑 ㅈㄴ 똑같은데 (서로 다른 모션캡처로 살아 움직이는 어제 vs 오늘 쌍둥이 여친 & 고채도 시안/에메랄드 레이저 스캔 링!)
        ("S06_LivingTwinScan",   (WD-0.38,-2.22, 1.16), (WD+0.38,-2.22, 1.16), (WD-0.08,0.35, 1.02), (WD+0.08,0.35, 1.02), 27.0, 29.0,  0.0, 4.8, ENV_DARK),
        # S07: 뭘 맞히라는 거야 ㅅㅂ (1프레임 칼하드컷 -> 남친의 실시간 모션캡처 목·어깨 좌표를 매 프레임 추적하여 얼굴과 양손 제스처가 화면 정중앙에 완벽히 잡힘!)
        ("S07_BFPanicMocap",     (WA-0.18, 0.22, 1.20), (WA+0.14, 0.08, 1.18), (WA+0.0,-0.80, 1.04), (WA+0.0,-0.82, 1.06), 30.0, 35.0, -2.2, 4.8, ENV_CAFE),
        # S08: 인간의 눈으론 어림도 없으니 (PrimaryIonDrive 터빈 + 치차가 맞물려 돌아가는 10개 대형 황동·강철 기어 트레인!)
        ("S08_GearTurbineLab",   (WE-0.95,-2.35, 1.12), (WE-0.28,-1.82, 0.98), (WE+0.0, 0.05, 0.88), (WE+0.0, 0.00, 0.86), 27.0, 32.0,  2.2, 4.5, ENV_DARK),
        # S09: 과학의 힘을 빌려야 하는데 (고속 회전하는 steampunk_camera 황동 광학 경통 & 맞물림 기어 매크로!)
        ("S09_OpticGearsMacro",  (WE+0.72,-1.68, 0.96), (WE+0.24,-1.22, 0.88), (WE+0.0,-0.22, 0.86), (WE+0.0,-0.32, 0.86), 33.0, 41.0, -2.2, 4.5, ENV_DARK),
    ]

    bg_str = bg_node.inputs["Strength"]
    mix_fac = mix_node.inputs["Fac"]
    mp_rot = mp_node.inputs["Rotation"]

    beats = []
    for idx, bspec in enumerate(specs):
        sc_item = screens[idx]
        bname, cs, ce, ls, le, l0, l1, rdeg, fst, env_p = bspec
        f0 = 1 if idx == 0 else max(1, int(round(sc_item["t0"] * fps)))
        f1 = tot_frames if idx == len(specs) - 1 else min(tot_frames, int(round(sc_item["t1"] * fps)) - 1)
        beats.append((idx + 1, bname, f0, f1, sc_item["text"]))

        c_s, c_e = Vector(cs), Vector(ce)
        l_s, l_e = Vector(ls), Vector(le)
        span = max(1, f1 - f0)
        arm_bf = bpy.data.objects.get("Arm_WA_BF")
        for f in range(f0, f1 + 1):
            u = (f - f0) / span
            c_pos = c_s.lerp(c_e, u)
            g_pos = l_s.lerp(l_e, u)
            # S07 남친 컷에서는 모션캡처로 상체가 크게 움직여도 항상 남친 얼굴·가슴 중심을 카메라가 실시간 추적!
            if bname == "S07_BFPanicMocap" and arm_bf is not None:
                sc.frame_set(f)
                pb_nk = arm_bf.pose.bones.get("Neck") or arm_bf.pose.bones.get("Head")
                if pb_nk is not None:
                    nk_w = arm_bf.matrix_world @ pb_nk.head
                    g_pos = Vector((nk_w.x, nk_w.y, nk_w.z - 0.04))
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
    return beats


# ---------------------------------------------------------------------------
# 6. 메인 빌더 & '연속 프레임 실제 움직임 검증(verify_motion)' / 60fps 본 렌더
# ---------------------------------------------------------------------------
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["verify_motion", "render_all"], default="verify_motion")
    ap.add_argument("--blend", type=Path, default=EP / "preview15_living" / "living16s_60fps.blend")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--res-pct", type=int, default=50)
    args = ap.parse_args(argv)

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    screens = json.loads((AUD / "screens_synced.json").read_text(encoding="utf-8"))[:9]
    tot_frames = int(round(TEST_DUR_S * args.fps))

    if args.mode == "render_all" and args.blend.is_file():
        bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
        sc = bpy.context.scene
        setup_cycles_60fps_mblur(sc, fps=args.fps, samples=args.samples, res_pct=args.res_pct)
        beats = []
    else:
        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        setup_cycles_60fps_mblur(sc, fps=args.fps, samples=args.samples, res_pct=args.res_pct)
        bg_node, mix_node, mp_node = setup_world_hdri(sc)

        M = {
            "brick_pbr":     make_pbr_mat("PBR_Brick", PBR_SHARED / "brick", scale=(0.5, 0.5, 0.5), bump_str=0.7),
            "concrete_pbr":  make_pbr_mat("PBR_Concrete", PBR_SHARED / "concrete", scale=(0.35, 0.35, 0.35), bump_str=0.5),
            "wood_warm":     make_solid_mat("Wood_Warm", (0.28, 0.14, 0.05), roughness=0.35, coat=0.35),
            "dark_steel":    make_solid_mat("Dark_Steel", (0.042, 0.048, 0.060), metallic=0.85, roughness=0.30),
            "basalt_dark":   make_solid_mat("Basalt_Dark", (0.028, 0.026, 0.030), metallic=0.15, roughness=0.72),
            "brass_gold":    make_solid_mat("Brass_Gold", (0.86, 0.62, 0.22), metallic=0.94, roughness=0.22),
            "steel_bright":  make_solid_mat("Steel_Bright", (0.74, 0.77, 0.82), metallic=0.95, roughness=0.20),
            "copper_metal":  make_solid_mat("Copper_Metal", (0.82, 0.41, 0.24), metallic=0.93, roughness=0.24),
            "navy_knit":     make_solid_mat("BF_NavySweater", (0.06, 0.13, 0.28), roughness=0.68),
            "asphalt":       make_solid_mat("Street_Asphalt", (0.055, 0.058, 0.065), roughness=0.78),
            "cream_wall":    make_solid_mat("Shop_Cream", (0.82, 0.76, 0.66), roughness=0.65),
            "sage_wall":     make_solid_mat("Shop_Sage", (0.52, 0.62, 0.54), roughness=0.65),
            "terracotta":    make_solid_mat("Awning_Terra", (0.72, 0.24, 0.14), roughness=0.58),
            "warm_win_glow": make_emit_mat("Shop_WinGlow", (1.0, 0.86, 0.62), strength=2.2),
            "day_sky_emit":  make_emit_mat("Day_Sky", (0.56, 0.76, 0.98), strength=1.8),
            "flame_red":     make_emit_mat("Flame_Red", (1.0, 0.08, 0.01), strength=3.8),
            "flame_orange":  make_emit_mat("Flame_Orange", (1.0, 0.34, 0.02), strength=3.6),
            "emit_cyan":     make_emit_mat("Emit_Cyan", (0.02, 0.82, 1.0), strength=4.2),
            "emit_emerald":  make_emit_mat("Emit_Emerald", (0.02, 1.0, 0.36), strength=4.2),
        }

        build_living_16s_worlds(sc, M, screens, args.fps, tot_frames)
        beats = build_camera_16s(sc, bg_node, mix_node, mp_node, screens, args.fps, tot_frames)

        sc.frame_start = 1
        sc.frame_end = tot_frames
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
        print(f"[LIVING 16S V2 BUILD OK] Saved {tot_frames}-frame 60fps .blend in {time.time()-t0:.1f}s -> {args.blend}", flush=True)

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    if args.mode == "verify_motion":
        for idx_b, bname, f0, f1, stxt in beats:
            span = max(6, f1 - f0)
            tri = [
                int(round(f0 + span * 0.20)),
                int(round(f0 + span * 0.50)),
                int(round(f0 + span * 0.80)),
            ]
            for sub_i, fm in enumerate(tri):
                sc.frame_set(fm)
                fp = out_dir / f"b{idx_b:02d}_{sub_i}_{bname}_f{fm:04d}.jpg"
                sc.render.filepath = str(fp)
                bpy.ops.render.render(write_still=True)
            print(f"[MOTION VERIFY {idx_b:02d}/09] {bname} frames={tri} ('{stxt}')", flush=True)
    else:
        t_all = time.time()
        sc.frame_start = 1
        sc.frame_end = tot_frames
        sc.frame_step = 1
        sc.render.use_overwrite = True
        sc.render.use_placeholder = False
        sc.render.use_file_extension = True
        sc.render.filepath = str(out_dir / "frame_####")
        done_cnt = [0]

        def _on_post(scene, _deps=None):
            done_cnt[0] += 1
            if done_cnt[0] % 60 == 0 or done_cnt[0] == tot_frames:
                el = time.time() - t_all
                print(f"[RENDER 60FPS] {done_cnt[0]}/{tot_frames} (f={scene.frame_current}) | avg={el/done_cnt[0]:.2f}s/f | elapsed={el/60:.1f}m", flush=True)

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
