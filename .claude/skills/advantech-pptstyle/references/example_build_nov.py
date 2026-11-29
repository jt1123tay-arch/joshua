"""REFERENCE ONLY: the November 2026 build script. Paths point to a past session scratchpad;
copy the patterns (set_paras, motif_shape, hero_bands, web_card, flag_tile, count-up, fix_plot bands,
punctuation split, VI logo move) rather than running it as-is."""
import copy, re, sys
sys.path.insert(0, '/tmp/claude-0/-home-user-joshua/f46f4952-f391-57df-b5d6-f1d0759cd349/scratchpad')
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Inches, Pt
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from data_nov import compute, num

SRC = '/tmp/claude-0/-home-user-joshua/f46f4952-f391-57df-b5d6-f1d0759cd349/scratchpad/ppt/in.pptx'
OUT = '/home/user/joshua/ISG2_20261126_NOV_Monthly_Report_EN.pptx'
NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}
P = '{%s}' % NS['p']
BLUE, ORANGE, GRAY = RGBColor(0x00, 0x42, 0x80), RGBColor(0xF3, 0x98, 0x00), RGBColor(0x9A, 0xA0, 0xA6)

D = compute()
pg, isg, non, L = D['page'], D['isg'], D['non'], D['lines']
f0 = lambda v: f'{v:,.0f}'
f1 = lambda v: f'{v:,.1f}'
pc1 = lambda v: f'{v*100:.1f}%'
pc2 = lambda v: f'{v*100:.2f}%'

prs = Presentation(SRC)
S = {i + 1: s for i, s in enumerate(prs.slides)}


def sh(slide, sid):
    for x in slide.shapes:
        if x.shape_id == sid:
            return x
    raise KeyError(sid)


def set_paras(shape, paras):
    tf = shape.text_frame
    for pa, texts in zip(tf.paragraphs, paras):
        if isinstance(texts, str):
            texts = [texts]
        runs = pa.runs
        if not runs:
            r = pa.add_run(); r.text = ''.join(texts); continue
        for i, r in enumerate(runs):
            r.text = texts[i] if i < len(texts) else ''
        if len(texts) > len(runs):
            runs[-1].text += ''.join(texts[len(runs):])


def one_line(shape):
    """drop all paragraphs after the first"""
    ps = shape.text_frame._txBody.findall('{%s}p' % NS['a'])
    for pe in ps[1:]:
        pe.getparent().remove(pe)


def solid_text(shape, text, rgb='243C50'):
    pa = shape.text_frame.paragraphs[0]
    runs = pa.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    for al in runs[0]._r.iter('{%s}alpha' % NS['a']):
        al.getparent().remove(al)
    runs[0].font.color.rgb = RGBColor.from_string(rgb)


def fit_picture(slide, path, x, y, w, h, name):
    from PIL import Image
    iw, ih = Image.open(path).size
    sc = min(w / iw, h / ih)
    pw, ph = iw * sc, ih * sc
    pic = slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    pic.name = name
    return pic


def set_cell(cell, text):
    pa = cell.text_frame.paragraphs[0]
    runs = pa.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r.text = ''
    else:
        pa.add_run().text = text


def delete(slide, ids):
    for x in list(slide.shapes):
        if x.shape_id in ids:
            x._element.getparent().remove(x._element)


def next_id(slide):
    return max(int(e.get('id')) for e in slide._element.iter(P + 'cNvPr')) + 1


def clone_shape(slide, shape, left=None, top=None, width=None, height=None):
    el = copy.deepcopy(shape._element)
    slide.shapes._spTree.append(el)
    el.find('.//' + P + 'cNvPr').set('id', str(next_id(slide) ))
    new = slide.shapes[-1]
    if left is not None: new.left = Inches(left)
    if top is not None: new.top = Inches(top)
    if width is not None: new.width = Inches(width)
    if height is not None: new.height = Inches(height)
    return new


