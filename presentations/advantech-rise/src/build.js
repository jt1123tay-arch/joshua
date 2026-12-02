// #AdvantechRISE proposal — rebuilt in an Advantech corporate style.
// Usage: node build.js <out.pptx> <imgDir> <applyThemePath>
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const [, , OUT, IMG, APPLY] = process.argv;
const { applyTheme } = require(APPLY);
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

// ---------- Theme: Advantech Blue dominant, orange as the single sharp accent ----------
const THEME = {
  name: "Advantech RISE",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "1F2933", // body text
    lt1: "FFFFFF",
    dk2: "004280", // Advantech Blue
    lt2: "F2F5F9", // card tint
    accent1: "004280", // Advantech Blue
    accent2: "F39800", // Advantech orange (accent only)
    accent3: "002B55", // deep navy (dark slides)
    accent4: "C9D9EC", // ice blue (secondary text on dark)
    accent5: "667382", // muted gray text
    accent6: "E5ECF3", // light blue tint
    hlink: "0563C1",
    folHlink: "954F72",
  },
};
const EA_FONT = "Microsoft JhengHei"; // 微軟正黑體 for Traditional Chinese
const HEX = { line: "D5DCE4", navy: "002B55", gray: "667382", ice: "C9D9EC" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "#AdvantechRISE 部門專屬 Hashtag 提案";
pres.author = "Joshua Tay";
pres.company = "Advantech";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const M = 0.6; // side margin
const CW = 13.333 - 2 * M; // 12.133 content width
const FOOT_Y = 6.9;

// ---------- Layouts ----------
const wordmark = (color, x, y, size) => ({
  text: {
    text: "ADVANTECH",
    options: { x, y, w: 2.2, h: 0.32, fontSize: size, bold: true, color, charSpacing: 1.5, margin: 0, valign: "middle", objectName: "Logo (replace with official logo)" },
  },
});
const sunDot = (y) => ({ rect: { x: M, y: y + 0.095, w: 0.15, h: 0.15, fill: { color: C.accent2 }, line: { type: "none" } } });

pres.defineSlideMaster({
  title: "COVER",
  background: { path: path.join(IMG, "cover_bg.png") },
  objects: [
    wordmark(C.background1, M, 0.55, 18),
    { placeholder: { options: { name: "eyebrow", type: "body", x: M, y: 1.75, w: 10, h: 0.4, fontSize: 16, bold: true, color: C.accent2, margin: 0, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.2, w: CW, h: 1.2, fontSize: 66, bold: true, color: C.background1, margin: 0, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: M, y: 3.45, w: CW, h: 0.55, fontSize: 24, color: C.accent4, margin: 0, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "presenter", type: "body", x: M, y: 4.3, w: 9, h: 0.4, fontSize: 14, color: C.background1, margin: 0, valign: "middle", align: "left" }, text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  margin: [0.5, M, 0.6, M],
  objects: [
    sunDot(0.42),
    { placeholder: { options: { name: "eyebrow", type: "body", x: M + 0.28, y: 0.42, w: 9, h: 0.34, fontSize: 14, bold: true, color: C.accent1, margin: 0, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.86, w: CW, h: 1.1, fontSize: 28, bold: true, color: C.text1, margin: 0, valign: "top", align: "left", lineSpacingMultiple: 1.05 }, text: "" } },
    wordmark(C.accent1, M, FOOT_Y, 12),
    { text: { text: "#AdvantechRISE｜部門專屬 Hashtag 提案", options: { x: M + 1.75, y: FOOT_Y, w: 6, h: 0.32, fontSize: 10, color: C.accent5, margin: 0, valign: "middle" } } },
  ],
  slideNumber: { x: 12.133, y: FOOT_Y, w: 0.6, h: 0.32, fontSize: 10, color: HEX.gray, align: "right", margin: 0 },
});

pres.defineSlideMaster({
  title: "DARK",
  background: { color: HEX.navy },
  objects: [
    sunDot(0.42),
    { placeholder: { options: { name: "eyebrow", type: "body", x: M + 0.28, y: 0.42, w: 9, h: 0.34, fontSize: 14, bold: true, color: C.accent2, margin: 0, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.86, w: CW, h: 1.1, fontSize: 36, bold: true, color: C.background1, margin: 0, valign: "top", align: "left" }, text: "" } },
    wordmark(C.background1, M, FOOT_Y, 12),
    { text: { text: "#AdvantechRISE｜部門專屬 Hashtag 提案", options: { x: M + 1.75, y: FOOT_Y, w: 6, h: 0.32, fontSize: 10, color: C.accent4, margin: 0, valign: "middle" } } },
  ],
  slideNumber: { x: 12.133, y: FOOT_Y, w: 0.6, h: 0.32, fontSize: 10, color: HEX.ice, align: "right", margin: 0 },
});

// helper: two-tone headline (line 1 dark, line 2 Advantech Blue)
const headline = (l1, l2, l2color = C.accent1) =>
  l2 ? [{ text: l1, options: { breakLine: true } }, { text: l2, options: { color: l2color } }] : [{ text: l1 }];

// =====================================================================
// 1. Cover
// =====================================================================
pres.addSection({ title: "開場" });
{
  const s = pres.addSlide({ masterName: "COVER", sectionTitle: "開場" });
  s.addText("部門專屬 Hashtag 提案｜2026 年 12 月", { placeholder: "eyebrow" });
  s.addText([{ text: "#Advantech" }, { text: "RISE", options: { color: C.accent2 } }], { placeholder: "title" });
  s.addText("Reliable Intelligent Systems for the Edge", { placeholder: "subtitle" });
  s.addText("Joshua Tay · Embedded｜Marcom｜ISG2", { placeholder: "presenter" });
  s.addNotes("（約 5 秒）開場不用多說，直接進下一頁。 全場節奏：正文 4 頁加 1 頁請求，約 2 分半：名稱的意義 → 產品依據 → 為什麼值得做 → 四個選項比較 → 請您選定。使用規則與查證細節放在附錄 A，被追問時再翻。");
}

// =====================================================================
// 2. 名稱的意義
// =====================================================================
pres.addSection({ title: "提案內容" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "提案內容" });
  s.addText("名稱的意義", { placeholder: "eyebrow" });
  s.addText(headline("四個字母講清楚我們做什麼，", "合起來是開啟新篇章的日出"), { placeholder: "title" });

  const items = [
    ["R", "Reliable", "工業級的可靠度"],
    ["I", "Intelligent", "支援 Edge AI 的智慧運算"],
    ["S", "Systems", "完整的運算整機"],
    ["E", "Edge", "在現場設備端運算"],
  ];
  const gap = 0.25, w = (CW - 3 * gap) / 4, y = 2.15, h = 1.95;
  items.forEach(([L, word, desc], i) => {
    const x = M + i * (w + gap);
    s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: C.background2 }, line: { type: "none" }, objectName: `Card ${L}` });
    s.addText(L, { x: x + 0.25, y: y + 0.25, w: 0.72, h: 0.72, fill: { color: C.accent1 }, color: C.background1, fontSize: 32, bold: true, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `Letter ${L}` });
    s.addText(word, { x: x + 0.25, y: y + 1.07, w: w - 0.5, h: 0.38, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
    s.addText(desc, { x: x + 0.25, y: y + 1.45, w: w - 0.5, h: 0.36, fontSize: 14, color: C.accent5, margin: 0, valign: "middle", isTextBox: true });
  });

  const by = 4.4, bh = 2.2;
  s.addImage({ path: path.join(IMG, "band.jpg"), x: M, y: by, w: CW, h: bh, altText: "破曉時分，太陽從層層雲霧山巒後升起", objectName: "Sunrise band" });
  s.addText("Rise to the new horizon of Edge AI.", { x: M + 0.4, y: by + 0.4, w: 7.5, h: 0.55, fontSize: 24, bold: true, italic: true, color: C.background1, margin: 0, valign: "middle", isTextBox: true });
  s.addText(
    [
      { text: "RISE 是破曉的第一道光：象徵團隊蒸蒸日上，", options: { breakLine: true } },
      { text: "為 Edge AI 開啟新篇章，主題換了依然成立。" },
    ],
    { x: M + 0.4, y: by + 1.05, w: 6.8, h: 0.8, fontSize: 15, color: C.background1, margin: 0, valign: "top", lineSpacingMultiple: 1.2, isTextBox: true }
  );
  s.addNotes("（約 30 秒）#AdvantechRISE 是 Reliable Intelligent Systems for the Edge 的縮寫，「為邊緣打造的可靠智慧系統」。 R 可靠：工業級；I 智慧：支援 Edge AI；S 系統：我們賣的是運算整機，客戶裝進自己的設備，不是客戶的終端系統；E 邊緣：在現場設備端運算。 合起來，RISE 就是「升起」：像破曉時分的第一道光，象徵我們團隊蒸蒸日上，也是為 Edge AI 開啟新篇章的日出。這正好對上 2027 主題 The New Horizon of Edge AI，標語是 Rise to the new horizon of Edge AI。 重點：它不綁部門名稱（ISG 會改名）、不綁年份、也不綁單一產品，可以永久使用。");
}

// =====================================================================
// 3. 產品依據 (evidence matrix)
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "提案內容" });
  s.addText("產品依據", { placeholder: "eyebrow" });
  s.addText([{ text: "每個字母，" }, { text: "都能在五條產品線的英文資料中找到依據", options: { color: C.accent1 } }], { placeholder: "title" });

  const lines = ["ARK", "MIC", "UNO", "EPC", "AIR"];
  const rows = [
    ["R", "Reliable", [["6+ Certifications in 30+ Countries", "ARK 產品頁"], ["Real-Time Safe Intelligence", "MIC-735 新聞稿"], ["rugged components", "UNO 產品頁"], ["Reliability, longevity", "EPC 型錄"], ["Medical-Grade", "AIR-427A 新聞稿"]]],
    ["I", "Intelligent", [["Intelligent Edge Computers", "ARK 產品頁"], ["Agentic AI", "MIC-AI 系列新聞稿"], ["intelligent features", "UNO 產品頁"], ["for Edge AI applications", "EPC-B 系列頁"], ["Edge AI HPC", "AIR-420 新聞稿"]]],
    ["S", "Systems", [["fanless embedded systems", "ARK 產品頁"], ["AI Computing Systems", "MIC-700AI 產品指南"], ["UNO systems", "UNO 產品頁"], ["enclosures systems", "EPC 產品頁"], ["Edge AI HPC system", "AIR-420 新聞稿"]]],
    ["E", "Edge", [["edge computers", "ARK 產品頁"], ["edge artificial intelligence (AI) platform", "MIC-710AIX 新聞"], ["Edge Automation Computer", "UNO-2484V3 新聞稿"], ["edge computers", "EPC-B5000 新聞稿"], ["edge AI deployment", "AIR-420 新聞稿"]]],
  ];
  const y0 = 2.05, labW = 1.45, g = 0.06, headH = 0.38;
  const colW = (CW - labW - 5 * g) / 5;
  const rowsTop = y0 + headH + g, rowsEnd = 6.3;
  const rowH = (rowsEnd - rowsTop - 3 * g) / 4;
  lines.forEach((ln, c) => {
    s.addText(ln, { x: M + labW + g + c * (colW + g), y: y0, w: colW, h: headH, fill: { color: C.accent6 }, color: C.accent1, fontSize: 14, bold: true, margin: [9, 9, 0, 0], valign: "middle", isTextBox: true, objectName: `Header ${ln}` });
  });
  rows.forEach(([L, word, cells], r) => {
    const y = rowsTop + r * (rowH + g);
    s.addText(
      [{ text: L, options: { fontSize: 26, bold: true, breakLine: true } }, { text: word, options: { fontSize: 12 } }],
      { x: M, y, w: labW, h: rowH, fill: { color: C.accent1 }, color: C.background1, margin: [10, 10, 0, 0], valign: "middle", isTextBox: true, objectName: `Row ${L}` }
    );
    cells.forEach(([q, src], c) => {
      s.addText(
        [
          { text: `“${q}”`, options: { fontSize: 12, bold: true, color: C.accent1, breakLine: true } },
          { text: src, options: { fontSize: 10, color: C.accent5 } },
        ],
        { x: M + labW + g + c * (colW + g), y, w: colW, h: rowH, fill: { color: "FFFFFF" }, line: { color: HEX.line, width: 0.75 }, margin: [8, 6, 3, 3], valign: "middle", paraSpaceAfter: 2, isTextBox: true, objectName: `Cell ${L}-${lines[c]}` }
      );
    });
  });
  s.addText("引號內為產品資料原文，來源見本頁講者備註｜第六條產品線確認後補上", { x: M, y: 6.4, w: 9, h: 0.3, fontSize: 10, color: C.accent5, margin: 0, valign: "middle", isTextBox: true });
  s.addNotes("（約 40 秒）這一頁證明 RISE 不是硬湊的：每一格的英文，都是從該產品線自己的產品頁、型錄或新聞稿裡找到的原文。 R：ARK 有 30 多國安規認證、MIC-735 主打即時安全、UNO 用堅固元件、EPC 強調可靠度與長期供貨、AIR-427A 是醫療級。 I：ARK 官網名稱就是 Intelligent Edge Computers，MIC、EPC、AIR 都是 Edge AI 產品，UNO 也寫明有智慧功能。 S：每條產品線都被描述為系統或整機。E：每條產品線都定位在邊緣運算。 來源： ARK 產品頁 https://www.advantech.com/embedded-boards-design-in-services/ark MIC-735、MIC-AI 系列、UNO-2484V3 新聞稿 https://www.advantech.com/es-co/about/corporate-news MIC-700AI 產品指南 https://www.eenewseurope.com/download_whitepaper/18229 MIC-710AIX 新聞 https://www.automationworld.com/home/company/13308977/advantech-corporation UNO 產品頁 https://www2.advantech.com/ia/iiot/uno-embedded-box-pc/product.html EPC 型錄 https://advcloudfiles.advantech.com/ecatalog/2023/02081650.pdf EPC 產品頁與 EPC-B 系列 https://alitek.advantech.com/products/Embedded-PCs/sub/f7e91925-0eb5-49f9-b869-af4859231d04 EPC-B5000 新聞稿 https://www.advantech.com/en-eu/resources/news/advantech-releases-epc-b5000-for-use-in-ai-and-edge-computing AIR-427A 新聞稿 https://www.advantech.com/en-sg/resources/news/advantech-introduces-next-gen-edge-ai-system-powered-by-nvidia-igx-thor-for-real-time-safe-intelligence AIR-420 新聞稿 https://www.advantech.com/en-us/resources/news/a-new-low-power-benchmark-in-high-performance-edge-computing-with-amd-epyc%E2%84%A2-embedded-4005-series-processors");
}

