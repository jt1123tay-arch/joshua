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

`showcase.py`：ARK-1252 像 CPU 一樣坐在電路板中央，四個角落各有一個會動的應用場景，光點沿走線從主機流向場景。畫面旋轉一圈，約 58 秒無縫循環，60 fps。沿路有 12 站，每一站都會停下來，畫面靜止時才講解：

| 站 | 停留 | 內容 |
| --- | --- | --- |
| 全景 | 2 秒 | 標題、Up to 41 TOPS，四個應用場景各有名稱標籤 |
| 正面 | 7.4 秒 | 第一頁：8× USB、3× LAN、3× displays；第二頁：1× DIO、2× audio、Power button |
| Robot cell | 1.5 秒 | 鏡頭推近場景，主機退到背景；場景正上方有標籤卡（2× CANbus，選配） |
| 頂部 | 2.4 秒 | 4× COM、12–28 V、Remote switch；從機身印字是正的那一側看 |
| 底部 | 1.5 秒 | 機器翻身，介紹 iDoor |
| Smart traffic | 1.5 秒 | 5G（選配）、工作溫度 |
| 背面 | 2 秒 | DIN rail、尺寸、重量、材質 |
| AMR logistics | 1.5 秒 | Wi-Fi（選配）、耐振動與衝擊 |
| AI inspection | 1.5 秒 | PoE（選配） |
| 內部 | 7.8 秒 | 機身拆開，主機板升出來：CPU 浮到前面介紹 Intel Core Series 3，接著是 DDR5 記憶體和 NVMe；翻面後是 5G／iDoor 和 Wi-Fi／AI 插槽（只有加 `--cad` 才有這一站） |
| 散熱 | 2.7 秒 | Fanless：主機板放回去，熱從 CPU 傳到鋁製機身，再合起來（需要 `--cad`） |
| 規格表 | 3.4 秒 | 機器合起來，上方列出軟體、安全與管理、耗電與環境、認證 |

標題和 41 TOPS 在主機擋到它的時候（應用場景近景）會自動淡出。影片文字全部是英文，右下角全程顯示研華標誌（`advantech_logo.png`，取自研華官網的向量檔）。

| 檔案 | 內容 |
| --- | --- |
| `ark1252_kaggle.ipynb` | 在 Kaggle GPU 上渲染的筆記本，程式和字型都包在裡面，上傳這一個檔案就能跑 |
| `output/ark1252_showcase.mp4` | 舊版（24 fps、正面不停留），含標題、字幕和接口標註 |
| `output/ark1252_showcase_clean.mp4` | 舊版，沒有任何文字 |
| `output/ark1252_showcase_cover.png` | 舊版封面圖 |

## 用 Kaggle GPU 渲染

1. 到 kaggle.com 按 Create → New Notebook，再選 File → Import Notebook，上傳 `ark1252_kaggle.ipynb`。
2. 右側 Settings：Accelerator 選 GPU T4 x2，Internet 打開（要先驗證手機號碼）。
3. 按 Save Version → Save & Run All，跑完後到該版本的 Output 下載影片。

停留時間倍數、fps、畫質和時間上限都在筆記本第 1 格。筆記本會先測速，估計會超過時間上限（預設 8 小時）時自動降低取樣數，然後在每張 GPU 上各跑一個程序；沒有可用的 GPU 時會直接停止。GPU 一直排不到時，可以把 `DEVICE` 改成 `"cpu"`、Accelerator 選 None，再用 `PART, PARTS` 分成幾份筆記本同時跑。它固定使用 Blender 5.1.2（NVIDIA 驅動 535 以上即可；5.3 需要 580 以上）。改過 `showcase.py`、`showcase_overlay.py`、字型或標誌後，執行 `python make_notebook.py` 重新產生筆記本。

分段渲染時，每一段會多輸出一個幾乎無損、沒有文字的母片（`_master.mkv`）和 `track.json`。把每一段的母片解成畫格，就能一次疊上文字並編碼，之後改文字或標誌也不必重新渲染：

```bash
ffmpeg -i ark1252_showcase_part2_master.mkv -start_number 1755 frames/f_%04d.png    # 這一段的第一格：總格數 x (PART - 1) / PARTS，取整數
python showcase_overlay.py --frames frames --out ark1252_showcase.mp4               # frames 裡也要放 track.json
```

## 在自己的電腦上執行

```bash
pip install bpy pillow numpy
python showcase.py --out frames --track                         # 接口位置和時間軸，約 1 分鐘，並印出總長和每一站的時間
python showcase.py --out frames --frames all --samples 64       # 有 GPU 會自動使用；中斷後重跑會接續
python showcase_overlay.py --frames frames --out ark1252_showcase.mp4
```

其他參數：`--pace`（所有停留時間的倍數）、`--fps`、`--step 4`（每 4 格算一張，做預覽用）、`--device auto|gpu|optix|cuda|cpu`、`--still 0,900`（只渲染指定畫格）、`--cam 方位角,仰角,距離,x,y,z,焦距`（固定鏡頭近看，單位為度和 mm）、`--res`、`--blend file.blend`；`showcase_overlay.py --clean` 不加文字和標誌，`--corner left` 把標誌放到左下角。文字使用 `fonts/` 裡的 Inter 字型，只保留英文字母、數字和常用符號。

## 說明

- 機身依規格書的工程圖重建：60×141×173 mm、鰭片只在右側、頂部為 DC-in／COM×4／開關、背面為 DIN 軌夾。`scene.py`（插線動畫）仍是先前從照片估算的舊模型，兩者不同。
- 為了畫面效果，機身相對場景放大（`ARK_S`），場景和電路板不是實際比例；電路板是示意，不是 ARK-1252 的主機板。
- 場景：AI 視覺檢測、機器人工作站、智慧交通、AMR 物流。這是依接口和同系列機種挑的，規格書沒有列出 ARK-1252 的指定應用。
- 文字在 `showcase_overlay.py` 的 `TITLE`、`SUB`、`HERO`、`APPS`（應用場景的標籤卡）、`CALLOUTS`（接口標註的站名、時間、位置、數量、說明）和 `TABLE`（規格表），改文字不必重新渲染；接口位置來自 `showcase.py` 的 `PORTS`。電路板上的場景名稱在 `showcase.py` 的 `LABELS`。規格數字來自 2026-12-31 版規格書，該版標示為 Preliminary。
- 真機的 3D 檔不放在這個公開專案裡。有轉好的零件網格（`.npz`）時加 `--cad 檔案`，機身會換成真機並播放拆解動畫；沒有時用程式畫的外觀模型，拆解那一站只顯示文字。零件拆開的方向在 `MOVE`，主機板、CPU 和插卡移出的位置在 `FORTH`、`POP`、`OUT`，所有開合的時間在 `openness()`。
- 主機板上的小晶片、電容、記憶體和插卡上的晶片是示意（`small_parts()`、`cards()`），3D 檔裡沒有，不是實際布局。
- 路線在 `showcase.py` 的 `TOUR`：每一站的停留秒數、角度、鏡頭仰角、距離和對準的點，總長由它算出來。站與站之間最快每秒轉 64 度；轉得多的那一段鏡頭會先拉遠（`BACK`）。改了站名要同步改 `CALLOUTS`、`APPS` 和 `TABLE`。
