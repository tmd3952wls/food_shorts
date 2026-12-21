"""공용 초고속 컷 조립기 v3 (말안되는 연구소 제로비식 원가+빠른 컷 표준).
- 전 클립 0.25s 이동평균 모션 프로파일(sm >= 1.5)로 앞뒤 정지 구간 자동 제거
- 연속 동일 씬 0% 강제 검증 (assert raw_cuts[i].scene != raw_cuts[i-1].scene)
- 슬로모션 0% 강제 검증 (전 컷 speed >= 1.02x)
- 전 컷 30fps 서브픽셀 동적 줌(zoompan d=1) 적용 후 full/_build_typo/joined.mkv 생성

사용:
  python tools/build_fast_cuts_v3.py <episode_dir> [--raw-cuts tools/raw_cuts.json]
"""
import argparse
import json
import subprocess
import sys
import numpy as np
from pathlib import Path

W, H, FPS = 1080, 1920, 30


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        sys.exit(p.stderr[-3000:])
    return p.stdout


def find_active_window(mp4_path: Path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(mp4_path), "-vf", "scale=120:214", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True
    ).stdout
    fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 214, 120).astype(np.float32)
    diffs = np.mean(np.abs(fr[1:] - fr[:-1]), axis=(1, 2))
    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4_path)],
        capture_output=True, text=True, check=True
    ).stdout.strip())
    fps = len(fr) / dur
    win = max(3, int(round(0.25 * fps)))
    sm = np.convolve(diffs, np.ones(win) / win, mode="same")
    idx = np.where(sm >= 1.5)[0]
    if len(idx) < int(0.8 * fps):
        return (0.12, round(dur - 0.08, 2), round(dur, 2))
    a0 = max(0.06, round(float(idx[0]) / fps, 2))
    a1 = min(round(dur - 0.06, 2), round(float(idx[-1] + 1) / fps, 2))
    if a1 - a0 < 1.1:
        a0, a1 = 0.12, round(dur - 0.08, 2)
    return (a0, a1, round(dur, 2))


