// Renders the text layer for one language: node overlay.js <en|zh> <framesDir> <outDir> [--at s06:40,s12:100] [--shots s01,s02]
// Fonts (OFL) are read from FONT_DIR (node_modules/@expo-google-fonts). One transparent PNG per frame; identical frames are hard-linked.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [lang, frames, out] = process.argv.slice(2), opt = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : ''; };
const SHOTS = { s01: 96, s02: 96, s03: 96, s04: 120, s05: 72, s06: 144, s07: 72, s08: 72, s09: 120, s10: 72, s11: 96, s12: 144, s13: 144, s14: 84 };
const F = process.env.FONT_DIR, face = (fam, w, f) => `@font-face{font-family:"${fam}";font-weight:${w};src:url(data:font/ttf;base64,${fs.readFileSync(path.join(F, f)).toString('base64')})}`;
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } }); p.on('pageerror', e => { console.error('PAGE', e.message); process.exitCode = 1; });
  await p.goto('file://' + path.join(__dirname, 'overlay_page.html'));
  await p.addStyleTag({ content: [face('Michroma', 400, 'michroma/400Regular/Michroma_400Regular.ttf'), face('Barlow', 500, 'barlow/500Medium/Barlow_500Medium.ttf'), face('Barlow', 600, 'barlow/600SemiBold/Barlow_600SemiBold.ttf'), face('Barlow', 700, 'barlow/700Bold/Barlow_700Bold.ttf'),
    ...(lang === 'zh' ? [face('Noto Sans TC', 500, 'noto-sans-tc/500Medium/NotoSansTC_500Medium.ttf'), face('Noto Sans TC', 600, 'noto-sans-tc/600SemiBold/NotoSansTC_600SemiBold.ttf'), face('Noto Sans TC', 700, 'noto-sans-tc/700Bold/NotoSansTC_700Bold.ttf')] : [])].join('\n') });
  const anch = {}; for (const s in SHOTS) anch[s] = JSON.parse(fs.readFileSync(path.join(frames, s, 'anchors.json')));
  await p.evaluate(([l, a, g]) => init(l, a, g), [lang, anch, 'data:image/png;base64,' + fs.readFileSync(path.join(__dirname, 'assets/advantech_logo.png')).toString('base64')]);
  const at = opt('--at'), only = opt('--shots').split(',').filter(Boolean), todo = [];
  if (at) at.split(',').forEach(x => { const [s, f] = x.split(':'); todo.push([s, +f]); });
  else for (const s in SHOTS) if (!only.length || only.includes(s)) for (let f = 0; f < SHOTS[s]; f++) todo.push([s, f]);
  let last = '', lastP = '';
  for (const [s, f] of todo) {
    const o = path.join(out, s, `t_${String(f).padStart(4, '0')}.png`); fs.mkdirSync(path.dirname(o), { recursive: true }); fs.rmSync(o, { force: true });
    const key = await p.evaluate(([s, f, n]) => draw(s, f, n), [s, f, SHOTS[s]]);
    if (key === last) { fs.linkSync(lastP, o); continue; }
    fs.writeFileSync(o, Buffer.from(await p.evaluate(() => png()), 'base64')); last = key; lastP = o;
  }
  await b.close(); console.log(lang, todo.length, 'frames');
})();