// =====================================================================
// 4. 為什麼值得做
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "提案內容" });
  s.addText("為什麼值得做", { placeholder: "eyebrow" });
  s.addText(headline("零預算、名稱完全專屬，", "一個 tag 就能串起全球 RBU 的發文"), { placeholder: "title" });

  const stats = [
    ["0", "篇貼文在用", "2026/12/1 在 LinkedIn 搜尋 #AdvantechRISE 結果為零，研華也沒有同名產品，名稱完全屬於我們"],
    ["0", "元新增預算", "不需要新工具，部門與 RBU 發文時加上 tag 就能開始"],
    ["1", "個 tag 串起所有貼文", "目前沒有 UTM、GA4 或 CRM；有了 tag，月報直接搜尋就能統計 RBU 的發文與附評論轉發"],
  ];
  const gap = 0.25, w = (CW - 2 * gap) / 3, y = 2.15, h = 2.6;
  stats.forEach(([n, label, desc], i) => {
    const x = M + i * (w + gap);
    s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: C.background2 }, line: { type: "none" }, objectName: `Stat card ${i + 1}` });
    s.addText(n, { x: x + 0.3, y: y + 0.15, w: w - 0.6, h: 1.0, fontSize: 60, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: `Stat ${i + 1}` });
    s.addText(label, { x: x + 0.3, y: y + 1.17, w: w - 0.6, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
    s.addText(desc, { x: x + 0.3, y: y + 1.62, w: w - 0.6, h: 0.88, fontSize: 13, color: C.accent5, margin: 0, valign: "top", lineSpacingMultiple: 1.1, isTextBox: true });
  });

  const by = 5.0, bh = 1.45, bw = 5.75;
  s.addText(
    [
      { text: "現在", options: { fontSize: 13, bold: true, color: C.accent5, breakLine: true } },
      { text: "沒有統一標記，部門與 RBU 的貼文分散在各地區頁面", options: { fontSize: 15, color: C.text1 } },
    ],
    { x: M, y: by, w: bw, h: bh, fill: { color: C.background2 }, margin: [14, 14, 10, 10], valign: "middle", paraSpaceAfter: 6, isTextBox: true, objectName: "Before" }
  );
  s.addShape(pres.ShapeType.rightArrow, { x: M + CW / 2 - 0.225, y: by + bh / 2 - 0.22, w: 0.45, h: 0.44, fill: { color: C.accent2 }, line: { type: "none" }, objectName: "Arrow" });
  s.addText(
    [
      { text: "用 #AdvantechRISE 之後", options: { fontSize: 13, bold: true, color: C.accent4, breakLine: true } },
      { text: "點進 tag 就看到部門完整內容，月報直接搜尋統計", options: { fontSize: 15, color: C.background1 } },
    ],
    { x: M + CW - bw, y: by, w: bw, h: bh, fill: { color: C.accent1 }, margin: [14, 14, 10, 10], valign: "middle", paraSpaceAfter: 6, isTextBox: true, objectName: "After" }
  );
  s.addNotes("（約 30 秒）為什麼值得做，三個數字。 第一，0：12 月 1 日在 LinkedIn 搜尋 #AdvantechRISE 是零篇貼文，同時搜尋 #Advantech 有正常結果，確認不是搜尋出問題；公開網路上也沒有研華同名產品，所以這個名字可以完全屬於我們。 第二，0 元：不需要任何新工具或預算。 第三，1 個 tag：我們目前沒有 UTM、GA4 或 CRM，看不到社群帶來的成效；統一用一個 tag，RBU 和夥伴的貼文就能集中，月報「本月亮點」裡的 RBU 轉發可以直接用 tag 搜尋整理。限制是：單純轉發不會帶 tag，要附評論轉發或自己發文才算得到。");
}

