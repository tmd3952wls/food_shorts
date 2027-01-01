"""RTX 4060 Cycles OptiX 병렬 워커(기본 2프로세스) 3,413프레임(1080x1920 @ 60fps) 무결점 렌더 오케스트레이터."""
import argparse
import subprocess
import sys
import time
from pathlib import Path

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
ROOT_LOG = Path(r"C:\Users\tmd39\Desktop\factory_shorts\log_bridge")
BUILDER = ROOT_LOG / "tools" / "build_full_cycles_300cars.py"
DEFAULT_BLEND = ROOT_LOG / "renders" / "log_bridge_full_cycles300.blend"
DEFAULT_OUT = ROOT_LOG / "renders" / "frames_full_60fps"


def launch_worker(wid: int, blend: Path, out_dir: Path, f0: int, f1: int, samples: int, res_pct: int):
    log_p = out_dir / f"worker_{wid}.log"
    fh = open(log_p, "w", encoding="utf-8")
    cmd = [
        BLENDER, "-b", "--factory-startup", "-P", str(BUILDER), "--",
        "--mode", "render_range",
        "--blend", str(blend),
        "--out", str(out_dir),
        "--samples", str(samples),
        "--res-pct", str(res_pct),
        "--f-start", str(f0),
        "--f-end", str(f1),
        "--f-step", "1",
    ]
    proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
    return proc, fh, log_p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", type=Path, default=DEFAULT_BLEND)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--total-frames", type=int, default=3413)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--samples", type=int, default=18)
    ap.add_argument("--res-pct", type=int, default=100)
    args = ap.parse_args()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for fp in out_dir.glob("frame_*.jpg"):
        if fp.stat().st_size <= 15_000:
            fp.unlink(missing_ok=True)
    tot = args.total_frames
    nw = max(1, args.workers)
    chunk = (tot + nw - 1) // nw

    t0 = time.time()
    procs = []
    for w in range(nw):
        f0 = 1 + w * chunk
        f1 = min(tot, (w + 1) * chunk)
        if f0 > tot:
            break
        p, fh, lp = launch_worker(w + 1, args.blend.resolve(), out_dir, f0, f1, args.samples, args.res_pct)
        procs.append((w + 1, p, fh, lp, f0, f1))
        print(f"[LAUNCH] Worker #{w+1}: frames {f0}..{f1} -> {lp.name}", flush=True)

    while any(p.poll() is None for _, p, _, _, _, _ in procs):
        time.sleep(30)
        done = sum(1 for fp in out_dir.glob("frame_*.jpg") if fp.stat().st_size > 15_000)
        el = time.time() - t0
        rate = done / max(1.0, el)
        eta_m = (tot - done) / max(0.01, rate) / 60.0
        print(f"[PROGRESS] {done}/{tot} ({done*100/tot:.1f}%) | {rate:.2f} fps ({1/max(0.01,rate):.2f}s/f) | elapsed={el/60:.1f}m | ETA={eta_m:.1f}m", flush=True)

    for wid, p, fh, lp, f0, f1 in procs:
        fh.close()
        print(f"[EXIT] Worker #{wid} ({f0}..{f1}) code={p.returncode}", flush=True)

    # 누락 프레임 전수 검사 & 자동 복구 패스
    missing = [f for f in range(1, tot + 1) if not (out_dir / f"frame_{f:04d}.jpg").is_file() or (out_dir / f"frame_{f:04d}.jpg").stat().st_size <= 15_000]
    if missing:
        for f in missing:
            (out_dir / f"frame_{f:04d}.jpg").unlink(missing_ok=True)
        print(f"[REPAIR] Re-rendering {len(missing)} missing frames: {missing[:10]}...", flush=True)
        p, fh, _ = launch_worker(99, args.blend.resolve(), out_dir, min(missing), max(missing), args.samples, args.res_pct)
        p.wait()
        fh.close()

    missing_after = [f for f in range(1, tot + 1) if not (out_dir / f"frame_{f:04d}.jpg").is_file() or (out_dir / f"frame_{f:04d}.jpg").stat().st_size <= 15_000]
    if missing_after:
        sys.exit(f"FATAL: Still missing {len(missing_after)} frames: {missing_after[:20]}")

    tot_min = (time.time() - t0) / 60.0
    print(f"[RENDER 100% COMPLETE] All {tot}/{tot} 1080p Cycles frames verified in {tot_min:.1f} min!", flush=True)


if __name__ == "__main__":
    main()
