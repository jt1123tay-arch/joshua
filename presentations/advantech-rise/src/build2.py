"""#AdvantechRISE proposal on the Advantech template used in Joshua's own decks.
Usage: python3 build2.py <template.pptx> <band.jpg> <out.pptx>
Keeps the template's cover (slide 1) and back cover (last slide); content slides use layout "CONTENT".
"""
import sys
import copy
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.oxml.ns import qn

TPL, BAND, OUT = sys.argv[1:4]
prs = Presentation(TPL)

THEME = {
    "dk1": MSO_THEME_COLOR.TEXT_1, "lt1": MSO_THEME_COLOR.BACKGROUND_1,
    "dk2": MSO_THEME_COLOR.TEXT_2, "lt2": MSO_THEME_COLOR.BACKGROUND_2,
    "accent1": MSO_THEME_COLOR.ACCENT_1, "accent2": MSO_THEME_COLOR.ACCENT_2,
    "accent3": MSO_THEME_COLOR.ACCENT_3, "accent6": MSO_THEME_COLOR.ACCENT_6,
}
LINE = "D5DCE4"
ICE = "C9D9EC"


def set_color(colorfmt, c):
    if c in THEME:
        colorfmt.theme_color = THEME[c]
    else:
        colorfmt.rgb = RGBColor.from_string(c)



NOTES_BODY = (
    '<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
    '<p:nvSpPr><p:cNvPr id="90" name="Notes Placeholder"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
    '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
    '<p:spPr><a:xfrm><a:off x="685800" y="4400550"/><a:ext cx="5486400" cy="3600450"/></a:xfrm></p:spPr>'
    '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="zh-TW"/></a:p></p:txBody></p:sp>'
)


def set_notes(slide, text):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:  # the template's notes master has no body placeholder
        ns.shapes._spTree.append(etree.fromstring(NOTES_BODY))
    ns.notes_text_frame.text = text

# ---------------------------------------------------------------- structure
sld_ids = prs.slides._sldIdLst
ids = list(sld_ids)
cover_id, back_id = ids[0], ids[-1]
for sid in ids[1:-1]:
    rid = sid.get(qn("r:id"))
    sld_ids.remove(sid)
    prs.part.drop_rel(rid)

content_layout = next(l for l in prs.slide_layouts if l.name == "CONTENT")
# footer text on the content layout
for shp in content_layout.shapes:
    if shp.has_text_frame and "訪談系列" in shp.text_frame.text:
        r = shp.text_frame.paragraphs[0].runs
        r[0].text = "#AdvantechRISE｜部門專屬 Hashtag 提案"
        for extra in r[1:]:
            extra._r.getparent().remove(extra._r)


def replace_keep_format(shape, lines):
    """Replace paragraph texts keeping the first run's formatting of each paragraph."""
    paras = shape.text_frame.paragraphs
    for i, p in enumerate(paras):
        if i >= len(lines):
            p._p.getparent().remove(p._p)
            continue
        runs = p.runs
        runs[0].text = lines[i]
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)


cover = prs.slides[0]
for shp in cover.shapes:
    if shp.name == "副標題 1":
        replace_keep_format(shp, ["#AdvantechRISE"])
    elif shp.name == "副標":
        replace_keep_format(shp, ["Reliable Intelligent Systems for the Edge"])
    elif shp.name == "日期":
        replace_keep_format(shp, ["部門專屬 Hashtag 提案｜2026 年 12 月"])
    elif shp.name == "作者":
        replace_keep_format(shp, ["Joshua Tay, Embedded Marcom｜ISG2", "Advantech"])
set_notes(cover, (
    "（約 5 秒）開場不用多說，直接進下一頁。 全場節奏：正文 5 頁加 1 頁請求，約 3 分鐘：現況問題 → 名稱的意義 → 產品依據 → "
    "四個選項比較 → 成本與追蹤 → 請您選定。使用規則與查證細節放在附錄 A，被追問時再翻。"
))