def textbox(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT):
    """paras: list of (text, size, bold, RGB)"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, (t, sz, b, col) in enumerate(paras):
        pa = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pa.alignment = align
        r = pa.add_run(); r.text = t
        r.font.size = Pt(sz); r.font.bold = b; r.font.name = 'Noto Sans TC'; r.font.color.rgb = col
    return tb


SHOTS = '/tmp/claude-0/-home-user-joshua/f46f4952-f391-57df-b5d6-f1d0759cd349/scratchpad/shots_img/'


def shot(slide, x, y, w, h, name, url, label, pid):
    import os
    f = SHOTS + re.sub(r'[^0-9A-Za-z]', '_', pid) + '.png'
    if not os.path.exists(f):
        return placeholder(slide, x, y, w, h, name, url, label)
    pic = fit_picture(slide, f, x, y, w, h, name)
    pic.line.color.rgb = RGBColor(0xD9, 0xD9, 0xD9); pic.line.width = Pt(0.5)
    pic.click_action.hyperlink.address = url
    return pic


def placeholder(slide, x, y, w, h, name, url, label):
    r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.name = name
    r.fill.solid(); r.fill.fore_color.rgb = RGBColor(0xF5, 0xF7, 0xFA)
    r.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF); r.line.width = Pt(0.75)
    r.line.dash_style = 4  # dash
    r.shadow.inherit = False
    tf = r.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, (t, sz, b) in enumerate([('Post screenshot', 10, True), (label, 9, False)]):
        pa = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pa.alignment = PP_ALIGN.CENTER
        rr = pa.add_run(); rr.text = t
        rr.font.size = Pt(sz); rr.font.bold = b; rr.font.name = 'Noto Sans TC'
        rr.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
        if i == 1:
            rr.hyperlink.address = url
    return r


# ------------------------------------------------------------ timing helpers
class T:
    def __init__(s, start=5): s.n = start
    def id(s): s.n += 1; return s.n


def eff_set(t, spid, val, delay, preset_class, preset_id, node='withEffect', grp=0):
    return (f'<p:par><p:cTn id="{t.id()}" presetID="{preset_id}" presetClass="{preset_class}" presetSubtype="0" fill="hold" grpId="{grp}" nodeType="{node}">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr>'
            f'<p:cTn id="{t.id()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:to><p:strVal val="{val}"/></p:to></p:set></p:childTnLst></p:cTn></p:par>')


def eff_wipe_left(t, spid, delay, dur, node='withEffect'):
    return (f'<p:par><p:cTn id="{t.id()}" presetID="22" presetClass="entr" presetSubtype="8" fill="hold" grpId="0" nodeType="{node}">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr>'
            f'<p:cTn id="{t.id()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:to><p:strVal val="visible"/></p:to></p:set><p:animEffect transition="in" filter="wipe(left)"><p:cBhvr>'
            f'<p:cTn id="{t.id()}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')


def eff_filter(t, spid, delay, dur, preset_id, subtype, filt, node='withEffect'):
    return (f'<p:par><p:cTn id="{t.id()}" presetID="{preset_id}" presetClass="entr" presetSubtype="{subtype}" decel="100000" fill="hold" grpId="0" nodeType="{node}">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr>'
            f'<p:cTn id="{t.id()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:to><p:strVal val="visible"/></p:to></p:set><p:animEffect transition="in" filter="{filt}"><p:cBhvr>'
            f'<p:cTn id="{t.id()}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')


def eff_fade(t, spid, delay, dur=600, node='withEffect'):
    return eff_filter(t, spid, delay, dur, 10, 0, 'fade', node)


def eff_wheel(t, spid, delay, dur=1400, node='withEffect'):
    return eff_filter(t, spid, delay, dur, 21, 1, 'wheel(1)', node)


def timing_xml(effects, bld_ids, graphic_ids=()):
    bld = ''.join(f'<p:bldP spid="{i}" grpId="0" animBg="1"/>' for i in bld_ids)
    bld += ''.join(f'<p:bldGraphic spid="{i}" grpId="0"><p:bldAsOne/></p:bldGraphic>' for i in graphic_ids)
    return (f'<p:timing xmlns:p="{NS["p"]}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            f'<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{"".join(effects)}</p:childTnLst></p:cTn></p:par>'
            f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
            f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
            f'<p:bldLst>{bld}</p:bldLst></p:timing>')


def replace_timing(slide, xml):
    el = slide._element
    old = el.find(P + 'timing')
    new = etree.fromstring(xml)
    if old is not None:
        old.addprevious(new); el.remove(old)
    else:
        # timing goes after clrMapOvr/transition
        anchor = el.find(P + 'transition')
        if anchor is None: anchor = el.find(P + 'clrMapOvr')
        anchor.addnext(new)


# ================================================================ COVER
s = S[1]
set_paras(sh(s, 3), ['November Marketing Report'])
set_paras(sh(s, 2), ["Highlights, ISG2 Performance, Short-Video IMC and December Actions"])

# ================================================================ SLIDE 3 -> Appendix B lead page: ISG2 overview
s = S[3]
set_paras(sh(s, 2), ['Appendix B · ISG2 overview']); sh(s, 2).width = Inches(3.1)
set_paras(sh(s, 3), [['ISG2 Reach Fell Below the Page Average',
                      'AIR and DS beat the Advantech page average; ARK, MIC and UNO trailed, and EPC had no posts']])
set_paras(sh(s, 15), ['2'])
imp_share = isg['imp'] / pg['imp']; post_share = isg['n'] / pg['n']
set_paras(sh(s, 18), [pc1(imp_share)]); set_paras(sh(s, 21), [pc1(post_share)])
for sid, v in ((17, imp_share), (20, post_share)):
    cd = CategoryChartData(number_format='0.0%'); cd.categories = ['v', 'rest']; cd.add_series('s', [round(v, 4), round(1 - v, 4)])
    sh(s, sid).chart.replace_data(cd)
ratio = isg['imp_pp'] / pg['imp_pp']
set_paras(sh(s, 23), [f'{ratio:.2f}×'])
set_paras(sh(s, 24), ['ISG2 impressions per post vs Advantech page', f'{f0(isg["imp_pp"])} vs {f0(pg["imp_pp"])} (Oct: 1.31×)'])
set_paras(sh(s, 30), ['Above page']); set_paras(sh(s, 32), ['Below page']); set_paras(sh(s, 36), ['Advantech page (baseline)'])
set_paras(sh(s, 14), [f'Source: Hootsuite posts table, exported 11/26; posts 11/1–11/25 GMT. Baseline = all {pg["n"]} page posts, ISG2 included. ISG2 = posts naming an ARK, EPC, MIC, UNO, AIR or DS model; '
                      'ARK-5355 + MIC-770 counts in both lines. Clicks include PDF page turns. Drivers: page 2; reactions and shares by line: next two pages.'])

order = ['AIR', 'DS', 'UNO', 'MIC', 'ARK', 'EPC']          # top -> bottom
cats = ['Advantech page (%d)' % pg['n'], 'ISG2 total (%d)' % isg['n']] + [f'{f} ({L[f]["n"]})' for f in reversed(order)]
chips = {k: sh(s, i).fill.fore_color.rgb for k, i in (('above', 29), ('below', 31), ('isg', 33), ('base', 35))}


def bar_chart(sid, vals_line, base_val, isg_val, nfmt, delay_top):
    ch = sh(s, sid).chart
    cd = CategoryChartData(number_format=nfmt); cd.categories = cats
    vals = [base_val, isg_val] + [vals_line[f] for f in reversed(order)]
    cd.add_series('v', vals)
    ch.replace_data(cd)
    ser = ch.plots[0].series[0]
    for i, v in enumerate(vals):
        pt = ser.points[i]
        pt.format.fill.solid()
        if i == 0: col = chips['base']
        elif i == 1: col = chips['isg']
        else: col = chips['above'] if (v is not None and v >= base_val) else chips['below']
        pt.format.fill.fore_color.rgb = col
    return len(vals)


n_cat = bar_chart(27, {f: (round(L[f]['imp_pp']) if L[f]['n'] else None) for f in order},
                  round(pg['imp_pp']), round(isg['imp_pp']), '#,##0', 350)
bar_chart(28, {f: (round(L[f]['ctr'], 4) if L[f]['n'] else None) for f in order},
          round(pg['ctr'], 4), round(isg['ctr'], 4), '0.0%', 500)

# chart build timing: extend categories 6,7 and re-stagger (top bar first)
tim = s._element.find(P + 'timing')
maxid = max(int(c.get('id')) for c in tim.iter(P + 'cTn'))
for spid, top_delay in (('27', 350), ('28', 500)):
    pars = []
    for par in tim.iter(P + 'par'):
        c = par.find(P + 'cTn')
        tg = par.find('.//' + P + 'spTgt')
        if c is not None and c.get('presetID') and tg is not None and tg.get('spid') == spid:
            ce = par.find('.//{%s}chart' % NS['a'])
            pars.append((int(ce.get('categoryIdx')), par))
    pars.sort(key=lambda x: x[0])
    last = pars[-1][1]
    for k in range(len(pars), n_cat):
        new = copy.deepcopy(pars[-1][1])
        for ce in new.iter('{%s}chart' % NS['a']):
            ce.set('categoryIdx', str(k))
        for c in new.iter(P + 'cTn'):
            maxid += 1; c.set('id', str(maxid))
        last.addnext(new); last = new; pars.append((k, new))
    for k, par in pars:
        par.find(P + 'cTn').find(P + 'stCondLst').find(P + 'cond').set('delay', str(top_delay + (n_cat - 1 - k) * 110))

# ================================================================ NEW SLIDE -> page 3: why ISG2 reach fell
import statistics as _st
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK
PDF_URNS = set(open('/tmp/claude-0/-home-user-joshua/f46f4952-f391-57df-b5d6-f1d0759cd349/scratchpad/pdf_urns.txt').read().split())
CUT = '2026-11-20'
allp = D['posts']; isgp = [r for r in allp if r['isg2']]
mean = lambda rs: sum(num(r['Impressions']) for r in rs) / len(rs)
p_old = [r for r in allp if r['Date (GMT)'][:10] < CUT]; p_new = [r for r in allp if r['Date (GMT)'][:10] >= CUT]
i_old = [r for r in isgp if r['Date (GMT)'][:10] < CUT]; i_new = [r for r in isgp if r['Date (GMT)'][:10] >= CUT]
w_old = len(p_old) / len(allp)
std_isg = w_old * mean(i_old) + (1 - w_old) * mean(i_new)
is_pdf = lambda r: r['LinkedIn Post URL'].split('/update/')[1] in PDF_URNS
pdfs = [r for r in isgp if is_pdf(r)]; imgs = [r for r in isgp if not is_pdf(r) and r['Post Type'] != 'Video']
ctr_of = lambda rs: sum(num(r['Clicks']) for r in rs) / sum(num(r['Impressions']) for r in rs)
share_new_isg = len(i_new) / len(isgp); share_new_pg = len(p_new) / len(allp)
per_day = {}
for r in isgp:
    per_day[int(r['Date (GMT)'][8:10])] = per_day.get(int(r['Date (GMT)'][8:10]), 0) + 1
busiest = max(per_day.items(), key=lambda kv: kv[1])
p_new_ex = [r for r in p_new if num(r['Impressions']) < 10000]

s3 = S[3]
s = prs.slides.add_slide(s3.slide_layout)
for ph in list(s.placeholders):
    ph._element.getparent().remove(ph._element)
def cp(sid, **kw):
    return clone_shape(s, sh(s3, sid), **kw)
_tag = cp(2); set_paras(_tag, ['NOV MKT Report']); _tag.width = Inches(1.85)
ttl = cp(3)
set_paras(ttl, [['Timing, Not Content, Cut ISG2 Reach',
                 f'ISG2 ran {isg["imp_pp"]/pg["imp_pp"]:.2f}× the page overall, {mean(i_old)/mean(p_old):.2f}× on posts with 7+ days; {len(i_new)} of {len(isgp)} came in the last 6 days']])
src_d = cp(14)
pgn = cp(15)
h1 = cp(25, left=1.11, top=2.5, width=3.6); set_paras(h1, ['Impressions per post by posting window'])
h2 = cp(25, left=5.05, top=2.5, width=4.0); set_paras(h2, ['ISG2 posts per day, November (GMT)'])

def style_chart(ch):
    ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(10.5); ch.font.name = 'Noto Sans TC'
    ch.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    va = ch.value_axis; va.visible = False; va.has_major_gridlines = False; va.minimum_scale = 0
    ca = ch.category_axis; ca.has_major_gridlines = False; ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.format.line.color.rgb = RGBColor(0xCB, 0xCB, 0xCB); ca.tick_labels.font.size = Pt(10.5)
    pl = ch.plots[0]; pl.has_data_labels = True
    dl = pl.data_labels; dl.font.size = Pt(10.5); dl.font.bold = True; dl.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A); dl.number_format_is_linked = False
    return pl, dl

# chart 1: windows x (ISG2, page)
cd = CategoryChartData(number_format='#,##0')
cd.categories = ['Under 7 days\n11/20–11/25', '7+ days live\n11/1–11/19']
cd.add_series('Advantech page', [round(mean(p_new)), round(mean(p_old))])
cd.add_series('ISG2', [round(mean(i_new)), round(mean(i_old))])
g1 = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(1.11), Inches(2.8), Inches(3.6), Inches(1.95), cd)
pl, dl = style_chart(g1.chart); dl.number_format = '#,##0'; dl.position = XL_LABEL_POSITION.OUTSIDE_END
pl.gap_width = 55; pl.overlap = -5
g1.chart.value_axis.maximum_scale = max(mean(p_new), mean(p_old), mean(i_new), mean(i_old)) * 1.3
for ser, col in zip(pl.series, (chips['base'], chips['isg'])):
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = col
c_isg = cp(33, left=1.11, top=4.86); l_isg = cp(34, left=1.31, top=4.83); set_paras(l_isg, ['ISG2'])
c_pg = cp(35, left=1.72, top=4.86); l_pg = cp(36, left=1.92, top=4.83, width=1.2); set_paras(l_pg, ['Advantech page'])
hero = cp(23, left=1.11, top=5.12); set_paras(hero, [f'{mean(i_old)/mean(p_old):.2f}×'])
hcap = cp(24, left=1.11, top=5.68); set_paras(hcap, ['ISG2 vs page, posts with 7+ days', f'{f0(mean(i_old))} vs {f0(mean(p_old))} (Oct: 1.31×)'])

# chart 2: ISG2 posts per day
days = list(range(1, 26))
cd = CategoryChartData(number_format='0'); cd.categories = [str(d_) for d_ in days]
vals = [per_day.get(d_) for d_ in days]
cd.add_series('posts', vals)
g2 = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(5.05), Inches(2.8), Inches(4.0), Inches(2.55), cd)
pl2, dl2 = style_chart(g2.chart); dl2.number_format = '0'; dl2.position = XL_LABEL_POSITION.OUTSIDE_END
pl2.gap_width = 45
g2.chart.category_axis.tick_labels.font.size = Pt(8)
dl2.font.size = Pt(9.5)
g2.chart.value_axis.maximum_scale = 5
ser = pl2.series[0]
for i_, d_ in enumerate(days):
    pt = ser.points[i_]; pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = ORANGE                       # orange = ISG2, same as the left chart
note = textbox(s, 5.05, 5.45, 4.0, 0.75, [(f'{len(i_new)} of {len(isgp)} ISG2 posts ({share_new_isg*100:.0f}%) went out 11/20–11/25, vs {share_new_pg*100:.0f}% of page posts; {busiest[1]} on 11/{busiest[0]} alone.', 10.5, False, RGBColor(0x4D, 0x4D, 0x4D))])

# ---- shared "under 7 days" band behind both charts (aqua), with fixed plot layouts so the band lines up
CN_ = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
def fix_plot(ch, x, y, w, h):
    pa = ch._chartSpace.find('.//' + CN_ + 'plotArea')
    for old in pa.findall(CN_ + 'layout'): pa.remove(old)
    lay = etree.SubElement(pa, CN_ + 'layout'); pa.remove(lay); pa.insert(0, lay)
    ml = etree.SubElement(lay, CN_ + 'manualLayout')
    for tag, val in (('layoutTarget', 'inner'), ('xMode', 'edge'), ('yMode', 'edge'), ('x', x), ('y', y), ('w', w), ('h', h)):
        etree.SubElement(ml, CN_ + tag).set('val', str(val))
    for sp_ in (ch._chartSpace.find(CN_ + 'spPr'), pa.find(CN_ + 'spPr')):
        pass
L1 = dict(x=0.30, y=0.04, w=0.62, h=0.92); fix_plot(g1.chart, **L1)
L2 = dict(x=0.02, y=0.10, w=0.96, h=0.78); fix_plot(g2.chart, **L2)
AQ = RGBColor(0xE1, 0xEE, 0xFA)
def band(x, y, w, h, nm):
    b_ = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    b_.name = nm; b_.fill.solid(); b_.fill.fore_color.rgb = AQ; b_.line.fill.background(); b_.shadow.inherit = False
    tree = s.shapes._spTree; tree.remove(b_._element); tree.insert(2, b_._element)
    return b_
# left chart: horizontal bars, category 0 (under 7 days) is the lower half of the plot
gx, gy, gw, gh = 1.11, 2.8, 3.6, 1.95
band(gx - 0.05, gy + gh * (L1['y'] + L1['h'] / 2), gw + 0.1, gh * L1['h'] / 2 + 0.02, 'Band under 7 days (left)')
# right chart: days 20-25 = categories 19..24
gx, gy, gw, gh = 5.05, 2.8, 4.0, 2.55
cw = gw * L2['w'] / 25
band(gx + gw * L2['x'] + 19 * cw, gy + 0.05, 6 * cw, gh * (L2['y'] + L2['h']) - 0.05 + 0.02, 'Band under 7 days (right)')
textbox(s, gx + gw * L2['x'] + 19 * cw, gy - 0.02, 6 * cw, 0.2, [('Under 7 days', 8, True, RGBColor(0x4D, 0x4D, 0x4D))], PP_ALIGN.CENTER)
c_bd = band(3.2, 4.86, 0.14, 0.14, 'Legend band'); tree_ = s.shapes._spTree; tree_.remove(c_bd._element); tree_.append(c_bd._element)
textbox(s, 3.4, 4.84, 1.4, 0.22, [('Under 7 days live', 9, False, RGBColor(0x4D, 0x4D, 0x4D))])

# reads
reads = [
    ('Older posts held up', f'Posts with 7+ days ran {mean(i_old)/mean(p_old):.2f}× the page, close to October’s 1.31×', BLUE),
    ('Timing explains the gap', f'With the page’s posting mix, ISG2 would average about {f0(std_isg)} per post, {std_isg/pg["imp_pp"]:.2f}× the page', BLUE),
    ('PDFs trade reach for clicks', f'{len(pdfs)} PDF posts: {ctr_of(pdfs)*100:.1f}% CTR vs {ctr_of(imgs)*100:.1f}% for images, but {f0(mean(pdfs))} vs {f0(mean(imgs))} impressions per post', BLUE),
    ('Next steps', 'About 5 ISG2 posts a week, no more than 2 a day; pick PDFs when clicks matter more than reach', ORANGE),
]
read_boxes = []
for k_, (hd, bd, col) in enumerate(reads):
    read_boxes.append(textbox(s, 9.4, 2.5 + k_ * 0.95, 2.8, 0.88, [(hd, 11.5, True, col), (bd, 9.5, False, RGBColor(0x4D, 0x4D, 0x4D))]))
set_paras(src_d, [f'Source: Hootsuite export 11/26; {pg["n"]} page posts, {isg["n"]} ISG2 (line detail: Appendix B). Split at 11/20, under 7 days to accumulate. '
                  f'Mix-adjusted = window averages weighted {w_old*100:.0f}/{(1-w_old)*100:.0f} like the page. Without the 10,687-impression GBLM post, the page’s 11/20–11/25 average is {f0(mean(p_new_ex))}. Small samples.'])

# animation: bars by category, hero, columns rising day by day, notes, reads
t = T(); eff = []
def eff_chart_cat(spid, cat, delay, dur, subtype, filt):
    return (f'<p:par><p:cTn id="{t.id()}" presetID="22" presetClass="entr" presetSubtype="{subtype}" decel="100000" fill="hold" grpId="0" nodeType="withEffect">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr>'
            f'<p:cTn id="{t.id()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"><p:graphicEl><a:chart xmlns:a="{NS["a"]}" seriesIdx="-4" categoryIdx="{cat}" bldStep="category"/></p:graphicEl></p:spTgt></p:tgtEl>'
            f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
            f'<p:animEffect transition="in" filter="{filt}"><p:cBhvr><p:cTn id="{t.id()}" dur="{dur}"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"><p:graphicEl><a:chart xmlns:a="{NS["a"]}" seriesIdx="-4" categoryIdx="{cat}" bldStep="category"/></p:graphicEl></p:spTgt></p:tgtEl>'
            f'</p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')
eff.append(eff_chart_cat(g1.shape_id, 1, 0, 1000, 8, 'wipe(left)'))
eff.append(eff_chart_cat(g1.shape_id, 0, 150, 1000, 8, 'wipe(left)'))
eff.append(eff_fade(t, hero.shape_id, 700, 700)); eff.append(eff_fade(t, hcap.shape_id, 850, 600))
for k_ in range(len(days)):
    eff.append(eff_chart_cat(g2.shape_id, k_, 400 + k_ * 45, 500, 1, 'wipe(up)'))
eff.append(eff_fade(t, note.shape_id, 1700, 600))
for k_, rb in enumerate(read_boxes):
    eff.append(eff_fade(t, rb.shape_id, 1900 + k_ * 200, 600))
bldp = [hero.shape_id, hcap.shape_id, note.shape_id] + [rb.shape_id for rb in read_boxes]
xml = timing_xml(eff, bldp)
gb = ''.join(f'<p:bldGraphic spid="{g.shape_id}" grpId="0"><p:bldSub><a:bldChart xmlns:a="{NS["a"]}" bld="category" animBg="0"/></p:bldSub></p:bldGraphic>' for g in (g1, g2))
xml = xml.replace('</p:bldLst>', gb + '</p:bldLst>')
replace_timing(s, xml)
S[18] = s

# ================================================================ SLIDE 4 -> page 3: top 2 + IMC focus
s = S[4]
top2 = sorted([r for r in D['posts'] if r['isg2']], key=lambda r: -num(r['Impressions']))[:2]
a, b = top2
rk = D['rank']
avg = pg['imp_pp']
set_paras(sh(s, 7), ['NOV MKT Report'])
import re as _re
_cred = _re.compile(r'award|certified|winner|wins|excellence', _re.I)
_first = lambda r: [l_ for l_ in r['Post Message'].split('\n') if l_.strip()][0]
_isg = [r for r in D['posts'] if r['isg2']]
_led = [r for r in _isg if _cred.search(_first(r))]; _rest = [r for r in _isg if r not in _led]
_m = lambda rs, k: sum(num(r[k]) for r in rs) / len(rs)
_ctr = lambda rs: sum(num(r['Clicks']) for r in rs) / sum(num(r['Impressions']) for r in rs)
lift = _m(_led, 'Impressions') / _m(_rest, 'Impressions')
set_paras(sh(s, 29), [[f'Proof-First Posts Drew {lift:.1f}× ISG2 Reach'],
                      [f'AIR-055 and AIR-420 ranked #{rk[a["LinkedIn Post ID"]]} and #{rk[b["LinkedIn Post ID"]]} of {pg["n"]} page posts; both opened with an award or certification']])
set_paras(sh(s, 42), ['3'])
set_paras(sh(s, 4), [['Top 2 ', 'ISG2', ' ', 'posts', '; both passed ', '60 reactions']])
set_paras(sh(s, 10), [[f0(num(a['Impressions'])), ' ', ' impressions']])
set_paras(sh(s, 13), [[f0(num(b['Impressions'])), ' ', ' ', 'impressions']])
set_paras(sh(s, 11), [['Award win ', f'· {f0(num(a["Reactions"]))} reactions'], [f'{num(a["Impressions"])/avg:.1f}× ', 'Advantech'], ['Linkedin', ' ', 'page average']])
set_paras(sh(s, 14), [['NVIDIA-certified ', f'· {f0(num(b["Reactions"]))} reactions'], [f'{num(b["Impressions"])/avg:.1f}× ', 'Advantech'], ['Linkedin', ' ', 'page average']])
set_paras(sh(s, 43), [['#1  ', f'{f0(num(a["Impressions"]))} ', 'impressions'], ['       ', f'{f0(num(a["Reactions"]))} ', 'reactions']])
set_paras(sh(s, 44), [['#2', '  ', f'{f0(num(b["Impressions"]))} ', 'impressions'], ['       ', f0(num(b['Reactions'])), ' ', 'reactions']])
set_paras(sh(s, 45), [f'Source: Hootsuite posts table, exported 11/26; posts 11/1–11/25 GMT. Page average across {pg["n"]} posts: {f0(avg)} impressions per post. '
                      f'Proof-first = an award or certification in the first line ({len(_led)} of {len(_isg)} ISG2 posts). Screenshots taken 11/26; figures follow the export.'])
delete(s, {6, 8, 30, 21, 33, 39, 35})            # old screenshots + flags
# re-layout: panel narrower, stats shift left, right column = why they won
sh(s, 25).width = Inches(7.45)
sh(s, 4).left = Inches(1.3)
for sid in (9, 10, 11, 12, 13, 14):
    sh(s, sid).left = Inches(Emu(sh(s, sid).left).inches - 1.77)
cap1, cap2 = sh(s, 43), sh(s, 44)
cap1.left, cap2.left = Inches(1.3), Inches(3.42)
cap1.top = cap2.top = Inches(5.2)
cap1.width = cap2.width = Inches(1.95)
for x, r in ((1.3, a), (3.42, b)):
    shot(s, x, 3.5, 2.02, 1.6, '貼文截圖 ' + r['Date (GMT)'][:10].replace('-', '/'),
         r['LinkedIn Post URL'], r['Date (GMT)'][5:10].replace('-', '/') + ' · ' + r['codes'][0], r['LinkedIn Post ID'])
set_paras(sh(s, 15), [['What the top 2 share'], ['']])
t11 = sh(s, 15); t11.left = Inches(8.85); t11.width = Inches(3.4); t11.top = Inches(2.63)
items = [
    ('Proof in the first line', f'The only {len(_led)} of {len(_isg)} ISG2 posts that opened with an award or NVIDIA certification', BLUE),
    (f'{lift:.1f}× the reach of the rest', f'{f0(_m(_led, "Impressions"))} vs {f0(_m(_rest, "Impressions"))} impressions per post; {_m(_led, "Shares"):.1f} vs {_m(_rest, "Shares"):.1f} shares', BLUE),
    ('Attention, not clicks', f'{_ctr(_led)*100:.1f}% CTR vs {_ctr(_rest)*100:.1f}% for other ISG2 posts; no product link to follow', BLUE),
    ('December', 'Lead with proof where a product has it, and add a trackable product link (action 02)', ORANGE),
]
for i, (h, d, col) in enumerate(items):
    y = 3.2 + i * 0.78
    textbox(s, 8.85, y, 3.4, 0.72, [(h, 11.5, True, col), (d, 10, False, RGBColor(0x4D, 0x4D, 0x4D))])

# ================================================================ SLIDE 2 -> page 4: Short-video IMC strategy
s = S[2]
set_paras(sh(s, 2), ['NOV MKT Report'])
set_paras(sh(s, 15), ['4'])
src = clone_shape(s, sh(S[3], 14), top=6.62)
delete(s, set(range(16, 38)))
set_paras(sh(s, 3), [['Short Videos Open the IMC Lead Funnel'],
                     ['11/27–1/6: Shorts and Reels clips pull viewers to LinkedIn, whitepapers and RBU']])
GRAYD = RGBColor(0x66, 0x66, 0x66)
TINT = {  # reference palette: one dark anchor, light tints for the rest
    'anchor': (BLUE, RGBColor(0xFF, 0xFF, 0xFF)),
    'blue': (RGBColor(0xEE, 0xF3, 0xF8), BLUE),
    'lead': (RGBColor(0xFE, 0xF3, 0xE0), BLUE),
    'sales': (RGBColor(0xF2, 0xF2, 0xF2), RGBColor(0x4D, 0x4D, 0x4D)),
}
STAGES = [  # stage, when (bold), when (sub), what, kpi, colour
    ('ATTENTION', '5 clips · 12/2–1/4', '12/2, 12/4, 12/16, 12/18, 1/4', '15–30 s clips on YouTube Shorts and FB Reels lead back to the full interviews', 'Clip reach, view retention', 'anchor'),
    ('INTEREST', 'Ep.1 11/27 · Ep.2 12/11', 'RBU 12/28 · recap 1/6', 'Full LinkedIn interviews, then concept graphics and cards 3 days later', '60 s completion, paper clicks, new followers', 'blue'),
    ('LEAD CAPTURE', 'Ep.1 paper from 11/27', 'Ep.2 paper from 12/11', 'Each premiere carries its whitepaper form; cards on 12/8 and 12/22 re-invite downloads', 'Form conversion (valid ÷ visitors)', 'lead'),
    ('MARKETING LEADS', 'Weekly from 12/4', 'CRM list update', 'Valid forms build the list; CRM dedupes, one person counts once', 'Valid leads', 'lead'),
    ('NURTURING', 'From 12/4 (W2)', 'after each download', 'EDM by download topic: application cases or integration checklist', 'EDM click rate', 'sales'),
    ('MQL', 'Weekly from 12/11', 'MQL review', 'Fit (industry, company type, role) plus a demand signal', 'MQL count, MQL ÷ valid leads', 'sales'),
    ('SALES FOLLOW-UP', 'From 12/11', 'inquiry entry in 1/6 recap', 'RBU/Sales take leads by region and need, and log progress', 'Qualified inquiries, opportunities', 'sales'),
]
HEAD = RGBColor(0x9A, 0x9A, 0x9A); BODY = RGBColor(0x4D, 0x4D, 0x4D); KINK = RGBColor(0x1A, 0x1A, 0x1A)
FX, FW, DEC = 1.11, 3.5, 0.26           # funnel x, top width, width step
WX, WW = 4.85, 1.85                     # when
HX, HW = 6.85, 3.2                      # what happens
KX, KW = 10.2, 2.0                      # KPI
textbox(s, FX, 2.5, FW, 0.25, [('Funnel stage', 11, True, HEAD)], PP_ALIGN.CENTER)
textbox(s, WX, 2.5, WW, 0.25, [('When', 11, True, HEAD)])
textbox(s, HX, 2.5, HW, 0.25, [('What happens', 11, True, HEAD)])
textbox(s, KX, 2.5, KW, 0.25, [('KPI', 11, True, HEAD)])
rule = s.shapes.add_connector(1, Inches(WX), Inches(2.8), Inches(12.2), Inches(2.8)); rule.line.color.rgb = BLUE; rule.line.width = Pt(1.5)
t = T(); effects = []; bld = []
ROW0, STEP, H = 2.9, 0.525, 0.45
for i, (stage, w1, w2, what, kpi, col) in enumerate(STAGES):
    y = ROW0 + i * STEP
    w = FW - i * DEC
    bar = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(FX + (FW - w) / 2), Inches(y), Inches(w), Inches(H))
    bar.adjustments[0] = 0.22
    bar.name = f'Funnel {stage}'
    fill_c, text_c = TINT[col]
    bar.fill.solid(); bar.fill.fore_color.rgb = fill_c; bar.line.fill.background(); bar.shadow.inherit = False
    tf = bar.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.margin_left = tf.margin_right = Inches(0.05)
    pa = tf.paragraphs[0]; pa.alignment = PP_ALIGN.CENTER
    rn = pa.add_run(); rn.text = stage; rn.font.size = Pt(10); rn.font.bold = True; rn.font.name = 'Noto Sans TC'
    rn._r.get_or_add_rPr().set('spc', '120')   # letter-spaced caps
    rn.font.color.rgb = text_c
    tn = textbox(s, WX, y + 0.02, WW, H, [(w1, 10, True, BLUE), (w2, 9, False, GRAYD)]); tn.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    tw = textbox(s, HX, y + 0.02, HW, H, [(what, 10, False, BODY)]); tw.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    tk = textbox(s, KX, y + 0.02, KW, H, [(kpi, 10, True, KINK)]); tk.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    ln = s.shapes.add_connector(1, Inches(WX), Inches(y + H + 0.035), Inches(12.2), Inches(y + H + 0.035))
    ln.line.color.rgb = RGBColor(0xCB, 0xCB, 0xCB); ln.line.width = Pt(0.75)
    d = i * 160
    effects.append(eff_wipe_left(t, bar.shape_id, d, 600)); bld.append(bar.shape_id)
    for x_ in (tn, tw, tk):
        effects.append(eff_fade(t, x_.shape_id, d + 250, 500)); bld.append(x_.shape_id)
replace_timing(s, timing_xml(effects, bld))
set_paras(src, ['Schedule: campaign roadmap 2026/11/27–2027/01/06 (W1–W2 Ep.1, W3–W4 Ep.2, W5 RBU interview, W6 recap); lead-handling cadence is proposed. '
                'A whitepaper download counts as a Marketing Lead; only fit plus a demand signal makes an MQL. Source: ISG2 Promotion Campaign IMC plan.'])

# ================================================================ SLIDE 6 -> page 5: December actions
s = S[6]
set_paras(sh(s, 9), ['NOV MKT Report'])
set_paras(sh(s, 3), [['December: Run IMC, Lift Reach and eDM']]); one_line(sh(s, 3))
set_paras(sh(s, 35), ['6'])
set_paras(sh(s, 17), ['Run the short-video IMC'])
set_paras(sh(s, 18), ['Full interviews on LinkedIn (Ep.1 11/27, Ep.2 12/11, RBU 12/28); 15–30 s clips on Shorts and Reels lead back to them'])
set_paras(sh(s, 19), ['Clip reach and view retention; 60 s completion; whitepaper clicks'])
set_paras(sh(s, 20), ['Marcom\n11/27–1/6'])
set_paras(sh(s, 23), ['Lift reach, cover EPC and UNO'])
set_paras(sh(s, 24), ['Spread ISG2 posts evenly (about 5 a week, max 2 a day); open with proof (awards, certifications) plus a product link; at least 2 posts each for EPC and UNO'])
set_paras(sh(s, 25), [f'ISG2 ≥ {f0(pg["imp_pp"])} impressions per post (page average); every line ≥ 2 posts'])
set_paras(sh(s, 26), ['Marcom\nDecember'])
set_paras(sh(s, 29), ['Clean data, retest the eDM'])
set_paras(sh(s, 30), ['Clean invalid addresses in CRM, then resend with a machine-vision case and a trackable product link'])
set_paras(sh(s, 31), ['Delivery rate above 76.2%; product-page clicks above 0'])
set_paras(sh(s, 32), ['Marcom\nDecember'])
set_paras(sh(s, 34), [f'KPI basis: all {pg["n"]} Advantech page posts averaged {f0(pg["imp_pp"])} impressions per post in November. eDM baseline: MailBee report aae3e9b477. Actions are proposed from the November data, the IMC plan and the eDM results; owners and dates to be confirmed.'])

# ================================================================ SLIDE 7: appendix divider
# ================================================================ SLIDE 7: appendix divider -> dark hero with square motif
A_NS = '{%s}' % NS['a']


def _alpha(clr_parent, pct):
    clr = clr_parent.find('.//' + A_NS + 'srgbClr')
    for old in clr.findall(A_NS + 'alpha'):
        clr.remove(old)
    al = etree.SubElement(clr, A_NS + 'alpha'); al.set('val', str(int(pct * 1000)))


def rsquare(slide, cx, cy, side, rot, fill=None, fill_a=None, line=None, line_a=None, lw=2.0, name='Motif'):
    """rounded square centred on (cx, cy) inches, rotated clockwise by rot degrees"""
    sp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx - side / 2), Inches(cy - side / 2), Inches(side), Inches(side))
    sp.name = name; sp.adjustments[0] = 0.15; sp.rotation = rot; sp.shadow.inherit = False
    spPr = sp._element.spPr
    if fill is not None:
        sp.fill.solid(); sp.fill.fore_color.rgb = fill; _alpha(spPr.find(A_NS + 'solidFill'), fill_a)
    else:
        sp.fill.background()
    if line is not None:
        sp.line.color.rgb = line; sp.line.width = Pt(lw); _alpha(spPr.find(A_NS + 'ln'), line_a)
    else:
        sp.line.fill.background()
    return sp


# geometry measured from the advantech.com motif asset (px at 1x); frame side 70.5 px
MOTIF_PAL = {
    'light': dict(t0='02427A', t1='278EE1', ta=20, f0='044A89', f1='288DDE', fa=64),
    'dark': dict(t0='2D6BB0', t1='4A9BEA', ta=22, f0='4A8FD6', f1='9CCBF6', fa=80),
    'white': dict(t0='FFFFFF', t1='FFFFFF', ta=0, f0='FFFFFF', f1='FFFFFF', fa=60),
}


def _grad(c0, c1, alpha, tag='gradFill'):
    a_ = int(alpha * 1000)
    return (f'<a:{tag} xmlns:a="{NS["a"]}" flip="none" rotWithShape="0"><a:gsLst>'
            f'<a:gs pos="0"><a:srgbClr val="{c0}"><a:alpha val="{a_}"/></a:srgbClr></a:gs>'
            f'<a:gs pos="100000"><a:srgbClr val="{c1}"><a:alpha val="{a_}"/></a:srgbClr></a:gs>'
            f'</a:gsLst><a:lin ang="0" scaled="1"/></a:{tag}>')


def _mix(c0, c1, t):
    a0 = [int(c0[i:i + 2], 16) for i in (0, 2, 4)]; a1 = [int(c1[i:i + 2], 16) for i in (0, 2, 4)]
    return ''.join(f'{round(x + (y - x) * t):02X}' for x, y in zip(a0, a1))


def motif_shape(slide, cx, cy, side, rot, adj, name, fill=None, line=None, lw_pt=0):
    sp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx - side / 2), Inches(cy - side / 2), Inches(side), Inches(side))
    sp.name = name; sp.adjustments[0] = adj; sp.rotation = rot; sp.shadow.inherit = False
    spPr = sp._element.spPr
    for tag in ('solidFill', 'gradFill', 'noFill', 'ln'):
        for e_ in spPr.findall(A_NS + tag): spPr.remove(e_)
    fill_el = etree.fromstring(_grad(*fill)) if fill else etree.fromstring(f'<a:noFill xmlns:a="{NS["a"]}"/>')
    if line:
        ln = etree.fromstring(f'<a:ln xmlns:a="{NS["a"]}" w="{int(lw_pt * 12700)}">' + _grad(*line) + '</a:ln>')
    else:
        ln = etree.fromstring(f'<a:ln xmlns:a="{NS["a"]}"><a:noFill/></a:ln>')
    # DrawingML order: xfrm, prstGeom, FILL, LN, effectLst ... (PowerPoint ignores out-of-order fills)
    spPr.find(A_NS + 'prstGeom').addnext(fill_el)
    fill_el.addnext(ln)
    return sp


def motif(slide, f0x, f0y, frame_in, style='dark'):
    """advantech.com square motif. (f0x, f0y) = centre of the lower-left frame, frame_in = frame side in inches"""
    import math as _m
    P_ = MOTIF_PAL[style]; k_ = frame_in / 70.5; rot = 23
    ra = _m.radians(rot); uu = (_m.cos(ra), _m.sin(ra)); vv = (-_m.sin(ra), _m.cos(ra))
    F0, F1 = (182.5, 93.1), (240.2, 61.5)
    ST = 270.0; TC = (60 + ST / 2 * (uu[0] + vv[0]), 48.5 + ST / 2 * (uu[1] + vv[1]))
    to_in = lambda pt: (f0x + (pt[0] - F0[0]) * k_, f0y + (pt[1] - F0[1]) * k_)
    # horizontal colour positions so the two frames share one continuous gradient (138..286 px)
    fx = lambda cc, sd: (((cc[0] - (sd + 4.5) * 0.6555) - 138) / 148, ((cc[0] + (sd + 4.5) * 0.6555) - 138) / 148)
    t0a, t1a = fx(F0, 70.5); t0b, t1b = fx(F1, 70.5)
    clamp = lambda t: max(0.0, min(1.0, t))
    lw = 4.5 * k_ * 72
    tile_c = to_in(TC); f0c = to_in(F0); f1c = to_in(F1)
    shapes = [
        motif_shape(slide, *tile_c, ST * k_, rot, 0.16, 'Motif tile', fill=(P_['t0'], P_['t1'], P_['ta'])),
        motif_shape(slide, *f0c, 70.5 * k_, rot, 10 / 70.5, 'Motif frame A', line=(_mix(P_['f0'], P_['f1'], clamp(t0a)), _mix(P_['f0'], P_['f1'], clamp(t1a)), P_['fa']), lw_pt=lw),
        motif_shape(slide, *f1c, 70.5 * k_, rot, 10 / 70.5, 'Motif frame B', line=(_mix(P_['f0'], P_['f1'], clamp(t0b)), _mix(P_['f0'], P_['f1'], clamp(t1b)), P_['fa']), lw_pt=lw),
    ]
    tree = slide.shapes._spTree
    for i_, sp in enumerate(shapes):            # send behind everything else
        tree.remove(sp._element); tree.insert(2 + i_, sp._element)
    return shapes


s = S[7]
bgf = s.background.fill
bgf.gradient(); bgf.gradient_angle = 315
bgf.gradient_stops[0].color.rgb = RGBColor(0x0B, 0x25, 0x45); bgf.gradient_stops[0].position = 0
bgf.gradient_stops[1].color.rgb = RGBColor(0x0F, 0x4A, 0x86); bgf.gradient_stops[1].position = 1.0
motif(s, 10.6, 2.75, 1.7, 'dark')
tag = sh(s, 2); tag.left, tag.top = Inches(1.11), Inches(2.45)
set_paras(tag, ['Appendix'])
ttl = sh(s, 3); ttl.left, ttl.top, ttl.width, ttl.height = Inches(1.11), Inches(2.95), Inches(7.4), Inches(1.6)
ttl.text_frame.paragraphs[0].text = 'ISG2 November\vData Details'
ttl.text_frame.vertical_anchor = MSO_ANCHOR.TOP
for pa in ttl.text_frame.paragraphs:
    pa.alignment = PP_ALIGN.LEFT
    for r in pa.runs:
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF); r.font.size = Pt(44); r.font.bold = True; r.font.name = 'Noto Sans TC'
line_ = sh(s, 4); line_.left, line_.top, line_.width = Inches(1.11), Inches(4.75), Inches(1.6)
textbox(s, 1.11, 4.98, 7.4, 0.5, [('eDM detail · LinkedIn benchmarks · followers · post-by-post results', 14, False, RGBColor(0xCA, 0xDC, 0xFC))])


# ================================================================ website-style elements across the deck
import io as _io


def round_corners(shape, adj=0.06):
    """turn a rect into a roundRect (same corner language as the website motif)"""
    pg = shape._element.spPr.find(A_NS + 'prstGeom')
    pg.set('prst', 'roundRect')
    av = pg.find(A_NS + 'avLst')
    if av is None:
        av = etree.SubElement(pg, A_NS + 'avLst')
    for g in list(av): av.remove(g)
    gd = etree.SubElement(av, A_NS + 'gd'); gd.set('name', 'adj'); gd.set('fmla', f'val {int(adj * 100000)}')


def motif_frames(slide, f0x, f0y, frame_in, style='light', alpha=None, name='Brand mark', to_back=True):
    """just the two interlocked frames (website footer style), sent to the back"""
    import math as _m
    P_ = dict(MOTIF_PAL[style]); k_ = frame_in / 70.5; rot = 23
    a_ = alpha if alpha is not None else P_['fa']
    F0, F1 = (182.5, 93.1), (240.2, 61.5)
    to_in = lambda pt: (f0x + (pt[0] - F0[0]) * k_, f0y + (pt[1] - F0[1]) * k_)
    fx = lambda cc: (max(0.0, ((cc[0] - 75 * 0.6555) - 138) / 148), min(1.0, ((cc[0] + 75 * 0.6555) - 138) / 148))
    out = []
    for nm_, c_ in (('A', F0), ('B', F1)):
        t0, t1 = fx(c_)
        out.append(motif_shape(slide, *to_in(c_), 70.5 * k_, rot, 10 / 70.5, f'{name} {nm_}',
                               line=(_mix(P_['f0'], P_['f1'], t0), _mix(P_['f0'], P_['f1'], t1), a_), lw_pt=4.5 * k_ * 72))
    if to_back:
        tree = slide.shapes._spTree
        for i_, sp in enumerate(out):
            tree.remove(sp._element); tree.insert(2 + i_, sp._element)
    return out


def web_card(slide, x, y, w, h, band_h=0.6, radius=0.18):
    """advantech.com news card: white rounded card, light-blue gradient header band with white frames"""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.name = 'Web card'; card.adjustments[0] = radius / min(w, h); card.shadow.inherit = False
    card.fill.solid(); card.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF); card.line.fill.background()
    band = slide.shapes.add_shape(MSO_SHAPE.ROUND_2_SAME_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(band_h))
    band.name = 'Web card band'; band.adjustments[0] = radius / band_h; band.adjustments[1] = 0; band.shadow.inherit = False
    spPr = band._element.spPr
    for tag in ('solidFill', 'gradFill', 'noFill'):
        for e_ in spPr.findall(A_NS + tag): spPr.remove(e_)
    spPr.find(A_NS + 'prstGeom').addnext(etree.fromstring(_grad('B3D5F3', '8DC1EE', 100)))
    band.line.fill.background()
    fr = motif_frames(slide, x + w - 1.3, y + band_h - 0.04, 0.45, 'white', alpha=62, name='Web card frames', to_back=False)
    return card, band, fr


def fit_table(gf, x, y, w):
    old = sum(c.width for c in gf.table.columns)
    for c in gf.table.columns:
        c.width = int(c.width * Inches(w) / old)
    gf.left, gf.top, gf.width = Inches(x), Inches(y), Inches(w)


def _grad_stops(stops, ang_deg=0, rot_with_shape=True):
    gs = ''.join(f'<a:gs pos="{int(p_ * 1000)}"><a:srgbClr val="{c_}"><a:alpha val="{int(a_ * 1000)}"/></a:srgbClr></a:gs>' for p_, c_, a_ in stops)
    return etree.fromstring(f'<a:gradFill xmlns:a="{NS["a"]}" flip="none" rotWithShape="{1 if rot_with_shape else 0}">'
                            f'<a:gsLst>{gs}</a:gsLst><a:lin ang="{int(ang_deg * 60000)}" scaled="0"/></a:gradFill>')


def hero_beams(slide, beams):
    """45-degree light streaks on the dark hero background (behind everything).
    beams: (cx, cy, length, width, kind, alpha); kind 'soft' = glow across its width, 'line' = thin line fading at both ends"""
    made = []
    for cx, cy, L_, W_, kind, a_ in beams:
        sp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx - L_ / 2), Inches(cy - W_ / 2), Inches(L_), Inches(W_))
        sp.name = f'Hero beam {kind}'; sp.rotation = 315; sp.shadow.inherit = False
        spPr = sp._element.spPr
        for tag in ('solidFill', 'gradFill', 'noFill', 'ln'):
            for e_ in spPr.findall(A_NS + tag): spPr.remove(e_)
        if kind == 'soft':
            g = _grad_stops([(0, '5E9BE0', 0), (50, '6FA8E8', a_), (100, '5E9BE0', 0)], ang_deg=90)
        else:
            g = _grad_stops([(0, '4A8FD6', 0), (35, '6FA8E8', a_), (65, '9CCBF6', a_), (100, '9CCBF6', 0)], ang_deg=0)
        ln = etree.fromstring(f'<a:ln xmlns:a="{NS["a"]}"><a:noFill/></a:ln>')
        spPr.find(A_NS + 'prstGeom').addnext(g); g.addnext(ln)
        made.append(sp)
    tree = slide.shapes._spTree
    for i_, sp in enumerate(made):
        tree.remove(sp._element); tree.insert(2 + i_, sp._element)
    return made


HERO_BEAMS = [
    (1.55, 1.55, 8.0, 1.5, 'soft', 16),     # wide glow across the top-left corner
    (1.05, 1.05, 4.8, 0.035, 'line', 55),   # crisp line near the corner
    (9.7, 4.5, 8.5, 0.03, 'line', 42),     # long line on the right, behind the motif (clear of text)
]


# ---- cover -> website hero
s = S[1]
s._element.set('showMasterSp', '0')                       # hide the sky template art on this slide only
bgf = s.background.fill
bgf.gradient(); bgf.gradient_angle = 315
bgf.gradient_stops[0].color.rgb = RGBColor(0x0B, 0x25, 0x45); bgf.gradient_stops[0].position = 0
bgf.gradient_stops[1].color.rgb = RGBColor(0x0F, 0x4A, 0x86); bgf.gradient_stops[1].position = 1.0
logo_src = [x for x in [l for l in prs.slide_layouts if l.name == 'Title and body'][0].shapes if x.shape_type == 13][0]
lg_ = s.shapes.add_picture(_io.BytesIO(logo_src.image.blob), logo_src.left, logo_src.top, logo_src.width, logo_src.height)
lg_.name = 'Advantech logo'
motif(s, 10.35, 2.55, 1.95, 'dark')
WHITE = RGBColor(0xFF, 0xFF, 0xFF); PALE = RGBColor(0xCA, 0xDC, 0xFC)
ttl = sh(s, 3)
ttl.left, ttl.top, ttl.width, ttl.height = Inches(1.11), Inches(2.6), Inches(7.2), Inches(1.9)
ttl.text_frame.paragraphs[0].text = 'November\vMarketing Report'
ttl.text_frame.vertical_anchor = MSO_ANCHOR.TOP
for pa in ttl.text_frame.paragraphs:
    pa.alignment = PP_ALIGN.LEFT
    for r in pa.runs:
        r.font.size = Pt(48); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = 'Noto Sans TC'
tag_ = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.11), Inches(2.05), Inches(1.95), Inches(0.38))
tag_.fill.solid(); tag_.fill.fore_color.rgb = ORANGE; tag_.line.fill.background(); tag_.shadow.inherit = False
tf_ = tag_.text_frame; tf_.margin_left = tf_.margin_right = Inches(0.1); tf_.vertical_anchor = MSO_ANCHOR.MIDDLE
r_ = tf_.paragraphs[0].add_run(); r_.text = 'ISG2 · NOV 2026'; r_.font.size = Pt(12); r_.font.bold = True
r_.font.name = 'Noto Sans TC'; r_.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A); tf_.paragraphs[0].alignment = PP_ALIGN.CENTER
acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.11), Inches(4.62), Inches(1.6), Inches(0.045))
acc.fill.solid(); acc.fill.fore_color.rgb = ORANGE; acc.line.fill.background(); acc.shadow.inherit = False
sub_ = sh(s, 2)
sub_.left, sub_.top, sub_.width, sub_.height = Inches(1.11), Inches(4.85), Inches(7.2), Inches(0.5)
set_paras(sub_, ['Highlights, ISG2 Performance, Short-Video IMC and December Actions'])
for pa in sub_.text_frame.paragraphs:
    pa.alignment = PP_ALIGN.LEFT
    for r in pa.runs: r.font.size = Pt(15); r.font.color.rgb = PALE; r.font.name = 'Noto Sans TC'
sub_.fill.background(); sub_.line.fill.background()
au_ = sh(s, 5)
au_.left, au_.top, au_.width, au_.height = Inches(1.11), Inches(6.35), Inches(6.5), Inches(0.7)
for pa in au_.text_frame.paragraphs:
    pa.alignment = PP_ALIGN.LEFT
    for r in pa.runs: r.font.color.rgb = PALE; r.font.size = Pt(12); r.font.name = 'Noto Sans TC'

# ================================================================ SLIDE 9: appendix B table 1
s = S[9]
idx = lambda a, b: f'{a/b*100:.0f}'
tbl = [sh_ for sh_ in s.shapes if sh_.has_table][0].table
rows = [
    ['Posts', f0(isg['n']), f0(pg['n']), f'{post_share*100:.1f}% of page'],
    ['Impressions', f0(isg['imp']), f0(pg['imp']), f'{imp_share*100:.1f}% of page'],
    ['Impressions per post', f0(isg['imp_pp']), f0(pg['imp_pp']), idx(isg['imp_pp'], pg['imp_pp'])],
    ['Reactions per post', f1(isg['rea_pp']), f1(pg['rea_pp']), idx(isg['rea_pp'], pg['rea_pp'])],
    ['Shares per post', f1(isg['sh_pp']), f1(pg['sh_pp']), idx(isg['sh_pp'], pg['sh_pp'])],
    ['Comments', f0(isg['cm']), f0(pg['cm']), f'{isg["cm_pp"]/pg["cm_pp"]*100:.0f} (per post)'],
    ['Engagement rate', pc2(isg['er']), pc2(pg['er']), idx(isg['er'], pg['er'])],
    ['Clicks / impressions', pc2(isg['ctr']), pc2(pg['ctr']), 'Platform clicks'],
]
for ri, r in enumerate(rows, 1):
    for ci, v in enumerate(r):
        set_cell(tbl.cell(ri, ci), v)
sh_ratio = isg['sh_pp'] / pg['sh_pp'] - 1
set_paras(sh(s, 3), ['ISG2 Trails on Reach, Leads on Shares'])
set_paras(sh(s, 7), [f'Source: Hootsuite export 11/26; posts 11/1–11/25 GMT. Engagement rate = (reactions + comments + shares) ÷ impressions. '
                     'Followers 127,557 on 11/25 vs 126,747 on 10/28 (+810). Index: Advantech page = 100.'])
set_paras(sh(s, 8), ['9'])
delete(s, {9, 10})

# ================================================================ SLIDE 10: appendix B table 2
s = S[10]
tbl = [sh_ for sh_ in s.shapes if sh_.has_table][0].table
hdr = ['Metric (page = 100)', 'ARK', 'AIR', 'MIC', 'DS', 'UNO', 'EPC']
for ci, v in enumerate(hdr): set_cell(tbl.cell(0, ci), v)
fams = ['ARK', 'AIR', 'MIC', 'DS', 'UNO', 'EPC']
def row(label, fn):
    return [label] + [(fn(L[f]) if L[f]['n'] else '–') for f in fams]
body = [
    row('Posts', lambda v: str(v['n'])),
    row('Impressions per post', lambda v: idx(v['imp_pp'], pg['imp_pp'])),
    row('Reactions per post', lambda v: idx(v['rea_pp'], pg['rea_pp'])),
    row('Shares per post', lambda v: idx(v['sh_pp'], pg['sh_pp'])),
    row('Comments per post', lambda v: idx(v['cm_pp'], pg['cm_pp'])),
    row('Engagement rate', lambda v: idx(v['er'], pg['er'])),
    row('Click-through rate', lambda v: idx(v['ctr'], pg['ctr'])),
]
for ri, r in enumerate(body, 1):
    for ci, v in enumerate(r): set_cell(tbl.cell(ri, ci), v)
set_paras(sh(s, 7), [f'ARK and MIC share 1 post (ARK-5355 + MIC-770), so lines are not additive. ISG2 sample: {isg["n"]} posts; UNO has 1 post and EPC had none. Posts accumulated over different numbers of days, so impressions alone cannot rank the lines.'])
set_paras(sh(s, 8), ['Index = line average or rate ÷ page × 100. Published 11/1–11/25, exported 11/26. Platform clicks are measured separately from website traffic.'])
set_paras(sh(s, 9), ['10'])
delete(s, {10})

# ================================================================ SLIDE 11: appendix C followers (count-up)
s = S[11]
TOTAL = 127557
cty = [('Taiwan', 30227), ('India', 19007), ('US', 12730), ('Brazil', 7423), ('China', 4565)]
cty.append(('Other / unlisted', TOTAL - sum(v for _, v in cty)))
set_paras(sh(s, 3), [['Taiwan Still Leads at 23.7%']]); one_line(sh(s, 3))
set_paras(sh(s, 4), [f'Page followers: {TOTAL:,} (+810 vs 10/28). Taiwan {cty[0][1]:,}; India {cty[1][1]:,}; US {cty[2][1]:,}.'])
set_paras(sh(s, 36), [f'Source: Hootsuite 11/26 export; country values from the 11/25 row. Base: {TOTAL:,}; Other/unlisted = page total minus the five countries.'])
set_paras(sh(s, 37), ['11'])
# remove odometer rows + masks
for x in list(s.shapes):
    if x.name.startswith('數字滾動') or x.name.startswith('遮罩'):
        x._element.getparent().remove(x._element)
bar_ids = [7, 10, 13, 16, 19, 22]; val_ids = [8, 11, 14, 17, 20, 23]
old_w = [1.77, 1.12, 0.74, 0.44, 0.27, 3.12]; old_v = [23.7, 15.0, 10.0, 5.8, 3.6, 41.9]
effects = []; bld = []; t = T()
# white rounded panel behind the value column (card language): lets the opaque count-up frames sit cleanly over the map
_vp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(11.44), Inches(1.84), Inches(1.26), Inches(3.75))
_vp.name = 'Value panel'; _vp.adjustments[0] = 0.08; _vp.shadow.inherit = False
_vp.fill.solid(); _vp.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
_vp.line.color.rgb = RGBColor(0xE1, 0xEE, 0xFA); _vp.line.width = Pt(1)
_map = [x for x in s.shapes if x.shape_type == 13][0]
_map._element.addnext(_vp._element)                     # just above the map picture, below everything else
K = 20                                   # count-up frames per value
STEP_MS = 70                             # 20 x 70 ms = 1.4 s, in step with the 1.5 s bar wipe
bld_exit = []
WHITE_ = RGBColor(0xFF, 0xFF, 0xFF)
for i, ((nm, v), bid, vid) in enumerate(zip(cty, bar_ids, val_ids)):
    pct = v / TOTAL * 100
    bar = sh(s, bid); bar.width = Inches(old_w[i] * pct / old_v[i] * 0.93)
    solid_text(sh(s, vid), f'{pct:.1f}%')
    d0 = i * 120
    effects.append(eff_wipe_left(t, bid, d0, 1500, 'afterEffect' if i == 0 else 'withEffect')); bld.append(bid)
    final = sh(s, vid)
    final.fill.solid(); final.fill.fore_color.rgb = WHITE_      # opaque, same white as the value panel
    frames = []
    for j in range(K):                                          # ease-out (cubic) count-up
        val = pct * (1 - (1 - (j + 1) / (K + 1)) ** 3)
        fr = clone_shape(s, final)                              # appended -> z-order rises frame by frame
        fr.name = f'數字計數 {nm} {j+1:02d}'
        solid_text(fr, f'{val:.1f}%')
        frames.append(fr)
    final._element.getparent().append(final._element)          # final value on top of all frames
    seq = frames + [final]
    for j, fr in enumerate(seq):
        tj = d0 + j * STEP_MS
        effects.append(eff_set(t, fr.shape_id, 'visible', tj, 'entr', 1)); bld.append(fr.shape_id)
        if j < len(seq) - 1:                                    # exit needs its own build group (grpId 1)
            effects.append(eff_set(t, fr.shape_id, 'hidden', tj + STEP_MS, 'exit', 1, grp=1)); bld_exit.append(fr.shape_id)
_tx = timing_xml(effects, bld).replace('</p:bldLst>', ''.join(f'<p:bldP spid="{i_}" grpId="1" animBg="1"/>' for i_ in bld_exit) + '</p:bldLst>')
replace_timing(s, _tx)

# ================================================================ SLIDES 12-14: appendix D post list (7 per page, rebuilt grid)
isg_posts = [r for r in D['posts'] if r['isg2']]
PER = 7
chunks = [isg_posts[i:i + PER] for i in range(0, len(isg_posts), PER)]
EMO = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]+')


def headline(r, lim=30):
    first = [ln.strip() for ln in r['Post Message'].split('\n') if ln.strip()][0]
    first = EMO.sub('', first).strip()
    first = re.sub(r'^(Advantech|研華)\s+', '', first)
    if len(first) > lim:
        cut = first[:lim]
        first = (cut.rsplit(' ', 1)[0] if ' ' in cut else cut[:lim - 4]) + '…'
    return first


def topic(r):
    c = r['codes']
    return c[0] if len(c) == 1 else (' / '.join(c) if len(c) == 2 else f'{r["fams"][0]} ({len(c)} models)')


best_imp = sorted(isg_posts, key=lambda r: -num(r['Impressions']))[:2]
best_rea = max(isg_posts, key=lambda r: num(r['Reactions']))
GRID = RGBColor(0xCB, 0xCB, 0xCB); INK = RGBColor(0x1A, 0x1A, 0x1A); RED = RGBColor(0xE0, 0x30, 0x30)
X0, LW, XR = 0.5, 1.45, 12.83
CW = (XR - X0 - LW) / PER
Y_SHOT, Y_DATE, Y_TOPIC, Y_MET = 0.92, 2.18, 2.51, 3.42
MET = [('Impressions', 'imp', False), ('Reach', 'reach', False), ('Engagements', 'eng', True), ('Engagement Rate', 'er', True),
       ('Clicks', 'clk', False), ('Reactions', 'rea', False), ('Comments', 'cm', False), ('Shares', 'sh', False)]
RH = 0.39
Y_END = Y_MET + RH * len(MET)


def hline(slide, y, x0=X0, x1=XR, col=GRID, w=0.75):
    l = slide.shapes.add_connector(1, Inches(x0), Inches(y), Inches(x1), Inches(y)); l.line.color.rgb = col; l.line.width = Pt(w)


def vline(slide, x, y0, y1):
    l = slide.shapes.add_connector(1, Inches(x), Inches(y0), Inches(x), Inches(y1)); l.line.color.rgb = GRID; l.line.width = Pt(0.75)


for pi, orig in enumerate((12, 13, 14)):
    s = S[orig]; ch = chunks[pi]
    keep = {}
    for x in list(s.shapes):
        txt = x.text_frame.text if x.has_text_frame else ''
        if x.shape_id == 2:
            keep['title'] = x; continue
        if txt.startswith('Oct 2026'):
            keep['pg'] = x; continue
        if txt.strip().isdigit() and Emu(x.top).inches > 7.0:
            keep['num'] = x; continue
        x._element.getparent().remove(x._element)
    set_paras(keep['title'], ['ISG2 November LinkedIn Posts Performance'])
    for r_ in keep['title'].text_frame.paragraphs[0].runs: r_.font.size = Pt(24)
    bp_ = keep['title'].text_frame._txBody.find(A_NS + 'bodyPr')
    for na_ in bp_.findall(A_NS + 'normAutofit'): bp_.remove(na_)
    etree.SubElement(bp_, A_NS + 'noAutofit')
    keep['title'].text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    set_paras(keep['pg'], [f'Nov 2026  {pi+1}/{len(chunks)}'])
    set_paras(keep['num'], [str(12 + pi)])
    # date band + frame
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(Y_DATE), Inches(XR - X0), Inches(Y_TOPIC - Y_DATE))
    band.fill.solid(); band.fill.fore_color.rgb = BLUE; band.line.fill.background(); band.shadow.inherit = False
    fr = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(Y_SHOT), Inches(XR - X0), Inches(Y_END - Y_SHOT))
    fr.fill.background(); fr.line.color.rgb = GRID; fr.line.width = Pt(0.75); fr.shadow.inherit = False
    hline(s, Y_TOPIC); hline(s, Y_MET)
    for k in range(1, len(MET)): hline(s, Y_MET + k * RH)
    for c in range(PER + 1):
        vline(s, X0 + LW + c * CW if c < PER else XR, Y_SHOT, Y_END) if c < PER else None
    # row labels
    textbox(s, X0 + 0.08, Y_SHOT, LW - 0.1, Y_DATE - Y_SHOT, [('LinkedIn Post', 11, True, BLUE)]).text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    textbox(s, X0, Y_DATE, LW, Y_TOPIC - Y_DATE, [('Date', 10.5, True, RGBColor(0xFF, 0xFF, 0xFF))], PP_ALIGN.CENTER).text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    textbox(s, X0 + 0.08, Y_TOPIC, LW - 0.1, Y_MET - Y_TOPIC, [('Topic', 10.5, True, INK)]).text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for k, (lab, _, _) in enumerate(MET):
        tb = textbox(s, X0 + 0.08, Y_MET + k * RH, LW - 0.1, RH, [(lab, 10, True, INK)]); tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for col, r in enumerate(ch):
        cx = X0 + LW + col * CW
        imp = num(r['Impressions']); eng = num(r['Post engagement'])
        vals = dict(imp=f0(imp), reach=f0(num(r['Reach'])), eng=f0(eng), er=pc2(eng / imp) if imp else '–', clk=f0(num(r['Clicks'])),
                    rea=f0(num(r['Reactions'])), cm=f0(num(r['Comments'])), sh=f0(num(r['Shares'])))
        date = r['Date (GMT)'][:10].replace('-', '/')
        shot(s, cx + 0.06, Y_SHOT + 0.06, CW - 0.12, Y_DATE - Y_SHOT - 0.12, '貼文截圖 ' + date, r['LinkedIn Post URL'], date[5:], r['LinkedIn Post ID'])
        t_ = textbox(s, cx, Y_DATE, CW, Y_TOPIC - Y_DATE, [(date, 10.5, True, RGBColor(0xFF, 0xFF, 0xFF))], PP_ALIGN.CENTER)
        t_.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        t_ = textbox(s, cx + 0.05, Y_TOPIC, CW - 0.1, Y_MET - Y_TOPIC, [(topic(r), 9.5, True, BLUE), (headline(r), 9, False, RGBColor(0x40, 0x40, 0x40))], PP_ALIGN.CENTER)
        t_.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for k, (_, key, bold) in enumerate(MET):
            col_ = INK
            if key == 'imp' and r in best_imp: col_ = ORANGE
            if key == 'rea' and r is best_rea: col_ = RED
            tb = textbox(s, cx, Y_MET + k * RH, CW, RH, [(vals[key], 10.5, bold or col_ != INK, col_)], PP_ALIGN.CENTER)
            tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    vline(s, XR, Y_SHOT, Y_END)

# ================================================================ SLIDE 8 -> page 5: Indonesia eDM (MailBee)
E = dict(recip=2112, deliv=1610, bounce=487, other=15, opens=217, clicks=5, unsub=2, mkt=1, sales=0, opps=0)
dr, orate, ctr = E['deliv'] / E['recip'], E['opens'] / E['deliv'], E['clicks'] / E['deliv']
s = S[8]
set_paras(sh(s, 2), [['eDM', ' · Indonesia · MIC-770 V3 + iCAM-540']]); sh(s, 2).width = Inches(4.3)
set_paras(sh(s, 3), [['Cleaner Data Could Add 487 Inboxes'],
                     [f'Sent 11/12–11/14 to Indonesia: {E["deliv"]:,} inboxes reached, {E["opens"]} opens ({orate*100:.1f}%) and {E["mkt"]} MKT Lead so far']])
sub = sh(s, 3).text_frame.paragraphs[1]
for r in sub.runs:
    r.font.size = Pt(16); r.font.bold = False; r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
for sid, v in ((9, f'{E["deliv"]:,}'), (10, f'Delivery rate {dr*100:.1f}%'), (14, f'{E["opens"]:,}'), (15, f'Open rate {orate*100:.1f}%'),
               (19, str(E['clicks'])), (20, f'CTR {ctr*100:.2f}%'), (24, str(E['mkt'])), (28, str(E['sales'])), (29, 'As of 11/25'),
               (33, str(E['opps'])), (34, 'As of 11/25')):
    set_paras(sh(s, sid), [v])
sh(s, 31).fill.solid(); sh(s, 31).fill.fore_color.rgb = sh(s, 26).fill.fore_color.rgb      # Opportunities card: same tint as the rest
for pa in sh(s, 33).text_frame.paragraphs:
    for r in pa.runs: r.font.color.rgb = BLUE
delete(s, {5})
fit_picture(s, '/tmp/claude-0/-home-user-joshua/f46f4952-f391-57df-b5d6-f1d0759cd349/scratchpad/kv_nov.png', 1.11, 3.95, 3.47, 2.35, 'MailBee KV MIC-770 V3')
set_paras(sh(s, 44), [['Delivery breakdown', '', '']])
delete(s, {45, 46, 47, 48, 49, 50})
from pptx.enum.chart import XL_CHART_TYPE
cd = CategoryChartData(number_format='0.0%'); cd.categories = ['Delivered', 'Hard bounce', 'Other']
cd.add_series('s', [E['deliv'], E['bounce'], E['other']])
gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(4.9), Inches(4.3), Inches(1.95), Inches(1.95), cd)
gf.name = 'Ring 寄達率'
ch_ = gf.chart; ch_.has_legend = False; ch_.has_title = False
CN = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
dn = next(ch_._chartSpace.iter(CN + 'doughnutChart'))
for hs in list(dn.iter(CN + 'holeSize')): dn.remove(hs)
hs = etree.SubElement(dn, CN + 'holeSize'); hs.set('val', '74')
for dl in list(dn.iter(CN + 'dLbls')): dl.getparent().remove(dl)
for i_, col in enumerate((BLUE, GRAY, RGBColor(0xCB, 0xCB, 0xCB))):
    pt = ch_.plots[0].series[0].points[i_]
    pt.format.fill.solid(); pt.format.fill.fore_color.rgb = col; pt.format.line.fill.background()
rv = textbox(s, 4.9, 4.98, 1.95, 0.6, [(f'{dr*100:.1f}%', 16, True, BLUE), ('Delivery rate', 9, False, RGBColor(0x66, 0x66, 0x66))], PP_ALIGN.CENTER)
lg = [textbox(s, 7.0, 4.42, 2.0, 0.3, [(f'{E["recip"]:,} recipients', 12, True, RGBColor(0x1A, 0x1A, 0x1A))])]
for j, (lab, v, col) in enumerate((('Delivered', E['deliv'], BLUE), ('Hard bounce', E['bounce'], GRAY), ('Other undelivered', E['other'], RGBColor(0xCB, 0xCB, 0xCB)))):
    y = 4.88 + j * 0.36
    chip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.0), Inches(y + 0.06), Inches(0.13), Inches(0.13))
    chip.fill.solid(); chip.fill.fore_color.rgb = col; chip.line.fill.background(); chip.shadow.inherit = False
    lg.append(chip)
    lg.append(textbox(s, 7.2, y, 1.8, 0.28, [(f'{lab} {v:,}', 10.5, False, RGBColor(0x4D, 0x4D, 0x4D))]))
t = T(); effects = [eff_wheel(t, gf.shape_id, 0), eff_fade(t, rv.shape_id, 700, 700)]
for k_, x_ in enumerate(lg):
    effects.append(eff_fade(t, x_.shape_id, 900 + k_ * 80, 500))
replace_timing(s, timing_xml(effects, [rv.shape_id] + [x_.shape_id for x_ in lg], [gf.shape_id]))
set_paras(sh(s, 36), ['Mostly invalid addresses'])
set_paras(sh(s, 37), [f'{E["bounce"]} of {E["recip"]-E["deliv"]} undelivered addresses hard-bounced; a CRM cleanup removes them before the next send'])
set_paras(sh(s, 38), ['Product clicks come next'])
set_paras(sh(s, 39), [f'{E["opens"]} opens and {E["clicks"]} clicks; the next send adds a trackable product link'])
set_paras(sh(s, 41), ['Marcom cleans CRM contact data, then retests with a machine-vision case and a product link'])
set_paras(sh(s, 42), ['Source: MailBee report aae3e9b477, sent 11/12–11/14 to Indonesia; data as of 11/25. Rates use delivered as the denominator. '
                      'Leads and opportunities as of 11/25. Subject test: Appendix A.'])
set_paras(sh(s, 43), ['5'])

# ---- Indonesia accents: flag chip next to the tag + faint flag tile (brand rounded-square, 23deg) as a watermark
ID_RED = 'E70011'


def flag_tile(slide, cx, cy, side, rot=23, red_a=9, line_a=22, name='Indonesia flag tile'):
    sp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx - side / 2), Inches(cy - side / 2), Inches(side), Inches(side))
    sp.name = name; sp.adjustments[0] = 0.16; sp.rotation = rot; sp.shadow.inherit = False
    spPr = sp._element.spPr
    for tag in ('solidFill', 'gradFill', 'noFill', 'ln'):
        for e_ in spPr.findall(A_NS + tag): spPr.remove(e_)
    g = etree.fromstring(
        f'<a:gradFill xmlns:a="{NS["a"]}" flip="none" rotWithShape="1"><a:gsLst>'
        f'<a:gs pos="0"><a:srgbClr val="{ID_RED}"><a:alpha val="{red_a * 1000}"/></a:srgbClr></a:gs>'
        f'<a:gs pos="50000"><a:srgbClr val="{ID_RED}"><a:alpha val="{red_a * 1000}"/></a:srgbClr></a:gs>'
        f'<a:gs pos="50000"><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:gs>'
        f'<a:gs pos="100000"><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:gs>'
        f'</a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>')
    ln = etree.fromstring(f'<a:ln xmlns:a="{NS["a"]}" w="15875"><a:solidFill><a:srgbClr val="{ID_RED}"><a:alpha val="{line_a * 1000}"/></a:srgbClr></a:solidFill></a:ln>')
    spPr.find(A_NS + 'prstGeom').addnext(g); g.addnext(ln)
    tree = slide.shapes._spTree; tree.remove(sp._element); tree.insert(2, sp._element)
    return sp


def flag_chip(slide, x, y, w=0.36, h=0.24):
    top = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h / 2))
    bot = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + h / 2), Inches(w), Inches(h / 2))
    top.fill.solid(); top.fill.fore_color.rgb = RGBColor.from_string(ID_RED); top.line.fill.background()
    bot.fill.solid(); bot.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF); bot.line.fill.background()
    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    frame.fill.background(); frame.line.color.rgb = RGBColor(0xCB, 0xCB, 0xCB); frame.line.width = Pt(0.75)
    for sp_, nm_ in ((top, 'Flag red'), (bot, 'Flag white'), (frame, 'Flag frame')):
        sp_.name = nm_; sp_.shadow.inherit = False
    return top, bot, frame


_tag = sh(s, 2)
flag_chip(s, Emu(_tag.left + _tag.width).inches + 0.14, Emu(_tag.top).inches + (Emu(_tag.height).inches - 0.24) / 2)
flag_tile(s, 12.2, 5.6, 4.6, red_a=8, line_a=12)

# ================================================================ SLIDE 5 -> page 8: Appendix A, MailBee detail
s = S[5]
set_paras(sh(s, 115), ['Appendix A · MailBee eDM detail']); sh(s, 115).width = Inches(3.4)
set_paras(sh(s, 118), [['Subject D Led the Test, Not the Send', 'Indonesia MIC-770 V3 + iCAM-540 eDM; the test and the full send reached different audiences', '', '']])
set_paras(sh(s, 43), ['MIC-770 V3 + iCAM-540'])
set_paras(sh(s, 50), ['Indonesia'])
for r in sh(s, 50).text_frame.paragraphs[0].runs: r.font.size = Pt(9)
set_paras(sh(s, 53), ['11/12–11/14'])
for r in sh(s, 53).text_frame.paragraphs[0].runs: r.font.size = Pt(9)
row1 = {56: (f'{E["deliv"]:,}', f'({dr*100:.2f}%)'), 59: (f'{E["opens"]}', f'({orate*100:.2f}%)'), 62: (str(E['clicks']), f'({ctr*100:.2f}%)'),
        65: (str(E['unsub']), '(0.09%)')}
for sid, (a_, b_) in row1.items():
    set_paras(sh(s, sid), [[a_], [b_]])
for sid, v in ((68, str(E['mkt'])), (71, str(E['sales'])), (74, str(E['opps']))):
    set_paras(sh(s, sid), [v])
delete(s, {45})   # old October key visual in row 1
# remove the October (row 2) cells, image and lines, then pull the lower block up
for x_ in list(s.shapes):
    tp = Emu(x_.top).inches
    if 3.705 <= tp <= 4.67 and Emu(x_.left).inches >= 1.0 and x_.shape_id not in (106,):
        x_._element.getparent().remove(x_._element)
UP = 0.95
sh(s, 5).height = Inches(Emu(sh(s, 5).height).inches - UP)
sh(s, 7).height = Inches(Emu(sh(s, 7).height).inches - UP)
for sid in (106, 107, 108):
    sh(s, sid).top = Inches(Emu(sh(s, sid).top).inches - UP)
fit_picture(s, '/tmp/claude-0/-home-user-joshua/f46f4952-f391-57df-b5d6-f1d0759cd349/scratchpad/kv_nov.png', 2.16, 2.78, 1.62, 0.90, 'MailBee KV MIC-770 V3')
set_paras(sh(s, 106), ['Subject test: ~83 delivered per group; D led at 23.17%, then 12.38% in the full send'])
tbl = sh(s, 109).table
tr_tpl = tbl._tbl.tr_lst[3]
for _ in range(2):
    tr_tpl.addnext(copy.deepcopy(tr_tpl))
tests = [('A', 'First-round test', 83, 11, 0), ('B', 'First-round test', 83, 15, 0), ('C', 'First-round test', 83, 14, 0),
         ('D', 'First-round test (winner)', 82, 19, 0), ('E', 'First-round test', 84, 10, 2),
         ('Full send', 'Version D: Edge AI + Vision AI: Kombinasi Cerdas untuk Industri', 1195, 148, 3)]
set_cell(tbl.cell(0, 3), 'Opens (rate)'); set_cell(tbl.cell(0, 4), 'Clicks (rate)')
for ri, (g, subj, dl, op, ck) in enumerate(tests, 1):
    for ci, v in enumerate([g, subj, f'{dl:,}', f'{op} ({op/dl*100:.2f}%)', f'{ck} ({ck/dl*100:.2f}%)']):
        set_cell(tbl.cell(ri, ci), v)
for r_ in tbl.rows:
    r_.height = Inches(0.235)
for c_ in [c for r_ in tbl.rows for c in r_.cells]:
    c_.margin_top = c_.margin_bottom = Inches(0.02)
    for pa in c_.text_frame.paragraphs:
        for rn in pa.runs: rn.font.size = Pt(9.5)
sh(s, 109).top = Inches(5.02 - UP + 0.15)
set_paras(sh(s, 110), [['Source: ', 'MailBee', ' report aae3e9b477, data as of 11/25; delivered per group = opens ÷ open rate, summing to 1,610. Rates use delivered as the denominator; unsubscribe rate as reported by MailBee.']])
set_paras(sh(s, 111), ['8'])

# ================================================================ delete unused slides, reorder
sld = prs.slides._sldIdLst
ids = list(sld)
round_corners(sh(S[4], 25), 0.035)                                   # top-2 panel
for sid in (7, 12, 17, 22, 26, 31, 4, 6):                              # eDM KPI cards + KV frame
    round_corners(sh(S[8], sid), 0.07)
for sl_, (cy_, ch_, ty_) in ((S[9], (1.6, 4.95, 2.4)), (S[10], (1.5, 5.0, 2.3))):
    delete(sl_, {4, 5})                                                # old table back-plates
    tag_, ttl_ = sh(sl_, 2), sh(sl_, 3)
    tag_.left, tag_.top = Inches(1.11), Inches(0.95)
    ttl_.left = Inches(1.11 + Emu(tag_.width).inches + 0.2); ttl_.top = Inches(0.9)
    card_parts = web_card(sl_, 1.11, cy_, 11.11, ch_)
    tree_ = sl_.shapes._spTree
    for i_, el_ in enumerate([card_parts[0], card_parts[1]] + list(card_parts[2])):   # card behind the table
        tree_.remove(el_._element); tree_.insert(2 + i_, el_._element)
    gf_ = [x_ for x_ in sl_.shapes if x_.has_table][0]
    fit_table(gf_, 1.31, ty_, 10.71)
    tbl_bottom = ty_ + sum(Emu(r.height).inches for r in gf_.table.rows)
    for r_ in ttl_.text_frame.paragraphs[0].runs: r_.font.size = Pt(24)
    for x_ in sl_.shapes:
        if x_.has_text_frame and x_.shape_id not in (2, 3) and 5.4 < Emu(x_.top).inches < 6.0:   # note under the table
            x_.left, x_.width, x_.top = Inches(1.31), Inches(10.71), Inches(tbl_bottom + 0.12)
        elif x_.has_text_frame and 6.6 < Emu(x_.top).inches < 6.95:                               # source line
            x_.left = Inches(1.11)
for sl_ in (S[3], S[18], S[4], S[2], S[8], S[6], S[5]):
    motif_frames(sl_, 12.18, 0.66, 0.5, 'light', alpha=34)
def hero_bands(slide, c0='0B2545', c1='0F4A86', n=16, overlap=0.03):
    """stepped 45-degree background: n diagonal colour blocks from c0 (top-left) to c1 (bottom-right),
    the faint banded look of the advantech.com hero instead of a perfectly smooth gradient"""
    import math as _m
    SW_, SH_ = Emu(prs.slide_width).inches, Emu(prs.slide_height).inches
    smax = SW_ + SH_                                  # x + y runs 0 .. smax across the slide
    step = smax / n; made = []
    for i in range(n):
        cmid = (i + 0.5) * step                       # band centre line: x + y = cmid
        pts = []
        for x_ in (0.0, SW_):
            y_ = cmid - x_
            if 0 <= y_ <= SH_: pts.append((x_, y_))
        for y_ in (0.0, SH_):
            x_ = cmid - y_
            if 0 <= x_ <= SW_: pts.append((x_, y_))
        pts = sorted(set(pts))
        (xa, ya), (xb, yb) = pts[0], pts[-1]
        cx_, cy_ = (xa + xb) / 2, (ya + yb) / 2
        L_ = _m.hypot(xb - xa, yb - ya) + step * 2 + 0.5
        W_ = step / _m.sqrt(2) + overlap               # perpendicular width of the band
        sp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx_ - L_ / 2), Inches(cy_ - W_ / 2), Inches(L_), Inches(W_))
        sp.name = f'Hero band {i + 1}'; sp.rotation = 315; sp.shadow.inherit = False
        sp.fill.solid(); sp.fill.fore_color.rgb = RGBColor.from_string(_mix(c0, c1, i / (n - 1))); sp.line.fill.background()
        made.append(sp)
    tree = slide.shapes._spTree
    for i_, sp in enumerate(made):
        tree.remove(sp._element); tree.insert(2 + i_, sp._element)
    return made


hero_bands(S[1]); hero_bands(S[7])                                    # cover + divider
# the opaque bands hide the layout logo on the divider: put the VI logo (bottom-right) on top of the slide itself
_lp = [x for x in [l for l in prs.slide_layouts if l.name == 'Title and body'][0].shapes if x.shape_type == 13][0]
_lg = S[7].shapes.add_picture(_io.BytesIO(_lp.image.blob), prs.slide_width - Inches(0.21) - _lp.width,
                              prs.slide_height - Inches(0.22) - _lp.height, _lp.width, _lp.height)
_lg.name = 'Advantech logo'
keep_order = [1, 18, 4, 2, 8, 6, 7, 5, 3, 9, 10, 11, 12, 13, 14, 17]
for i in (15, 16):
    prs.part.drop_rel(ids[i - 1].rId); sld.remove(ids[i - 1])
for e in [ids[i - 1] for i in keep_order]:
    sld.remove(e)
for e in [ids[i - 1] for i in keep_order]:
    sld.append(e)
# company VI: on content pages the Advantech logo sits bottom-right (move it on the layout itself)
body_layout = [l for l in prs.slide_layouts if l.name == 'Title and body'][0]
vi_logo = [x for x in body_layout.shapes if x.shape_type == 13][0]
vi_logo.left = prs.slide_width - Inches(0.21) - vi_logo.width
vi_logo.top = prs.slide_height - Inches(0.22) - vi_logo.height
LOGO_X = Emu(vi_logo.left).inches
for n_, sl in enumerate(prs.slides, 1):
    for x in sl.shapes:
        if not x.has_text_frame:
            continue
        top_, left_, right_ = Emu(x.top).inches, Emu(x.left).inches, Emu(x.left + x.width).inches
        if x.text_frame.text.strip().isdigit() and top_ > 6.7:          # page number -> bottom-left
            set_paras(x, [str(n_)])
            x.left, x.top, x.width, x.height = Inches(0.5), Inches(7.02), Inches(0.5), Inches(0.26)
            for pa in x.text_frame.paragraphs: pa.alignment = PP_ALIGN.LEFT
        elif sl.slide_layout is body_layout and top_ > 6.45 and right_ > LOGO_X - 0.12:   # keep footnotes clear of the logo
            x.width = Inches(LOGO_X - 0.12 - left_)
# advantech.com aqua (#E1EEFA) replaces the old light-blue tints in shape, table and chart fills
AQUA = 'E1EEFA'
OLD_TINTS = {'EEF3F8', 'E5ECF3'}
for sl in prs.slides:
    for fill in sl._element.iter(A_NS + 'solidFill'):
        par = fill.getparent()
        if par.tag.endswith('}rPr') or par.tag.endswith('}defRPr'):
            continue                                                  # leave text colours alone
        for clr in list(fill):
            if (clr.tag == A_NS + 'srgbClr' and clr.get('val') in OLD_TINTS) or \
               (clr.tag == A_NS + 'schemeClr' and clr.get('val') == 'accent4'):
                new = etree.SubElement(fill, A_NS + 'srgbClr'); new.set('val', AQUA)
                for ch in list(clr): new.append(ch)
                fill.remove(clr)
    for shp in sl.shapes:
        if getattr(shp, 'has_chart', False) and shp.has_chart:
            for clr in shp.chart._chartSpace.iter(A_NS + 'srgbClr'):
                if clr.get('val') in OLD_TINTS:
                    clr.set('val', AQUA)
PUNCT = set('×·’‘“”…÷≥≤→–—')
def _split_punct(root):
    n_ = 0
    for r in list(root.iter(A_NS + 'r')):
        t_ = r.find(A_NS + 't')
        if t_ is None or not t_.text or not any(ch in PUNCT for ch in t_.text):
            continue
        segs = []
        for ch in t_.text:
            kind = ch in PUNCT
            if segs and segs[-1][0] == kind: segs[-1][1] += ch
            else: segs.append([kind, ch])
        for kind, txt in segs:
            nr = copy.deepcopy(r); nr.find(A_NS + 't').text = txt
            if kind:
                rpr = nr.find(A_NS + 'rPr')
                if rpr is None:
                    rpr = etree.Element(A_NS + 'rPr'); nr.insert(0, rpr)
                for tag in ('latin', 'ea', 'cs'):
                    for old in rpr.findall(A_NS + tag): rpr.remove(old)
                # schema order inside rPr: ln, fill..., effect..., highlight, uLnTx/uLn, uFillTx/uFill, latin, ea, cs, sym, hlinkClick...
                anchor = None
                for tag in ('sym', 'hlinkClick', 'hlinkMouseOver', 'rtl', 'extLst'):
                    anchor = rpr.find(A_NS + tag)
                    if anchor is not None: break
                for tag in ('latin', 'ea', 'cs'):
                    el = etree.Element(A_NS + tag); el.set('typeface', 'Arial')
                    if anchor is not None: anchor.addprevious(el)
                    else: rpr.append(el)
            r.addprevious(nr)
        r.getparent().remove(r); n_ += 1
    return n_
punct_runs = sum(_split_punct(sl._element) for sl in prs.slides)
print('punctuation runs split:', punct_runs)
prs.core_properties.title = 'ISG2 November Marketing Report'
prs.save(OUT)
print('saved', OUT)
