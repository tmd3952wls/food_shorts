"""S3 Pro 1.0배속(16.81s = 1,009f @ 60fps) 타임스탬프와 1:1 동기화된 실사 Cycles OptiX 무컷 시네마 드론 씬 빌더."""
import sys
from pathlib import Path

ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
SRC_SCRIPT = ROOT_LOG / "tools" / "build_preview15_cycles_photoreal.py"

# 기존 검증 완료된 실사 Cycles OptiX 15초 빌더(v3 다크 리무진 쿠페 캐노피 + 암벽 밀착 보정본)를 16.81초(1,009f) 1.0배속 타임스탬프로 정밀 스케일 매핑!
code = SRC_SCRIPT.read_text(encoding="utf-8")

# 1) 총 프레임 수: 910 (15.18s) -> 1009 (16.81s)
code = code.replace("TOTAL_FRAMES = 910  # 15.18s @ 60fps", "TOTAL_FRAMES = 1009  # 16.81s @ 60fps (S3 Pro 1.0x)")

# 2) 차량 액션 키프레임 1.0x 대사 타임스탬프 정밀 매핑:
#   - "딱 마주치면" (2.72~3.50s -> f=168 급정거!)
#   - "딱 1센티" (6.95s -> f=417 사이드미러 1.0cm 정지 & 레이저 캘리퍼 점등!)
#   - "움직였다가 / 긁으면" (9.17s 전진 -> 9.77s = f=586 스파크 폭발!)
#   - "결국 둘 다 밤낮없이..." (12.87~16.81s -> f=770..1009 낮밤 타임랩스 & 뒤차 대기열 유입!)
old_anim = """    # Phase 1 (0.00~2.55s, f=1..153): 0.0초 첫 프레임부터 두 슈퍼카가 화면 안에 100% 들어온 채 정면 돌진 -> 코앞 급브레이크!
    kf_loc(ra, 1,   ( -8.6, 0.0, 0.0))
    kf_loc(ra, 153, ( -2.75, 0.0, 0.0))
    kf_loc(ra, 212, ( -2.75, 0.0, 0.0))

    kf_loc(rb, 1,   (  8.6, 0.0, 0.0))
    kf_loc(rb, 153, (  2.75, 0.0, 0.0))
    kf_loc(rb, 212, (  2.75, 0.0, 0.0))

    # 급제동 노즈다이브(Pitch) 피직스
    for car, sgn in ((car_a, 1.0), (car_b, -1.0)):
        kf_rot(car["susp"], 140, (0, 0, 0))
        kf_rot(car["susp"], 156, (0, math.radians(2.6 * sgn), 0))
        kf_rot(car["susp"], 182, (0, math.radians(-0.6 * sgn), 0))
        kf_rot(car["susp"], 206, (0, 0, 0))

    # Phase 2 (3.53~6.25s, f=212..375): 통나무 다리 가장자리 40% 타이어 오버행 조향 -> 사이드미러 1.0cm 정지!
    kf_loc(ra, 295, (-1.65, car_a_stop_y, 0.0))
    kf_rot(ra, 212, (0, 0, 0))
    kf_rot(ra, 256, (0, 0, math.radians(-6.5)))
    kf_rot(ra, 305, (0, 0, 0))
    kf_loc(ra, 375, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 498, (car_a_stop_x, car_a_stop_y, 0.0))

    kf_loc(rb, 295, ( 1.65, car_b_stop_y, 0.0))
    kf_rot(rb, 212, (0, 0, 0))
    kf_rot(rb, 256, (0, 0, math.radians(-6.5)))
    kf_rot(rb, 305, (0, 0, 0))
    kf_loc(rb, 375, (car_b_stop_x, car_b_stop_y, 0.0))
    kf_loc(rb, 910, (car_b_stop_x, car_b_stop_y, 0.0))"""

new_anim = """    # Phase 1 (0.00~2.80s, f=1..168): 0.0초 첫 프레임부터 두 슈퍼카 정면 돌진 -> "딱 마주치면"(2.80s) 코앞 급브레이크!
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
    kf_loc(rb, 1009,(car_b_stop_x, car_b_stop_y, 0.0))"""

assert old_anim in code, "old_anim mismatch"
code = code.replace(old_anim, new_anim)

old_mid = """    kf_scale(caliper, 1,   (0.001, 0.001, 0.001))
    kf_scale(caliper, 371, (0.001, 0.001, 0.001))
    kf_scale(caliper, 379, (1.0, 1.0, 1.0))
    kf_scale(caliper, 488, (1.0, 1.0, 1.0))
    kf_scale(caliper, 495, (0.001, 0.001, 0.001))

    # Phase 3 (8.35~9.40s, f=501..595): "먼저 움직였다가 긁으면 독박인데" -> 살짝 움찔 전진해 스파크(f=538) 튀자마자 쫄아서 급정거!
    kf_loc(ra, 502, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 539, (car_a_stop_x + 0.19, car_a_stop_y + 0.012, 0.0))
    kf_loc(ra, 590, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 910, (car_a_stop_x, car_a_stop_y, 0.0))"""