# ---------------------------------------------------------------- helpers
def shape(slide, x, y, w, h, fill=None, line=None, kind=MSO_SHAPE.RECTANGLE, name=None, line_w=0.75):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        s.fill.solid()
        set_color(s.fill.fore_color, fill)
    else:
        s.fill.background()
    if line:
        set_color(s.line.color, line)
        s.line.width = Pt(line_w)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def fill_text(tf, paras, anchor="top", margin=(0, 0, 0, 0), wrap=True):
    tf.word_wrap = wrap
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(m) for m in margin]
    for i, para in enumerate(paras):
        if isinstance(para, tuple) and isinstance(para[0], list):
            runs, popts = para
        else:
            runs, popts = para, {}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[popts.get("align", "l")]
        if "after" in popts:
            p.space_after = Pt(popts["after"])
        if "line" in popts:
            p.line_spacing = popts["line"]
        for text, o in runs:
            r = p.add_run()
            r.text = text
            f = r.font
            f.size = Pt(o.get("size", 14))
            f.bold = o.get("bold", False)
            f.italic = o.get("italic", False)
            set_color(f.color, o.get("color", "dk1"))


def tb(slide, x, y, w, h, paras, name=None, **kw):
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_text(s.text_frame, paras, **kw)
    if name:
        s.name = name
    return s


def boxed(slide, x, y, w, h, paras, fill=None, line=None, kind=MSO_SHAPE.RECTANGLE, name=None, **kw):
    s = shape(slide, x, y, w, h, fill=fill, line=line, kind=kind, name=name)
    fill_text(s.text_frame, paras, **kw)
    return s


def R(text, **o):
    return (text, o)


def new_slide(title, pill, notes):
    s = prs.slides.add_slide(content_layout)
    next(ph for ph in s.placeholders if ph.placeholder_format.idx == 100).text = title  # layout title is idx 100
    w = 0.32 + 0.155 * sum(2 if ord(ch) > 0x2E80 else 1.1 for ch in pill) / 1.0 * 0.62
    pl = boxed(s, 0.5, 1.0, w, 0.32, [([R(pill, size=12, bold=True, color="lt1")], {"align": "c"})],
               fill="accent1", kind=MSO_SHAPE.ROUNDED_RECTANGLE, anchor="middle", name="Section pill")
    pl.adjustments[0] = 0.5
    set_notes(s, notes)
    return s


def cell_border(cell, color=LINE, w_pt=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
        ln = etree.SubElement(tcPr, qn(tag), w=str(int(w_pt * 12700)), cap="flat", cmpd="sng", algn="ctr")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val=color)
        etree.SubElement(ln, qn("a:prstDash"), val="solid")
    # schema order: borders must precede the cell fill
    fills = [c for c in tcPr if c.tag in (qn("a:solidFill"), qn("a:noFill"))]
    for f in fills:
        tcPr.remove(f)
        tcPr.append(f)


def table(slide, x, y, colw, rowh, rows, name):
    gs = slide.shapes.add_table(len(rows), len(colw), Inches(x), Inches(y), Inches(sum(colw)), Inches(sum(rowh)))
    gs.name = name
    t = gs.table
    t.first_row = True
    t.horz_banding = False
    for i, w in enumerate(colw):
        t.columns[i].width = Inches(w)
    for i, h in enumerate(rowh):
        t.rows[i].height = Inches(h)
    for r, row in enumerate(rows):
        for c, (paras, fill) in enumerate(row):
            cell = t.cell(r, c)
            cell.fill.solid()
            set_color(cell.fill.fore_color, fill)
            fill_text(cell.text_frame, paras, anchor="middle", margin=(0.12, 0.12, 0.06, 0.06))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell_border(cell)
    return t


X0, CW = 0.5, 12.33  # content left edge and width (to the logo's right edge)

# ======================================================== 2. 現況問題
s = new_slide("部門與 RBU 的貼文分散各地，月報看不到社群成效", "現況問題",
              "（約 25 秒）先講為什麼需要一個部門 hashtag。現在部門和 RBU 的貼文分散在各地區頁面，沒有統一標記；我們也沒有 UTM、GA4 或 CRM，"
              "看不到社群帶來的成效；月報「本月亮點」要整理 RBU 的轉發，也沒有直接的方法。 解法很簡單：用一個部門專屬 hashtag 把所有發文串起來，"
              "點進 tag 就看到部門完整內容，月報直接搜尋統計。我們提的名字是 #AdvantechRISE。")
