// Usage: NODE_PATH=$(npm root -g) node linkedin_media_shots.js posts.json out_dir
// posts.json = [{"id": "<LinkedIn Post ID>", "urn": "urn:li:share:..."}, ...]
// Screenshots the largest img/video/iframe (post media only) from the public embed page.
const {chromium}=require('playwright');const fs=require('fs');
const L=JSON.parse(fs.readFileSync(process.argv[2]));const out=process.argv[3];
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:552,height:1400},deviceScaleFactor:3});
for(const it of L){const f=`${out}/${it.id.replace(/[^0-9A-Za-z]/g,'_')}.png`;
 try{await p.goto('https://www.linkedin.com/embed/feed/update/'+it.urn,{timeout:45000,waitUntil:'networkidle'});await p.waitForTimeout(3500);
  const h=await p.evaluateHandle(()=>{let best=null,ba=0;for(const e of document.querySelectorAll('img,video,iframe')){const r=e.getBoundingClientRect();const a=r.width*r.height;if(r.width>200&&a>ba){ba=a;best=e;}}return best;});
  const el=h.asElement(); if(!el){console.log('NOIMG',it.urn);continue;}
  const tag=await el.evaluate(e=>e.tagName); const bb=await el.boundingBox();
  await el.screenshot({path:f}); console.log('ok',tag,Math.round(bb.width),Math.round(bb.height),it.urn);
 }catch(e){console.log('ERR',it.urn,e.message.slice(0,120))}}
await b.close()})();
