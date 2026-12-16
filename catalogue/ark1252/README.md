# ARK-1252 產品型錄（草稿 v0.1）

A4、六頁，依閱讀順序排列：封面 → 三個重點 → 正面接口 → 三步安裝 → 規格 → 封底（索取規格書／報價）。
版面用 Folio（`vendor-skills/folio`）的頁面結構，以 Playwright 渲染成 PDF。

## 檔案
- `index.html`：型錄內容（含 `[[TK]]` 待填欄位）
- `css/tokens.css`：顏色與字級（品牌色尚未提供，目前為中性色，綠與橘取自動畫的指示燈）
- `fonts/`：Archivo 與 Noto Sans TC（繁體中文子集），由 `fonts.py` 取得
- `img/front.png`：參考照片（來源見下方授權事項）
- `img/install.png`：安裝動畫截圖（960×540，列印解析度不足，正式版需以 1920×1080 重新渲染）
- `out/index.pdf`、`out/contact.png`：目前版本的 PDF 與拼版預覽

## 重新渲染
```bash
cd catalogue/ark1252
python3 ../../vendor-skills/folio/scripts/render.py index.html --out out --no-editable
```

## 尚未確認（[[TK]]）
- 公司名稱、標誌、聯絡方式、QR 碼、版次與年份
- 所有規格：處理器、記憶體、儲存、作業系統、網路速率、USB 版本、顯示解析度、DIO 通道、工作溫度、尺寸、重量、電源、安裝方式、認證
- 正面接口的 DIO 腳位與電壓、音訊孔功能、LAN2／LAN3 燈號
- 印刷規格：CMYK 色值或 Pantone、出血、PDF/X 預設

尺寸不要寫入型錄：`animations/ark1252/scene.py` 裡的 72×130×200 mm 只是依照片比例估算的，不是規格書數據。

## 授權與商標（送印前必須處理）
- 參考照片印有 **ADVANTECH** 品牌與 ARK-1252 型號。如果您不是 Advantech 或其授權經銷商，型錄裡不應使用其品牌字樣，照片也需要取得使用權。目前草稿保留了照片以便排版，正式版前須確認。
- 版面與文案中沒有使用 Advantech 標誌，但照片本身仍帶有品牌字樣。

## 準確性
- 正面接口的 1–8 順序依照參考照片整理，列出的是照片可見的接口。速率、數量與功能以規格書為準。
- 「無風扇、兩側散熱鰭片、LAN1 綠燈 Link／橘燈 Activity」來自專案內的 README 與動畫腳本。