probs = [
    ("沒有統一標記", "部門與 RBU 的貼文分散在各地區頁面，找不到部門的完整內容"),
    ("沒有追蹤工具", "目前沒有 UTM、GA4 或 CRM，看不到社群帶來的成效"),
    ("RBU 轉發難整理", "月報「本月亮點」的 RBU 轉發，沒有直接的方法統計"),
]
gap = 0.3
w = (CW - 2 * gap) / 3
for i, (h, d) in enumerate(probs):
    x = X0 + i * (w + gap)
    shape(s, x, 1.6, w, 2.4, fill="lt2", name=f"Problem card {i+1}")
    boxed(s, x + 0.3, 1.88, 0.5, 0.5, [([R(str(i + 1), size=16, bold=True, color="lt1")], {"align": "c"})],
          fill="accent1", kind=MSO_SHAPE.OVAL, anchor="middle", name=f"Problem no {i+1}")
    tb(s, x + 0.3, 2.55, w - 0.6, 0.42, [[R(h, size=18, bold=True, color="dk2")]], anchor="middle")
    tb(s, x + 0.3, 3.0, w - 0.6, 0.85, [([R(d, size=14, color="accent6")], {"line": 1.1})])
banner = shape(s, X0, 4.35, CW, 1.75, fill="accent1", name="Solution banner")
tb(s, X0 + 0.4, 4.55, 7.4, 1.35, [
    ([R("提案", size=14, bold=True, color="accent2")], {"after": 4}),
    ([R("用一個部門專屬 hashtag 串起所有發文：", size=18, bold=True, color="lt1")], {}),
    ([R("點進 tag 就看到部門完整內容，月報直接搜尋統計", size=16, color="lt1")], {}),
], anchor="middle")
tb(s, X0 + 7.9, 4.55, CW - 8.3, 1.35, [([R("#AdvantechRISE", size=32, bold=True, color="lt1")], {"align": "r"})], anchor="middle")

# ======================================================== 3. 名稱的意義
s = new_slide("四個字母講清楚我們做什麼，合起來是開啟新篇章的日出", "名稱的意義",
              "（約 30 秒）#AdvantechRISE 是 Reliable Intelligent Systems for the Edge 的縮寫，「為邊緣打造的可靠智慧系統」。 R 可靠：工業級；I 智慧：支援 Edge AI；"
              "S 系統：我們賣的是運算整機，客戶裝進自己的設備，不是客戶的終端系統；E 邊緣：在現場設備端運算。 合起來，RISE 就是「升起」：像破曉時分的第一道光，"
              "象徵我們團隊蒸蒸日上，也是為 Edge AI 開啟新篇章的日出。這正好對上 2027 主題 The New Horizon of Edge AI，標語是 Rise to the new horizon of Edge AI。 "
              "重點：它不綁部門名稱（ISG 會改名）、不綁年份、也不綁單一產品，可以永久使用。")
items = [("R", "Reliable", "工業級的可靠度"), ("I", "Intelligent", "支援 Edge AI 的智慧運算"),
         ("S", "Systems", "完整的運算整機"), ("E", "Edge", "在現場設備端運算")]
gap = 0.25
w = (CW - 3 * gap) / 4
for i, (L, word, d) in enumerate(items):
    x = X0 + i * (w + gap)
    shape(s, x, 1.6, w, 2.0, fill="lt2", name=f"Card {L}")
    boxed(s, x + 0.25, 1.82, 0.68, 0.68, [([R(L, size=30, bold=True, color="lt1")], {"align": "c"})],
          fill="accent1", anchor="middle", name=f"Letter {L}")
    tb(s, x + 0.25, 2.62, w - 0.5, 0.4, [[R(word, size=18, bold=True, color="dk2")]], anchor="middle")
    tb(s, x + 0.25, 3.02, w - 0.5, 0.4, [[R(d, size=14, color="accent6")]], anchor="middle")
bh = CW / (2400 / 435)
pic = s.shapes.add_picture(BAND, Inches(X0), Inches(3.9), Inches(CW), Inches(bh))
pic.name = "Sunrise band"
pic._element.nvPicPr.cNvPr.set("descr", "破曉時分，太陽從層層雲霧山巒後升起")
tb(s, X0 + 0.4, 4.25, 7.5, 0.55, [[R("Rise to the new horizon of Edge AI.", size=24, bold=True, italic=True, color="lt1")]], anchor="middle")
tb(s, X0 + 0.4, 4.9, 6.8, 0.9, [([R("RISE 是破曉的第一道光：象徵團隊蒸蒸日上，", size=15, color="lt1")], {"line": 1.2}),
                                  ([R("為 Edge AI 開啟新篇章，主題換了依然成立。", size=15, color="lt1")], {"line": 1.2})])

