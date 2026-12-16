"""Build the Application Stories catalogue (A4 portrait, 6 pages = 3 spreads).

Usage:
    python3 build.py --xlsx /path/to/ISG2_案例資料庫_合併版.xlsx

Writes:
    data/summary.json        domain statistics and the 8 topics used (no raw case table)
    img/qr/NN.png            one QR code per topic, linking to its source page
    img/logo-trim.png        logo with white margin trimmed
    index.html               the six pages

Evidence tiers (from the sheet's 證據判定 column):
    1 具名導入    named customer or government unit is in use
    2 業者描述    source describes use or application; customer not named
    3 應用設計    application design or scenario; deployment not confirmed
"""
import argparse, collections, glob, html, json, os, re
import openpyxl, qrcode
from qrcode.constants import ERROR_CORRECT_M
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TOPICS = [  # (domain in sheet, English label, representative case id)
    ("自動化", "Automation", "R05"),
    ("交通物流", "Transport & Logistics", "T03"),
    ("零售餐飲", "Retail & Dining", "S02"),
    ("機器人", "Robotics", "R04"),
    ("能源", "Energy", "E04"),
    ("安全", "Safety & Security", "P01"),
    ("自助服務", "Self-Service", "F01"),
    ("醫療", "Medical", "M01"),
]
TIER_LABEL = {1: "具名導入", 2: "業者描述", 3: "應用設計"}
TIER_NOTE = {
    1: "有具名的客戶或政府單位在使用",
    2: "原文描述應用或採用，客戶未具名",
    3: "應用設計或情境示意，未證實部署",
}
BLUE = "#004280"


def tier_of(text):
    t = text or ""
    if "具名" in t and "未具名" not in t:  # "未具名" contains "具名"; exclude it
        return 1
    if any(k in t for k in ["未證實", "未明", "應用設計", "應用方案", "情境示例", "應用示例", "組織案例"]):
        return 3
    return 2


def clean_summary(s):
    s = re.sub(r"\s*PDF 第 \d+ 頁。?", "", s or "").strip()
    return s


def load(xlsx):
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    rows = [r for r in list(wb["案例主表"].iter_rows(values_only=True))[1:] if r and r[0]]
    cases = {r[0]: r for r in rows}
    links = list(wb["案例領域與型號"].iter_rows(values_only=True))[1:]
    dom_cases = collections.defaultdict(set)
    for r in links:
        if r and r[0]:
            dom_cases[r[1]].add(r[0])
    tiers = collections.Counter(tier_of(r[7]) for r in rows)
    return cases, dom_cases, len(rows), tiers


def make_qr(url, path):
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    qr.make_image(fill_color="black", back_color="white").save(path)


def trim_logo(src, dst):
    im = Image.open(src).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    from PIL import ImageChops
    bbox = ImageChops.difference(im, bg).getbbox()
    im.crop(bbox).save(dst)


def esc(s):
    return html.escape(s or "", quote=True)