def build_episode(ep_dir: Path, raw_cuts_path: Path):
    cfg = json.loads(raw_cuts_path.read_text(encoding="utf-8"))
    raw_cuts = cfg["cuts"]
    clamps = {int(k): tuple(v) for k, v in cfg.get("clamps", {}).items()}
    sfx_overrides = {int(k): float(v) for k, v in cfg.get("sfx_overrides", {}).items()}
    bgm_vol = float(cfg.get("bgm_vol", 0.16))
    sfx_vol = float(cfg.get("sfx_vol", 0.55))
    bgm_start = float(cfg.get("bgm_start", 1.6))

    for i in range(1, len(raw_cuts)):
        assert raw_cuts[i]["scene"] != raw_cuts[i - 1]["scene"], (
            f"연속 중복 클립 감지! cut #{i+1}: scene-{raw_cuts[i]['scene']:02d}"
        )

    scene_ids = sorted(set(int(c["scene"]) for c in raw_cuts))
    active = {}
    print(f"=== AUTO MOTION PROFILE ({len(scene_ids)} UNIQUE CLIPS) ===")
    for sid in scene_ids:
        mp4 = ep_dir / "vid" / f"scene-{sid:02d}.mp4"
        if not mp4.exists():
            sys.exit(f"클립 파일 없음: {mp4}")
        a0, a1, sd = find_active_window(mp4)
        if sid in clamps:
            a0, a1 = clamps[sid][0], min(clamps[sid][1], round(sd - 0.05, 2))
        active[sid] = (a0, a1, sd)
        if (a1 - a0) < 2.0 or sid in clamps:
            print(f"  sc-{sid:02d}: active=[{a0:4.2f}, {a1:4.2f}] ({a1-a0:4.2f}s / {sd:4.2f}s)")

    plan, cuts = [], []
    prev = 0.0
    for idx, item in enumerate(raw_cuts, 1):
        sid = int(item["scene"])
        end = round(float(item["end"]), 2)
        z0 = float(item.get("z0", 1.00))
        z1 = float(item.get("z1", 1.07))
        note = item.get("note", "")
        target = round(end - prev, 2)
        assert target >= 0.55, f"Cut #{idx} 너무 짧음 ({target}s): {note}"

        a0, a1, sd = active[sid]
        avail = round(a1 - a0, 2)
        ss = float(item.get("ss", a0))
        if "ss" in item:
            avail = round(min(a1, sd - 0.06) - ss, 2)

        if avail >= target * 1.16:
            spd = 1.16
        elif avail >= target * 1.04:
            spd = round(avail / target, 3)
        else:
            full_avail = round(sd - 0.06 - ss, 2)
            if full_avail >= target * 1.02:
                spd = round(min(1.16, full_avail / target), 3)
            else:
                ss = 0.05
                full_avail2 = round(sd - 0.06 - ss, 2)
                if full_avail2 < target * 1.02:
                    sys.exit(
                        f"슬로모션 위험! Cut #{idx} (scene-{sid:02d}, '{note}') target={target:.2f}s > 원본 가용 {full_avail2:.2f}s. 컷을 2개로 분할하세요!"
                    )
                spd = round(full_avail2 / target, 3)

        assert spd >= 1.02, f"Cut #{idx} speed < 1.02x: {spd}"
        sfx_mult = float(item.get("sfx", sfx_overrides.get(sid, 1.0)))
        plan.append({
            "cut": idx, "scene": sid, "start": round(prev, 2), "end": end, "dur": target,
            "ss": round(ss, 3), "speed": spd, "z0": z0, "z1": z1, "sfx": sfx_mult, "note": note
        })
        c_entry = {
            "file": str(ep_dir / "vid" / f"scene-{sid:02d}.mp4").replace("\\", "/"),
            "end": end, "ss": round(ss, 3), "speed": spd, "z0": z0, "z1": z1
        }
        if sfx_mult != 1.0:
            c_entry["sfx"] = sfx_mult
        cuts.append(c_entry)
        prev = end

    full_dir = ep_dir / "full"
    full_dir.mkdir(parents=True, exist_ok=True)
    (full_dir / "cut_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")

    root_factory = Path(__file__).resolve().parents[1]
    spec = {
        "narration": "audio/narration.wav",
        "timing": "audio/timing.json",
        "bgm": str(root_factory / "assets" / "music" / "RunAmok.mp3").replace("\\", "/"),
        "bgm_vol": bgm_vol,
        "sfx_vol": sfx_vol,
        "bgm_start": bgm_start,
        "cuts": cuts,
    }
    (full_dir / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")

    total = prev
    print(
        f"FAST CUT v3 PLAN: {len(plan)} cuts ({len(scene_ids)} unique scenes, 0 consecutive dupes) "
        f"in {total:.2f}s (avg {total/len(plan):.2f}s/cut, minSpeed={min(c['speed'] for c in plan):.2f}x)"
    )

    work = full_dir / "_build_typo"
    work.mkdir(parents=True, exist_ok=True)
    t0, segs = 0.0, []
    for i, c in enumerate(cuts):
        target = round(c["end"] * FPS) / FPS - t0
        nf = round(target * FPS)
        src = Path(c["file"])
        ss, spd, z0, z1 = float(c["ss"]), float(c["speed"]), float(c["z0"]), float(c["z1"])
        gain = float(c.get("sfx", 1.0))
        dst = work / f"cut{i:02d}.mkv"
        z_expr = f"{z0:.4f}+({z1 - z0:.4f})*min(in/{max(1, nf - 1)},1)"
        vf = (
            f"[0:v]setpts={1.0/spd:.5f}*PTS,"
            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"fps={FPS},tpad=stop_mode=clone:stop_duration=0.3,"
            f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},"
            f"setsar=1,format=yuv420p[v];"
            f"[0:a]atempo={min(2.0, spd):.5f},volume={gain:.4f},aresample=48000,apad[a]"
        )
        run([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", src,
            "-filter_complex", vf, "-map", "[v]", "-map", "[a]",
            "-frames:v", nf, "-t", f"{target:.4f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
            "-c:a", "pcm_s16le", "-ac", "2", dst
        ])
        segs.append(dst)
        t0 += target

    lst = work / "list.txt"
    lst.write_text("\n".join(f"file '{s.as_posix()}'" for s in segs), encoding="utf-8")
    joined = work / "joined.mkv"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    print(f"joined.mkv built: {joined} ({len(segs)} cuts, {t0:.2f}s, {round(t0*FPS)} frames)")
    return joined, spec, t0


def mix_final(ep_dir: Path, joined: Path, spec: dict, total: float, overlay: Path, out: Path):
    base = ep_dir / "full"
    work = joined.parent
    inputs = [
        "-i", str(joined),
        "-i", str((base / spec["narration"]).resolve()),
        "-stream_loop", "-1", "-ss", f"{spec.get('bgm_start', 1.6)}", "-i", str(Path(spec["bgm"]).resolve()),
        "-i", str(overlay.resolve()),
    ]
    fc = [
        "[0:v][3:v]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[vout]",
        f"[0:a]volume={spec.get('sfx_vol', 0.55)}[sfx]",
        "[1:a]aresample=48000,apad[nar]",
        f"[2:a]aresample=48000,volume={spec.get('bgm_vol', 0.16)},afade=t=out:st={total - 0.6:.3f}:d=0.6[bgm]",
        "[nar][sfx][bgm]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]",
    ]
    run([
        "ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out.resolve())
    ])
    print(f"FINAL 1080p MIXED: {out} ({total:.2f}s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ep_dir", type=Path)
    ap.add_argument("--raw-cuts", type=Path, default=None)
    ap.add_argument("--overlay", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    ep = args.ep_dir.resolve()
    rc = (args.raw_cuts or (ep / "tools" / "raw_cuts.json")).resolve()
    joined, spec, total = build_episode(ep, rc)
    if args.overlay and args.out:
        mix_final(ep, joined, spec, total, args.overlay, args.out)