# ======================================================== 4. 產品依據
s = new_slide("每個字母，都能在五條產品線的英文資料中找到依據", "產品依據",
              "（約 40 秒）這一頁證明 RISE 不是硬湊的：每一格的英文，都是從該產品線自己的產品頁、型錄或新聞稿裡找到的原文。 R：ARK 有 30 多國安規認證、MIC-735 主打即時安全、"
              "UNO 用堅固元件、EPC 強調可靠度與長期供貨、AIR-427A 是醫療級。 I：ARK 官網名稱就是 Intelligent Edge Computers，MIC、EPC、AIR 都是 Edge AI 產品，UNO 也寫明有智慧功能。 "
              "S：每條產品線都被描述為系統或整機。E：每條產品線都定位在邊緣運算。 來源： ARK 產品頁 https://www.advantech.com/embedded-boards-design-in-services/ark "
              "MIC-735、MIC-AI 系列、UNO-2484V3 新聞稿 https://www.advantech.com/es-co/about/corporate-news MIC-700AI 產品指南 https://www.eenewseurope.com/download_whitepaper/18229 "
              "MIC-710AIX 新聞 https://www.automationworld.com/home/company/13308977/advantech-corporation UNO 產品頁 https://www2.advantech.com/ia/iiot/uno-embedded-box-pc/product.html "
              "EPC 型錄 https://advcloudfiles.advantech.com/ecatalog/2023/02081650.pdf EPC 產品頁與 EPC-B 系列 https://alitek.advantech.com/products/Embedded-PCs/sub/f7e91925-0eb5-49f9-b869-af4859231d04 "
              "EPC-B5000 新聞稿 https://www.advantech.com/en-eu/resources/news/advantech-releases-epc-b5000-for-use-in-ai-and-edge-computing "
              "AIR-427A 新聞稿 https://www.advantech.com/en-sg/resources/news/advantech-introduces-next-gen-edge-ai-system-powered-by-nvidia-igx-thor-for-real-time-safe-intelligence "
              "AIR-420 新聞稿 https://www.advantech.com/en-us/resources/news/a-new-low-power-benchmark-in-high-performance-edge-computing-with-amd-epyc%E2%84%A2-embedded-4005-series-processors")
lines_ = ["ARK", "MIC", "UNO", "EPC", "AIR"]
rows = [
    ("R", "Reliable", [("6+ Certifications in 30+ Countries", "ARK 產品頁"), ("Real-Time Safe Intelligence", "MIC-735 新聞稿"), ("rugged components", "UNO 產品頁"), ("Reliability, longevity", "EPC 型錄"), ("Medical-Grade", "AIR-427A 新聞稿")]),
    ("I", "Intelligent", [("Intelligent Edge Computers", "ARK 產品頁"), ("Agentic AI", "MIC-AI 系列新聞稿"), ("intelligent features", "UNO 產品頁"), ("for Edge AI applications", "EPC-B 系列頁"), ("Edge AI HPC", "AIR-420 新聞稿")]),
    ("S", "Systems", [("fanless embedded systems", "ARK 產品頁"), ("AI Computing Systems", "MIC-700AI 產品指南"), ("UNO systems", "UNO 產品頁"), ("enclosures systems", "EPC 產品頁"), ("Edge AI HPC system", "AIR-420 新聞稿")]),
    ("E", "Edge", [("edge computers", "ARK 產品頁"), ("edge artificial intelligence (AI) platform", "MIC-710AIX 新聞"), ("Edge Automation Computer", "UNO-2484V3 新聞稿"), ("edge computers", "EPC-B5000 新聞稿"), ("edge AI deployment", "AIR-420 新聞稿")]),
]
y0, labW, g, headH = 1.55, 1.45, 0.06, 0.38
colW = (CW - labW - 5 * g) / 5
rowsTop = y0 + headH + g
rowH = (6.4 - rowsTop - 3 * g) / 4
for c, ln in enumerate(lines_):
    boxed(s, X0 + labW + g + c * (colW + g), y0, colW, headH, [[R(ln, size=14, bold=True, color="accent1")]],
          fill="accent6" if False else "lt2", anchor="middle", margin=(0.12, 0.12, 0, 0), name=f"Header {ln}")
