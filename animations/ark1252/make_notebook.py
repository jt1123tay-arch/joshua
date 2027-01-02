"""
Build ark1252_kaggle.ipynb: one self-contained notebook that renders the ARK-1252 showcase on
Kaggle's GPUs. The scripts and fonts are packed inside it, so run this again after changing them.

    python make_notebook.py
"""
import base64, io, json, os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["showcase.py", "showcase_overlay.py", "advantech_logo.png"] + sorted("fonts/" + f for f in os.listdir(os.path.join(HERE, "fonts")))
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in FILES:
        info = zipfile.ZipInfo(f, (2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, open(os.path.join(HERE, f), "rb").read())
packed = base64.b64encode(buf.getvalue()).decode()
packed = "\n".join(packed[i:i + 160] for i in range(0, len(packed), 160))

CELLS = [("markdown", """# ARK-1252 旋轉展示影片：Kaggle GPU 渲染

**執行前先設定（右側 Settings）**
1. **Accelerator** 選 **GPU T4 x2**
2. **Internet** 打開（第一次需要先驗證手機號碼）

**執行**
- 想先看一眼：按 **Run All**，第 3 步會先顯示正面和拆解的測試圖，並估算要多久。
- 想關掉瀏覽器讓它自己跑：按 **Save Version**，選 **Save & Run All (Commit)**，跑完後到該版本的 **Output** 下載。

**完成後的檔案**：`ark1252_showcase.mp4`（正式版）、`ark1252_showcase_clean.mp4`（無文字）、`ark1252_showcase_cover.png`（封面）。
"""),
("code", """# 1. 設定
PACE    = 1.0       # 每一站停留時間的倍數：1.0 約 58 秒，1.2 約 66 秒
FPS     = 60
SAMPLES = 64        # 越高越乾淨，也越慢
RES     = "1080x1080"
CAD     = ""        # 真機零件網格的檔名（放在私人資料集並加到這份筆記本）；留空就用程式畫的外觀模型
PART, PARTS = 1, 1  # 分段渲染：第幾段、共幾段。例如兩份筆記本分別設 1, 2 和 2, 2 同時跑，再把影片接起來
DEVICE  = "gpu"     # "gpu"：沒有可用的 GPU 時直接停止，不會偷偷改用很慢的 CPU。"cpu"：GPU 一直排不到時用，建議分成很多段
BUDGET  = 8         # 渲染最多用幾小時；測速後發現不夠時會自動降低 SAMPLES
"""),
("code", '''# 2. 解開程式和字型，安裝 Blender（約 1-2 分鐘）
import base64, glob, hashlib, io, os, subprocess, sys, time, zipfile
WORK = "/tmp/ark1252"
TESTS = f"{WORK}/test"
OUT = "/kaggle/working" if os.path.isdir("/kaggle/working") else os.getcwd()
os.makedirs(TESTS, exist_ok=True)
PACKED = """
''' + packed + '''
"""
zipfile.ZipFile(io.BytesIO(base64.b64decode(PACKED))).extractall(WORK)
VERSION = hashlib.md5((PACKED + CAD).encode()).hexdigest()[:8]

if CAD and not os.path.exists(CAD):
    found = glob.glob(f"/kaggle/input/**/{CAD}", recursive=True)
    if not found:
        raise RuntimeError(f"找不到 {CAD}，請把私人資料集加到這份筆記本")
    CAD = found[0]

def sh(cmd, need=True):
    r = subprocess.run(cmd, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode and need:
        raise RuntimeError(f"{cmd}\\n{r.stdout[-3000:]}")
    return r.stdout

PY = "/tmp/blender/bin/python"
if not os.path.exists("/tmp/blender/ready"):
    sh("apt-get update -qq && apt-get install -y -qq libgl1 libegl1 libsm6 libice6 libx11-6 libxext6 libxfixes3 libxi6 libxrender1 libxkbcommon0", need=False)
    sh(f"{sys.executable} -m pip install -q uv")
    UV = f"{sys.executable} -m uv"
    # Blender 5.1.2 需要 NVIDIA 驅動 535 以上；5.3 需要 580 以上，所以固定用 5.1.2
    sh(f"{UV} venv -q --clear --python 3.13 /tmp/blender && {UV} pip install -q --python {PY} bpy==5.1.2 numpy pillow imageio-ffmpeg")
    open("/tmp/blender/ready", "w").close()
print(sh(f"{PY} -c 'import bpy; print(\\"Blender\\", bpy.app.version_string)'").strip().splitlines()[-1])
gpus = [g for g in sh("nvidia-smi --query-gpu=name,driver_version --format=csv,noheader", need=False).splitlines() if "," in g]
print("GPU:", gpus or "沒有找到，請把 Accelerator 設成 GPU T4 x2")
'''),
("code", '''# 3. 測試圖：正面和拆解的畫面，同時確認 GPU 能用並測速
import json, shutil
SCENE  = f"{PY} -W ignore {WORK}/showcase.py --pace {PACE} --fps {FPS} --res {RES}" + (f" --cad {CAD}" if CAD else "")
print(sh(f"{SCENE} --device cpu --out {TESTS} --track").strip().splitlines()[-1])
track = json.load(open(f"{TESTS}/track.json")); TOTAL = track["frames"]
A, B = TOTAL * (PART - 1) // PARTS, TOTAL * PART // PARTS - 1; COUNT = B - A + 1       # 這份筆記本負責的畫格
FRONT, OPEN = (round((track["stops"][s][1] - 0.6) * FPS) for s in ("front", "open"))
TRY = (FRONT, FRONT + 1, OPEN, OPEN + 1) if DEVICE == "gpu" else (FRONT, OPEN)
log = sh(f"CUDA_VISIBLE_DEVICES=0 {SCENE} --device {DEVICE} --out {TESTS} --samples {SAMPLES} --still {','.join(map(str, TRY))}")
print([l for l in log.splitlines() if l.startswith("Rendering on")][0])
at = [os.path.getmtime(f"{TESTS}/still_{f:04d}.png") for f in TRY]
each, n = (at[-1] - at[0]) / (len(TRY) - 1), max(1, len(gpus)) if DEVICE == "gpu" else 1; hours = each * COUNT / n / 3600
print(f"每張 {each:.1f} 秒，{COUNT} 張用 {n} 個程序約 {hours:.1f} 小時")
if DEVICE == "cpu":
    n = max(1, os.cpu_count() // 2)                     # 每個程序用不滿所有核心，同時跑幾個比較快
if hours > BUDGET:
    SAMPLES = min(SAMPLES, max(16, int(SAMPLES * BUDGET / hours))); print("超過時間上限，SAMPLES 改為", SAMPLES)
FRAMES = f"{WORK}/frames_{VERSION}_{PACE}_{FPS}fps_{RES}_{SAMPLES}_{PART}of{PARTS}"     # 程式或設定不同就分開放，不會混到舊畫面
os.makedirs(FRAMES, exist_ok=True); shutil.copy(f"{TESTS}/track.json", FRAMES)
from IPython.display import Image, Video, display
for f in (FRONT, OPEN):
    display(Image(f"{TESTS}/still_{f:04d}.png", width=540))
'''),
("code", '''# 4. 渲染全部畫面：每張 GPU 跑一個程序，中斷後重跑這格會接續
def done():
    return len(glob.glob(f"{FRAMES}/f_*[0-9].png"))
start, t0 = done(), time.time()
for attempt in range(3):
    if done() >= COUNT:
        break
    procs = []
    for i in range(n):
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(i)) if gpus else dict(os.environ)
        procs.append(subprocess.Popen(f"{SCENE} --device {DEVICE} --out {FRAMES} --samples {SAMPLES} --frames {A}-{B} --first {i} --step {n} > {WORK}/render_{i}.log 2>&1",
                                      shell=True, env=env))
    while any(p.poll() is None for p in procs):
        time.sleep(60); k = done(); left = (time.time() - t0) / max(1, k - start) * (COUNT - k) / 60
        print(f"{k}/{COUNT} 張" + (f"，約剩 {left:.0f} 分鐘" if k > start else ""), flush=True)
if done() < COUNT:
    print(sh(f"tail -n 15 {WORK}/render_*.log")); raise RuntimeError(f"只完成 {done()}/{COUNT} 張，請看上面的訊息")
print(f"渲染完成，用了 {(time.time() - t0) / 60:.0f} 分鐘")
'''),
("code", '''# 5. 疊上文字和接口標註，輸出影片
ADD = f"{PY} {WORK}/showcase_overlay.py --frames {FRAMES} --span {A}-{B}"
NAME = f"{OUT}/ark1252_showcase" + (f"_part{PART}" if PARTS > 1 else "")
print(sh(f"{ADD} --out {NAME}.mp4").strip())
print(sh(f"{ADD} --out {NAME}_clean.mp4 --clean").strip())
if PARTS > 1:                                            # 幾乎無損、沒有文字的母片：接起來後可以再改文字，不必重新渲染
    print(sh(f"{ADD} --out {NAME}_master.mkv --clean --master").strip()); shutil.copy(f"{FRAMES}/track.json", OUT)
if A <= FRONT <= B:
    sh(f"{ADD} --out {OUT}/ark1252_showcase_cover.png --still {FRONT}")
    display(Image(f"{OUT}/ark1252_showcase_cover.png", width=540))
display(Video(f"{NAME}.mp4", embed=os.path.getsize(f"{NAME}.mp4") < 30e6, width=540))
''')]

def cell(i, kind, src):
    c = dict(cell_type=kind, id=f"step{i}", metadata={}, source=src.strip("\n").splitlines(keepends=True))
    if kind == "code":
        c.update(execution_count=None, outputs=[])
    return c
nb = dict(cells=[cell(i, *c) for i, c in enumerate(CELLS)], nbformat=4, nbformat_minor=5, metadata=dict(
    kernelspec=dict(name="python3", display_name="Python 3", language="python"), language_info=dict(name="python"),
    kaggle=dict(accelerator="nvidiaTeslaT4", isGpuEnabled=True, isInternetEnabled=True, language="python", sourceType="notebook"),
    accelerator="GPU"))
path = os.path.join(HERE, "ark1252_kaggle.ipynb")
json.dump(nb, open(path, "w"), ensure_ascii=False, indent=1)
print("wrote", path, os.path.getsize(path) // 1024, "KB")
