"""만궁실 스타일 Blender 5.3 60fps 샘플 1편: 「배달 치킨 3초 레일건 직배송」 3D 월드·메카닉·스플라인 카메라 빌더 (v2 시각검수 보정본).

실행:
  blender.exe --background --python build_scene_chicken_railgun.py -- --mode preview --out <dir>
  blender.exe --background --python build_scene_chicken_railgun.py -- --mode full --out <dir>
"""
import argparse
import math
import random
import sys
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bl_kit as K

FPS = 60
TOTAL_FRAMES = 3562  # 59.37s @ 60fps


def iter_action_fcurves(act):
    fcs = getattr(act, "fcurves", None)
    if fcs:
        for fc in fcs:
            yield fc
    for layer in getattr(act, "layers", []):
        for strip in getattr(layer, "strips", []):
            for bag in getattr(strip, "channelbags", []):
                for fc in getattr(bag, "fcurves", []):
                    yield fc


def set_interp(obj, mode="BEZIER", f0=None, f1=None):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    for fc in iter_action_fcurves(ad.action):
        for kp in fc.keyframe_points:
            if f0 is not None and kp.co.x < f0:
                continue
            if f1 is not None and kp.co.x > f1:
                continue
            kp.interpolation = mode


def build_materials():
    M = {}
    M["asphalt"] = K.mat_pbr("Asphalt", (0.042, 0.045, 0.052), roughness=0.78, noise_scale=35, bump_strength=0.18, roughness_var=0.12)
    M["sidewalk"] = K.mat_pbr("Sidewalk", (0.14, 0.15, 0.17), roughness=0.74, noise_scale=25, bump_strength=0.12)
    M["lane_white"] = K.mat_pbr("LaneWhite", (0.88, 0.90, 0.93), roughness=0.45, emission=(0.75, 0.80, 0.85), em_strength=0.25)
    M["lane_yellow"] = K.mat_pbr("LaneYellow", (0.95, 0.68, 0.06), roughness=0.45, emission=(0.95, 0.65, 0.04), em_strength=0.35)
    M["concrete"] = K.mat_pbr("Concrete", (0.32, 0.34, 0.37), roughness=0.76, noise_scale=18, bump_strength=0.22)
    M["charred"] = K.mat_pbr("CharredConcrete", (0.08, 0.06, 0.05), roughness=0.88, noise_scale=24, bump_strength=0.32)
    M["apt_wall"] = K.mat_pbr("AptWall", (0.44, 0.46, 0.50), roughness=0.68, noise_scale=12, bump_strength=0.12)
    M["cut_trim"] = K.mat_pbr("CutTrim", (0.025, 0.028, 0.036), metallic=0.35, roughness=0.35)
    M["steel"] = K.mat_pbr("BrushedSteel", (0.58, 0.61, 0.66), metallic=0.92, roughness=0.26, noise_scale=40, roughness_var=0.08)
    M["dark_steel"] = K.mat_pbr("DarkSteel", (0.11, 0.13, 0.16), metallic=0.88, roughness=0.32, noise_scale=22, bump_strength=0.08)
    M["bay_interior"] = K.mat_pbr("BayInterior", (0.04, 0.05, 0.07), metallic=0.75, roughness=0.38)
    M["chrome"] = K.mat_pbr("Chrome", (0.86, 0.89, 0.94), metallic=1.0, roughness=0.10)
    M["titanium"] = K.mat_pbr("Titanium", (0.66, 0.70, 0.76), metallic=0.94, roughness=0.21, coat=0.3, noise_scale=30, roughness_var=0.06)
    M["ind_yellow"] = K.mat_pbr("IndYellow", (0.94, 0.60, 0.03), metallic=0.18, roughness=0.28, coat=0.4)
    M["wood_oak"] = K.mat_pbr("WoodOak", (0.24, 0.13, 0.06), roughness=0.48, noise_scale=12, bump_strength=0.16)
    M["kitchen_tile"] = K.mat_pbr("KitchenTile", (0.68, 0.72, 0.76), roughness=0.24, coat=0.3, noise_scale=18, bump_strength=0.05)
    M["kitchen_wall"] = K.mat_pbr("KitchenWall", (0.76, 0.75, 0.71), roughness=0.58)
    M["oil_gold"] = K.mat_pbr("GoldenOil", (0.92, 0.48, 0.03), roughness=0.08, transmission=0.40, emission=(0.88, 0.42, 0.02), em_strength=0.85)
    M["chicken"] = K.mat_fried_chicken()
    M["chicken_cold"] = K.mat_pbr("ColdChicken", (0.34, 0.23, 0.11), roughness=0.82, noise_scale=24, bump_strength=0.52)
    M["bone_white"] = K.mat_pbr("BoneWhite", (0.92, 0.89, 0.82), roughness=0.42)
    M["kraft_box"] = K.mat_pbr("KraftBox", (0.46, 0.30, 0.16), roughness=0.84, noise_scale=22, bump_strength=0.14)
    M["paper_white"] = K.mat_pbr("PaperWhite", (0.92, 0.92, 0.90), roughness=0.65, emission=(0.85, 0.85, 0.82), em_strength=0.15)
    M["glass_tube"] = K.mat_pbr("GlassTube", (0.68, 0.86, 0.98), roughness=0.06, transmission=0.78, alpha=0.22)
    # 채도가 살아있는 선명한 레드/시안/앰버 발광 (AgX 화이트 클리핑 방지!)
    M["red_light"] = K.mat_pbr("RedSignal", (0.95, 0.02, 0.02), roughness=0.2, emission=(1.0, 0.02, 0.015), em_strength=6.5)
    M["cyan_plasma"] = K.mat_pbr("CyanPlasma", (0.04, 0.78, 1.0), roughness=0.15, emission=(0.05, 0.82, 1.0), em_strength=11.0)
    M["amber_led"] = K.mat_pbr("AmberLED", (1.0, 0.48, 0.02), roughness=0.2, emission=(1.0, 0.45, 0.01), em_strength=7.5)
    M["win_warm"] = K.mat_pbr("WinWarm", (1.0, 0.78, 0.46), roughness=0.2, emission=(1.0, 0.74, 0.40), em_strength=3.2)
    M["win_dark"] = K.mat_pbr("WinDark", (0.05, 0.08, 0.13), metallic=0.4, roughness=0.12)
    M["phone_screen"] = K.mat_pbr("PhoneScreen", (0.03, 0.06, 0.13), roughness=0.12, emission=(0.05, 0.14, 0.30), em_strength=0.95)
    M["phone_card"] = K.mat_pbr("PhoneCard", (0.08, 0.14, 0.24), roughness=0.2, emission=(0.10, 0.20, 0.36), em_strength=0.8)
    M["app_accent"] = K.mat_pbr("AppAccent", (0.02, 0.88, 0.72), roughness=0.15, emission=(0.02, 0.92, 0.75), em_strength=3.2)
    M["flame_core"] = K.mat_pbr("FlameCore", (1.0, 0.42, 0.03), roughness=0.1, emission=(1.0, 0.38, 0.02), em_strength=16.0)
    M["shockwave"] = K.mat_pbr("Shockwave", (0.65, 0.92, 1.0), roughness=0.08, emission=(0.55, 0.90, 1.0), em_strength=3.4, alpha=0.30)
    M["cola_red"] = K.mat_pbr("ColaLabelRed", (0.86, 0.02, 0.03), roughness=0.18, coat=0.6, emission=(0.55, 0.01, 0.01), em_strength=0.45)
    M["cola_liquid"] = K.mat_pbr("ColaLiquid", (0.055, 0.016, 0.006), roughness=0.09, coat=0.85)
    M["cola_foam"] = K.mat_pbr("ColaFoam", (0.44, 0.24, 0.10), roughness=0.38, emission=(0.32, 0.17, 0.07), em_strength=0.55, noise_scale=18, bump_strength=0.38)
    M["foam_cream"] = K.mat_pbr("FoamCream", (0.78, 0.62, 0.42), roughness=0.42, emission=(0.55, 0.42, 0.26), em_strength=0.45, noise_scale=20, bump_strength=0.30)
    M["steam_white"] = K.mat_pbr("SteamWhite", (0.92, 0.94, 0.97), roughness=0.55, emission=(0.80, 0.84, 0.88), em_strength=0.85, alpha=0.42)
    M["scooter_blue"] = K.mat_pbr("ScooterBlue", (0.06, 0.44, 0.88), metallic=0.3, roughness=0.28, coat=0.4)
    return M


def build_chicken_cluster(name, parent, loc, mat, bone_mat, count=6, radius=0.17):
    """누가 봐도 즉시 인식되는 바삭한 황금 치킨 닭다리(Drumstick) + 순살 클러스터!"""
    root = K.make_empty(name, loc=loc, parent=parent)
    for i in range(count):
        ang = i * (2 * math.pi / max(1, count))
        rr = 0.04 if i == 0 else radius * (0.72 + 0.25 * (i % 2))
        px = rr * math.cos(ang)
        py = rr * math.sin(ang)
        pz = 0.085 if i == 0 else 0.03 + 0.025 * (i % 2)
        rot_z = ang + 0.5
        piece = K.make_empty(f"{name}_d{i}", loc=(px, py, pz), rot=(math.radians(14), math.radians(-18), rot_z), parent=root)
        K.make_sphere(
            f"{name}_meat{i}", r=0.095, loc=(0, 0, 0),
            scale=(1.38, 0.88, 0.82), mat=mat, parent=piece, segs=20
        )
        # 짝수 조각은 리얼 닭다리 뼈대 손잡이 추가!
        if i % 2 == 0:
            K.make_cyl(f"{name}_bone{i}", r=0.020, depth=0.13, loc=(0.14, 0, 0.01), rot=(0, math.radians(90), 0), mat=bone_mat, bevel=0.003, parent=piece)
            K.make_sphere(f"{name}_knA{i}", r=0.026, loc=(0.20, 0.014, 0.01), mat=bone_mat, parent=piece, segs=12)
            K.make_sphere(f"{name}_knB{i}", r=0.026, loc=(0.20, -0.014, 0.01), mat=bone_mat, parent=piece, segs=12)
    return root