for r_, (L, word, cells) in enumerate(rows):
    y = rowsTop + r_ * (rowH + g)
    boxed(s, X0, y, labW, rowH, [[R(L, size=26, bold=True, color="lt1")], [R(word, size=12, color="lt1")]],
          fill="accent1", anchor="middle", margin=(0.14, 0.14, 0, 0), name=f"Row {L}")
    for c, (q, src) in enumerate(cells):
        boxed(s, X0 + labW + g + c * (colW + g), y, colW, rowH,
              [([R(f"“{q}”", size=12, bold=True, color="accent1")], {"after": 2}), [R(src, size=10, color="accent6")]],
              fill="lt1", line=LINE, anchor="middle", margin=(0.12, 0.1, 0.04, 0.04), name=f"Cell {L}-{lines_[c]}")
tb(s, X0, 6.5, 10, 0.3, [[R("引號內為產品資料原文，來源見本頁講者備註｜第六條產品線確認後補上", size=10, color="accent6")]], anchor="middle")

# ======================================================== 5. 四個選項
s = new_slide("三個原候選各有缺點，RISE 是唯一扣上 2027 主題的選項", "四個選項",
              "（約 30 秒）四個選項並排給您選。 #AdvantechRISE 是我們的建議：完整生效、說明部門在做什麼，也直接呼應 2027 主題 New Horizon。 "
              "三個原候選：#AIAdvantechplus 能完整生效，但 AI、Advantech、plus 三個字黏在一起不好讀；#EdgeAdvantech+ 和 #AdvantechEdgeAI+ 的「+」不會進入 hashtag 連結，"
              "實際只會連到 #EdgeAdvantech 和 #AdvantechEdgeAI，後者還可能和研華其他做 Edge AI 的事業群重疊。")
HI, W_, HD = "lt2", "lt1", "accent1"


def P(*runs):
    return [list(runs)]


def hd(t):
    return (P(R(t, size=14, bold=True, color="lt1")), HD)


trows = [
    [hd("選項"), hd("實際生效的 tag"), hd("說明部門做什麼"), hd("呼應主題"), hd("主要風險")],
    [([[R("#AdvantechRISE", size=14, bold=True, color="accent1")], [R("建議", size=12, bold=True, color="accent2")]], HI),
     (P(R("#AdvantechRISE，完整生效")), HI),
     (P(R("是：", bold=True, color="accent1"), R("可靠智慧的邊緣系統")), HI),
     (P(R("是：", bold=True, color="accent1"), R("RISE＝升起")), HI),
     ([[R("需確認第六條產品線")], [R("與內部撞名")]], HI)],
    [(P(R("#AIAdvantechplus", bold=True)), W_), (P(R("#AIAdvantechplus，完整生效")), W_),
     (P(R("部分：", bold=True), R("只有 AI")), W_), (P(R("否", color="accent6")), W_), (P(R("三個字黏在一起，不好讀")), W_)],
    [(P(R("#EdgeAdvantech+", bold=True)), W_), ([[R("#EdgeAdvantech，")], [R("「+」被截斷")]], W_),
     (P(R("部分：", bold=True), R("只有 Edge")), W_), (P(R("否", color="accent6")), W_), (P(R("「+」不會進入連結，詞序不自然")), W_)],
    [(P(R("#AdvantechEdgeAI+", bold=True)), W_), ([[R("#AdvantechEdgeAI，")], [R("「+」被截斷")]], W_),
     (P(R("部分：", bold=True), R("Edge AI")), W_), (P(R("否", color="accent6")), W_), (P(R("研華多個單位都在做 Edge AI，可能和其他事業群重疊")), W_)],
]
table(s, X0, 1.6, [2.35, 3.0, 2.55, 1.9, 2.53], [0.5, 0.85, 0.62, 0.85, 0.95], trows, "Options table")
tb(s, X0, 5.6, 11, 0.32, [[R("LinkedIn 的 hashtag 只認字母、數字與底線，「+」之後的字元不會連進 tag", size=12, color="accent6")]], anchor="middle")