new_mid = """    kf_scale(caliper, 1,   (0.001, 0.001, 0.001))
    kf_scale(caliper, 412, (0.001, 0.001, 0.001))
    kf_scale(caliper, 420, (1.0, 1.0, 1.0))
    kf_scale(caliper, 524, (1.0, 1.0, 1.0))
    kf_scale(caliper, 532, (0.001, 0.001, 0.001))

    # Phase 3 (9.17~10.20s, f=550..640): "움직였다가 긁으면"(9.77s = f=586) 스파크 폭발 직후 급정거!
    kf_loc(ra, 550, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 586, (car_a_stop_x + 0.19, car_a_stop_y + 0.012, 0.0))
    kf_loc(ra, 638, (car_a_stop_x, car_a_stop_y, 0.0))
    kf_loc(ra, 1009,(car_a_stop_x, car_a_stop_y, 0.0))"""

assert old_mid in code, "old_mid mismatch"
code = code.replace(old_mid, new_mid)

old_spk = """        kf_scale(sp, 536, (0.001, 0.001, 0.001))
        kf_loc(sp, 537, (0.04 + vx * 0.06, vy * 0.06, mirror_mid_z + vz * 0.06))
        kf_scale(sp, 538, (1.2, 1.0, 1.0))
        kf_loc(sp, 568, (0.04 + vx, vy, mirror_mid_z + vz - 0.35))
        kf_scale(sp, 574, (0.001, 0.001, 0.001))

    # Phase 4 (11.20~15.18s, f=672..910): 초고속 낮 -> 한밤중 -> 새벽 -> 2일차 한밤중 타임랩스!
    # HDRI 회전 + 노출 전환 + 리얼 Cycles 헤드라이트 SPOT 18,000W 야간 점등!
    tl_keyframes = [
        # (frame, hdri_strength, sun_e, moon_e, spot_e, hdri_rot_z_deg)
        (672, 1.35, 5.2, 0.0,   350.0,  38.0),
        (745, 0.04, 0.0, 1.8, 16000.0, 145.0),
        (825, 1.20, 4.4, 0.0,   400.0, 255.0),
        (898, 0.03, 0.0, 2.0, 18000.0, 365.0),
    ]"""

new_spk = """        kf_scale(sp, 583, (0.001, 0.001, 0.001))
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
    ]"""

assert old_spk in code, "old_spk mismatch"
code = code.replace(old_spk, new_spk)

code = code.replace("f_arr0 = 672 + slot_idx * 34", "f_arr0 = 768 + slot_idx * 36")
code = code.replace("f_arr1 = min(905, f_arr0 + 82)", "f_arr1 = min(1004, f_arr0 + 86)")

old_wp = """    waypoints = [
        (0.00, (-14.8, -8.2, 4.35), (-0.4,  0.0, 0.50), 20.5,  10.0, 8.0),
        (1.20, ( -8.6, -6.8, 2.75), (-0.6,  0.0, 0.55), 23.5,   8.0, 7.1),
        (2.55, ( -1.0, -5.6, 2.05), ( 0.0,  0.0, 0.60), 27.0,   2.5, 5.6),

        # 타이어 통나무 절벽 끝 40% 오버행 저공 원호 선회
        (3.85, (  2.6, -4.15, 1.15),(-0.4, -1.65, 0.28), 29.0, -7.0, 4.5),
        (4.95, ( -3.1, -2.15, 2.45),(-0.1,  0.0,  mz),   34.0, -4.0, 4.0),

        # 지붕 사이 V-채널 상공 매크로 패스 (루프 가림 0% + 리무진 틴팅으로 실내 노출 0% + 시네마 아웃포커싱 f/2.8!)
        (6.05, ( -1.60,-0.44, 2.08),( 0.0,  0.0,  mz),   58.0, -1.0, 2.8),
        (7.55, ( -0.18,-0.40, 2.04),( 0.0,  0.0,  mz),   66.0,  0.5, 2.6),
        (9.05, (  1.35,-0.54, 2.14),( 0.03, 0.0,  mz),   52.0,  3.0, 3.2),

        # 스파크 직후 협곡 상공으로 솟구치며 240도 시네마 드론 대화전 + 야간 헤드라이트 타임랩스 & 양쪽 뒤차 대기열 조망
        (10.35,(  4.90,-5.40, 4.10),( 0.0,  0.0,  0.65), 27.0,  8.5, 6.3),
        (11.70,(  9.60,-10.2, 6.80),( 0.0,  0.0,  0.45), 23.0,  7.0, 8.0),
        (13.45,( 10.40,  8.6, 8.10),( 0.0,  0.0,  0.35), 22.0, -6.5, 8.0),
        (15.18,( -6.40, 12.6, 6.80),( 0.0,  0.0,  0.40), 24.0, -4.5, 8.0),
    ]"""

new_wp = """    waypoints = [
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
    ]"""

assert old_wp in code, "old_wp mismatch"
code = code.replace(old_wp, new_wp)

code = code.replace("if f % 3 != 1 and not (355 <= f <= 575):", "if f % 3 != 1 and not (395 <= f <= 625):")
code = code.replace("if 365 <= f <= 565:", "if 405 <= f <= 615:")
code = code.replace('default=ROOT_LOG / "preview15" / "renders_cycles" / "photoreal_drone15.blend"',
                    'default=ROOT_LOG / "preview_s3pro_1x" / "renders_cycles" / "photoreal_s3pro_1x.blend"')
code = code.replace('default=910', 'default=1009')

DST_SCRIPT = ROOT_LOG / "tools" / "build_preview_s3pro_1x_cycles.py"
DST_SCRIPT.write_text(code, encoding="utf-8")
print("Generated:", DST_SCRIPT)
