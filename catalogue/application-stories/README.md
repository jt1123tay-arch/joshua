# 應用場景手冊（Application Stories）草稿 v0.1

A4 直式、6 頁，三個跨頁：1|2 封面與總覽、3|4 主題 01–04、5|6 主題 05–08。
共 8 個應用主題，每個主題有標題、場景、「現場資料 → 邊緣運算（型號）→ 結果與動作」流程、證據等級、同主題案例，以及一個指向來源頁的 QR 碼。頁面底部沒有 Notes 區。

## 檔案
- `build.py`：從 Excel 生成 `data/summary.json`、QR 碼與 `index.html`。
- `data/summary.json`：統計與 8 個主題的欄位（只含主題需要的欄位，不含整張案例表）。
- `css/app.css`：版面樣式。品牌藍取自 Logo：`#004280`。
- `img/logo.png`、`img/logo-trim.png`：Logo（由 `.ai` 渲染，600 dpi）。
- `img/qr/`：各主題與總覽的 QR 碼。
- `out/index.pdf`、`out/contact.png`：目前版本的 PDF 與拼版預覽。

## 重新生成
```bash
cd catalogue/application-stories
python3 build.py --xlsx /path/to/ISG2_案例資料庫_合併版.xlsx
python3 ../../vendor-skills/folio/scripts/render.py index.html --out out --no-editable
```

## 統計與證據等級
- 87 則案例、18 個應用領域。每則案例可屬於多個領域，所以各領域加總大於 87。
- 八個主題依案例數取前八個領域：自動化 25、交通物流 18、零售餐飲 18、機器人 13、能源 8、安全 7、自助服務 6、醫療 5。
- 證據等級由「證據判定」欄位判斷：
  - 1 具名導入：16 則
  - 2 業者描述：28 則
  - 3 應用設計：43 則
- 大多數案例沒有證實部署狀態，文案只描述案例原文或應用方案，不寫成已部署。

## 待確認
- 主題場景與「結果與動作」節點是通用說明，正式版應依每則案例的原文改寫。
- 「同主題案例」只列兩則，完整名單在案例總覽頁。
- 聯絡資訊與版次尚未提供。
- QR 碼指向 Excel「原始連結」欄位的來源頁面，送印前要逐一測試能否開啟。
- Logo 使用需要品牌負責人確認。