def build_cola_bottle(name, parent, M, loc=(0, 0, 0)):
    root = K.make_empty(name, loc=loc, parent=parent)
    K.make_cyl(f"{name}_Body", r=0.118, depth=0.40, loc=(0, 0, 0.20), mat=M["cola_liquid"], bevel=0.025, parent=root)
    K.make_cyl(f"{name}_Bottom", r=0.114, depth=0.10, loc=(0, 0, 0.05), mat=M["cola_liquid"], bevel=0.02, parent=root)
    K.make_cyl(f"{name}_Label", r=0.122, depth=0.16, loc=(0, 0, 0.22), mat=M["cola_red"], bevel=0.005, parent=root)
    K.make_cyl(f"{name}_Wave", r=0.124, depth=0.024, loc=(0, 0, 0.22), mat=M["paper_white"], bevel=0.003, parent=root)
    K.make_cone(f"{name}_Neck", r1=0.115, r2=0.038, depth=0.15, loc=(0, 0, 0.46), mat=M["cola_liquid"], parent=root)
    K.make_cyl(f"{name}_Ring", r=0.044, depth=0.016, loc=(0, 0, 0.52), mat=M["cola_red"], bevel=0.003, parent=root)
    cap = K.make_cyl(f"{name}_Cap", r=0.043, depth=0.050, loc=(0, 0, 0.555), mat=M["cola_red"], bevel=0.006, parent=root)
    return root, cap


def build_capsule(name, M, loc=(0, 0, 0)):
    """내부 중공 격실(Hollow Payload Bay)이 실제로 열려 치킨과 콜라가 선명히 보이는 티타늄 보온 캡슐!"""
    root = K.make_empty(name, loc=loc)
    # 상부 노즈콘 + 상단 캡 + 하단 베이스 캡
    K.make_cyl(f"{name}_TopCap", r=0.54, depth=0.22, vertices=8, loc=(0, 0, 0.58), mat=M["titanium"], bevel=0.025, parent=root)
    K.make_cyl(f"{name}_BotCap", r=0.54, depth=0.24, vertices=8, loc=(0, 0, -0.58), mat=M["titanium"], bevel=0.025, parent=root)
    K.make_cone(f"{name}_Nose", r1=0.53, r2=0.14, depth=0.55, loc=(0, 0, 0.96), mat=M["dark_steel"], parent=root)
    K.make_cyl(f"{name}_Tail", r=0.46, depth=0.25, vertices=8, loc=(0, 0, -0.80), mat=M["dark_steel"], bevel=0.02, parent=root)

    # 후면(+Y) 및 좌우 측면 티타늄 장갑 벽체 -> 전면(-Y)은 뻥 뚫린 실제 중공 격실!
    K.make_box(f"{name}_BackHull", size=(0.94, 0.36, 0.96), loc=(0, 0.32, 0.0), mat=M["titanium"], bevel=0.025, parent=root)
    K.make_box(f"{name}_SideHullL", size=(0.18, 0.82, 0.96), loc=(-0.44, -0.02, 0.0), mat=M["titanium"], bevel=0.02, parent=root)
    K.make_box(f"{name}_SideHullR", size=(0.18, 0.82, 0.96), loc=(0.44, -0.02, 0.0), mat=M["titanium"], bevel=0.02, parent=root)
    K.make_box(f"{name}_BayLiner", size=(0.74, 0.06, 0.90), loc=(0, 0.14, 0.0), mat=M["bay_interior"], bevel=0.01, parent=root)
    # 격실 내부 웜 LED 조명 바 (열렸을 때 치킨과 콜라가 황금빛으로 빛남!)
    K.make_box(f"{name}_BayLED", size=(0.58, 0.08, 0.04), loc=(0, -0.05, 0.43), mat=M["win_warm"], bevel=0.005, parent=root)

    # 발광 상태 링 2개
    K.make_torus(f"{name}_RingTop", major_r=0.55, minor_r=0.026, loc=(0, 0, 0.56), mat=M["cyan_plasma"], parent=root)
    K.make_torus(f"{name}_RingBot", major_r=0.55, minor_r=0.026, loc=(0, 0, -0.56), mat=M["amber_led"], parent=root)

    # 양문형 슬라이딩 티타늄 해치 도어 (앞면 -Y 방향 개폐)
    door_l = K.make_box(f"{name}_DoorL", size=(0.38, 0.07, 0.92), loc=(-0.19, -0.46, 0.0), mat=M["titanium"], bevel=0.015, parent=root)
    door_r = K.make_box(f"{name}_DoorR", size=(0.38, 0.07, 0.92), loc=(0.19, -0.46, 0.0), mat=M["titanium"], bevel=0.015, parent=root)

    # 전면 슬라이드 아웃 서빙 캐리지 (치킨 트레이 + 우측 콜라 홀더 일체형!)
    payload = K.make_empty(f"{name}_Payload", loc=(0, -0.06, -0.34), parent=root)
    tray = K.make_cyl(f"{name}_Tray", r=0.25, depth=0.045, loc=(-0.11, 0, 0.0), mat=M["chrome"], parent=payload)
    chk = build_chicken_cluster(f"{name}_HotChicken", tray, (0, 0, 0.04), M["chicken"], M["bone_white"], count=6, radius=0.14)
    K.make_torus(f"{name}_ColaHolder", major_r=0.13, minor_r=0.016, loc=(0.24, -0.04, 0.14), mat=M["chrome"], parent=payload)
    cola, cap = build_cola_bottle(f"{name}_Cola", payload, M, loc=(0.24, -0.04, -0.02))

    # 전방 역추진 로켓 노즐 & 화염 콘 4개 (45도 외향 분사, 초기 스케일 0.001)
    flames = []
    for i in range(4):
        ang = math.radians(45 + i * 90)
        fx = 0.44 * math.cos(ang)
        fy = 0.44 * math.sin(ang)
        fl = K.make_cone(
            f"{name}_RetroFlame{i}", r1=0.22, r2=0.02, depth=2.6,
            loc=(fx * 1.35, fy * 1.35, 1.75),
            rot=(-0.22 * math.sin(ang), 0.22 * math.cos(ang), 0),
            mat=M["flame_core"], parent=root
        )
        fl.scale = (0.001, 0.001, 0.001)
        flames.append(fl)

    # 초음속 비행 시 꼬리 플라즈마 슬립스트림 트레일
    trail = K.make_cone(f"{name}_MachTrail", r1=0.45, r2=0.04, depth=5.5, loc=(0, 0, -3.6), rot=(math.radians(180), 0, 0), mat=M["cyan_plasma"], parent=root)
    trail.scale = (0.001, 0.001, 0.001)

    return {
        "root": root, "door_l": door_l, "door_r": door_r, "payload": payload,
        "tray": tray, "chicken": chk, "cola": cola, "cola_cap": cap,
        "flames": flames, "trail": trail
    }