// =====================================================================
// 5. 四個選項
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "提案內容" });
  s.addText("四個選項", { placeholder: "eyebrow" });
  s.addText(headline("三個原候選各有缺點，", "RISE 是唯一扣上 2027 主題的選項"), { placeholder: "title" });

  const base = { fontSize: 14, color: C.text1, valign: "middle", margin: [0.08, 0.12, 0.08, 0.12], border: { type: "solid", pt: 0.75, color: HEX.line } };
  const hd = (t) => ({ text: t, options: { ...base, bold: true, color: C.background1, fill: { color: C.accent1 } } });
  const cell = (runs, extra = {}) => ({ text: runs, options: { ...base, ...extra } });
  const verdict = (label, rest, strong) => [
    { text: label, options: { bold: true, color: strong ? C.accent1 : C.text1 } },
    ...(rest ? [{ text: rest }] : []),
  ];
  const no = () => [{ text: "否", options: { color: C.accent5 } }];
  const hi = { fill: { color: C.accent6 } };

  const rows = [
    [hd("選項"), hd("實際生效的 tag"), hd("說明部門做什麼"), hd("呼應主題"), hd("主要風險")],
    [
      cell([{ text: "#AdvantechRISE", options: { bold: true, color: C.accent1, breakLine: true } }, { text: "建議", options: { bold: true, color: C.accent2, fontSize: 12 } }], hi),
      cell("#AdvantechRISE，完整生效", hi),
      cell(verdict("是：", "可靠智慧的邊緣系統", true), hi),
      cell(verdict("是：", "RISE＝升起", true), hi),
      cell([{ text: "需確認第六條產品線", options: { breakLine: true } }, { text: "與內部撞名" }], hi),
    ],
    [cell([{ text: "#AIAdvantechplus", options: { bold: true } }]), cell("#AIAdvantechplus，完整生效"), cell(verdict("部分：", "只有 AI")), cell(no()), cell("三個字黏在一起，不好讀")],
    [cell([{ text: "#EdgeAdvantech+", options: { bold: true } }]), cell([{ text: "#EdgeAdvantech，", options: { breakLine: true } }, { text: "「+」被截斷" }]), cell(verdict("部分：", "只有 Edge")), cell(no()), cell("「+」不會進入連結，詞序不自然")],
    [cell([{ text: "#AdvantechEdgeAI+", options: { bold: true } }]), cell([{ text: "#AdvantechEdgeAI，", options: { breakLine: true } }, { text: "「+」被截斷" }]), cell(verdict("部分：", "Edge AI")), cell(no()), cell("研華多個單位都在做 Edge AI，可能和其他事業群重疊")],
  ];
  s.addTable(rows, { x: M, y: 2.15, w: CW, colW: [2.3, 2.95, 2.5, 1.85, 2.533], rowH: [0.5, 0.82, 0.62, 0.82, 0.9], objectName: "Options table" });
  s.addText("LinkedIn 的 hashtag 只認字母、數字與底線，「+」之後的字元不會連進 tag", { x: M, y: 6.0, w: 10, h: 0.32, fontSize: 12, color: C.accent5, margin: 0, valign: "middle", isTextBox: true });
  s.addNotes("（約 30 秒）四個選項並排給您選。 #AdvantechRISE 是我們的建議：完整生效、說明部門在做什麼，也直接呼應 2027 主題 New Horizon。 三個原候選：#AIAdvantechplus 能完整生效，但 AI、Advantech、plus 三個字黏在一起不好讀；#EdgeAdvantech+ 和 #AdvantechEdgeAI+ 的「+」不會進入 hashtag 連結，實際只會連到 #EdgeAdvantech 和 #AdvantechEdgeAI，後者還可能和研華其他做 Edge AI 的事業群重疊。");
}

