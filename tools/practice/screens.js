const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
// Full-page phone screenshots of every tab and chip on the recorded practice day, plus a game pop-up and the bet sheet,
// for the fresh-eyes review (Scott, Dec 29 2026 9:27-9:28 AM: check that screens make sense, work well and look good).
// Usage: node tools/practice/screens.js <site_dir> <out_dir>
const dir=path.resolve(process.argv[2]||'.'),day=path.join(__dirname,'day');
const R=JSON.parse(fs.readFileSync(path.join(day,'responses.json'))),when=JSON.parse(fs.readFileSync(path.join(day,'when.json'))).at;
const strip=u=>{try{const x=new URL(u);x.searchParams.delete('t');x.searchParams.delete('_');return x.toString()}catch(e){return u}};const RS={};Object.keys(R).forEach(u=>RS[strip(u)]=R[u]);
const out=path.resolve(process.argv[3]||'screens');fs.mkdirSync(out,{recursive:true});
(async()=>{const b=await chromium.launch();const c=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:1.5,isMobile:true,hasTouch:true,timezoneId:'America/Chicago'});
 await c.route('**/*',r=>{const u=r.request().url();if(u.startsWith('https://site.test/')){const pn=new URL(u).pathname.slice(1)||'index.html';const f=pn==='data.json'?path.join(day,'data.json'):path.join(dir,pn);return fs.existsSync(f)&&fs.statSync(f).isFile()?r.fulfill({path:f}):r.fulfill({status:404,body:''})}
  if(/supabase\.co/.test(u))return r.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*'},body:'[]'});const hit=R[u]||RS[strip(u)];if(hit)return r.fulfill({status:200,body:Buffer.from(hit.b,'base64'),headers:{'content-type':hit.ct,'access-control-allow-origin':'*'}});return r.fulfill({status:404,body:''})});
 const p=await c.newPage();await p.clock.install({time:new Date(when)});await p.addInitScript(()=>{try{localStorage.setItem('cs-tour-v1','1')}catch(e){}});
 await p.goto('https://site.test/index.html');await p.waitForTimeout(7000);await p.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));await p.waitForTimeout(5000);
 const tabs=await p.evaluate(()=>[...document.querySelectorAll('nav [data-tab]')].map(x=>x.getAttribute('data-tab')));
 for(const t of tabs){await p.evaluate(t=>{document.querySelector('nav [data-tab="'+t+'"]').click();window.scrollTo(0,0)},t);await p.waitForTimeout(1800);
  const chips=await p.evaluate(()=>[...document.querySelectorAll('.stbar .stm button')].filter(e=>e.offsetParent!==null).map(e=>e.innerText.trim()));
  for(let i=0;i<Math.max(1,chips.length);i++){if(chips.length){await p.evaluate(i=>{const e=[...document.querySelectorAll('.stbar .stm button')].filter(e=>e.offsetParent!==null)[i];e&&e.click();window.scrollTo(0,0)},i);await p.waitForTimeout(1200)}
   await p.evaluate(()=>document.querySelectorAll('.ov').forEach(o=>o.remove()));
   const nm=(t+'_'+(chips[i]||'main')).replace(/[^a-z0-9]+/gi,'_').toLowerCase();await p.screenshot({path:path.join(out,nm+'.png'),fullPage:true});console.log(nm)}}
 // a game pop-up and the bet sheet
 await p.evaluate(()=>{document.querySelector('nav [data-tab="today"]').click()});await p.waitForTimeout(1500);
 await p.evaluate(()=>{const r=[...document.querySelectorAll('[data-act=game]')].find(r=>r.offsetParent!==null&&/NFL|Green Bay|Buffalo/.test(r.innerText));r&&r.click()});await p.waitForTimeout(900);await p.screenshot({path:path.join(out,'popup_game.png'),fullPage:false});
 await p.evaluate(()=>{const e=document.querySelector('.ov .pagame [data-pa=open]');e&&e.click()});await p.waitForTimeout(800);await p.screenshot({path:path.join(out,'popup_betsheet.png')});console.log('popups');
 await b.close()})();
