# ARK-1252 產品介紹影片（3D）

59.5 秒主片，五個特點各成一章，每章可單獨剪成一支短片。3D 畫面、文字層、配樂分開產生，中英文版共用同一批 3D 畫面。

| 章節 | 時間 | 內容 |
| --- | --- | --- |
| 開場 | 0–8 秒 | 機身特寫、產品名 |
| 01 Edge AI | 8–20 秒 | Intel Core Series 3、41 TOPS、DDR5-6400 |
| 02 Connectivity | 20–32 秒 | DIO、LAN、USB、COM、DC 輸入、三螢幕 |
| 03 Built for the cabinet | 32–44 秒 | DIN 導軌、尺寸、無風扇與操作溫度 |
| 04 Expansion | 44–50 秒 | 三組 M.2、選配 iDoor／CAN／PoE |
| 05 Remote management | 50–56 秒 | DeviceOn、EdgeBMC 帶外管理 |
| 片尾 | 56–59.5 秒 | Logo、產品名、網址 |

## 成品

`output/` 共 12 支，1920x1080、24 fps、H.264／AAC，沒有旁白。3D 以 1280x720 算圖後放大，文字為原生 1080p。

| 檔名 | 長度 |
| --- | --- |
| `ARK-1252_film_{en,zh}.mp4` | 59.5 秒 |
| `ARK-1252_series1_edge-ai_{en,zh}.mp4` | 15.5 秒 |
| `ARK-1252_series2_connectivity_{en,zh}.mp4` | 15.5 秒 |
| `ARK-1252_series3_cabinet_{en,zh}.mp4` | 15.5 秒 |
| `ARK-1252_series4_expansion_{en,zh}.mp4` | 9.5 秒 |
| `ARK-1252_series5_remote-management_{en,zh}.mp4` | 9.5 秒 |

## 重新產生

```bash
pip install bpy numpy scipy pillow                       # Blender 5.x 模組，需要 Python 3.13
npm i playwright @expo-google-fonts/michroma @expo-google-fonts/barlow @expo-google-fonts/noto-sans-tc
python film.py --shot all --out frames --samples 9       # 3D 畫面 1280x720；4 核 CPU 約 2.5 小時，中斷後重跑會接續
FONT_DIR=node_modules/@expo-google-fonts node overlay.js en frames text/en
FONT_DIR=node_modules/@expo-google-fonts node overlay.js zh frames text/zh
python assemble.py --frames frames --text text/en --lang en --out output
python assemble.py --frames frames --text text/zh --lang zh --out output
```

有 GPU 時把 `studio.py` 的 `c.device` 改成 `"GPU"`，並用 `--res 1920x1080 --samples 64` 重跑，畫質會更細。

## 檔案

- `product.py`：機身模型，單位 mm。`ANCHORS` 是各接口的座標。
- `film.py`：14 個鏡頭的運鏡與動作。`--at 0.1,0.5` 可快速預覽單格，`--blend x.blend` 另存場景。
- `studio.py`：燈光、背景、算圖設定。
- `overlay_page.html`、`overlay.js`：所有文字、尺寸線、引線。改文案只要改 `overlay_page.html` 的 `SHOT`，不必重跑 3D。
- `music.py`：程式合成的配樂與音效，沒有使用外部音樂或音效素材。
- `assemble.py`：合成影片與五支單集。

## 模型與內容依據

- 沒有找到 ARK-1252 的 CAD／STEP 檔。模型依規格書尺寸（173 × 60 × 141 mm）和官方產品照重建，接口位置由照片量測。拿到 STEP 後可以取代 `product.py` 的 `build()`。
- 規格文字依初步規格書（2026-06-12）。
- 屬於示意、不代表實機的部分：機內主機板與 M.2 位置、DIN 導軌扣具、機身背面、螢幕畫面、第 13 鏡的網路中斷情境。除機身背面外都已在畫面上標示。
- −20 ~ 60 °C 有條件（寬溫週邊元件、0.7 m/s 風速），畫面附註不可拿掉。
- CAN、iDoor、PoE 是選配，不可寫成標配。
