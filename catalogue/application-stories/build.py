"""Build the ARK-1252 Success Stories: A4 portrait, 6 pages, two stories per page, 12 stories.

Style: Advantech_Success_Stories_A4 (Arial, navy cards, blue headings, logo footer).
Layout: Edge AI Solutions eBook success-story pages (photo band, SOLUTIONS / BENEFITS bars,
architecture diagram with the product in the middle and interface labels on every link).
The Notes area is replaced by one QR per story.

All copy lives in this file; nothing is read from external data sheets. Stories are application
scenarios built on the ARK-1252 front I/O visible in the product photo (3x LAN, 7x USB, Type-C,
HDMI, DP, DIO, line-out, mic). They are not named customer cases and claim no CPU or AI figures.
Scene photos come from the user's reference files and are for layout only; three stories use a
placeholder background marked [[TK: scene photo]]. QR codes encode plain text, not URLs.

    python3 build.py              # writes index.html
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HEAD, MODEL, TEXT, GREY, LINE, CIRCLE = "#0069A8", "#004E95", "#333A40", "#5F6B76", "#7DB9E0", "#DCEFFB"

ICONS = {
    "camera": '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.2"/>',
    "cloud": '<path d="M7 18h10a4 4 0 0 0 .6-8A6 6 0 0 0 6 9.5 4.3 4.3 0 0 0 7 18z"/>',
    "server": '<rect x="4" y="4" width="16" height="6" rx="1"/><rect x="4" y="14" width="16" height="6" rx="1"/><path d="M8 7h.01M8 17h.01"/>',
    "motor": '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 5v3M12 16v3M5 12h3M16 12h3"/>',
    "display": '<rect x="3" y="4" width="18" height="12" rx="1"/><path d="M12 16v4M8 20h8"/>',
    "portrait": '<rect x="7" y="2" width="10" height="16" rx="1"/><path d="M12 18v3M9 21h6"/>',
    "barcode": '<path d="M4 6v12M7 6v12M10 6v12M14 6v12M16 6v12M20 6v12"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="1"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "speaker": '<path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    "touch": '<path d="M9 11V5a1.5 1.5 0 0 1 3 0v5"/><path d="M12 10V9a1.5 1.5 0 0 1 3 0v2"/><path d="M15 11a1.5 1.5 0 0 1 3 0v3a6 6 0 0 1-6 6h-1a5 5 0 0 1-4-2l-3-4a1.5 1.5 0 0 1 2.3-2L9 14"/>',
    "card": '<rect x="3" y="6" width="18" height="12" rx="1.5"/><path d="M3 10h18M7 15h4"/>',
    "printer": '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="1"/><path d="M7 14h10v7H7z"/>',
    "light": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
    "sensor": '<circle cx="12" cy="12" r="2"/><path d="M8 8a5.5 5.5 0 0 0 0 8M16 8a5.5 5.5 0 0 1 0 8M5 5a9.9 9.9 0 0 0 0 14M19 5a9.9 9.9 0 0 1 0 14"/>',
    "solar": '<path d="M3 18 6 8h12l3 10z"/><path d="M4.5 13h15M9 8l-1 10M15 8l1 10"/>',
    "robot": '<path d="M4 21h8"/><path d="M8 21v-4"/><circle cx="8" cy="15" r="2"/><path d="M9.5 13.5 14 8"/><circle cx="15" cy="7" r="1.6"/><path d="M16.5 6.5 20 4"/><path d="M20 4l1 3M20 4l-3-.5"/>',
    "door": '<path d="M6 21V4h10v17"/><path d="M3 21h18"/><path d="M13 12h.01"/>',
    "gate": '<path d="M4 20V8M4 10h16"/><path d="M8 10l2-2M12 10l2-2M16 10l2-2"/><path d="M2 20h5"/>',
}

STORIES = {
    1: dict(cat="Factory automation", title="Checking every part<br>at line speed",
            intro="Parts pass the inspection station every few seconds. Each one must be checked, and bad parts pushed off the line before packing.",
            solution="Two line cameras and the MES link use the three LAN ports of the <b>ARK-1252</b>. Its <b>DIO port</b> triggers the reject gate.",
            benefits=["Cameras, reject gate and plant network on <b>one box</b>", "<b>No add-on cards</b> for networking or I/O"],
            photo="01", role="Inspection PC", up=("server", "MES", "LAN"),
            periph=[("camera", "Camera 1", "LAN"), ("camera", "Camera 2", "LAN"), ("motor", "Reject gate", "DIO"), ("display", "Operator HMI", "HDMI")]),
    2: dict(cat="Semiconductors", title="Confirming the carrier<br>before the tool opens",
            intro="Before a tool loads wafers, it must confirm that the right carrier sits on the load port, the right way round.",
            solution="A barcode reader and a camera connect to the <b>ARK-1252</b> over USB. <b>DIO</b> releases the tool interlock only after a match.",
            benefits=["<b>Wrong carriers are stopped</b> at the load port", "Spare ports for a status screen at the tool"],
            photo="02", role="Load-port check", up=("server", "Host system", "LAN"),
            periph=[("barcode", "Barcode reader", "USB"), ("camera", "Camera", "USB"), ("lock", "Tool interlock", "DIO"), ("display", "Status screen", "HDMI")]),
    3: dict(cat="Digital signage", title="Two screens<br>from one player",
            intro="Each mall entrance has a landscape screen and a portrait poster. Both need fresh content from one central server.",
            solution="The <b>ARK-1252</b> drives both screens from its <b>HDMI and DP</b> ports and pulls content over LAN.",
            benefits=["<b>One player per entrance</b> instead of two", "<b>Fanless</b>, so it runs quietly beside shoppers"],
            photo="03", role="Media player", up=("server", "Content server", "LAN"),
            periph=[("display", "Landscape screen", "HDMI"), ("portrait", "Portrait poster", "DP"), ("speaker", "Speaker", "Audio")]),
    4: dict(cat="Self-service", title="One computer<br>for the whole kiosk",
            intro="A self-service kiosk needs a touch screen, a card reader and a receipt printer, all inside a small cabinet.",
            solution="Touch panel, card reader and printer share the <b>seven USB ports</b> of the <b>ARK-1252</b>. HDMI drives the screen.",
            benefits=["Spare USB for a <b>scanner or camera</b> later", "<b>Audio out</b> for spoken prompts"],
            photo=None, role="Kiosk PC", up=("server", "Back office", "LAN"),
            periph=[("touch", "Touch screen", "HDMI"), ("card", "Card reader", "USB"), ("printer", "Receipt printer", "USB"), ("speaker", "Speaker", "Audio")]),
    5: dict(cat="Transportation", title="Departures and<br>announcements at each bay",
            intro="A bus terminal shows departures on two screens per bay and announces boarding over the bay speakers.",
            solution="One <b>ARK-1252</b> per bay: <b>HDMI and DP</b> feed the screens, line-out feeds the speakers.",
            benefits=["<b>Screens and audio</b> from one box per bay", "Content updated over the terminal network"],
            photo="05", crop="background-size:165% auto;background-position:100% 100%;", role="Bay display PC", up=("server", "Timetable server", "LAN"),
            periph=[("display", "Departures", "HDMI"), ("display", "Bay screen", "DP"), ("speaker", "PA speaker", "Audio")]),
    6: dict(cat="Traffic", title="Vehicle counts without<br>streaming every camera",
            intro="A city wants vehicle counts from a busy junction without sending every video stream to the control center.",
            solution="Junction cameras connect to an <b>ARK-1252</b> in the roadside cabinet. <b>Only the counts</b> go upstream.",
            benefits=["<b>Less network load</b> on the city link", "DIO watches the <b>cabinet door</b>"],
            photo="06", role="Roadside PC", up=("server", "Traffic center", "LAN"),
            periph=[("camera", "Camera 1", "LAN"), ("camera", "Camera 2", "LAN"), ("door", "Cabinet door", "DIO")]),
    7: dict(cat="Solar energy", title="Three networks<br>in one cabinet",
            intro="A solar site keeps inverters, security cameras and the uplink to the office on separate networks.",
            solution="The <b>ARK-1252</b> gives each network <b>its own LAN port</b> and reads the alarm contact through DIO.",
            benefits=["<b>Plant data stays apart</b> from camera traffic", "One fanless box in the field cabinet"],
            photo="07", role="Site gateway", up=("server", "Office link", "LAN"),
            periph=[("solar", "Inverters", "LAN"), ("camera", "Site cameras", "LAN"), ("light", "Alarm contact", "DIO")]),
    8: dict(cat="Fuel retail", title="Watching an unattended<br>fuel station",
            intro="At night the station runs without staff. If something looks wrong at a pump, the system must warn the driver at once.",
            solution="Pump cameras connect over LAN. The <b>ARK-1252</b> switches the alarm light through <b>DIO</b> and speaks through line-out.",
            benefits=["<b>Video, alarm and voice</b> from one box", "<b>Fanless</b> for the dusty forecourt"],
            photo="08", role="Station PC", up=("server", "Monitoring center", "LAN"),
            periph=[("camera", "Pump camera 1", "LAN"), ("camera", "Pump camera 2", "LAN"), ("light", "Alarm light", "DIO"), ("speaker", "Speaker", "Audio")]),
    9: dict(cat="Worker safety", title="Warnings at the machine,<br>not after the shift",
            intro="Operators must wear gloves and helmets near the press. A warning has to come the moment someone does not.",
            solution="A camera feeds the <b>ARK-1252</b>. When gear is missing, its <b>DIO port</b> switches on the warning light.",
            benefits=["Staff are <b>warned on the spot</b>", "Each event is <b>logged</b> for review"],
            photo="09", role="Safety PC", up=("server", "Safety log", "LAN"),
            periph=[("camera", "Machine camera", "LAN"), ("light", "Warning light", "DIO"), ("speaker", "Speaker", "Audio"), ("display", "Operator HMI", "HDMI")]),
    10: dict(cat="Access control", title="Visitor sign-in<br>at the lobby kiosk",
             intro="Visitors sign in at a lobby kiosk that scans an ID, takes a photo and prints a badge before the gate opens.",
             solution="ID scanner, camera and badge printer run on USB. The <b>ARK-1252</b> opens the gate through <b>DIO</b>.",
             benefits=["<b>Sign-in, badge and gate</b> on one computer", "Visitor records go to the host system"],
             photo=None, role="Check-in PC", up=("server", "Visitor system", "LAN"),
             periph=[("card", "ID scanner", "USB"), ("camera", "Camera", "USB"), ("printer", "Badge printer", "USB"), ("gate", "Gate", "DIO")]),
    11: dict(cat="Robotics", title="Vision and motion<br>on separate networks",
             intro="Items arrive on a conveyor in any position. A camera finds each one so a robot arm can pick it in time.",
             solution="The <b>ARK-1252</b> reads the camera on one LAN port and sends pick positions to the robot on <b>another</b>.",
             benefits=["<b>Image traffic stays off</b> the robot network", "DIO reads the cell's <b>safety door</b>"],
             photo="11", role="Vision PC", up=("server", "Line control", "LAN"),
             periph=[("camera", "Vision camera", "LAN"), ("robot", "Robot controller", "LAN"), ("door", "Safety door", "DIO")]),
    12: dict(cat="Mobile robots", title="A small computer that<br>rides on the robot",
             intro="A mobile robot carries a lidar, a camera and a status screen around a dusty warehouse.",
             solution="Lidar and camera connect over LAN and USB. The <b>ARK-1252</b> sends drive commands to the <b>motor controller</b>.",
             benefits=["<b>No fan to clog</b> with warehouse dust", "Enough ports for <b>every sensor</b>"],
             photo=None, role="Onboard PC", up=("server", "Fleet manager", "LAN"),
             periph=[("sensor", "Lidar", "LAN"), ("camera", "Camera", "USB"), ("motor", "Motor controller", "LAN"), ("display", "Status screen", "HDMI")]),
}

# page: (theme, stories, photo side). Photos sit on the outer edge of each spread.
PAGES = [
    ("Machine vision", (1, 2), "pl"),
    ("Smart retail", (3, 4), "pr"),
    ("Transportation", (5, 6), "pl"),
    ("Energy", (7, 8), "pr"),
    ("Safety & security", (9, 10), "pl"),
    ("Robotics", (11, 12), "pr"),
]


def esc(s):
    return html.escape(s, quote=False)


def plain(s):
    return s.replace("<br>", " ").replace("<b>", "").replace("</b>", "")


# ----------------------------------------------------------------- architecture diagram
def _w(text, size):
    return sum(size * (.62 if c.isupper() or c.isdigit() else .52) for c in text)


def _circle(cx, cy, ic, r=11):
    return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{CIRCLE}"/>'
            f'<svg x="{cx - 7.5:.1f}" y="{cy - 7.5:.1f}" width="15" height="15" viewBox="0 0 24 24" fill="none" '
            f'stroke="{HEAD}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[ic]}</svg>')


def _pill(cx, cy, label):
    w = max(20, _w(label, 6.8) + 8)
    return (f'<rect x="{cx - w / 2:.1f}" y="{cy - 4.6:.1f}" width="{w:.1f}" height="9.2" rx="4.6" fill="{LINE}"/>'
            f'<text x="{cx:.1f}" y="{cy + 2.4:.1f}" font-size="6.8" font-weight="700" fill="#fff" text-anchor="middle">{esc(label)}</text>')


def diagram(s):
    W, H = 260, 134
    px, pw, ph = 88, 76, 44          # product centre x, image width, height
    out = [f'<svg class="diag" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" '
           f'aria-label="ARK-1252 system diagram">']
    # upstream system to the right of the product
    ic, label, iface = s["up"]
    out.append(f'<line x1="{px + pw / 2 + 2}" y1="22" x2="206" y2="22" stroke="{LINE}" stroke-width="1.2"/>')
    out.append(_pill(166, 22, iface))
    out.append(_circle(218, 22, ic, 12))
    out.append(f'<text x="218" y="45" font-size="8" font-weight="700" fill="{TEXT}" text-anchor="middle">{esc(label)}</text>')
    # product photo, model, role
    out.append(f'<image href="img/ark1252.png" x="{px - pw / 2}" y="1" width="{pw}" height="{ph}" preserveAspectRatio="xMidYMid meet"/>')
    out.append(f'<text x="{px}" y="54" font-size="10" font-weight="700" fill="{HEAD}" text-anchor="middle">ARK-1252</text>')
    out.append(f'<text x="{px}" y="63" font-size="7" fill="{GREY}" text-anchor="middle" letter-spacing=".3">{esc(s["role"])}</text>')
    # bus to peripherals
    n = len(s["periph"])
    xs = [45, 130, 215] if n == 3 else [36 + i * (186 / (n - 1)) for i in range(n)]
    bus = 76
    out.append(f'<line x1="{px}" y1="67" x2="{px}" y2="{bus}" stroke="{LINE}" stroke-width="1.2"/>')
    out.append(f'<line x1="{min(xs + [px]):.1f}" y1="{bus}" x2="{max(xs + [px]):.1f}" y2="{bus}" stroke="{LINE}" stroke-width="1.2"/>')
    for x, (ic, label, iface) in zip(xs, s["periph"]):
        out.append(f'<line x1="{x:.1f}" y1="{bus}" x2="{x:.1f}" y2="98" stroke="{LINE}" stroke-width="1.2"/>')
        out.append(_pill(x, 88, iface))
        out.append(_circle(x, 108, ic))
        out.append(f'<text x="{x:.1f}" y="129" font-size="8" font-weight="700" fill="{TEXT}" text-anchor="middle">{esc(label)}</text>')
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------- page parts
def card(no, s, side):
    if s["photo"]:
        photo = f'<div class="photo" style="background-image:url(img/scenes/{s["photo"]}.jpg);{s.get("crop", "")}"></div>'
        tk = ""
    else:
        photo = '<div class="photo" style="background-image:url(img/scenes/fpo.jpg)"></div>'
        tk = '<span class="tk">[[TK: scene photo]]</span>'
    return f"""
      <div class="card {side}">
        {photo}<div class="fade"></div>{tk}
        <div class="ctext">
          <div class="lab"><b>{no:02d}</b><i></i><span>{esc(s["cat"])}</span></div>
          <h3>{s["title"]}</h3>
          <p>{esc(s["intro"])}</p>
        </div>
      </div>"""


def story(no, top, side):
    s = STORIES[no]
    bens = "".join(f"<li>{b}</li>" for b in s["benefits"])
    return f"""
    <section class="abs story" style="top:{top}mm">{card(no, s, side)}
      <div class="lower">
        <div>
          <div class="sol"><span class="bar">SOLUTIONS</span><p>{s["solution"]}</p></div>
          <div class="ben"><span class="bar">BENEFITS</span><ul>{bens}</ul></div>
        </div>
        {diagram(s)}
      </div>
    </section>"""


def more(a, b):
    def item(no):
        return (f'<div class="item"><img src="img/qr/story-{no:02d}.png" alt="Sample QR for story {no:02d}">'
                f'<div><b><em>{no:02d}</em>{esc(plain(STORIES[no]["title"]))}</b>'
                f'<span>Scan for the full story (sample QR, no link yet)</span></div></div>')
    return f"""
    <div class="abs more">
      <h4>Learn more</h4>
      <div class="row">{item(a)}{item(b)}</div>
    </div>"""


RULE = ('<svg class="abs prule" viewBox="0 0 179 5.5" preserveAspectRatio="none">'
        '<polyline points="0,4.9 67.6,4.9 71.6,0.5 179,0.5" fill="none" stroke="#55A4CD" stroke-width=".35"/></svg>')


def page(i, theme, pair, side):
    a, b = pair
    return f"""
<div class="page">
  <h1 class="abs ptitle">Success Stories</h1>
  <div class="abs ptheme">{esc(theme)}</div>
  {RULE}
  {story(a, 30, side)}
  {story(b, 135, side)}
  {more(a, b)}
  <img class="abs flogo" src="img/logo-trim.png" alt="ADVANTECH">
  <div class="abs fcredit">Scene images from Advantech reference materials, for layout only</div>
  <div class="abs fnum">{i:02d}</div>
</div>"""


def build():
    body = "".join(page(i, *p) for i, p in enumerate(PAGES, start=1))
    doc = f"""<!doctype html>
<!-- ARK-1252 Success Stories · draft v0.5 · generated by build.py; edit build.py and rebuild. -->
<html data-size="A4" lang="en">
<head>
<meta charset="utf-8">
<title>ARK-1252 Success Stories — draft</title>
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