def build_zone_a_dining(M):
    """Zone A (-80, 0, 0): 실내 천장 차광 + 식탁 스마트폰 배달앱 + 식은 치킨 박스 + 5,000원 영수증."""
    ox = -80.0
    K.make_box("ZA_Floor", size=(12, 12, 0.2), loc=(ox, 0, -0.1), mat=M["dark_steel"], bevel=0.0)
    K.make_box("ZA_Ceiling", size=(12, 12, 0.3), loc=(ox, 0, 4.2), mat=M["dark_steel"], bevel=0.0)  # 태양광 직사 차단!
    K.make_box("ZA_BackWall", size=(12, 0.3, 4.5), loc=(ox, 3.8, 2.1), mat=M["concrete"], bevel=0.0)
    K.make_box("ZA_Table", size=(4.2, 2.4, 0.10), loc=(ox + 0.5, 0.2, 0.76), mat=M["wood_oak"], bevel=0.02)
    K.add_light("ZA_Key", "AREA", 95, (ox + 0.2, -1.4, 2.6), rot=(math.radians(32), 0, 0), color=(1.0, 0.93, 0.84), size=2.2)
    K.add_light("ZA_Rim", "AREA", 65, (ox + 1.8, 1.8, 2.3), rot=(math.radians(-35), 0, 0), color=(0.55, 0.78, 1.0), size=1.8)

    # 스마트폰 (-80.0, -0.05, 0.83) — 선명한 다크모드 배달앱 UI
    ph = K.make_empty("ZA_Phone", loc=(ox, -0.05, 0.83), rot=(math.radians(10), 0, 0))
    K.make_box("Phone_Body", size=(0.46, 0.90, 0.045), loc=(0, 0, 0), mat=M["dark_steel"], bevel=0.016, parent=ph)
    K.make_box("Phone_Scr", size=(0.41, 0.84, 0.01), loc=(0, 0, 0.024), mat=M["phone_screen"], bevel=0.004, parent=ph)
    K.make_box("Phone_TopCard", size=(0.35, 0.16, 0.012), loc=(0, 0.27, 0.030), mat=M["red_light"], bevel=0.004, parent=ph)
    K.make_box("Phone_MapCard", size=(0.35, 0.42, 0.011), loc=(0, -0.04, 0.028), mat=M["phone_card"], bevel=0.004, parent=ph)
    K.make_box("Phone_BotCard", size=(0.35, 0.12, 0.011), loc=(0, -0.33, 0.028), mat=M["phone_card"], bevel=0.004, parent=ph)
    K.make_box("Phone_Route1", size=(0.028, 0.28, 0.013), loc=(-0.07, -0.02, 0.033), mat=M["app_accent"], bevel=0.003, parent=ph)
    K.make_box("Phone_Route2", size=(0.17, 0.028, 0.013), loc=(0.02, -0.15, 0.033), mat=M["app_accent"], bevel=0.003, parent=ph)
    dot = K.make_sphere("Phone_RiderDot", r=0.034, loc=(-0.07, 0.09, 0.039), mat=M["amber_led"], parent=ph)
    K.make_sphere("Phone_HomeDot", r=0.028, loc=(0.10, -0.15, 0.038), mat=M["red_light"], parent=ph)

    # 옆 빈 접시 & 젓가락
    K.make_cyl("ZA_Plate", r=0.28, depth=0.028, loc=(ox - 0.62, 0.05, 0.825), mat=M["paper_white"], bevel=0.01)
    K.make_box("ZA_Chop1", size=(0.016, 0.46, 0.016), loc=(ox - 0.28, 0.02, 0.825), mat=M["chrome"], bevel=0.004)
    K.make_box("ZA_Chop2", size=(0.016, 0.46, 0.016), loc=(ox - 0.24, 0.02, 0.825), mat=M["chrome"], bevel=0.004)

    # 우측 식은 치킨 상자 (ox + 1.25, 0.15, 0.82)
    bx = ox + 1.25
    K.make_box("ColdBox_Base", size=(0.72, 0.60, 0.20), loc=(bx, 0.15, 0.91), mat=M["kraft_box"], bevel=0.012)
    K.make_box("ColdBox_In", size=(0.66, 0.54, 0.02), loc=(bx, 0.15, 0.99), mat=M["paper_white"], bevel=0.004)
    K.make_box("ColdBox_Lid", size=(0.72, 0.60, 0.028), loc=(bx, 0.54, 1.24), rot=(math.radians(-68), 0, 0), mat=M["kraft_box"], bevel=0.008)
    build_chicken_cluster("ColdChicken", None, (bx, 0.15, 1.01), M["chicken_cold"], M["bone_white"], count=6, radius=0.19)

    # 영수증 스탠드 (bx + 0.72, 0.05, 0.82)
    rx = bx + 0.72
    K.make_cyl("Rcpt_Base", r=0.12, depth=0.03, loc=(rx, 0.05, 0.825), mat=M["dark_steel"])
    K.make_cyl("Rcpt_Pin", r=0.012, depth=0.58, loc=(rx, 0.05, 1.11), mat=M["chrome"])
    rc = K.make_box("Rcpt_Paper", size=(0.34, 0.014, 0.52), loc=(rx, 0.02, 1.13), rot=(math.radians(-8), 0, 0), mat=M["paper_white"], bevel=0.003)
    for k in range(6):
        is_fee = (k == 4)
        mat_bar = M["red_light"] if is_fee else M["cut_trim"]
        h_bar = 0.048 if is_fee else 0.018
        w_bar = 0.27 if is_fee else (0.18 if k == 0 else 0.23)
        K.make_box(f"Rcpt_Line{k}", size=(w_bar, 0.010, h_bar), loc=(0.0, -0.011, 0.19 - k * 0.072), mat=mat_bar, bevel=0.002, parent=rc)
    return {"phone": ph, "dot": dot, "receipt": rc, "ox": ox, "bx": bx, "rx": rx}


