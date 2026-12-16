"""Build the Edge AI application-story catalogue: A4 portrait, 6 pages, every page a story page.

Pages (spreads 1|2, 3|4, 5|6):
    1 story 01 (full page)      2 stories 02 + 03
    3 story 04 (full page)      4 stories 05 + 06
    5 story 07 (full page)      6 story 08 (full page)

All copy lives in this file; nothing is read from external data sheets. The stories are
generic application scenarios, not named customer cases. [[TK: ...]] marks model numbers
and scene photos still to be supplied. QR images in img/qr/ are samples that encode plain
text, not URLs. Icons and architecture diagrams are drawn here as SVG.

    python3 build.py              # writes index.html
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, BLUE_L, INK, INK2 = "#004280", "#1F6FC0", "#15191E", "#4B5560"

ICONS = {
    "factory": '<path d="M3 21V11l5 3v-3l5 3V7h2V4h3v3h3v14z"/><path d="M7 17h2M11 17h2M15 17h2"/>',
    "robot": '<path d="M4 21h8"/><path d="M8 21v-4"/><circle cx="8" cy="15" r="2"/><path d="M9.5 13.5 14 8"/><circle cx="15" cy="7" r="1.6"/><path d="M16.5 6.5 20 4"/><path d="M20 4l1 3M20 4l-3-.5"/>',
    "energy": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    "transport": '<rect x="4" y="3" width="16" height="14" rx="2"/><path d="M4 11h16"/><path d="M8 7h8"/><circle cx="8" cy="14" r="1"/><circle cx="16" cy="14" r="1"/><path d="M7 17l-2 4M17 17l2 4"/>',
    "retail": '<rect x="3" y="3" width="18" height="12" rx="1"/><path d="M12 15v5M8 20h8"/><path d="M7 7h6M7 10h10"/>',
    "kiosk": '<rect x="6" y="2" width="12" height="20" rx="1.5"/><rect x="8.5" y="4.5" width="7" height="7"/><path d="M9 15h6M9 18h3"/>',
    "security": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "medical": '<rect x="3" y="4" width="18" height="13" rx="1"/><path d="M12 7.5v6M9 10.5h6"/><path d="M9 21h6M12 17v4"/>',
    "camera": '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.2"/>',
    "sensor": '<circle cx="12" cy="12" r="2"/><path d="M8 8a5.5 5.5 0 0 0 0 8M16 8a5.5 5.5 0 0 1 0 8M5 5a9.9 9.9 0 0 0 0 14M19 5a9.9 9.9 0 0 1 0 14"/>',
    "chip": '<rect x="7" y="7" width="10" height="10" rx="1"/><rect x="10" y="10" width="4" height="4"/><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
    "display": '<rect x="3" y="4" width="18" height="12" rx="1"/><path d="M12 16v4M8 20h8"/><path d="M7 12l3-3 2 2 4-4"/>',
    "bell": '<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "rugged": '<rect x="3" y="6" width="18" height="12" rx="1"/><path d="M7 6v12M10 6v12M13 6v12"/><circle cx="17" cy="12" r="1.2"/>',
    "remote": '<rect x="3" y="4" width="11" height="8" rx="1"/><path d="M8.5 12v3M6 15h5"/><path d="M15 15a4 4 0 0 1 4-4M15 18.5a7.5 7.5 0 0 1 7-7"/><circle cx="15.5" cy="19" r=".8"/>',
    "scale": '<path d="M5 20v-5M10 20v-9M15 20v-12M20 20V4"/><path d="M3 20h19"/>',
    "route": '<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h6a3 3 0 0 0 0-6h-4a3 3 0 0 1 0-6h6"/>',
    "meter": '<circle cx="12" cy="13" r="8"/><path d="M12 13l4-4"/><path d="M8 19h8"/>',
    "scan": '<path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/><circle cx="12" cy="12" r="3.5"/>',
    "touch": '<path d="M9 11V5a1.5 1.5 0 0 1 3 0v5"/><path d="M12 10V9a1.5 1.5 0 0 1 3 0v2"/><path d="M15 11a1.5 1.5 0 0 1 3 0v3a6 6 0 0 1-6 6h-1a5 5 0 0 1-4-2l-3-4a1.5 1.5 0 0 1 2.3-2L9 14"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="1"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "report": '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/><path d="M9 12h7M9 15h7M9 18h4"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="1"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/><path d="M12 15v2"/>',
    "card": '<rect x="3" y="6" width="18" height="12" rx="1.5"/><path d="M3 10h18M7 15h4"/>',
    "printer": '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="1"/><path d="M7 14h10v7H7z"/>',
    "speaker": '<path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    "motor": '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 5v3M12 16v3M5 12h3M16 12h3"/>',
    "cloud": '<path d="M7 18h10a4 4 0 0 0 .6-8A6 6 0 0 0 6 9.5 4.3 4.3 0 0 0 7 18z"/>',
    "light": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
}


def icon(name):
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def esc(s):
    return html.escape(s, quote=False)


# ----------------------------------------------------------------- stories
STORIES = [
    dict(no=1, zh="工廠自動化", en="Factory Automation", ic="factory",
         title="產線即時瑕疵檢測",
         intro="產線速度越來越快，靠人眼抽檢已經跟不上。把影像分析放在產線旁的邊緣運算主機，每個工件通過工站時都能完成檢測，結果直接回到產線控制。",
         challenge="檢測必須跟上產線節拍。影像資料量大，送回機房處理會造成延遲，也占用廠內網路。",
         solution="工站上的工業相機透過網路接到邊緣運算主機（[[TK: 型號]]），在本地執行瑕疵辨識模型，判定結果經 DIO 回傳產線控制器。",
         gains=["每個工件都能即時檢測", "不良品在工站上就被剔除", "模型可遠端更新，換線不必到場"],
         photo=("img/install.png", "示意動畫截圖"),
         up=("report", "產線管理系統", "LAN"),
         periph=[("camera", "工業相機", "LAN"), ("light", "光源控制", "DIO"),
                 ("motor", "剔除機構", "DIO"), ("display", "現場看板", "HDMI")],
         keys=[("camera", "多路相機輸入"), ("chip", "本地模型推論"), ("route", "DIO 連動產線"), ("remote", "遠端更新模型")]),
    dict(no=2, zh="機器人與自動搬運", en="Robotics & AMR", ic="robot",
         title="自主移動機器人的導航與避障",
         intro="倉儲與產線之間的自主移動機器人，要同時處理相機與雷達資料，判斷路徑並閃避人員。運算放在車上，反應不必等待網路。",
         solution="車上的邊緣運算主機（[[TK: 型號]]）整合相機與雷達資料，執行定位與避障，並把狀態回報給車隊管理系統。",
         gains=["定位與避障在車上完成", "較不受廠區網路狀況影響", "車隊狀態集中管理"],
         tags=["深度相機", "雷達", "車隊管理"],
         up=("remote", "車隊管理系統", "Wi-Fi"),
         periph=[("camera", "深度相機", "USB"), ("sensor", "雷達", "LAN"),
                 ("motor", "馬達控制", "COM"), ("bell", "安全感測", "DIO")]),
    dict(no=3, zh="能源與設備監控", en="Energy & Utilities", ic="energy",
         title="分散式儲能場站的集中監控",
         intro="分散各地的儲能櫃要持續回報電池與環境狀態。邊緣主機在場站內整理資料，只把重點送回監控中心，異常能即時被看見。",
         solution="每個場站以邊緣主機（[[TK: 型號]]）透過串列埠讀取電池管理系統與電表資料，整理後上傳監控中心。",
         gains=["各場站狀態集中呈現", "異常即時告警", "減少人員到場巡檢"],
         tags=["電池管理", "電表", "環境感測"],
         up=("display", "監控中心", "4G／LAN"),
         periph=[("energy", "電池管理", "COM"), ("meter", "電表", "COM"),
                 ("sensor", "環境感測", "DIO"), ("bell", "消防告警", "DIO")]),
    dict(no=4, zh="交通與物流", en="Transport & Logistics", ic="transport",
         title="車站旅客資訊與設備管理",
         intro="車站與轉運站的班次資訊、導引畫面與現場設備分散各處。以邊緣主機統一驅動顯示並回報設備狀態，維護人員不必逐一到場檢查。",
         challenge="螢幕與設備數量多、位置分散，故障常要等旅客反映才發現，維護需要大量人力巡檢。",
         solution="各區域的邊緣主機（[[TK: 型號]]）同時驅動多個顯示器，從班次系統取得資料，並把設備狀態回報到遠端管理平台。",
         gains=["班次與導引資訊即時更新", "多處螢幕統一管理", "設備故障可遠端發現與重啟"],
         tags=["班次看板", "導引螢幕", "遠端管理"],
         up=("remote", "班次與遠端管理", "LAN"),
         periph=[("display", "班次看板", "HDMI"), ("retail", "導引螢幕", "DP"),
                 ("speaker", "廣播系統", "Audio"), ("camera", "監視攝影", "LAN")],
         keys=[("display", "多螢幕輸出"), ("clock", "資訊即時更新"), ("remote", "遠端監看與重啟"), ("rugged", "長時間運作")]),
    dict(no=5, zh="零售與數位看板", en="Retail & Digital Signage", ic="retail",
         title="連鎖門市的數位看板",
         intro="連鎖門市用數位看板傳達菜單與促銷。內容要依時段切換，並在各店同步更新，讓每家店的畫面風格一致。",
         solution="每家店以播放主機（[[TK: 型號]]）驅動看板，內容由總部排程後統一派送，依時段自動切換。",
         gains=["多店內容一次更新", "依時段自動切換", "播放狀態遠端監看"],
         tags=["菜單看板", "內容排程", "多店同步"],
         up=("calendar", "內容管理平台", "LAN"),
         periph=[("retail", "菜單看板", "HDMI"), ("display", "櫥窗螢幕", "DP"),
                 ("report", "收銀系統", "USB")]),
    dict(no=6, zh="自助服務", en="Self-Service", ic="kiosk",
         title="自助報到與取號機台",
         intro="醫院、公部門與機場的自助機台，要長時間穩定運作，並把排隊與服務資訊即時同步到櫃檯。",
         solution="機台主機（[[TK: 型號]]）整合觸控螢幕、讀卡機與印表機並連到後台；機台與周邊狀態可遠端監看。",
         gains=["取號與報到流程自動化", "周邊設備狀態遠端監看", "服務內容集中更新"],
         tags=["觸控螢幕", "讀卡機", "叫號顯示"],
         up=("remote", "後台服務系統", "LAN"),
         periph=[("touch", "觸控螢幕", "HDMI"), ("card", "讀卡機", "USB"),
                 ("printer", "單據印表", "USB"), ("display", "叫號顯示", "HDMI")]),
    dict(no=7, zh="安全監控", en="Safety & Security", ic="security",
         title="廠區人員安全與門禁管理",
         intro="廠區入口與危險區域需要確認人員身分與防護裝備。影像在現場完成分析，發現未戴安全帽或闖入管制區時立即告警。",
         challenge="監視畫面數量多，值班人員無法同時盯著每一路影像，事件常在事後回看時才發現。",
         solution="邊緣主機（[[TK: 型號]]）接收多路攝影機影像，在本地辨識人員與防護裝備，並連動門禁與警示燈。",
         gains=["多路影像在現場分析", "異常事件即時告警", "只回傳事件影像，節省頻寬"],
         tags=["多路影像", "門禁連動", "即時告警"],
         up=("security", "保全中心", "LAN"),
         periph=[("camera", "攝影機", "LAN"), ("lock", "門禁控制", "COM"),
                 ("light", "警示燈", "DIO"), ("display", "值班螢幕", "HDMI")],
         keys=[("camera", "多路影像分析"), ("bell", "異常即時告警"), ("lock", "門禁連動"), ("scale", "只回傳事件")]),
    dict(no=8, zh="醫療影像與設備", en="Medical Imaging", ic="medical",
         title="院內醫療影像分析工作站",
         intro="醫療影像需要快速完成分析，並整合到醫師的報告流程。運算在院內完成，影像不必離開醫院網路，資料流向更清楚。",
         challenge="影像檔案大，送到外部運算耗時，也增加資料管理與稽核的負擔。",
         solution="院內工作站（[[TK: 型號]]）從影像系統取得檢查影像，在本地執行分析模型，結果寫回報告系統供醫師確認。",
         gains=["影像分析在院內完成", "結果直接進入報告流程", "資料流向清楚、便於管理"],
         tags=["影像設備", "分析模型", "報告系統"],
         up=("report", "院內影像系統", "LAN"),
         periph=[("scan", "影像設備", "LAN"), ("display", "診斷螢幕", "DP"),
                 ("report", "報告系統", "LAN")],
         keys=[("scan", "影像本地分析"), ("report", "整合報告流程"), ("display", "高解析顯示"), ("lock", "資料留在院內")]),
]
S = {s["no"]: s for s in STORIES}


# ----------------------------------------------------------------- SVG architecture diagram
def _w(text, size):
    return sum(size * (1.0 if ord(c) > 255 else .58) for c in text)


def _node(cx, cy, ic, r=13):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="{BLUE}" stroke-width="1.2"/>'
            f'<svg x="{cx - 8}" y="{cy - 8}" width="16" height="16" viewBox="0 0 24 24" fill="none" '
            f'stroke="{BLUE}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[ic]}</svg>')


def _pill(cx, cy, label):
    w = max(24, _w(label, 7.5) + 10)
    return (f'<rect x="{cx - w / 2:.1f}" y="{cy - 5.5}" width="{w:.1f}" height="11" rx="5.5" fill="#fff" '
            f'stroke="{BLUE_L}" stroke-width=".8"/>'
            f'<text x="{cx}" y="{cy + 2.6}" font-size="7.5" font-weight="700" fill="{BLUE_L}" text-anchor="middle" '
            f'font-family="Archivo, Noto Sans TC, sans-serif">{esc(label)}</text>')


def arch_svg(s, k=1.0):
    """Hub-and-spoke diagram. k stretches the vertical spacing so a taller panel is filled."""
    W = 260
    y_up = 22 * k
    y_dev = 60 * k
    y_bus = y_dev + 36 + 20 * k
    y_node = y_bus + 45 * k
    H = y_node + 40
    up_ic, up_label, up_if = s["up"]
    out = [f'<svg class="d" viewBox="0 0 {W} {H:.0f}" preserveAspectRatio="xMidYMid meet" aria-label="系統架構示意">']
    # upstream system
    out.append(f'<line x1="130" y1="{y_up + 13:.1f}" x2="130" y2="{y_dev:.1f}" stroke="{BLUE}" stroke-width="1.2"/>')
    out.append(_node(130, y_up, up_ic))
    out.append(f'<text x="149" y="{y_up + 3.5:.1f}" font-size="9.5" font-weight="700" fill="{INK}">{esc(up_label)}</text>')
    out.append(_pill(130, (y_up + 13 + y_dev) / 2, up_if))
    # edge device
    out.append(f'<rect x="68" y="{y_dev:.1f}" width="124" height="36" rx="3" fill="{BLUE}"/>')
    out.append(f'<svg x="76" y="{y_dev + 8:.1f}" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" '
               f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS["chip"]}</svg>')
    out.append(f'<text x="102" y="{y_dev + 14.5:.1f}" font-size="7.5" fill="#CFE0F3">邊緣運算主機</text>')
    out.append(f'<text x="102" y="{y_dev + 28.5:.1f}" font-size="10" font-weight="800" fill="#fff" '
               'font-family="Archivo, Noto Sans TC, sans-serif">[[TK: 型號]]</text>')
    # bus to peripherals
    n = len(s["periph"])
    xs = [30 + i * (W - 60) / (n - 1) for i in range(n)]
    out.append(f'<line x1="130" y1="{y_dev + 36:.1f}" x2="130" y2="{y_bus:.1f}" stroke="{BLUE}" stroke-width="1.2"/>')
    out.append(f'<line x1="{xs[0]:.1f}" y1="{y_bus:.1f}" x2="{xs[-1]:.1f}" y2="{y_bus:.1f}" stroke="{BLUE}" stroke-width="1.2"/>')
    for x, (ic, label, iface) in zip(xs, s["periph"]):
        out.append(f'<line x1="{x:.1f}" y1="{y_bus:.1f}" x2="{x:.1f}" y2="{y_node - 13:.1f}" stroke="{BLUE}" stroke-width="1.2"/>')
        out.append(_pill(x, (y_bus + y_node - 13) / 2, iface))
        out.append(_node(x, y_node, ic))
        out.append(f'<text x="{x:.1f}" y="{y_node + 27:.1f}" font-size="9" font-weight="700" fill="{INK}" text-anchor="middle">{esc(label)}</text>')
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------- page parts
def head(on):
    cells = "".join(f'<i class="{"on" if n in on else ""}">{n:02d}</i>' for n in range(1, 9))
    return (f'<div class="abs head"><img class="logo-s" src="img/logo-trim.png" alt="">'
            f'<span class="doc">應用案例<em>Application Stories</em></span>'
            f'<div class="progress">{cells}</div></div>')


def foot(page, left):
    return f'<div class="abs foot"><span>{left}</span><span><b>{page:02d}</b> / 06</span></div>'


def pic(s, solo):
    if s.get("photo"):
        src, cap = s["photo"]
        return f'<div class="pic"><img src="{src}" alt="{cap}"><span class="cap">{cap}</span></div>'
    # vector scene panel: rings, large icon and three tags
    if solo:
        big, r1, r2 = 34, 52, 74
        chips = [("8%", "10%"), ("54%", "20%"), ("12%", "76%")]
    else:
        big, r1, r2 = 22, 34, 48
        chips = [("6%", "9%"), ("50%", "22%"), ("10%", "70%")]
    rings = "".join(
        f'<div class="ring" style="width:{d}mm;height:{d}mm;left:calc(50% - {d / 2}mm);top:calc(50% - {d / 2}mm)"></div>'
        for d in (r1, r2))
    tags = "".join(
        f'<span class="chip" style="left:{x};top:{y}">{t}</span>' for (x, y), t in zip(chips, s["tags"]))
    return (f'<div class="pic illus">{rings}'
            f'<div class="big" style="width:{big}mm;height:{big}mm;left:calc(50% - {big / 2}mm);top:calc(50% - {big / 2}mm)">{icon(s["ic"])}</div>'
            f'{tags}<span class="cap">[[TK: 情境照片]]</span></div>')


def cat(s):
    return (f'<div class="cat"><b>{s["no"]:02d}</b><span>{s["zh"]}</span>'
            f'<span class="en">{esc(s["en"])}</span></div>')


def sec(label_en, label_zh, body):
    return f'<div class="sec"><span class="lbl">{label_en}<i>{label_zh}</i></span>{body}</div>'


def gains(s):
    return "<ul>" + "".join(f"<li>{g}</li>" for g in s["gains"]) + "</ul>"


def arch(s, k=1.0):
    return (f'<div class="arch"><div class="arch-h">系統架構示意<span>System Architecture</span></div>'
            f'{arch_svg(s, k)}</div>')


def solo_page(no, page):
    s = S[no]
    keys = "".join(f'<div class="key"><div class="ic">{icon(ic)}</div><span>{t}</span></div>' for ic, t in s["keys"])
    return f"""
