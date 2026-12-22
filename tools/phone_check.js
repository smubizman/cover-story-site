// Cover Story daily app check (phone + computer): usage node tools/phone_check.js <site folder> ["iPhone 13"|desk]
// Phone interaction check: every tab and section -> scroll to the bottom and hold; swipe every sideways row; confirm we stay put.
const {chromium,devices}=require('playwright');const fs=require('fs');const path=require('path');const R=process.argv[2]||'.';
const DEV=process.argv[3]||'iPhone 13';
(async()=>{const b=await chromium.launch();const ctx=await b.newContext(DEV==='desk'?{viewport:{width:1366,height:900}}:{...devices[DEV]});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
const THEME=process.argv[4]||'dark';
/* favorites = two teams that play today per the morning schedule (dash/myGames), so we can confirm they show on Today (added Dec 4 after the Stars game was missing) */
let FAVT=[];try{const D=JSON.parse(fs.readFileSync(path.join(R,'data.json'),'utf8'));const g=((D.dash||{}).myGames||{}).g||[];const td=new Date().toLocaleDateString('en-US',{timeZone:'America/Chicago'});
 const UF=(((D.ui||{}).favs||{}).teams)||[];/* the owner's saved teams (the site uses these, not the test's) */
 for(const f of UF){const x=g.find(r=>r.sp===f.sp&&(r.home.abbr===f.abbr||r.away.abbr===f.abbr)&&new Date(r.start).toLocaleDateString('en-US',{timeZone:'America/Chicago'})===td&&Date.parse(r.start)>Date.now()+30*60e3);if(x&&FAVT.length<4)FAVT.push({sp:f.sp,abbr:f.abbr,full:f.full,short:f.name||f.abbr,keep:1})}
 if(!UF.length)for(const sp of ['nba','nhl','nfl','cbb']){const x=g.find(r=>r.sp===sp&&new Date(r.start).toLocaleDateString('en-US',{timeZone:'America/Chicago'})===td&&Date.parse(r.start)>Date.now()+30*60e3);if(x&&FAVT.length<2)FAVT.push({sp,abbr:x.home.abbr,full:x.home.name,short:x.home.short||x.home.abbr})}}catch(e){}
await p.addInitScript(()=>{try{new MutationObserver(()=>{document.querySelectorAll('.ov').forEach(o=>{if(o.querySelector('.rv'))o.remove()})}).observe(document,{subtree:true,childList:true});}catch(e){}});
await p.addInitScript(([f,t])=>{try{localStorage.setItem('cs-tour-v1','1');localStorage.setItem('cs-theme',t);if(f.length)localStorage.setItem('cs-fav-v1',JSON.stringify(f.map(x=>({sp:x.sp,abbr:x.abbr,full:x.full}))))}catch(e){}},[FAVT,THEME]);
await p.route('https://site.test/**',r=>{let u=new URL(r.request().url()).pathname;if(u==='/')u='/index.html';const f=path.join(R,u);if(!fs.existsSync(f))return r.fulfill({status:404,body:''});const ct=u.endsWith('.js')?'application/javascript':u.endsWith('.css')?'text/css':u.endsWith('.json')?'application/json':'text/html; charset=utf-8';r.fulfill({contentType:ct,body:fs.readFileSync(f)})});
await p.route(/espn\.com/,r=>r.fulfill({status:503,body:''}));
await p.goto('https://site.test/');await p.waitForTimeout(4000);
const cdp=DEV==='desk'?null:await ctx.newCDPSession(p);const bad=[];
async function swipe(x0,y,x1){await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:x0,y}]});for(let k=1;k<=8;k++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x0+(x1-x0)*k/8,y}]});await p.waitForTimeout(16)}await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await p.waitForTimeout(600)}
const tabs=await p.evaluate(()=>[...document.querySelectorAll('#tabs button')].map(x=>x.dataset.tab));
for(const tb of tabs){await p.click('#tabs button[data-tab='+tb+']');await p.waitForTimeout(1200);
 const n=await p.evaluate(()=>document.querySelectorAll('.stm button[data-i]').length);
 for(let i=0;i<Math.max(n,1);i++){if(n>1){await p.evaluate(i=>document.querySelector('.stm button[data-i="'+i+'"]').click(),i);await p.waitForTimeout(900)}
  const where=tb+'/'+i;
  for(let k=0;k<40;k++){await p.mouse.wheel(0,500);await p.waitForTimeout(60)}
  await p.waitForTimeout(500);const y0=await p.evaluate(()=>scrollY);const H=await p.evaluate(()=>document.scrollingElement.scrollHeight-innerHeight);
  await p.waitForTimeout(9000);const y1=await p.evaluate(()=>scrollY);
  if(H>50&&y0<H-60)bad.push(where+': could not reach the bottom ('+y0+' of '+H+')');
  if(Math.abs(y1-y0)>40)bad.push(where+': jumped from '+y0+' to '+y1+' while resting at the bottom');
  if(cdp){const rails=await p.evaluate(()=>[...document.querySelectorAll('*')].filter(e=>{const cs=getComputedStyle(e);const r=e.getBoundingClientRect();return (cs.overflowX==='auto'||cs.overflowX==='scroll')&&e.scrollWidth>e.clientWidth+20&&r.width>200&&r.height>40&&!e.closest('.stm')}).slice(0,4).map(e=>{e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return {y:r.top+r.height/2,c:String(e.className).slice(0,20)}}));
   for(const rl of rails){const y=await p.evaluate(()=>0);const before=await p.evaluate(()=>[document.querySelector('#tabs button.on, #tabs [aria-current]')?.dataset.tab,window.STI]);await p.evaluate(c=>{},0);
    const yy=await p.evaluate(c=>{const e=[...document.querySelectorAll('*')].find(x=>String(x.className).slice(0,20)===c&&x.scrollWidth>x.clientWidth+20);if(!e)return null;e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return r.top+r.height/2},rl.c);if(yy==null)continue;
    const t0=await p.evaluate(()=>document.querySelector('main').className);await swipe(330,yy,60);await swipe(60,yy,330);const t1=await p.evaluate(()=>document.querySelector('main').className);
    if(t0!==t1)bad.push(where+': swiping row '+rl.c+' changed the page ('+t0+' -> '+t1+')')}}
  /* images (balls, pucks, goalposts, logos): must be clearly visible and not covered (added Dec 3 after faded/covered balls slipped past) */
  const ib=await p.evaluate(()=>{const out=[];const ims=[...document.querySelectorAll('img')].filter(im=>{const R=im.getBoundingClientRect();return R.width>=12&&R.height>=12&&im.offsetParent&&!im.closest('[aria-hidden="true"]')});
   ims.forEach(im=>im.style.pointerEvents='auto');
   for(const im of ims){let op=1,e=im;while(e&&e!==document.body){op*=+getComputedStyle(e).opacity;e=e.parentElement}if(op<.05)continue;
    im.scrollIntoView({block:'center'});const R=im.getBoundingClientRect();let cov=0,by='';
    for(const [fx,fy] of [[.5,.5],[.3,.3],[.7,.3],[.3,.7],[.7,.7]]){const L=document.elementsFromPoint(R.left+R.width*fx,R.top+R.height*fy);const i=L.indexOf(im);if(i>0&&!L[0].closest('#tabs,.stbar,#srchb,#thb,.mmtabs,.slimbar')){cov++;by=L[0].tagName+'.'+String(L[0].className).slice(0,20)}}
    const nm=String(im.className)||'img';if(/\b(lfob|mtob|nwob)\b/.test(nm))continue;/* v1294: faint full-card sport art is meant to be faded (Scott, Dec 4) */if(op<.6)out.push(nm+' is faded ('+op.toFixed(2)+')');if(cov>=2)out.push(nm+' is covered by '+by)}
   ims.forEach(im=>im.style.pointerEvents='');return [...new Set(out)].slice(0,6)});
  ib.forEach(x=>bad.push(where+': '+x));
  /* broken words on screen, and games with no win chance (added Dec 4) */
  const tx=await p.evaluate(()=>{const o=[];const t=document.querySelector('main')?document.querySelector('main').innerText:document.body.innerText;const m=t.match(/.{0,30}\b(undefined|NaN|null%|\[object Object\])\b.{0,20}/);if(m)o.push('broken text: "'+m[0].replace(/\n/g,' ')+'"');
   const up=[...document.querySelectorAll('.lfeat,.mtg')].filter(e=>e.offsetParent&&!e.matches('.mnx,.golfc')/* v1313: next-game cards (days out) and the golf card have no win chance */&&!/Final|Live|Postponed|Canceled|Half|OT\b|Q[1-4]|P[1-3]|\d(st|nd|rd|th)\b/.test(e.innerText));const no=up.filter(e=>!/%/.test(e.innerText));
   const hrCT=+new Date().toLocaleString('en-US',{timeZone:'America/Chicago',hour:'numeric',hour12:false});/* Dec 10: before the 4:45 PM build many of today's games have no win chance yet; only check from 2 PM on */if(hrCT>=14&&up.length>=4&&no.length/up.length>0.2)o.push(no.length+' of '+up.length+' upcoming games show no win chance (e.g. '+no.slice(0,3).map(e=>e.innerText.split('\n').map(x=>x.replace(/[^\x20-\x7E]/g,'').trim()).filter(Boolean).slice(0,3).join(' ')).join(' / ')+')');return o});
  tx.forEach(x=>bad.push(where+': '+x));
  if(tb==='today'&&i===0&&FAVT.length){const mt=await p.evaluate(()=>{/* v1311: your teams lead the combined Today's Games row as .mfav cards */const T=[...document.querySelectorAll('.tnl .tnr.fav')];if(T.length)return T.map(x=>x.innerText).join(' ');const F=[...document.querySelectorAll('.mtg.mfav')];if(F.length)return F.map(x=>x.innerText).join(' ');const e=[...document.querySelectorAll('.mtt')].find(x=>/Your Teams Today/.test(x.innerText));return e?e.innerText:''});for(const f of FAVT)if(!mt.includes(f.short)&&!mt.includes(f.abbr))bad.push(where+': Your Teams Today is missing '+f.full+' (they play today)')}
  await p.evaluate(()=>scrollTo(0,0));}}
console.log(DEV+(THEME!=='dark'?' '+THEME:''),'problems:',bad.length?'\n  '+bad.join('\n  '):'none','| errors:',errs.join('; ')||'none');await b.close()})();
