"""5일 지난 편 정리: 작업 자료(이미지·영상·음성·빌드 폴더)를 지우고 완성본 mp4·글 파일(대본·spec·스크립트)만 남김.
사용: python tools/cleanup_old.py [--do]   (--do 없으면 미리보기만)"""
import os, sys, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOW = "C:/Users/tmd39/flow-mcp-out"
DIRS = ["bmat", "saewoo", "shinramyun", "homerunball", "santa", "lunch", "yearend", "hoppang", "out", "style_samples", "worker_samples"]
KEEP = {  # 편별 완성본(업로드용)
    "bmat/full/투게더만드는법_본편_v3.mp4",
    "saewoo/full/새우깡만드는법_본편_v3_typo.mp4", "saewoo/full/새우깡만드는법_본편_v3_typo_4K.mp4",
    "shinramyun/full/신라면만드는법_본편_v3.mp4",
    "homerunball/full/홈런볼만드는법_본편_v3_typo.mp4", "homerunball/full/홈런볼만드는법_본편_v3_typo_4K.mp4",
    "santa/full/산타만나는법_본편_v1.mp4",
    "lunch/full/점심메뉴정하는법_본편_v2_썸네일.mp4", "lunch/full/점심메뉴정하는법_본편_v2_썸네일_4K.mp4",
    "yearend/full/송년회장기자랑안하는법_본편_v2_썸네일.mp4", "yearend/full/송년회장기자랑안하는법_본편_v2_썸네일_4K.mp4",
    "hoppang/full/호빵만드는법_본편_v2_썸네일.mp4", "hoppang/thumb/thumb_1_김뿜는손님.jpg", "hoppang/thumb/thumb_1_김뿜는손님_4K.jpg",
}
SKIP_DIRS = {"bmat/tools", "bmat/voice/.fish_profile"}          # 공용 도구·fish 로그인 프로필
TEXT = {".md", ".json", ".py", ".txt", ".ass", ".js", ".tsv", ".csv", ".srt"}
TEMP_DIR_NAMES = ("_build", "_chk", "style_frames_typo", "preview", "refs_dl", "hf_test", "blender",
                  "edge_bak", "run", "samples", "t2dir", "take", "frames", "raw", "raw3d")
FLOW_PREFIX = ("TG_", "SW_", "SR_", "HR_", "CH_", "CH2_", "CH3_", "SANTA_", "LUNCH_", "YE_", "HP_")

def rel(p): return os.path.relpath(p, ROOT).replace("\\", "/")
def main(do):
    files, total = [], 0
    for d in DIRS:
        for cur, subdirs, fs in os.walk(os.path.join(ROOT, d)):
            r = rel(cur)
            if any(r == s or r.startswith(s + "/") for s in SKIP_DIRS):
                subdirs[:] = []; continue
            temp = any(part.startswith(TEMP_DIR_NAMES) for part in r.split("/")[1:])
            for f in fs:
                p = os.path.join(cur, f); rp = rel(p)
                if rp in KEEP: continue
                if not temp and os.path.splitext(f)[1].lower() in TEXT: continue
                files.append(p); total += os.path.getsize(p)
    flows = [os.path.join(FLOW, x) for x in sorted(os.listdir(FLOW)) if x.startswith(FLOW_PREFIX)]
    ftotal = sum(os.path.getsize(os.path.join(c, f)) for d in flows for c, _, fs in os.walk(d) for f in fs)
    print(f"factory_shorts 파일 {len(files)}개 {total/1e9:.2f}GB / flow-mcp-out 폴더 {len(flows)}개 {ftotal/1e9:.2f}GB")
    print("flow 폴더:", " ".join(os.path.basename(x) for x in flows))
    missing = [k for k in KEEP if not os.path.exists(os.path.join(ROOT, k))]
    if missing: print("완성본 없음!", missing); return
    if not do: return
    for p in files: os.remove(p)
    for d in flows: shutil.rmtree(d)
    for d in DIRS:  # 빈 폴더 정리
        for cur, _, _ in sorted(os.walk(os.path.join(ROOT, d)), key=lambda x: -len(x[0])):
            if ".fish_profile" in cur: continue
            if os.path.isdir(cur) and not os.listdir(cur): os.rmdir(cur)
    print("삭제 완료")
if __name__ == "__main__": main("--do" in sys.argv)