# ======================================================== 6. 成本與追蹤
s = new_slide("零預算、名稱完全專屬，上線後用月報追蹤成效", "成本與追蹤",
              "（約 30 秒）成本與追蹤，三個數字。 第一，0：12 月 1 日在 LinkedIn 搜尋 #AdvantechRISE 是零篇貼文，同時搜尋 #Advantech 有正常結果，確認不是搜尋出問題；"
              "公開網路上也沒有研華同名產品，所以這個名字可以完全屬於我們。 第二，0 元：不需要任何新工具或預算。 第三，1 個 tag：我們目前沒有 UTM、GA4 或 CRM，看不到社群帶來的成效；"
              "統一用一個 tag，RBU 和夥伴的貼文就能集中，月報「本月亮點」裡的 RBU 轉發可以直接用 tag 搜尋整理。 上線後，月報每月記錄下方三個數字，季末回報成效。 "
              "限制是：單純轉發不會帶 tag，要附評論轉發或自己發文才算得到。")
stats = [("0", "篇貼文在用", "2026/12/1 在 LinkedIn 搜尋 #AdvantechRISE 結果為零，研華也沒有同名產品，名稱完全屬於我們"),
         ("0", "元新增預算", "不需要新工具，部門與 RBU 發文時加上 tag 就能開始"),
         ("1", "個 tag 串起所有貼文", "目前沒有 UTM、GA4 或 CRM；有了 tag，月報直接搜尋就能統計 RBU 的發文與附評論轉發")]
gap = 0.3
w = (CW - 2 * gap) / 3
for i, (n, lab, d) in enumerate(stats):
    x = X0 + i * (w + gap)
    shape(s, x, 1.6, w, 2.45, fill="lt2", name=f"Stat card {i+1}")
    tb(s, x + 0.3, 1.68, w - 0.6, 0.9, [[R(n, size=54, bold=True, color="accent1")]], anchor="middle")
    tb(s, x + 0.3, 2.58, w - 0.6, 0.4, [[R(lab, size=18, bold=True, color="dk2")]], anchor="middle")
    tb(s, x + 0.3, 3.02, w - 0.6, 0.95, [([R(d, size=13, color="accent6")], {"line": 1.1})])
tb(s, X0, 4.3, 8, 0.4, [[R("月報每月記錄三個數字", size=16, bold=True, color="dk2")]], anchor="middle")
metrics = [("部門貼文帶 tag 的比例", "部門每篇貼文都要加上（附錄 A 規則 3）"),
           ("RBU 帶 tag 的發文數", "自己發文或附評論轉發才算得到（規則 4）"),
           ("tag 搜尋結果總篇數", "每月在 LinkedIn 搜尋 #AdvantechRISE 記錄一次")]
for i, (m, d) in enumerate(metrics):
    x = X0 + i * (w + gap)
    boxed(s, x, 4.8, w, 1.15, [([R(m, size=16, bold=True, color="accent1")], {"after": 3}), [R(d, size=12, color="accent6")]],
          fill="lt1", line=LINE, anchor="middle", margin=(0.3, 0.2, 0.08, 0.08), name=f"Metric {i+1}")
tb(s, X0, 6.12, 11, 0.32, [[R("限制：單純轉發不會帶 tag，要附評論轉發或自己發文才統計得到", size=12, color="accent6")]], anchor="middle")

# ======================================================== 7. 請您選定
s = new_slide("需要您選定一件事：從四個選項中選定部門永久 hashtag", "決策請求",
              "（約 20 秒）這是整份提案的 pitch，講完直接停下來等主管回應。 直接問：「想請您從這四個選項中選定部門的 hashtag，我們建議 #AdvantechRISE。」 "
              "右邊四步是選定後的上線計畫；第 4 步讓主管放心：第一季用月報追蹤，季末回報成效。 被問到怎麼執行、真的沒人用嗎：翻附錄 A（四條使用規則與查證）。")