// =====================================================================
// 6. 決策請求 (dark)
// =====================================================================
pres.addSection({ title: "決策請求" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "決策請求" });
  s.addText("需要您選定一件事", { placeholder: "eyebrow" });
  s.addText("從四個選項中，選定部門永久 hashtag", { placeholder: "title" });

  // recommendation card
  const cx = M, cy = 2.2, cw = 6.2, ch = 4.1;
  s.addShape(pres.ShapeType.rect, { x: cx, y: cy, w: cw, h: ch, fill: { color: C.background1 }, line: { type: "none" }, objectName: "Recommendation card" });
  s.addText("我們的建議", { x: cx + 0.4, y: cy + 0.35, w: cw - 0.8, h: 0.35, fontSize: 14, bold: true, color: C.accent2, margin: 0, valign: "middle", isTextBox: true });
  s.addText("#AdvantechRISE", { x: cx + 0.4, y: cy + 0.75, w: cw - 0.8, h: 0.8, fontSize: 40, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true });
  s.addText("Reliable Intelligent Systems for the Edge", { x: cx + 0.4, y: cy + 1.55, w: cw - 0.8, h: 0.4, fontSize: 16, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
  s.addText(
    [
      { text: "其他選項", options: { fontSize: 13, bold: true, color: C.accent5, breakLine: true } },
      { text: "#AIAdvantechplus", options: { fontSize: 15, color: C.text1, breakLine: true } },
      { text: "#EdgeAdvantech+", options: { fontSize: 15, color: C.text1, breakLine: true } },
      { text: "#AdvantechEdgeAI+", options: { fontSize: 15, color: C.text1 } },
    ],
    { x: cx + 0.4, y: cy + 2.3, w: cw - 0.8, h: 1.45, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true }
  );

  // next steps
  const rx = 7.4, rw = 13.333 - M - rx;
  s.addText("選定後即可上線", { x: rx, y: cy, w: rw, h: 0.45, fontSize: 18, bold: true, color: C.background1, margin: 0, valign: "middle", isTextBox: true });
  const steps = [
    ["先確認兩件事（若選 RISE）", "第六條產品線是否符合四個字母；PM 確認內部無撞名"],
    ["發布第一篇說明貼文", "寫出全名 Reliable Intelligent Systems for the Edge"],
    ["通知 RBU 依附錄 A 規則使用", "自己發文或附評論轉發時加上 tag"],
  ];
  steps.forEach(([t, sub], i) => {
    const y = cy + 0.75 + i * 1.12;
    s.addText(String(i + 1), { shape: pres.ShapeType.ellipse, x: rx, y, w: 0.52, h: 0.52, fill: { color: C.accent2 }, color: C.background1, fontSize: 18, bold: true, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `Step ${i + 1}` });
    s.addText(
      [
        { text: t, options: { fontSize: 17, bold: true, color: C.background1, breakLine: true } },
        { text: sub, options: { fontSize: 13, color: C.accent4 } },
      ],
      { x: rx + 0.75, y: y - 0.05, w: rw - 0.75, h: 0.95, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true }
    );
  });
  s.addNotes("（約 20 秒）這是整份提案的 pitch，講完直接停下來等主管回應。 直接問：「想請您從這四個選項中選定部門的 hashtag，我們建議 #AdvantechRISE。」 被問到怎麼執行、真的沒人用嗎：翻附錄 A（四條使用規則與查證）。");
}

// =====================================================================
// 7. 附錄 A
// =====================================================================
pres.addSection({ title: "附錄" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "附錄" });
  s.addText("附錄 A｜備用頁", { placeholder: "eyebrow" });
  s.addText("使用規則與查證", { placeholder: "title" });
  const base = { fontSize: 14, color: C.text1, valign: "middle", margin: [0.08, 0.14, 0.08, 0.14], border: { type: "solid", pt: 0.75, color: HEX.line } };
  const hd = (t) => ({ text: t, options: { ...base, bold: true, color: C.background1, fill: { color: C.accent1 } } });
  const k = (t) => ({ text: t, options: { ...base, bold: true, color: C.accent1, fill: { color: C.background2 } } });
  const v = (t) => ({ text: t, options: { ...base } });
  const rows = [
    [hd("項目"), hd("內容")],
    [k("規則 1｜寫法固定"), v("一律寫成 #AdvantechRISE，RISE 全部大寫，表示是縮寫")],
    [k("規則 2｜首次說明"), v("頭幾篇貼文寫出全名 Reliable Intelligent Systems for the Edge，之後只放 tag")],
    [k("規則 3｜每篇必加"), v("部門每篇貼文都加上，再搭配 1～2 個通用 tag，例如 #EdgeAI")],
    [k("規則 4｜RBU 一起用"), v("RBU 自己發文或附評論轉發時加上；單純轉發不會帶 tag，搜尋不到")],
    [k("查證"), v("2026/12/1 在 LinkedIn 搜尋 #AdvantechRISE 為 0 篇（同時搜尋 #Advantech 有正常結果）；公開網路未見研華有名為 RISE 的產品")],
    [k("上線前待確認"), v("第六條產品線是否也符合四個字母；PM 確認內部無撞名、不與 RISC 產品混淆；團隊是否接受 Systems 一詞（否則 S 改回 Scalable）")],
  ];
  s.addTable(rows, { x: M, y: 2.05, w: CW, colW: [2.6, CW - 2.6], rowH: [0.46, 0.52, 0.52, 0.52, 0.52, 0.8, 0.8], objectName: "Rules table" });
  s.addNotes("備用頁，主管追問「怎麼執行」「真的沒人用嗎」時翻到這裡。 規則 4 是月報追蹤的關鍵：只有自己發文或附評論轉發的貼文會帶 tag。 Systems 指的是我們的運算整機（客戶裝進設備的主機），不是客戶的終端系統。");
}

// ---------- write, apply theme colors, then set the East Asian theme font ----------
(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  const themeFiles = Object.keys(zip.files).filter((f) => /^ppt\/theme\/theme\d+\.xml$/.test(f));
  for (const f of themeFiles) {
    let xml = await zip.file(f).async("string");
    xml = xml
      .replace(/<a:ea typeface="[^"]*"\s*\/>/g, `<a:ea typeface="${EA_FONT}"/>`)
      .replace(/(<a:font script="Hant" typeface=")[^"]*(")/g, `$1微軟正黑體$2`);
    zip.file(f, xml);
  }
  const clean = new JSZip(); // copy files only, so no folder entries end up in the package
  for (const f of Object.keys(zip.files)) if (!zip.files[f].dir) clean.file(f, await zip.file(f).async("nodebuffer"));
  fs.writeFileSync(OUT, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", OUT, "themes:", themeFiles.join(","));
})();
