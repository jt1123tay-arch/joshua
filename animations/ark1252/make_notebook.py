"""
Build ark1252_kaggle.ipynb: one self-contained notebook that renders the ARK-1252 showcase on
Kaggle's GPUs. The scripts and fonts are packed inside it, so run this again after changing them.

    python make_notebook.py
"""
import base64, io, json, os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["showcase.py", "showcase_overlay.py"] + sorted("fonts/" + f for f in os.listdir(os.path.join(HERE, "fonts")))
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
- 想先看一眼：按 **Run All**，第 3 步會先顯示一張正面測試圖。
- 想關掉瀏覽器讓它自己跑：按 **Save Version**，選 **Save & Run All (Commit)**，跑完後到該版本的 **Output** 下載。

**完成後的檔案**：`ark1252_showcase.mp4`（正式版）、`ark1252_showcase_clean.mp4`（無文字）、`ark1252_showcase_cover.png`（封面）。
"""),
("code", """# 1. 設定
SECONDS = 12        # 影片長度（秒）
HOLD    = 3         # 正面停留幾秒
FPS     = 60
SAMPLES = 64        # 越高越乾淨，也越慢
RES     = "1080x1080"
"""),
("code", '''# 2. 解開程式和字型，安裝 Blender（約 1-2 分鐘）
import base64, io, os, subprocess, sys, time, zipfile
WORK = "/tmp/ark1252"
FRAMES = f"{WORK}/frames_{SECONDS}s_{HOLD}s_{FPS}fps_{RES}_{SAMPLES}"     # 設定不同就分開放，不會混到舊畫面
OUT = "/kaggle/working" if os.path.isdir("/kaggle/working") else os.getcwd()
os.makedirs(FRAMES, exist_ok=True)
PACKED = """
''' + packed + '''
"""
zipfile.ZipFile(io.BytesIO(base64.b64decode(PACKED))).extractall(WORK)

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
("code", '''# 3. 測試圖：正面停留的畫面，同時確認 GPU 能用
DEVICE = "gpu"      # 沒有可用的 GPU 時會直接停止，不會偷偷改用很慢的 CPU
COMMON = f"--out {FRAMES} --seconds {SECONDS} --hold {HOLD} --fps {FPS} --res {RES}"
SCENE  = f"{PY} -W ignore {WORK}/showcase.py {COMMON}"
TOTAL, MIDDLE = round(SECONDS * FPS), round((1.6 + HOLD / 2) * FPS)
t0 = time.time()
log = sh(f"{SCENE} --device {DEVICE} --samples {SAMPLES} --still {MIDDLE}")
print([l for l in log.splitlines() if l.startswith("Rendering on")][0], f"| {time.time() - t0:.0f} 秒（含載入場景）")
from IPython.display import Image, Video, display
display(Image(f"{FRAMES}/still_{MIDDLE:04d}.png", width=540))
'''),
("code", '''# 4. 渲染全部畫面：每張 GPU 跑一個程序，中斷後重跑這格會接續
import glob
sh(f"{SCENE} --device cpu --track")
def done():
    return len(glob.glob(f"{FRAMES}/f_*[0-9].png"))
n = max(1, len(gpus)); start, t0 = done(), time.time()
for attempt in range(3):
    if done() >= TOTAL:
        break
    procs = []
    for i in range(n):
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(i)) if gpus else dict(os.environ)
        procs.append(subprocess.Popen(f"{SCENE} --device {DEVICE} --samples {SAMPLES} --frames {i}-{TOTAL - 1} --step {n} > {WORK}/render_{i}.log 2>&1",
                                      shell=True, env=env))
    while any(p.poll() is None for p in procs):
        time.sleep(20); k = done(); left = (time.time() - t0) / max(1, k - start) * (TOTAL - k) / 60
        print(f"{k}/{TOTAL} 張" + (f"，約剩 {left:.0f} 分鐘" if k > start else ""), flush=True)
if done() < TOTAL:
    print(sh(f"tail -n 15 {WORK}/render_*.log")); raise RuntimeError(f"只完成 {done()}/{TOTAL} 張，請看上面的訊息")
print(f"渲染完成，用了 {(time.time() - t0) / 60:.0f} 分鐘")
'''),
("code", '''# 5. 疊上文字和接口標註，輸出影片
ADD = f"{PY} {WORK}/showcase_overlay.py --frames {FRAMES}"
print(sh(f"{ADD} --out {OUT}/ark1252_showcase.mp4").strip())
print(sh(f"{ADD} --out {OUT}/ark1252_showcase_clean.mp4 --clean").strip())
sh(f"{ADD} --out {OUT}/ark1252_showcase_cover.png --still {MIDDLE}")
display(Image(f"{OUT}/ark1252_showcase_cover.png", width=540))
display(Video(f"{OUT}/ark1252_showcase.mp4", embed=os.path.getsize(f"{OUT}/ark1252_showcase.mp4") < 30e6, width=540))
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
