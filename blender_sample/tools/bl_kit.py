"""Blender 5.3 하드서피스 키트배싱 & 프로시저럴 PBR 머티리얼 공용 라이브러리 (만궁실/Zack D. Films 스타일)."""
import math
import bpy
from mathutils import Vector, Euler


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = 60
    sc.eevee.taa_render_samples = 24
    sc.eevee.use_shadows = True
    try:
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    return sc


def setup_world_sky(sc):
    world = bpy.data.worlds.new("MG_World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # 세련된 딥 네이비~스틸 블루 시뮬레이션 스튜디오 스카이 그라데이션
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.018, 0.026, 0.048, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.055, 0.095, 0.165, 1.0)
    e2 = ramp.color_ramp.elements.new(1.0)
    e2.color = (0.012, 0.020, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 1.15
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def mat_pbr(name, color=(0.5, 0.5, 0.5), metallic=0.0, roughness=0.4,
            emission=None, em_strength=0.0, coat=0.0, transmission=0.0, alpha=1.0,
            noise_scale=0.0, bump_strength=0.0, roughness_var=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if alpha < 1.0 or transmission > 0.1:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength

    if noise_scale > 0 and (bump_strength > 0 or roughness_var > 0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        if roughness_var > 0:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.2
            mr.inputs["From Max"].default_value = 0.8
            mr.inputs["To Min"].default_value = max(0.03, roughness - roughness_var)
            mr.inputs["To Max"].default_value = min(0.98, roughness + roughness_var)
            nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        if bump_strength > 0:
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump_strength
            bmp.inputs["Distance"].default_value = 0.03
            nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_fried_chicken():
    """Voronoi + Noise 기반 리얼 바삭 황금 후라이드 치킨 셰이더."""
    if "Mat_FriedChicken" in bpy.data.materials:
        return bpy.data.materials["Mat_FriedChicken"]
    m = bpy.data.materials.new("Mat_FriedChicken")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 26.0
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 14.0
    nz.inputs["Detail"].default_value = 8.0
    mix_f = nt.nodes.new("ShaderNodeMath")
    mix_f.operation = "ADD"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.24, 0.08, 0.012, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.78, 0.36, 0.035, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.78
    bmp.inputs["Distance"].default_value = 0.045
    bsdf.inputs["Roughness"].default_value = 0.38
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], mix_f.inputs[0])
    nt.links.new(nz.outputs["Fac"], mix_f.inputs[1])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix_f.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_bevel(obj, width=0.025, segments=3, smooth=True):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj


def make_box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.02, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        add_bevel(o, width=bevel, segments=2)
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def make_cyl(name, r=0.5, depth=1.0, vertices=32, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.015, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel > 0:
        add_bevel(o, width=bevel, segments=2)
    else:
        for poly in o.data.polygons:
            poly.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def make_torus(name, major_r=1.0, minor_r=0.1, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=40, minor_segments=16, location=loc, rotation=rot
    )
    o = bpy.context.active_object
    o.name = name
    for poly in o.data.polygons:
        poly.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def make_cone(name, r1=1.0, r2=0.0, depth=2.0, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, open_ends=False):
    fill = "NOTHING" if open_ends else "NGON"
    bpy.ops.mesh.primitive_cone_add(
        vertices=36, radius1=r1, radius2=r2, depth=depth, end_fill_type=fill, location=loc, rotation=rot
    )
    o = bpy.context.active_object
    o.name = name
    for poly in o.data.polygons:
        poly.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def make_sphere(name, r=0.5, loc=(0, 0, 0), scale=(1, 1, 1), mat=None, parent=None, segs=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=max(12, segs // 2), radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    for poly in o.data.polygons:
        poly.use_smooth = True
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def make_empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if parent:
        o.parent = parent
    return o


def add_light(name, kind, energy, loc, rot=(0, 0, 0), color=(1, 1, 1), size=2.0):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
    elif kind == "POINT":
        ld.shadow_soft_size = size
    elif kind == "SUN":
        ld.angle = math.radians(3.5)
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot
    return lo


def make_aimed_camera(name, lens=32.0, dof_fstop=0.0):
    """카메라 + Target Empty (Track-To 제약조건) 세트로 어떤 복잡한 3D 스플라인에서도 피사체를 정확히 조준!"""
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 900.0
    co = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(co)
    tgt = make_empty(name + "_Target", (0, 0, 0))
    con = co.constraints.new(type="TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    if dof_fstop > 0:
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = dof_fstop
    return co, tgt


def kf_loc(obj, frame, loc, interp="BEZIER"):
    obj.location = loc
    obj.keyframe_insert(data_path="location", frame=frame)


def kf_rot(obj, frame, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def kf_scale(obj, frame, sc):
    obj.scale = sc
    obj.keyframe_insert(data_path="scale", frame=frame)


def kf_lens(cam_obj, frame, lens):
    cam_obj.data.lens = lens
    cam_obj.data.keyframe_insert(data_path="lens", frame=frame)


def kf_cam(cam_obj, tgt_obj, frame, cam_loc, tgt_loc, lens=None):
    kf_loc(cam_obj, frame, cam_loc)
    kf_loc(tgt_obj, frame, tgt_loc)
    if lens is not None:
        kf_lens(cam_obj, frame, lens)


def bind_camera_at(sc, cam_obj, frame, label=None):
    mk = sc.timeline_markers.new(label or cam_obj.name, frame=frame)
    mk.camera = cam_obj
    return mk