<section class="page solo">
  <div class="trim">
    {head([no])}
    <div class="abs hero">
      {pic(s, True)}
      <div class="txt">{cat(s)}<h2>{s["title"]}</h2><p>{s["intro"]}</p><div class="num" aria-hidden="true">{no:02d}</div></div>
    </div>
    <div class="abs body">
      <div class="col">
        {sec("Challenge", "挑戰", f"<p>{s['challenge']}</p>")}
        {sec("Solution", "方案", f"<p>{s['solution']}</p>")}
        {sec("Benefits", "效益", gains(s))}
      </div>
      {arch(s, 1.55)}
    </div>
    <div class="abs keys">
      <div><div class="kh">需求重點</div><div class="kg">{keys}</div></div>
      <figure class="qr"><img src="img/qr/sample-{no:02d}.png" alt="示意 QR"><figcaption>了解更多（示意）</figcaption></figure>
    </div>
    {foot(page, f"應用案例｜{s['zh']}")}
  </div>
</section>"""


def duo_story(s):
    return f"""
      <article class="story">
        <div class="hero">
          {pic(s, False)}
          <div class="txt">{cat(s)}<h2>{s["title"]}</h2><p>{s["intro"]}</p></div>
        </div>
        <div class="lower">
          <div class="col">
            {sec("Solution", "方案", f"<p>{s['solution']}</p>")}
            {sec("Benefits", "效益", gains(s))}
            <div class="more"><figure class="qr"><img src="img/qr/sample-{s['no']:02d}.png" alt="示意 QR"></figure>
              <p>掃描了解更多<br>（示意 QR）</p></div>
          </div>
          {arch(s)}
        </div>
      </article>"""


def duo_page(a, b, page):
    return f"""
<section class="page duo">
  <div class="trim">
    {head([a, b])}
    <div class="abs stack">{duo_story(S[a])}{duo_story(S[b])}
    </div>
    {foot(page, f"應用案例｜{S[a]['zh']}　·　{S[b]['zh']}")}
  </div>
</section>"""


def build():
    body = (solo_page(1, 1) + duo_page(2, 3, 2) + solo_page(4, 3)
            + duo_page(5, 6, 4) + solo_page(7, 5) + solo_page(8, 6))
    doc = f"""<!doctype html>
<!-- Edge AI 應用案例 · 草稿 v0.4 · 由 build.py 生成；請改 build.py 後重新生成。 -->
<html data-size="A4" lang="zh-Hant">
<head>
<meta charset="utf-8">
<title>Edge AI 應用案例 — 草稿</title>
<link rel="stylesheet" href="fonts/fonts.css">
<link rel="stylesheet" href="css/app.css">
</head>
<body>{body}
</body>
</html>
"""
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)


if __name__ == "__main__":
    build()
    print("wrote index.html")