shape(s, X0, 1.6, 5.9, 4.85, fill="accent1", name="Recommendation card")
tb(s, X0 + 0.45, 1.95, 5.0, 0.35, [[R("我們的建議", size=14, bold=True, color="accent2")]], anchor="middle")
tb(s, X0 + 0.45, 2.35, 5.2, 0.8, [[R("#AdvantechRISE", size=38, bold=True, color="lt1")]], anchor="middle")
tb(s, X0 + 0.45, 3.15, 5.2, 0.4, [[R("Reliable Intelligent Systems for the Edge", size=16, color="lt1")]], anchor="middle")
tb(s, X0 + 0.45, 3.95, 5.0, 1.9, [([R("其他選項", size=13, bold=True, color=ICE)], {"after": 4}),
                                    ([R("#AIAdvantechplus", size=15, color="lt1")], {"after": 2}),
                                    ([R("#EdgeAdvantech+", size=15, color="lt1")], {"after": 2}),
                                    [R("#AdvantechEdgeAI+", size=15, color="lt1")]])
rx = X0 + 6.3
rw = X0 + CW - rx
tb(s, rx, 1.6, rw, 0.42, [[R("選定後的上線步驟", size=18, bold=True, color="dk2")]], anchor="middle")
steps = [("先確認兩件事（若選 RISE）", "第六條產品線是否符合四個字母；PM 確認內部無撞名"),
         ("發布第一篇說明貼文", "寫出全名 Reliable Intelligent Systems for the Edge"),
         ("通知 RBU 依附錄 A 規則使用", "自己發文或附評論轉發時加上 tag"),
         ("第一季用月報追蹤，季末回報", "部門帶 tag 比例、RBU 帶 tag 發文數、tag 總篇數")]
for i, (t_, d) in enumerate(steps):
    y = 2.15 + i * 1.08
    shape(s, rx, y, rw, 0.95, fill="lt2", name=f"Step card {i+1}")
    boxed(s, rx + 0.22, y + 0.22, 0.5, 0.5, [([R(str(i + 1), size=16, bold=True, color="lt1")], {"align": "c"})],
          fill="accent1", kind=MSO_SHAPE.OVAL, anchor="middle", name=f"Step no {i+1}")
    tb(s, rx + 0.9, y + 0.08, rw - 1.05, 0.8, [([R(t_, size=16, bold=True, color="dk2")], {"after": 2}), [R(d, size=12, color="accent6")]], anchor="middle")

# ======================================================== 8. 附錄 A
s = new_slide("使用規則與查證", "附錄 A｜備用頁",
              "備用頁，主管追問「怎麼執行」「真的沒人用嗎」時翻到這裡。 規則 4 是月報追蹤的關鍵：只有自己發文或附評論轉發的貼文會帶 tag。 "
              "Systems 指的是我們的運算整機（客戶裝進設備的主機），不是客戶的終端系統。")


def k(t):
    return (P(R(t, size=14, bold=True, color="accent1")), "lt2")


def v(t):
    return (P(R(t, size=14)), "lt1")


arows = [
    [hd("項目"), hd("內容")],
    [k("規則 1｜寫法固定"), v("一律寫成 #AdvantechRISE，RISE 全部大寫，表示是縮寫")],
    [k("規則 2｜首次說明"), v("頭幾篇貼文寫出全名 Reliable Intelligent Systems for the Edge，之後只放 tag")],
    [k("規則 3｜每篇必加"), v("部門每篇貼文都加上，再搭配 1～2 個通用 tag，例如 #EdgeAI")],
    [k("規則 4｜RBU 一起用"), v("RBU 自己發文或附評論轉發時加上；單純轉發不會帶 tag，搜尋不到")],
    [k("查證"), v("2026/12/1 在 LinkedIn 搜尋 #AdvantechRISE 為 0 篇（同時搜尋 #Advantech 有正常結果）；公開網路未見研華有名為 RISE 的產品")],
    [k("上線前待確認"), v("第六條產品線是否也符合四個字母；PM 確認內部無撞名、不與 RISC 產品混淆；團隊是否接受 Systems 一詞（否則 S 改回 Scalable）")],
]
table(s, X0, 1.6, [2.6, CW - 2.6], [0.46, 0.55, 0.55, 0.55, 0.55, 0.85, 0.85], arows, "Rules table")

# back cover to the end
sld_ids.remove(back_id)
sld_ids.append(back_id)
prs.core_properties.title = "#AdvantechRISE 部門專屬 Hashtag 提案"
prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