def build(xlsx):
    cases, dom_cases, n_cases, tiers = load(xlsx)
    domain_count = {d: len(dom_cases.get(d, set())) for d, _, _ in TOPICS}
    n_domains = len(dom_cases)

    topics = []
    for i, (dom, en, rep) in enumerate(TOPICS, start=1):
        r = cases[rep]
        model = (r[3] or "").split(";")[0].strip()
        others = [cid for cid in sorted(dom_cases[dom]) if cid != rep][:2]
        related = [{"id": cid, "title": cases[cid][1]} for cid in others]
        topics.append({
            "no": i, "domain": dom, "en": en, "rep": rep,
            "title": r[1], "scenario": clean_summary(r[6]), "model": model,
            "models_all": r[3], "tier": tier_of(r[7]), "evidence": r[7],
            "url": r[10], "cases": domain_count[dom], "related": related,
        })

    summary = {
        "cases": n_cases, "domains": n_domains,
        "domain_counts": [[t["domain"], t["cases"]] for t in topics],
        "tiers": {str(k): tiers.get(k, 0) for k in (1, 2, 3)},
        "topics": topics,
    }
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    with open(os.path.join(HERE, "data", "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    os.makedirs(os.path.join(HERE, "img", "qr"), exist_ok=True)
    for t in topics:
        make_qr(t["url"], os.path.join(HERE, "img", "qr", f"{t['no']:02d}.png"))
    make_qr("https://www.advantech.com/en-us/resource",
            os.path.join(HERE, "img", "qr", "overview.png"))
    trim_logo(os.path.join(HERE, "img", "logo.png"), os.path.join(HERE, "img", "logo-trim.png"))

    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_html(summary))
    return summary


# ----------------------------------------------------------------- HTML
def progress(active_nos):
    cells = "".join(
        f'<i class="{"on" if n in active_nos else ""}">{n:02d}</i>' for n in range(1, 9))
    return f'<div class="progress">{cells}</div>'


def head(active_nos, label):
    return f"""
    <div class="abs head">
      <img class="logo-s" src="img/logo-trim.png" alt="">
      <span class="doc">應用場景手冊</span>
      {progress(active_nos)}
      <span class="range">{label}</span>
    </div>"""


def block(t):
    tier = t["tier"]
    related = "".join(
        f'<li><b>{r["id"]}</b> {esc(r["title"])}</li>' for r in t["related"])
    return f"""
    <article class="topic">
      <div class="t-top">
        <div class="num">{t['no']:02d}</div>
        <div class="t-id">
          <div class="dom">{esc(t['domain'])} <span>{esc(t['en'])}</span></div>
          <h3>{esc(t['title'])}</h3>
        </div>
      </div>
      <p class="scene">{esc(t['scenario'])}</p>
      <div class="flow">
        <div class="node"><small>現場資料</small><span>感測、影像或現場訊號</span></div>
        <div class="arrow">→</div>
        <div class="node hub"><small>邊緣運算</small><span>{esc(t['model'])}</span></div>
        <div class="arrow">→</div>
        <div class="node"><small>結果與動作</small><span>顯示、通知或控制</span></div>
      </div>
      <div class="t-foot">
        <div class="meta">
          <span class="tier t{tier}">{TIER_LABEL[tier]}</span>
          <span class="tier-note">{TIER_NOTE[tier]}</span>
          <p class="count">本主題共 {t['cases']} 則案例</p>
          <ul class="related">{related}</ul>
        </div>
        <figure class="qr">
          <img src="img/qr/{t['no']:02d}.png" alt="主題 {t['no']} 來源 QR">
          <figcaption>掃描：來源頁面</figcaption>
        </figure>
      </div>
    </article>"""


def bars(summary):
    mx = max(c for _, c in summary["domain_counts"])
    rows = []
    for t in summary["topics"]:
        w = round(100 * t["cases"] / mx)
        rows.append(f"""
        <div class="bar-row">
          <span class="bn">{t['no']:02d}</span>
          <span class="bl">{esc(t['domain'])}<small>{esc(t['en'])}</small></span>
          <span class="bt"><i style="width:{w}%"></i></span>
          <span class="bv">{t['cases']}</span>
        </div>""")
    return "".join(rows)


def render_html(s):
    tiers = s["tiers"]
    legend = "".join(
        f'<div class="lg"><span class="tier t{k}">{TIER_LABEL[int(k)]}</span>'
        f'<span class="lgt">{TIER_NOTE[int(k)]}</span><b>{tiers[k]}</b></div>'
        for k in ("1", "2", "3"))
    blocks = [block(t) for t in s["topics"]]
    pages = f"""
<!doctype html>
<html data-size="A4" lang="zh-Hant">
<head>
<meta charset="utf-8">
<title>應用場景手冊 — 草稿</title>
<link rel="stylesheet" href="fonts/fonts.css">
<link rel="stylesheet" href="css/app.css">
</head>
<body>

<!-- 1 · cover -->
<section class="page p-cover">
  <div class="trim">
    <div class="abs field">
      <div class="kicker">Application Stories</div>
      <h1>應用場景手冊</h1>
      <p class="lead">從現場資料到決策的八個應用主題</p>
      <div class="big"><span>08</span><em>個應用主題</em></div>
    </div>
    <div class="abs stats">
      <div><b>{s['cases']}</b><span>則案例</span></div>
      <div><b>{s['domains']}</b><span>個應用領域</span></div>
      <div><b>3</b><span>級證據標示</span></div>
    </div>
    <p class="abs cover-note">每則案例都標明證據等級，讓讀者分得清楚哪些已經在現場採用，哪些只是應用設計。</p>
    <img class="abs cover-logo" src="img/logo-trim.png" alt="ADVANTECH">
  </div>
</section>

<!-- 2 · how to read, statistics, overview QR -->
<section class="page p-over">
  <div class="trim">
    {head([], "總覽")}
    <h2 class="abs">8 個應用主題，依案例數排序</h2>
    <p class="abs intro">數字是涵蓋該領域的案例數。一則案例可同時屬於多個領域，所以各列加總會大於 {s['cases']}。</p>
    <div class="abs bars">{bars(s)}</div>
    <div class="abs how">
      <h4>怎麼讀每個主題</h4>
      <ol>
        <li><b>先看標題與場景</b>　標題取自案例原文，場景是現場要解決的問題。</li>
        <li><b>再看三個節點</b>　現場資料進入邊緣運算，型號是實際執行的機器。</li>
        <li><b>最後看證據等級</b>　確認它是已採用、業者描述或應用設計。</li>
      </ol>
    </div>
    <div class="abs legend">
      <h4>證據等級</h4>
      {legend}
    </div>
    <div class="abs more">
      <div class="more-text">
        <h4>想看全部 {s['cases']} 則案例？</h4>
        <p>掃描右側 QR，進入研華案例總覽頁，依領域與產品型號搜尋。</p>
      </div>
      <figure class="qr"><img src="img/qr/overview.png" alt="案例總覽 QR"><figcaption>掃描：案例總覽</figcaption></figure>
    </div>
  </div>
</section>

<!-- 3 · topics 01–02 -->
<section class="page p-topics">
  <div class="trim">
    {head([1, 2], "01–02 / 08")}
    <div class="abs stack">{blocks[0]}{blocks[1]}</div>
  </div>
</section>

<!-- 4 · topics 03–04 -->
<section class="page p-topics">
  <div class="trim">
    {head([3, 4], "03–04 / 08")}
    <div class="abs stack">{blocks[2]}{blocks[3]}</div>
  </div>
</section>

<!-- 5 · topics 05–06 -->
<section class="page p-topics">
  <div class="trim">
    {head([5, 6], "05–06 / 08")}
    <div class="abs stack">{blocks[4]}{blocks[5]}</div>
  </div>
</section>

<!-- 6 · topics 07–08 -->
<section class="page p-topics">
  <div class="trim">
    {head([7, 8], "07–08 / 08")}
    <div class="abs stack">{blocks[6]}{blocks[7]}</div>
  </div>
</section>

</body>
</html>
"""
    return pages.lstrip()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", required=True)
    a = ap.parse_args()
    s = build(a.xlsx)
    print("built:", s["cases"], "cases,", s["domains"], "domains;", "tiers", s["tiers"])
