"""Usage: python3 -I example_data_classify.py <csv_folder> <YYYY-MM>
Compute November ISG2 numbers from the LinkedIn/Hootsuite export (no invented values)."""
import csv, glob, re, collections

import sys, os
D = (sys.argv[1].rstrip('/') + '/') if len(sys.argv) > 1 else './'   # folder with the unzipped Hootsuite CSVs
MONTH = sys.argv[2] if len(sys.argv) > 2 else '2026-11'          # YYYY-MM
PAT = re.compile(r'\b(ARK|EPC|MIC|UNO|AIR|DS)-\d{2,4}[A-Z]?')
LINES = ['ARK', 'AIR', 'MIC', 'DS', 'UNO', 'EPC']
num = lambda x: float(x or 0)


def load():
    rows = list(csv.DictReader(open(glob.glob(D + '*posts_table.csv')[0], encoding='utf-8-sig')))
    nov = [r for r in rows if r['Date (GMT)'][:7] == MONTH]
    nov.sort(key=lambda r: r['Date (GMT)'])
    for r in nov:
        r['codes'] = sorted(set(m.group(0) for m in PAT.finditer(r['Post Message'])))
        r['fams'] = sorted(set(c.split('-')[0] for c in r['codes']))
        r['isg2'] = bool(r['codes'])
    return nov


def agg(rs):
    n = len(rs)
    imp = sum(num(r['Impressions']) for r in rs)
    clk = sum(num(r['Clicks']) for r in rs)
    rea = sum(num(r['Reactions']) for r in rs)
    cm = sum(num(r['Comments']) for r in rs)
    sh = sum(num(r['Shares']) for r in rs)
    return dict(n=n, imp=imp, clk=clk, rea=rea, cm=cm, sh=sh,
                imp_pp=imp / n if n else None, ctr=clk / imp if imp else None,
                rea_pp=rea / n if n else None, sh_pp=sh / n if n else None,
                cm_pp=cm / n if n else None,
                er=(rea + cm + sh) / imp if imp else None)


def compute():
    nov = load()
    isg = [r for r in nov if r['isg2']]
    non = [r for r in nov if not r['isg2']]
    out = dict(posts=nov, page=agg(nov), isg=agg(isg), non=agg(non), lines={})
    for f in LINES:
        out['lines'][f] = agg([r for r in isg if f in r['fams']])
    out['rank'] = {r['LinkedIn Post ID']: i + 1 for i, r in
                   enumerate(sorted(nov, key=lambda r: -num(r['Impressions'])))}
    return out


if __name__ == '__main__':
    d = compute()
    for k in ('page', 'isg', 'non'):
        print(k, {a: round(b, 4) for a, b in d[k].items()})
    for f, v in d['lines'].items():
        print(f, v['n'], v['imp_pp'] and round(v['imp_pp']), v['ctr'] and round(v['ctr'], 4))
    top = sorted(d['posts'], key=lambda r: -num(r['Impressions']))[:6]
    for r in top:
        print(d['rank'][r['LinkedIn Post ID']], r['Date (GMT)'][:10], r['Impressions'], r['codes'], r['Post Message'][:50].replace('\n', ' '))
