# ARK-1252 插線動畫

一隻戴白色針織 PU 浸膠手套的右手，在工廠工作台上把 RJ45 網路線插進 ARK-1252 無風扇工控機的 LAN1 接口。插好後 Link 綠燈亮起、Activity 橘燈閃爍，手隨後離開。

全部用 Python（Blender `bpy` + Cycles 光線追蹤）程序化建模，沒有外部模型或貼圖。

## 執行

```bash
pip install bpy            # Blender 5.x 的 Python 模組，需要 Python 3.13
python scene.py --out frames --frames 1-120 --samples 40           # 渲染全部畫格
python scene.py --out preview --still 62 --samples 16 --res 480x270  # 預覽單張
ffmpeg -framerate 24 -i frames/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 ark1252.mp4
```

參數：`--res`（預設 960x540，正式版用 1920x1080）、`--samples`（越高越乾淨、越慢）、`--blend file.blend`（另存場景，可用 Blender 開啟調整）、`--step N`（每 N 格渲染一張，快速檢查動作）、`--cam x,y,z,tx,ty,tz[,lens]`（固定除錯鏡頭）、`--check`（逐格檢查網路線與手、手與機身是否穿模，印出距離後結束）。

## 說明

- ARK-1252 的外觀照 `reference/ark1252_front.png` 建模：直立機身、兩側直向散熱鰭片、右側銀色飾條（ADVANTECH／ARK-1252 直排字）。正面接口由上到下是：電源鍵、DIO（DB9）、音源孔×2、3 組「LAN＋USB×2」、USB 7＋Type-C、DP＋HDMI。
- 正面接口位置在 `scene.py` 的 `OPEN` 清單，用「距左緣 u mm、距上緣 v mm」表示。機身尺寸（72×130×200 mm）是從照片比例估算的，有規格書可再修正 `BW`、`BD`、`BH`。
- 有 GPU 的機器可以把 `sc.cycles.device` 改成 `"GPU"`，並提高解析度和 samples。
- 手是用手指骨架（每指三節、可設定彎曲角度）加手掌、大魚際等圓柱／橢球體組合，再以體素重建（voxel remesh）融合成一個網格，加上布料皺褶位移。手套材質：手背白色針織、掌面與指尖灰色 PU 塗層（依每個頂點朝向自動判斷）。放開插頭的動作是 shape key（拇指上抬、食指張開）。
- 握法：拇指壓在插頭護套上方，護套靠在食指中節側面，其餘三指自然彎曲；手臂從右前方伸入，袖子為深藍工作服加羅紋袖口。調整姿勢改 `FING`（各指彎曲角度）和 `PSI, PHI, RHO`（手的偏航、俯仰、翻轉角）。

---

# ARK-1252 旋轉展示動畫

`showcase.py`：ARK-1252 像 CPU 一樣坐在電路板中央，四個角落各有一個會動的應用場景，光點沿走線從主機流向場景。畫面旋轉 360°，12 秒無縫循環，轉到每個場景時會放慢並顯示字幕。主機轉到哪一面，就框出那一面的接口並數出數量（8× USB、3× LAN、1× DIO、3× displays、4× COM、12–28 V、DIN rail、Fanless），右上角固定顯示 Up to 41 TOPS。影片文字全部是英文。

| 檔案 | 內容 |
| --- | --- |
| `output/ark1252_showcase.mp4` | 正式版，1080×1080、24 fps，含標題、字幕和接口標註 |
| `output/ark1252_showcase_clean.mp4` | 沒有任何文字，方便自行上字 |
| `output/ark1252_showcase_cover.png` | 封面圖 |

## 執行

```bash
pip install bpy pillow numpy
python showcase.py --out frames --plate --samples 64            # 背景，只需一次
python showcase.py --out frames --frames 0-287 --samples 16     # 4 核 CPU 每格約 17 秒；中斷後重跑會接續
python showcase.py --out frames --track                         # 接口在畫面上的位置，幾秒鐘
python showcase_overlay.py --frames frames --out ark1252_showcase.mp4
```

其他參數：`--still 0,72,144,216`（只渲染指定畫格）、`--cam 方位角,仰角,距離,x,y,z,焦距`（固定鏡頭近看，單位為度和 mm）、`--res`、`--seconds`、`--blend file.blend`；`showcase_overlay.py --clean` 不加文字。文字使用 Inter 字型，沒有安裝時會改用 Pillow 內建字型。

## 說明

- 機身依 2026-06-12 版規格書的工程圖重建：60×141×173 mm、鰭片只在右側、頂部為 DC-in／COM×4／開關、背面為 DIN 軌夾。`scene.py`（插線動畫）仍是先前從照片估算的舊模型，兩者不同。
- 為了畫面效果，機身相對場景放大（`ARK_S`），場景和電路板不是實際比例；電路板是示意，不是 ARK-1252 的主機板。
- 場景：AI 視覺檢測、機器人工作站、智慧交通、AMR 物流。這是依接口和同系列機種挑的，規格書沒有列出 ARK-1252 的指定應用。
- 文字在 `showcase_overlay.py` 的 `TITLE`、`SUB`、`HERO`、`CAPS`（場景字幕）和 `CALLOUTS`（接口標註的時間、位置、數量、說明），改文字不必重新渲染；接口位置來自 `showcase.py` 的 `PORTS`。電路板上的場景名稱在 `showcase.py` 的 `LABELS`。規格數字來自規格書，該版標示為 Preliminary。
- 旋轉節奏：`DWELL`（0 為等速，越大在場景前停得越久）；起始角度：`AZ0`。