def build_city_and_apartments(M):
    """Zone B & D: 도로 시작점을 주방 앞(y = 5.5m)부터 배치해 단면도 주방 바닥 침범 완전 차단!"""
    K.make_box("City_Ground", size=(240, 260, 0.4), loc=(0, 75, -0.38), mat=M["sidewalk"], bevel=0.0)
    # 도로는 y = 5.5 .. 137.5 구간에만 깔림 (y = -4..+4 치킨집 주방 바닥과 완전 분리!)
    K.make_box("City_Road", size=(13.5, 132.0, 0.08), loc=(0, 71.5, -0.02), mat=M["asphalt"], bevel=0.0)
    K.make_box("Center_Line", size=(0.22, 128.0, 0.02), loc=(0, 71.5, 0.03), mat=M["lane_yellow"], bevel=0.0)
    for k in range(2, 21):
        for lx in (-3.3, 3.3):
            K.make_box(f"Dash_{k}_{lx}", size=(0.16, 3.2, 0.02), loc=(lx, k * 6.5, 0.03), mat=M["lane_white"], bevel=0.0)

    # 12개 빨간 신호등 갠트리 (y = 14..113) + 막힌 배달 오토바이 22대
    scooters = []
    rng = random.Random(7)
    for i in range(12):
        gy = 14.0 + i * 8.5
        K.make_cyl(f"TL_PoleL_{i}", r=0.14, depth=6.2, loc=(-7.0, gy, 3.1), mat=M["dark_steel"], bevel=0.0)
        K.make_cyl(f"TL_PoleR_{i}", r=0.14, depth=6.2, loc=(7.0, gy, 3.1), mat=M["dark_steel"], bevel=0.0)
        K.make_box(f"TL_Beam_{i}", size=(14.4, 0.22, 0.25), loc=(0, gy, 6.0), mat=M["dark_steel"], bevel=0.01)
        for sx in (-2.6, 0.0, 2.6):
            K.make_box(f"TL_Box_{i}_{sx}", size=(1.05, 0.35, 0.44), loc=(sx, gy - 0.15, 5.95), mat=M["cut_trim"], bevel=0.02)
            K.make_sphere(f"TL_Red_{i}_{sx}", r=0.16, loc=(sx - 0.26, gy - 0.34, 5.95), mat=M["red_light"], segs=14)
            K.make_sphere(f"TL_Off1_{i}_{sx}", r=0.14, loc=(sx + 0.04, gy - 0.33, 5.95), mat=M["dark_steel"], segs=12)
            K.make_sphere(f"TL_Off2_{i}_{sx}", r=0.14, loc=(sx + 0.30, gy - 0.33, 5.95), mat=M["dark_steel"], segs=12)

    for i in range(22):
        sy = 9.5 + i * 4.2 + rng.uniform(-0.35, 0.35)
        sx = rng.choice([-4.6, -1.8, 1.8, 4.6]) + rng.uniform(-0.25, 0.25)
        sc_root = K.make_empty(f"Scooter_{i}", loc=(sx, sy, 0.04))
        body_mat = M["scooter_blue"] if i % 2 == 0 else M["cola_red"]
        K.make_box(f"Sc_Body_{i}", size=(0.55, 1.45, 0.55), loc=(0, 0, 0.45), mat=body_mat, bevel=0.05, parent=sc_root)
        K.make_cyl(f"Sc_WhF_{i}", r=0.28, depth=0.16, loc=(0, 0.55, 0.28), rot=(0, math.radians(90), 0), mat=M["cut_trim"], bevel=0.01, parent=sc_root)
        K.make_cyl(f"Sc_WhB_{i}", r=0.28, depth=0.16, loc=(0, -0.55, 0.28), rot=(0, math.radians(90), 0), mat=M["cut_trim"], bevel=0.01, parent=sc_root)
        K.make_box(f"Sc_Box_{i}", size=(0.62, 0.58, 0.56), loc=(0, -0.52, 0.96), mat=M["ind_yellow"] if i % 3 == 0 else body_mat, bevel=0.03, parent=sc_root)
        K.make_sphere(f"Sc_HL_{i}", r=0.09, loc=(0, 0.74, 0.62), mat=M["amber_led"], parent=sc_root, segs=12)
        scooters.append(sc_root)

    # 도로 양옆 빌딩 숲 (4면 모두 창문 배치 + x = ±26m 로 마하 3 트래킹 배경 속도감 극대화!)
    b_locs = [(-26, 28, 24), (26, 28, 28), (-27, 62, 34), (27, 62, 30), (-26, 98, 38), (26, 98, 36), (-28, 142, 54), (28, 142, 54)]
    for bi, (bx, by, bh) in enumerate(b_locs):
        K.make_box(f"Bldg_{bi}", size=(13.0, 16.0, bh), loc=(bx, by, bh / 2.0), mat=M["apt_wall"], bevel=0.05)
        floors = int(bh // 3.2)
        for fl in range(1, floors):
            for wx in (-3.6, 0.0, 3.6):
                wmat = M["win_warm"] if (bi + fl + int(wx)) % 3 != 0 else M["win_dark"]
                for wy_off in (-8.02, 8.02):
                    K.make_box(f"BWinF_{bi}_{fl}_{wx}_{wy_off}", size=(2.1, 0.15, 1.5), loc=(bx + wx, by + wy_off, fl * 3.1), mat=wmat, bevel=0.0)
                wx_side = 6.52 if bx < 0 else -6.52
                K.make_box(f"BWinS_{bi}_{fl}_{wx}", size=(0.15, 2.2, 1.5), loc=(bx + wx_side, by + wx * 1.1, fl * 3.1), mat=wmat, bevel=0.0)

    # 타겟 아파트 103동 (0, 144.0, 높이 56m = 18층, 15층 베란다 높이 z = 42.0m)
    K.make_box("Apt103_Main", size=(18.0, 12.0, 56.0), loc=(0, 144.0, 28.0), mat=M["apt_wall"], bevel=0.06)
    for fl in range(1, 18):
        fz = fl * 3.0
        for col_x in (-5.5, 0.0, 5.5):
            if fl == 14 and col_x == 0.0:
                continue  # 15층(z=42m) 중앙 세대는 오픈 베란다!
            wmat = M["win_warm"] if (fl + int(col_x)) % 2 == 0 else M["win_dark"]
            K.make_box(f"Apt103_W_{fl}_{col_x}", size=(3.6, 0.25, 1.9), loc=(col_x, 137.95, fz), mat=wmat, bevel=0.0)
            K.make_box(f"Apt103_Rail_{fl}_{col_x}", size=(3.8, 0.6, 0.9), loc=(col_x, 137.75, fz - 0.6), mat=M["dark_steel"], bevel=0.02)

    # 15층 타겟 베란다 세대 (z = 42.0m, y = 138.0m)
    bz = 42.0
    bal_floor = K.make_box("Balcony_Floor", size=(4.8, 2.6, 0.30), loc=(0, 137.8, bz - 1.15), mat=M["concrete"], bevel=0.02)
    bal_glass = K.make_box("Balcony_BackGlass", size=(4.4, 0.15, 2.5), loc=(0, 139.0, bz + 0.1), mat=M["win_warm"], bevel=0.0)
    # 폭발 후 그을린 흔적 슬래브 (폭발 전엔 숨김)
    scorch = K.make_box("Balcony_Scorch", size=(4.6, 2.5, 0.33), loc=(0, 137.8, bz - 1.13), mat=M["charred"], bevel=0.02)
    scorch.scale = (0.001, 0.001, 0.001)
    bal_rail = K.make_box("Balcony_Railing", size=(4.8, 0.16, 0.95), loc=(0, 136.55, bz - 0.55), mat=M["steel"], bevel=0.02)
    K.add_light("Balcony_Key", "AREA", 520, (3.8, 131.5, bz + 3.2), rot=(math.radians(55), 0, math.radians(25)), color=(1.0, 0.95, 0.88), size=4.2)

    # 15층 베란다 난간 장착 거대 유압 포수 글러브 (45도 대각선 4-Jaw 배치로 캡슐 정면 시야 가림 0%!)
    K.make_box("Catcher_Mount", size=(2.2, 0.55, 1.4), loc=(0, 136.45, bz - 0.1), mat=M["dark_steel"], bevel=0.03)
    glove_carriage = K.make_empty("Catcher_Carriage", loc=(0, 135.55, bz + 0.05))
    K.make_cyl("Catcher_Cup", r=0.80, depth=0.30, loc=(0, 0.18, 0), rot=(math.radians(90), 0, 0), mat=M["ind_yellow"], bevel=0.03, parent=glove_carriage)
    for px, pz in ((-0.65, 0.42), (0.65, 0.42), (-0.65, -0.42), (0.65, -0.42)):
        K.make_cyl(f"Catch_Cyl_{px}_{pz}", r=0.09, depth=1.1, loc=(px, 136.15, bz + pz), rot=(math.radians(90), 0, 0), mat=M["dark_steel"])
        K.make_cyl(f"Catch_Rod_{px}_{pz}", r=0.055, depth=1.0, loc=(px, 0.45, pz), rot=(math.radians(90), 0, 0), mat=M["chrome"], parent=glove_carriage)
    jaws = []
    # ★ 45, 135, 225, 315도 대각선 배치 -> 정면(-Y)에서 캡슐 해치·치킨·콜라가 100% 개방! ★
    for ji, ang_deg in enumerate((45, 135, 225, 315)):
        ar = math.radians(ang_deg)
        jx, jz = 0.72 * math.cos(ar), 0.72 * math.sin(ar)
        piv = K.make_empty(f"JawPiv_{ji}", loc=(jx, 0.02, jz), parent=glove_carriage)
        K.make_box(f"JawArm_{ji}", size=(0.20, 0.72, 0.20), loc=(-0.10 * math.cos(ar), -0.32, -0.10 * math.sin(ar)), mat=M["ind_yellow"], bevel=0.022, parent=piv)
        jaws.append((piv, ar))

    return {
        "scooters": scooters, "bal_rail": bal_rail, "bal_glass": bal_glass, "scorch": scorch,
        "catcher_carriage": glove_carriage, "jaws": jaws, "bz": bz
    }


def build_cutaway_kitchen_and_railgun(M):
    """Zone C (0, 0, 0..16m): 전면 단면도 치킨집 주방 + 6축 로봇팔 + 천장 관통 유리 파이프 + 옥상 30m 전자기 레일건."""
    K.make_box("Kitchen_Floor", size=(8.4, 7.4, 0.35), loc=(0, 0, -0.17), mat=M["kitchen_tile"], bevel=0.01)
    K.make_box("Kitchen_BackWall", size=(8.4, 0.35, 6.8), loc=(0, 3.55, 3.4), mat=M["kitchen_wall"], bevel=0.01)
    K.make_box("Kitchen_LeftWall", size=(0.35, 7.4, 6.8), loc=(-4.05, 0, 3.4), mat=M["kitchen_wall"], bevel=0.01)
    K.make_box("CutTrim_FloorF", size=(8.5, 0.16, 0.38), loc=(0, -3.65, -0.17), mat=M["cut_trim"], bevel=0.0)
    K.make_box("CutTrim_WallL", size=(0.38, 0.16, 6.85), loc=(-4.05, -3.65, 3.4), mat=M["cut_trim"], bevel=0.0)
    K.make_box("CutTrim_WallR", size=(0.16, 0.38, 6.85), loc=(4.15, 3.55, 3.4), mat=M["cut_trim"], bevel=0.0)

    # ★ 전면 천장 슬래브도 U자형 단면도(Cross-Section)로 절개해 천장 관통 상승 시 카메라 시야 가림 0%! ★
    K.make_box("Roof_SlabL", size=(3.0, 7.4, 0.50), loc=(-2.7, 0, 6.8), mat=M["concrete"], bevel=0.02)
    K.make_box("Roof_SlabR", size=(3.0, 7.4, 0.50), loc=(2.7, 0, 6.8), mat=M["concrete"], bevel=0.02)
    K.make_box("Roof_SlabB", size=(2.4, 2.3, 0.50), loc=(0, 2.55, 6.8), mat=M["concrete"], bevel=0.02)
    K.make_box("CutTrim_RoofL", size=(3.05, 0.14, 0.54), loc=(-2.7, -3.65, 6.8), mat=M["cut_trim"], bevel=0.0)
    K.make_box("CutTrim_RoofR", size=(3.05, 0.14, 0.54), loc=(2.7, -3.65, 6.8), mat=M["cut_trim"], bevel=0.0)
    K.make_torus("Ceiling_HoleCollar", major_r=0.90, minor_r=0.11, loc=(0, 0.4, 6.8), mat=M["ind_yellow"])

    K.add_light("Kitchen_Key", "AREA", 420, (2.4, -3.2, 5.2), rot=(math.radians(40), 0, math.radians(20)), color=(1.0, 0.95, 0.88), size=3.5)
    K.add_light("Kitchen_Fill", "POINT", 180, (-1.8, -1.8, 3.4), color=(0.85, 0.92, 1.0), size=1.4)

    # 산업용 황금 기름 튀김기 (-1.85, 0.4, 0..1.35)
    K.make_box("Fryer_Body", size=(1.65, 1.35, 1.25), loc=(-1.85, 0.4, 0.62), mat=M["steel"], bevel=0.03)
    K.make_box("Fryer_Oil", size=(1.38, 1.08, 0.14), loc=(-1.85, 0.4, 1.22), mat=M["oil_gold"], bevel=0.01)
    basket = K.make_empty("Fryer_Basket", loc=(-1.85, 0.4, 1.22))
    K.make_box("Basket_Rim", size=(1.12, 0.86, 0.16), loc=(0, 0, 0.05), mat=M["chrome"], bevel=0.015, parent=basket)
    fry_chk = build_chicken_cluster("Fryer_Chicken", basket, (0, 0, 0.11), M["chicken"], M["bone_white"], count=7, radius=0.25)

    # 6축 노란 산업용 다관절 로봇팔 (1.85, 0.4, 0)
    K.make_cyl("Rob_Pedestal", r=0.52, depth=0.45, loc=(1.85, 0.4, 0.22), mat=M["dark_steel"])
    turret = K.make_empty("Rob_Turret", loc=(1.85, 0.4, 0.45))
    K.make_cyl("Rob_TurretMesh", r=0.42, depth=0.42, loc=(0, 0, 0.21), mat=M["ind_yellow"], parent=turret)
    arm1 = K.make_empty("Rob_Arm1", loc=(0, 0, 0.42), parent=turret)
    K.make_box("Rob_Arm1Mesh", size=(0.28, 0.26, 1.55), loc=(0, 0, 0.75), mat=M["ind_yellow"], bevel=0.025, parent=arm1)
    K.make_cyl("Rob_Piston", r=0.08, depth=1.1, loc=(-0.22, 0, 0.65), mat=M["chrome"], parent=arm1)
    arm2 = K.make_empty("Rob_Arm2", loc=(0, 0, 1.52), parent=arm1)
    K.make_sphere("Rob_Elbow", r=0.22, loc=(0, 0, 0), mat=M["dark_steel"], parent=arm2)
    K.make_box("Rob_Forearm", size=(1.55, 0.22, 0.22), loc=(-0.75, 0, 0), mat=M["ind_yellow"], bevel=0.02, parent=arm2)
    claw = K.make_empty("Rob_Claw", loc=(-1.55, 0, 0), parent=arm2)
    K.make_box("Rob_JawU", size=(0.35, 0.26, 0.08), loc=(-0.15, 0, 0.12), mat=M["chrome"], bevel=0.01, parent=claw)
    K.make_box("Rob_JawD", size=(0.35, 0.26, 0.08), loc=(-0.15, 0, -0.12), mat=M["chrome"], bevel=0.01, parent=claw)
    carried_chk = build_chicken_cluster("Carried_Chicken", claw, (-0.24, 0, 0), M["chicken"], M["bone_white"], count=6, radius=0.16)
    carried_chk.scale = (0.001, 0.001, 0.001)

    # 옥상 구조물 & 30m 레일건 전체 루트 (Shot 1~4 도로 풀백 샷에서 스포일러 방지를 위해 f>=570 부터 등장!)
    rg_system = K.make_empty("Railgun_SystemRoot", loc=(0, 0, 0))
    K.make_cyl("Launch_GlassTube", r=0.72, depth=7.0, loc=(0, 0.4, 5.9), mat=M["glass_tube"], bevel=0.0, parent=rg_system)
    for rz in (2.5, 3.4, 4.3, 5.2, 6.1, 7.4, 8.4, 9.3):
        K.make_torus(f"Tube_Ring_{rz}", major_r=0.75, minor_r=0.05, loc=(0, 0.4, rz), mat=M["dark_steel"], parent=rg_system)

    # 옥상 데크도 중앙 파이프 전방(-Y)을 U자로 열어 상승 카메라가 막히지 않게 설계!
    K.make_box("Railgun_DeckL", size=(2.4, 6.2, 0.40), loc=(-2.2, 0.4, 7.25), mat=M["dark_steel"], bevel=0.03, parent=rg_system)
    K.make_box("Railgun_DeckR", size=(2.4, 6.2, 0.40), loc=(2.2, 0.4, 7.25), mat=M["dark_steel"], bevel=0.03, parent=rg_system)
    K.make_box("Railgun_DeckB", size=(2.0, 2.4, 0.40), loc=(0, 2.3, 7.25), mat=M["dark_steel"], bevel=0.03, parent=rg_system)
    K.make_cyl("Railgun_RearMount", r=1.4, depth=1.6, loc=(0, 2.2, 8.2), mat=M["dark_steel"], parent=rg_system)

    pitch_rad = math.atan2(32.2, 136.6)
    rg_piv = K.make_empty("Railgun_Pivot", loc=(0, 0.4, 9.8), rot=(-math.radians(90.0 - math.degrees(pitch_rad)), 0, 0), parent=rg_system)
    for rx in (-0.72, 0.72):
        K.make_box(f"RG_Rail_{rx}", size=(0.28, 0.34, 29.0), loc=(rx, 0, 13.5), mat=M["titanium"], bevel=0.025, parent=rg_piv)
    K.make_box("RG_SpineTop", size=(1.55, 0.38, 28.0), loc=(0, 0.66, 13.2), mat=M["dark_steel"], bevel=0.03, parent=rg_piv)
    for hx in (-1.45, 1.45):
        K.make_cyl(f"RG_Hyd_{hx}", r=0.22, depth=4.6, loc=(hx, 3.2, 9.5), rot=(-math.radians(38), 0, 0), mat=M["chrome"], parent=rg_system)

    coils = []
    for ci in range(24):
        cz = 0.8 + ci * 1.18
        c_mat = K.mat_pbr(f"CoilMat_{ci}", (0.04, 0.78, 1.0), roughness=0.15, emission=(0.05, 0.82, 1.0), em_strength=4.2)
        ring = K.make_torus(f"RG_Coil_{ci:02d}", major_r=1.02, minor_r=0.085, loc=(0, 0, cz), mat=c_mat, parent=rg_piv)
        coils.append((ring, c_mat))

    K.add_light("Roof_Spot1", "AREA", 1800, (10.0, -8.0, 22.0), rot=(math.radians(45), 0, math.radians(35)), color=(0.85, 0.94, 1.0), size=8.0)
    K.add_light("Roof_Spot2", "AREA", 1400, (-10.0, 12.0, 20.0), rot=(math.radians(-35), 0, math.radians(-30)), color=(1.0, 0.90, 0.78), size=7.0)

    return {
        "basket": basket, "fry_chk": fry_chk, "turret": turret, "arm1": arm1, "arm2": arm2,
        "claw": claw, "carried_chk": carried_chk, "rg_system": rg_system, "rg_piv": rg_piv,
        "coils": coils, "pitch_rad": pitch_rad
    }


def build_wall_sim_room(M):
    """Shot 8 (x = +80, y = 0, z = 42): 거실 외벽 통째 파괴 시뮬레이션 룸."""
    ox, oz = 80.0, 42.0
    K.make_box("Sim_Floor", size=(8.4, 8.4, 0.3), loc=(ox, 0, oz - 1.2), mat=M["wood_oak"], bevel=0.01)
    K.make_box("Sim_Ceiling", size=(8.4, 8.4, 0.3), loc=(ox, 0, oz + 3.2), mat=M["dark_steel"], bevel=0.0)
    K.make_box("Sim_BackWall", size=(8.4, 0.3, 4.4), loc=(ox, 3.8, oz + 0.9), mat=M["kitchen_wall"], bevel=0.01)
    K.make_box("Sim_Sofa", size=(2.8, 1.1, 0.85), loc=(ox - 1.5, 2.2, oz - 0.65), mat=M["dark_steel"], bevel=0.05)
    K.make_box("Sim_TV", size=(2.2, 0.12, 1.25), loc=(ox + 1.4, 3.6, oz + 0.7), mat=M["cut_trim"], bevel=0.02)
    K.add_light("Sim_Light", "AREA", 520, (ox + 2.5, -2.5, oz + 2.6), rot=(math.radians(42), 0, math.radians(25)), color=(1.0, 0.72, 0.62), size=3.8)

    blocks = []
    for ix in range(-2, 3):
        for iz in range(-2, 3):
            b = K.make_box(
                f"SimBrick_{ix}_{iz}", size=(0.76, 0.28, 0.66),
                loc=(ox + ix * 0.80, -1.5, oz + 0.4 + iz * 0.70),
                mat=M["glass_tube"] if abs(ix) <= 1 and abs(iz) <= 1 else M["concrete"], bevel=0.02
            )
            blocks.append((b, ix, iz))
    sim_cap = K.make_cyl("Sim_Capsule", r=0.52, depth=1.6, vertices=8, loc=(ox, -7.0, oz + 0.4), rot=(-math.radians(90), 0, 0), mat=M["titanium"])
    K.make_torus("Sim_CapRing", major_r=0.54, minor_r=0.05, loc=(0, 0, 0.4), mat=M["cyan_plasma"], parent=sim_cap)
    return {"ox": ox, "oz": oz, "blocks": blocks, "sim_cap": sim_cap}


def animate_everything(sc, M, za, city, kit, cap, sim):
    K.add_light("Global_Sun", "SUN", 2.2, (20, -30, 60), rot=(math.radians(48), math.radians(15), math.radians(28)), color=(0.92, 0.95, 1.0))

    # Shot 1~4 동안에는 옥상 30m 레일건 스포일러 숨김 -> Shot 5(f=571) 진입 시 100% 등장!
    K.kf_scale(kit["rg_system"], 1, (0.001, 0.001, 0.001))
    K.kf_scale(kit["rg_system"], 569, (0.001, 0.001, 0.001))
    K.kf_scale(kit["rg_system"], 571, (1.0, 1.0, 1.0))

    # --- 1) Zone A 스마트폰 배달 아이콘 & 도로 오토바이 ---
    K.kf_loc(za["dot"], 1, (-0.07, 0.09, 0.039))
    K.kf_loc(za["dot"], 115, (-0.07, 0.06, 0.039))
    for s_obj in city["scooters"][:8]:
        y0 = s_obj.location.y
        K.kf_loc(s_obj, 110, (s_obj.location.x, y0, 0.04))
        K.kf_loc(s_obj, 295, (s_obj.location.x, y0 + 0.55, 0.04))

    # --- 2) Zone C 원테이크 주방 로봇팔 -> 중공 캡슐 투입 -> 천장 파이프 -> 30m 레일건 장전 ---
    c_root = cap["root"]
    K.kf_loc(c_root, 1, (0, 0.4, 2.45))
    K.kf_rot(c_root, 1, (0, 0, 0))
    # 도어 완전히 열림(±0.58) -> 중공 격실 내부 트레이와 빨간 콜라병이 선명히 노출!
    K.kf_loc(cap["door_l"], 1, (-0.58, -0.46, 0.0))
    K.kf_loc(cap["door_r"], 1, (0.58, -0.46, 0.0))
    K.kf_loc(cap["payload"], 1, (0, -0.10, -0.34))
    K.kf_scale(cap["chicken"], 1, (0.001, 0.001, 0.001))

    K.kf_loc(kit["basket"], 980, (-1.85, 0.4, 1.22))
    K.kf_loc(kit["basket"], 1045, (-1.85, 0.4, 1.74))

    K.kf_rot(kit["turret"], 1010, (0, 0, math.radians(-12)))
    K.kf_rot(kit["arm1"], 1010, (0, math.radians(-18), 0))
    K.kf_rot(kit["arm2"], 1010, (0, math.radians(15), 0))

    # 튀김기에서 황금 닭다리 클러스터 픽업 (f 1090)
    K.kf_rot(kit["turret"], 1090, (0, 0, math.radians(4)))
    K.kf_rot(kit["arm1"], 1090, (0, math.radians(-34), 0))
    K.kf_rot(kit["arm2"], 1090, (0, math.radians(44), 0))
    K.kf_scale(kit["fry_chk"], 1089, (1, 1, 1))
    K.kf_scale(kit["fry_chk"], 1092, (0.001, 0.001, 0.001))
    K.kf_scale(kit["carried_chk"], 1089, (0.001, 0.001, 0.001))
    K.kf_scale(kit["carried_chk"], 1092, (1, 1, 1))

    # 0.5초 초고속 스윙으로 열린 중공 캡슐 트레이 위에 안착 (f 1130..1155)
    K.kf_rot(kit["turret"], 1130, (0, 0, 0.0))
    K.kf_rot(kit["arm1"], 1130, (0, math.radians(10), 0))
    K.kf_rot(kit["arm2"], 1130, (0, math.radians(-12), 0))
    K.kf_scale(kit["carried_chk"], 1140, (1, 1, 1))
    K.kf_scale(kit["carried_chk"], 1143, (0.001, 0.001, 0.001))
    K.kf_scale(cap["chicken"], 1140, (0.001, 0.001, 0.001))
    K.kf_scale(cap["chicken"], 1143, (1, 1, 1))

    # 로봇팔 후퇴 & 양문형 티타늄 도어 '철컥!' 밀봉 (f 1168..1198)
    K.kf_rot(kit["turret"], 1190, (0, 0, math.radians(-38)))
    K.kf_loc(cap["door_l"], 1168, (-0.58, -0.46, 0.0))
    K.kf_loc(cap["door_r"], 1168, (0.58, -0.46, 0.0))
    K.kf_loc(cap["door_l"], 1198, (-0.19, -0.46, 0.0))
    K.kf_loc(cap["door_r"], 1198, (0.19, -0.46, 0.0))

    # f 1220..1415: 천장 파이프 수직 상승 & 옥상 30m 레일건 약실(0, 0.4, 9.8) 발사각 정렬!
    pitch_x = -math.radians(90.0 - math.degrees(kit["pitch_rad"]))
    K.kf_loc(c_root, 1220, (0, 0.4, 2.45))
    K.kf_rot(c_root, 1220, (0, 0, 0))
    K.kf_loc(c_root, 1355, (0, 0.4, 9.8))
    K.kf_rot(c_root, 1355, (0, 0, 0))
    K.kf_rot(c_root, 1415, (pitch_x, 0, 0))
    K.kf_loc(c_root, 1500, (0, 0.4, 9.8))

    # --- 3) 마하 3 레일건 발사 (f 1500 = 25.00s) + 24개 플라즈마 코일 순차 점화 ---
    for ci, (_, cmat) in enumerate(kit["coils"]):
        bsdf = cmat.node_tree.nodes.get("Principled BSDF")
        em_in = bsdf.inputs["Emission Strength"]
        f_trig = 1495 + ci
        em_in.default_value = 4.2
        em_in.keyframe_insert("default_value", frame=f_trig - 2)
        em_in.default_value = 28.0
        em_in.keyframe_insert("default_value", frame=f_trig)
        em_in.default_value = 7.5
        em_in.keyframe_insert("default_value", frame=f_trig + 14)

    # 초음속 직선 비행: 6프레임 간격 명시적 탄도 베이크로 베지어 오버슈트 0.00m 보장!
    for f_fl in range(1500, 1918, 6):
        if f_fl <= 1530:
            u = (f_fl - 1500) / 30.0
            yy = 0.4 + u * (29.0 - 0.4)
        elif f_fl <= 1794:
            u = (f_fl - 1530) / (1794.0 - 1530.0)
            yy = 29.0 + u * (92.0 - 29.0)
        else:
            u = (f_fl - 1794) / (1916.0 - 1794.0)
            yy = 92.0 + u * (112.0 - 92.0)
        zz = 9.8 + (yy - 0.4) * math.tan(kit["pitch_rad"])
        K.kf_loc(c_root, f_fl, (0.0, yy, zz))
    K.kf_scale(cap["trail"], 1499, (0.001, 0.001, 0.001))
    K.kf_scale(cap["trail"], 1505, (1.0, 1.0, 1.0))
    K.kf_scale(cap["trail"], 1915, (1.0, 1.0, 1.0))
    K.kf_scale(cap["trail"], 1918, (0.001, 0.001, 0.001))

    # ★ 소닉붐 이중 마하 충격파 링 + 얇은 베이퍼 콘 (화이트아웃 없이 캡슐이 링을 뚫고 나가는 선명한 연출!) ★
    for si, sy_off in enumerate((95.0, 99.5)):
        sz_off = 9.8 + (sy_off - 0.4) * math.tan(kit["pitch_rad"])
        ring = K.make_torus(
            f"SonicRing_{si}", major_r=1.35, minor_r=0.065,
            loc=(0, sy_off, sz_off), rot=(pitch_x, 0, 0), mat=M["shockwave"]
        )
        vcone = K.make_cone(
            f"SonicVapor_{si}", r1=1.45, r2=0.35, depth=1.8,
            loc=(0, sy_off - 0.8, sz_off - 0.2), rot=(pitch_x + math.radians(180), 0, 0),
            mat=M["shockwave"], open_ends=True
        )
        f_boom = 1806 + si * 10
        for sw_o in (ring, vcone):
            K.kf_scale(sw_o, 1, (0.001, 0.001, 0.001))
            K.kf_scale(sw_o, f_boom - 1, (0.001, 0.001, 0.001))
            K.kf_scale(sw_o, f_boom + 4, (0.75, 0.75, 0.75))
            K.kf_scale(sw_o, f_boom + 40, (2.35, 2.35, 1.5))
            K.kf_scale(sw_o, f_boom + 68, (0.001, 0.001, 0.001))

    # --- 4) Shot 8 (f 1917..2096): 거실 외벽 통째 관통 파쇄 시뮬레이션 ---
    K.kf_loc(sim["sim_cap"], 1917, (sim["ox"], -5.5, sim["oz"] + 0.4))
    K.kf_loc(sim["sim_cap"], 2015, (sim["ox"], 3.2, sim["oz"] + 0.4))
    rng_s = random.Random(99)
    for b_obj, ix, iz in sim["blocks"]:
        p0 = tuple(b_obj.location)
        K.kf_loc(b_obj, 1932, p0)
        K.kf_rot(b_obj, 1932, (0, 0, 0))
        K.kf_loc(b_obj, 2045, (p0[0] + ix * 1.15 + rng_s.uniform(-0.5, 0.5), p0[1] + 4.2 + rng_s.uniform(0.5, 2.8), p0[2] + iz * 0.8 - 0.9))
        K.kf_rot(b_obj, 2045, (rng_s.uniform(-4, 4), rng_s.uniform(-4, 4), rng_s.uniform(-4, 4)))

    # --- 5) Shot 9 & 10 (f 2096..2561): 베란다 10m 앞 역추진 로켓 4구 점화 급제동 + 유압 포수 글러브 도킹 ---
    bz = city["bz"]
    K.kf_loc(c_root, 2097, (0, 121.0, bz - 2.4))
    K.kf_rot(c_root, 2097, (pitch_x, 0, 0))
    K.kf_loc(c_root, 2335, (0, 134.5, bz + 0.05))
    K.kf_rot(c_root, 2335, (-math.radians(90), 0, 0))
    for fl in cap["flames"]:
        K.kf_scale(fl, 2168, (0.001, 0.001, 0.001))
        K.kf_scale(fl, 2180, (1.15, 1.15, 1.35))
        K.kf_scale(fl, 2260, (1.30, 1.30, 1.55))
        K.kf_scale(fl, 2335, (0.001, 0.001, 0.001))

    # 대각선 4-Jaw 유압 글러브 클램핑(f 2488) 후 도킹 완료(f 2555) 시 다시 살짝 벌려 정면 시야 완전 개방!
    for piv, ar in city["jaws"]:
        K.kf_rot(piv, 2350, (math.radians(-30) * math.sin(ar), 0, math.radians(30) * math.cos(ar)))
        K.kf_rot(piv, 2490, (math.radians(12) * math.sin(ar), 0, math.radians(-12) * math.cos(ar)))
        K.kf_rot(piv, 2555, (math.radians(-18) * math.sin(ar), 0, math.radians(18) * math.cos(ar)))
    K.kf_loc(city["catcher_carriage"], 2350, (0, 135.35, bz + 0.05))
    K.kf_loc(city["catcher_carriage"], 2485, (0, 135.35, bz + 0.05))
    K.kf_loc(c_root, 2485, (0, 135.25, bz + 0.05))
    K.kf_loc(city["catcher_carriage"], 2515, (0, 135.95, bz + 0.05))
    K.kf_loc(c_root, 2515, (0, 135.85, bz + 0.05))
    K.kf_rot(c_root, 2525, (-math.radians(90), 0, 0))
    K.kf_rot(c_root, 2560, (0, 0, 0))

    # --- 6) Shot 11 (f 2561..2785): 양문형 해치 활짝 오픈 + 치킨&콜라 서빙 트레이 전방(-Y) 슬라이드 아웃! ---
    K.kf_loc(cap["door_l"], 2568, (-0.19, -0.46, 0.0))
    K.kf_loc(cap["door_r"], 2568, (0.19, -0.46, 0.0))
    K.kf_loc(cap["door_l"], 2615, (-0.60, -0.46, 0.0))
    K.kf_loc(cap["door_r"], 2615, (0.60, -0.46, 0.0))
    K.kf_loc(cap["payload"], 2575, (0, -0.10, -0.34))
    K.kf_loc(cap["payload"], 2635, (0, -0.46, -0.30))  # 캡슐 밖 앞으로 쫙 밀려 나와 치킨과 콜라가 100% 무가림 노출!

    # 지글거리는 뜨거운 치킨 김(Steam) 상승
    for si in range(10):
        st = K.make_sphere(f"ChickenSteam_{si}", r=0.055, loc=(-0.11, 135.38, bz - 0.15), mat=M["steam_white"], segs=12)
        f_st = 2615 + si * 14
        K.kf_scale(st, 1, (0.001, 0.001, 0.001))
        K.kf_scale(st, f_st - 1, (0.001, 0.001, 0.001))
        K.kf_loc(st, f_st, (-0.11 + (si % 3 - 1) * 0.08, 135.38, bz - 0.16))
        K.kf_scale(st, f_st + 10, (1.0, 1.0, 1.0))
        K.kf_loc(st, f_st + 75, (-0.11 + (si % 3 - 1) * 0.14, 135.30, bz + 0.65))
        K.kf_scale(st, f_st + 75, (0.001, 0.001, 0.001))

    # --- 7) Shot 12 & 13 & 14 (f 2785..3368): 콜라 초고압 팽창·진동 -> 뚜껑 회전 -> 15층 베란다 콜라 대폭발 & 처참한 잔해! ---
    cola = cap["cola"]
    ccap = cap["cola_cap"]
    K.kf_scale(cola, 2780, (1.0, 1.0, 1.0))
    K.kf_scale(cola, 2985, (1.36, 1.36, 1.18))
    for jf in range(2790, 3046, 2):
        amp = 0.007 + 0.020 * ((jf - 2790) / 256.0)
        sgn = 1 if (jf // 2) % 2 == 0 else -1
        K.kf_loc(cola, jf, (0.24 + sgn * amp, -0.04, -0.02 + abs(sgn) * amp * 0.35))
        K.kf_rot(cola, jf, (0, sgn * 0.08, 0))
    K.kf_rot(ccap, 3005, (0, 0, 0))
    K.kf_loc(ccap, 3045, (0, 0, 0.555))
    K.kf_rot(ccap, 3045, (0, 0, math.radians(170)))
    K.kf_loc(ccap, 3060, (0, -3.5, 2.8))
    # 폭발 순간(f 3049) 콜라 페트병 완파 소멸 -> Shot 14 잔해 샷 물리 개연성 100%!
    K.kf_scale(cola, 3047, (1.38, 1.38, 1.20))
    K.kf_scale(cola, 3049, (0.001, 0.001, 0.001))

    # ★ 15층 베란다 콜라 거품 분출 (f 3048..3215 폭발·낙하 후 f 3218에 깔끔히 소멸해 Shot 14 카메라 렌즈 가림 0%!) ★
    rng_f = random.Random(2027)
    for fi in range(56):
        fmat = M["cola_foam"] if fi % 3 != 0 else M["foam_cream"]
        r_f = rng_f.uniform(0.32, 1.15)
        sp = K.make_sphere(f"ColaFoam_{fi}", r=r_f, loc=(0, 136.2, bz + 0.2), mat=fmat, segs=16)
        f0 = 3048 + (fi % 12) * 2
        K.kf_scale(sp, 1, (0.001, 0.001, 0.001))
        K.kf_scale(sp, f0 - 1, (0.001, 0.001, 0.001))
        K.kf_loc(sp, f0, (rng_f.uniform(-1.1, 1.1), 136.1, bz + rng_f.uniform(-0.3, 0.7)))
        K.kf_scale(sp, f0 + 10, (1.15, 1.15, 1.15))
        vx = rng_f.uniform(-10.5, 10.5)
        vy = -rng_f.uniform(5.0, 20.0)
        vz = rng_f.uniform(-6.0, 10.0)
        K.kf_loc(sp, f0 + 85, (vx, 136.1 + vy, bz + vz))
        K.kf_loc(sp, 3215, (vx * 1.25, 136.1 + vy * 1.15, bz + vz - 14.0))
        K.kf_scale(sp, 3190, (0.85, 0.85, 0.85))
        K.kf_scale(sp, 3218, (0.001, 0.001, 0.001))

    # 폭발 직후(f 3052) 베란다 바닥 그을림 + 창문 깨짐 + 난간 반파 덜렁거림!
    K.kf_scale(city["scorch"], 1, (0.001, 0.001, 0.001))
    K.kf_scale(city["scorch"], 3050, (0.001, 0.001, 0.001))
    K.kf_scale(city["scorch"], 3053, (1.0, 1.0, 1.0))
    K.kf_scale(city["bal_glass"], 3050, (1.0, 1.0, 1.0))
    K.kf_scale(city["bal_glass"], 3053, (0.001, 0.001, 0.001))

    K.kf_loc(city["bal_rail"], 3047, (0, 136.55, bz - 0.55))
    K.kf_rot(city["bal_rail"], 3047, (0, 0, 0))
    K.kf_loc(city["bal_rail"], 3095, (-1.1, 135.7, bz - 1.65))
    K.kf_rot(city["bal_rail"], 3095, (math.radians(32), math.radians(-28), math.radians(16)))
    for di in range(20):
        db = K.make_box(f"BalDebris_{di}", size=(0.45, 0.14, 0.35), loc=(0, 136.5, bz), mat=M["steel"] if di % 2 == 0 else M["charred"], bevel=0.01)
        K.kf_scale(db, 1, (0.001, 0.001, 0.001))
        K.kf_scale(db, 3047, (0.001, 0.001, 0.001))
        K.kf_scale(db, 3049, (1, 1, 1))
        K.kf_loc(db, 3049, (rng_f.uniform(-1.8, 1.8), 136.4, bz + rng_f.uniform(-0.5, 0.9)))
        K.kf_loc(db, 3190, (rng_f.uniform(-12, 12), 136.4 - rng_f.uniform(8, 24), bz - rng_f.uniform(6, 22)))
        K.kf_rot(db, 3190, (rng_f.uniform(-6, 6), rng_f.uniform(-6, 6), rng_f.uniform(-6, 6)))

    # Shot 14 (f 3221..3368): 처참히 박살난 베란다에서 피어오르는 잔여 연기 6줄기 (카메라 시야는 안 가리고 베란다 위쪽만 상승)
    for wi in range(6):
        sm = K.make_sphere(f"AfterSmoke_{wi}", r=0.32, loc=(-1.2 + wi * 0.48, 137.2, bz - 0.3), mat=M["steam_white"], segs=12)
        K.kf_scale(sm, 1, (0.001, 0.001, 0.001))
        K.kf_scale(sm, 3215, (0.001, 0.001, 0.001))
        K.kf_loc(sm, 3218, (-1.2 + wi * 0.48, 137.1, bz - 0.4))
        K.kf_scale(sm, 3235, (1.0, 1.0, 1.0))
        K.kf_loc(sm, 3365, (-1.2 + wi * 0.48, 137.0, bz + 2.4))
        K.kf_scale(sm, 3368, (0.001, 0.001, 0.001))

    # 초음속 비행 구간(f 1500..1916) 리니어 보간으로 카메라 락온 오차 0% 보장
    set_interp(c_root, "LINEAR", f0=1498, f1=1918)


def setup_cameras(sc, za, city, sim):
    ox, bx, rx = za["ox"], za["bx"], za["rx"]
    bz = city["bz"]
    sox, soz = sim["ox"], sim["oz"]

    # 무한 루프 매치 포즈 (f=1 과 f=3562 100.0% 일치!)
    LOOP_CAM = (ox, -0.88, 1.56)
    LOOP_TGT = (ox, -0.04, 0.84)
    LOOP_LENS = 35.0

    # Cam 01 (f 1..111, 0.00~1.85s): 스마트폰 50분 배달앱 줌인
    c1, t1 = K.make_aimed_camera("Cam_01_Phone", lens=LOOP_LENS)
    K.kf_cam(c1, t1, 1, LOOP_CAM, LOOP_TGT, LOOP_LENS)
    K.kf_cam(c1, t1, 111, (ox, -0.60, 1.26), LOOP_TGT, 41.0)
    K.bind_camera_at(sc, c1, 1, "S01_PhoneHook")

    # Cam 02 (f 111..294, 1.85~4.90s): 빨간 신호등 12개 막힌 도로 Zoom-out 풀백 (옥상 레일건 스포일러 제로!)
    c2, t2 = K.make_aimed_camera("Cam_02_Traffic", lens=28.0)
    K.kf_cam(c2, t2, 111, (1.8, 7.5, 3.4), (0.0, 26.0, 3.2), 30.0)
    K.kf_cam(c2, t2, 294, (8.8, -6.0, 24.0), (0.0, 52.0, 2.8), 24.0)
    K.bind_camera_at(sc, c2, 111, "S02_TrafficPullback")

    # Cam 03 (f 294..432, 4.90~7.20s): 다 식어버린 치킨 상자 전체와 닭다리가 한눈에 보이는 오빗 풀백
    c3, t3 = K.make_aimed_camera("Cam_03_ColdBox", lens=34.0)
    K.kf_cam(c3, t3, 294, (bx - 0.25, -0.95, 1.56), (bx, 0.16, 0.98), 35.0)
    K.kf_cam(c3, t3, 432, (bx + 0.48, -1.25, 1.78), (bx, 0.16, 1.00), 31.0)
    K.bind_camera_at(sc, c3, 294, "S03_ColdChicken")

    # Cam 04 (f 432..571, 7.20~9.52s): 영수증 스탠드 전체와 빨간 5,000원 줄이 또렷이 보이는 펀치 줌인 + 0.70s 칼정적!
    c4, t4 = K.make_aimed_camera("Cam_04_Receipt", lens=34.0)
    K.kf_cam(c4, t4, 432, (rx - 0.18, -1.15, 1.32), (rx, 0.02, 1.13), 34.0)
    K.kf_cam(c4, t4, 502, (rx - 0.04, -0.82, 1.20), (rx, 0.02, 1.13), 44.0)
    K.kf_cam(c4, t4, 571, (rx - 0.04, -0.82, 1.20), (rx, 0.02, 1.13), 44.0)
    K.bind_camera_at(sc, c4, 432, "S04_ReceiptDeadpan")

    # ★ Cam 05 (f 571..1500, 9.52~25.00s): 15.5초 무컷 원테이크 3D 단면도 스플라인 관통! ★
    c5, t5 = K.make_aimed_camera("Cam_05_OneTakeSpline", lens=26.0)
    K.kf_cam(c5, t5, 571,  (9.2, -12.5, 6.0),  (0.0, 0.4, 2.4),  26.0)
    K.kf_cam(c5, t5, 730,  (3.4, -5.0, 2.5),   (-0.7, 0.4, 2.0), 28.0)
    K.kf_cam(c5, t5, 960,  (2.2, -3.6, 2.85),  (0.0, 0.4, 2.35), 32.0)
    K.kf_cam(c5, t5, 1085, (2.4, -3.8, 2.65),  (-0.5, 0.4, 1.95), 30.0)
    K.kf_cam(c5, t5, 1185, (2.1, -3.5, 2.75),  (0.05, 0.4, 2.35), 33.0)
    K.kf_cam(c5, t5, 1295, (3.6, -6.4, 8.2),   (0.0, 0.4, 7.1),  26.0)  # 천장 단면 슬래브 위쪽으로 쾌적하게 관통 조망!
    K.kf_cam(c5, t5, 1375, (5.6, -6.4, 11.6),  (0.0, 1.4, 10.0), 26.0)
    K.kf_cam(c5, t5, 1500, (24.0, -14.5, 21.5), (0.0, 12.5, 13.0), 22.0)
    K.bind_camera_at(sc, c5, 571, "S05_OneTakeCutawayToRailgun")

    # Cam 06 (f 1500..1794, 25.00~29.90s): 마하 3 초음속 비행 6프레임 동기화 정중앙 락온 측면 트래킹!
    c6, t6 = K.make_aimed_camera("Cam_06_Mach3Track", lens=26.0)
    pitch_tan = math.tan(math.atan2(32.2, 136.6))
    for f_fl in range(1500, 1796, 6):
        if f_fl <= 1530:
            u = (f_fl - 1500) / 30.0
            yy = 0.4 + u * (29.0 - 0.4)
        else:
            u = (f_fl - 1530) / (1794.0 - 1530.0)
            yy = 29.0 + u * (92.0 - 29.0)
        zz = 9.8 + (yy - 0.4) * pitch_tan
        K.kf_cam(c6, t6, f_fl, (5.2, yy - 2.6, zz + 1.15), (0.0, yy + 0.3, zz), 26.0)
    K.bind_camera_at(sc, c6, 1500, "S06_Mach3Tracking")

    # Cam 07 (f 1794..1917, 29.90~31.95s): 이중 소닉붐 마하 링을 뚫고 날아가는 캡슐!
    c7, t7 = K.make_aimed_camera("Cam_07_SonicBoom", lens=26.0)
    K.kf_cam(c7, t7, 1794, (7.8, 106.5, 36.2), (0.0, 94.0, 31.9),  26.0)
    K.kf_cam(c7, t7, 1917, (6.5, 115.5, 38.0), (0.0, 108.0, 35.2), 26.0)
    K.bind_camera_at(sc, c7, 1794, "S07_SonicBoom")

    # Cam 08 (f 1917..2096, 31.95~34.94s): 거실 외벽 통째 파괴 시뮬레이션 룸
    c8, t8 = K.make_aimed_camera("Cam_08_WallSim", lens=26.0)
    K.kf_cam(c8, t8, 1917, (sox + 3.4, -4.6, soz + 1.3), (sox, -1.2, soz + 0.3), 26.0)
    K.kf_cam(c8, t8, 2096, (sox + 4.4, 1.4, soz + 1.9),  (sox - 0.2, 1.2, soz + 0.1), 24.0)
    K.bind_camera_at(sc, c8, 1917, "S08_WallShatterSim")

    # Cam 09 (f 2096..2351, 34.94~39.19s): 15층 베란다 앞 역추진 로켓 4구 화염 급제동 와이드 측면!
    c9, t9 = K.make_aimed_camera("Cam_09_RetroBrake", lens=28.0)
    K.kf_cam(c9, t9, 2096, (7.2, 123.0, bz + 1.4), (0.0, 123.5, bz - 1.8), 26.0)
    K.kf_cam(c9, t9, 2351, (5.4, 130.8, bz + 1.1), (0.0, 135.0, bz + 0.05), 28.0)
    K.bind_camera_at(sc, c9, 2096, "S09_RetroRocketBrake")

    # Cam 10 (f 2351..2561, 39.19~42.68s): 난간 유압 포수 글러브 '퍽!' 도킹 & 충격 흡수
    c10, t10 = K.make_aimed_camera("Cam_10_Catcher", lens=32.0)
    K.kf_cam(c10, t10, 2351, (3.6, 132.8, bz + 1.1), (0.0, 135.6, bz + 0.05), 32.0)
    K.kf_cam(c10, t10, 2561, (2.6, 133.5, bz + 0.8), (0.0, 135.85, bz + 0.05), 34.0)
    K.bind_camera_at(sc, c10, 2351, "S10_HydraulicCatcher")

    # Cam 11 (f 2561..2785, 42.68~46.42s): 무가림 정면 클로즈업 — 열린 중공 캡슐에서 밀려 나온 김 모락모락 황금 치킨 닭다리!
    c11, t11 = K.make_aimed_camera("Cam_11_HotChicken", lens=38.0)
    K.kf_cam(c11, t11, 2561, (-0.25, 133.95, bz + 0.45), (-0.05, 135.45, bz - 0.15), 36.0)
    K.kf_cam(c11, t11, 2785, (-0.18, 134.35, bz + 0.25), (-0.11, 135.39, bz - 0.22), 44.0)
    K.bind_camera_at(sc, c11, 2561, "S11_SteamingHotChicken")

    # Cam 12 (f 2785..3046, 46.42~50.76s): 무가림 정면 클로즈업 — 치킨 옆에서 빵빵하게 부풀어 고주파 진동하는 빨간 콜라 페트병!
    c12, t12 = K.make_aimed_camera("Cam_12_ColaShake", lens=46.0)
    K.kf_cam(c12, t12, 2785, (0.42, 134.30, bz + 0.20), (0.24, 135.35, bz - 0.05), 44.0)
    K.kf_cam(c12, t12, 3046, (0.36, 134.55, bz + 0.16), (0.24, 135.35, bz + 0.02), 52.0)
    K.bind_camera_at(sc, c12, 2785, "S12_PressurizedCola")

    # Cam 13 (f 3046..3221, 50.76~53.68s): 15층 아파트 베란다 콜라 거품 & 난간 파편 대폭발 와이드 Zoom-out!
    c13, t13 = K.make_aimed_camera("Cam_13_BalconyBlast", lens=26.0)
    K.kf_cam(c13, t13, 3046, (10.5, 118.0, bz - 1.0), (0.0, 136.5, bz + 0.2), 28.0)
    K.kf_cam(c13, t13, 3221, (19.5, 103.0, bz - 4.5), (0.0, 134.5, bz + 0.0), 23.0)
    K.bind_camera_at(sc, c13, 3046, "S13_BalconyColaExplosion")

    # Cam 14 (f 3221..3368, 53.68~56.14s): 그을리고 반파된 15층 베란다 선명한 클로즈업 + "집주인한테 뭐라고 말하냐 시발" 0.58s 정적!
    c14, t14 = K.make_aimed_camera("Cam_14_Aftermath", lens=34.0)
    K.kf_cam(c14, t14, 3221, (6.5, 125.5, bz + 1.0), (-0.3, 136.6, bz - 0.4), 34.0)
    K.kf_cam(c14, t14, 3330, (5.2, 127.8, bz + 0.7), (-0.4, 136.6, bz - 0.5), 38.0)
    K.kf_cam(c14, t14, 3368, (5.2, 127.8, bz + 0.7), (-0.4, 136.6, bz - 0.5), 38.0)
    K.bind_camera_at(sc, c14, 3221, "S14_AftermathDeadpan")

    # Cam 15 (f 3368..3562, 56.14~59.37s): f=1 첫 프레임과 100.0% 일치하는 무한 루프 엔딩!
    c15, t15 = K.make_aimed_camera("Cam_15_LoopPhone", lens=30.0)
    K.kf_cam(c15, t15, 3368, (ox + 0.65, -1.55, 2.15), (ox, 0.0, 0.86), 30.0)
    K.kf_cam(c15, t15, TOTAL_FRAMES, LOOP_CAM, LOOP_TGT, LOOP_LENS)
    K.bind_camera_at(sc, c15, 3368, "S15_InfiniteLoopToPhone")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preview", "full"], default="preview")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    sc = K.clear_scene()
    K.setup_world_sky(sc)
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES

    M = build_materials()
    za = build_zone_a_dining(M)
    city = build_city_and_apartments(M)
    cap = build_capsule("HeroCapsule", M, loc=(0, 0.4, 2.45))
    kit = build_cutaway_kitchen_and_railgun(M)
    sim = build_wall_sim_room(M)

    animate_everything(sc, M, za, city, kit, cap, sim)
    setup_cameras(sc, za, city, sim)

    out_p = Path(args.out).resolve()
    blend_p = HERE.parent / "renders" / "chicken_railgun_60fps.blend"
    blend_p.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_p))
    print("Saved .blend:", blend_p)

    if args.mode == "preview":
        out_p.mkdir(parents=True, exist_ok=True)
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 92
        sample_frames = [
            15, 180, 350, 515,
            640, 820, 1020, 1145, 1305, 1465,
            1650, 1830, 1985, 2240, 2495, 2680,
            2920, 3115, 3335, 3562
        ]
        for idx, f in enumerate(sample_frames, 1):
            sc.frame_set(f)
            fp = out_p / f"prev_{idx:02d}_f{f:04d}.jpg"
            sc.render.filepath = str(fp)
            bpy.ops.render.render(write_still=True)
            print(f"Preview {idx}/20 rendered: frame {f} ({f/FPS:.2f}s)", flush=True)
    else:
        out_p.mkdir(parents=True, exist_ok=True)
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 94
        sc.render.filepath = str(out_p / "frame_")
        sc.render.use_overwrite = True
        sc.render.use_placeholder = False
        print(f"Starting FULL 60fps sequence render: {TOTAL_FRAMES} frames -> {out_p}", flush=True)
        bpy.ops.render.render(animation=True)
        print("FULL 60fps RENDER COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
