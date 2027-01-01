"""Poly Haven 실사 카페 소품(원목 테이블, 의자, 당근케이크, 크루아상, 카메라 광학렌즈) & 실내 카페 HDRI 고속 다운로더."""
import json
import urllib.request
from pathlib import Path

OUT = Path(r"C:\Users\tmd39\Desktop\factory_shorts\gf_scanner\assets_hq")
OUT.mkdir(parents=True, exist_ok=True)


def dl(url: str, dst: Path):
    if dst.is_file() and dst.stat().st_size > 4096:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=45) as r:
        dst.write_bytes(r.read())


def dl_ph_gltf(slug: str):
    mdir = OUT / "models" / slug
    gltf_p = mdir / f"{slug}.gltf"
    if gltf_p.is_file():
        print(f"[SKIP] {slug}")
        return
    req = urllib.request.Request(f"https://api.polyhaven.com/files/{slug}", headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    g_info = data["gltf"]["1k"]["gltf"]
    dl(g_info["url"], gltf_p)
    for rel, finfo in g_info.get("include", {}).items():
        dl(finfo["url"], mdir / rel)
    print(f"[OK MODEL] {slug}")


def dl_ph_hdri(slugs, out_name: str):
    dst = OUT / out_name
    if dst.is_file() and dst.stat().st_size > 100_000:
        return
    for s in slugs:
        try:
            req = urllib.request.Request(f"https://api.polyhaven.com/files/{s}", headers={"User-Agent": "Mozilla/5.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
            u = data["hdri"]["2k"]["hdr"]["url"]
            dl(u, dst)
            print(f"[OK HDRI] {out_name} <- {s}")
            return
        except Exception as e:
            print(f"[WARN HDRI] {s}: {e}")


if __name__ == "__main__":
    for m in ("coffee_table_round_01", "dining_chair_02", "carrot_cake", "croissant", "Camera_01", "classic_laptop"):
        try:
            dl_ph_gltf(m)
        except Exception as e:
            print(f"[WARN MODEL] {m}: {e}")
    dl_ph_hdri(["coffee_cart", "cayley_interior", "brown_photostudio_02", "modern_buildings_2"], "cafe_indoor_2k.hdr")
