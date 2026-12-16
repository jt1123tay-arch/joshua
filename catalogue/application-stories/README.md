# 應用場景手冊（Application Stories）草稿 v0.2

A4 直式、6 頁，三個跨頁：1|2 封面與總覽、3|4 主題 01–04、5|6 主題 05–08。
八個應用主題各有標題、場景、「現場資料 → 邊緣運算 → 結果與動作」流程、重點與 QR 碼位置。頁面底部沒有 Notes 區。

## 設計依據
- 內容為通用的應用場景說明，沒有使用任何外部資料清單、統計數字或案例連結。
- 版面結構參考 Folio 的印刷規則：跨頁思考、固定的頁首與進度、一致的閱讀順序。
- 品牌藍取自 Logo：`#004280`。

## 檔案
- `index.html`：六頁內容。型號、QR 連結與聯絡資訊為 `[[TK]]`。
- `css/app.css`：版面樣式。
- `fonts/`：Archivo 與 Noto Sans TC（繁體中文子集）。
- `img/logo.png`、`img/logo-trim.png`：Logo（由 `.ai` 渲染，600 dpi）。

## 重新渲染
```bash
cd catalogue/application-stories
python3 ../../vendor-skills/folio/scripts/render.py index.html --out out --no-editable
```

## 待提供
- 每個主題的邊緣運算型號（目前為 `[[TK: 型號]]`）。
- 八個 QR 碼的連結，以及總覽頁的連結。
- 聯絡資訊與版次。
- 場景與重點的文字需要依產品資料與業務定位確認。
- Logo 使用需要品牌負責人確認。
