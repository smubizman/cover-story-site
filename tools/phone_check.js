// Cover Story daily app check (phone + computer): usage node tools/phone_check.js <site folder> ["iPhone 13"|desk]
// Phone interaction check: every tab and section -> scroll to the bottom and hold; swipe every sideways row; confirm we stay put.
const {chromium,devices}=require('playwright');const fs=require('fs');const path=require('path');const R=process.argv[2]||'.';
const DEV=process.argv[3]||'iPhone 13';
(async()=>{const b=await chromium.launch();const ctx=await b.newContext(DEV==='desk'?{viewport:{width:1366,height:900}}:{...devices[DEV]});const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(()=>{try{localStorage.setItem('cs-tour-v1','1')}catch(e){}});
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
    const nm=String(im.className)||'img';if(op<.6)out.push(nm+' is faded ('+op.toFixed(2)+')');if(cov>=2)out.push(nm+' is covered by '+by)}
   ims.forEach(im=>im.style.pointerEvents='');return [...new Set(out)].slice(0,6)});
  ib.forEach(x=>bad.push(where+': '+x));
  await p.evaluate(()=>scrollTo(0,0));}}
console.log(DEV,'problems:',bad.length?'\n  '+bad.join('\n  '):'none','| errors:',errs.join('; ')||'none');await b.close()})();
