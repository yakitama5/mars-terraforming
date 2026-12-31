/* 実際のMP4をローカル試写室から開き、章、コマ送り、音と版の切替を試す。 */
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {join,resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const fs = require('node:fs');
const starts = [1231,1321,1501,1621,1741,1891,2011,2281];

async function trial(browser,dir,width,mobile) {
  const page = await browser.newPage({locale:'ja-JP',viewport:{width,height:mobile?852:980}});
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',e=>{if(e.type()==='error') errors.push(e.text().slice(0,170));});
  await page.route('**/*', route=>{
    if(/^(file:|data:)/.test(route.request().url())) return route.continue();
    errors.push('外部通信');
    return route.abort();
  });
  const url=pathToFileURL(join(dir,'index.html')).href;
  // currentTime と実際に提示された映像の両方を検査。版の切替時は時刻の基点が変わる。
  await page.addInitScript(()=>{
    window.addEventListener('DOMContentLoaded',()=>{
      const v=document.querySelector('video');
      const mark=(now,p)=>{
        window.shown={time:p.mediaTime,src:v.currentSrc};
        v.requestVideoFrameCallback(mark);
      };
      v.requestVideoFrameCallback(mark);
    });
  });
  const marks=[];
  await page.goto(url,{waitUntil:'load'});
  page.setDefaultTimeout(12000);
  async function frame(g,first=1) {
    await page.waitForFunction(([g,first])=>{
      const v=document.querySelector('video');
      return v.readyState>=2 && !v.seeking && v.paused &&
        Math.abs(v.currentTime*30-(g-first))<.38 &&
        document.querySelector('#seek').value===String(g);
    },[g,first]);
    assert.equal(await page.inputValue('#frame'),String(g));
    await page.waitForFunction(([g,first])=>{
      const v=document.querySelector('video');
      return window.shown?.src===v.currentSrc &&
        first+Math.round(window.shown.time*30)===g;
    },[g,first]);
    marks.push(g);
  }
  const modes=await page.locator('#modes button').count();
  assert(modes===1||modes===4);
  await page.waitForFunction(()=>document.querySelector('video').readyState>=1);
  assert.deepEqual(await page.locator('.shot').evaluateAll(all=>all.map(x=>Number(x.dataset.g))),starts);
  assert.equal(await page.locator('#chapters button').count(),7);
  assert.equal(await page.locator('#events button').count(),20);
  assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth &&
              Array.from(document.images).every(img=>img.complete&&img.naturalWidth>0)));
  await page.screenshot({path:join(dir,'room-'+width+'.png'),fullPage:true});
  await page.click('#start');
  await page.waitForFunction(()=>document.querySelector('video').currentTime>.75);
  await page.keyboard.press('k');
  await page.waitForFunction(()=>document.querySelector('video').paused);
  const clickAt = async (selector,g,first=1)=>{
    await page.click(selector+' [data-g="'+g+'"]');
    await frame(g,first);
  };
  for(const g of starts) await clickAt('#rail',g);
  for(const section of ['chapters','events']){
    const entries=await page.locator('#'+section+' button').evaluateAll(all=>all.map(x=>Number(x.dataset.g)));
    for(const g of entries) await clickAt('#'+section,g);
  }
  await clickAt('#events',3678);
  await page.click('#next'); await frame(3679);
  await page.keyboard.press('ArrowLeft'); await frame(3678);
  await page.keyboard.press('Shift+ArrowRight'); await frame(3708);
  await page.fill('#frame','4504'); await page.press('#frame','Enter'); await frame(4504);
  await page.click('#home'); await frame(1);
  await page.click('#sound');
  assert(await page.locator('video').evaluate(v=>v.muted));
  await page.click('#sound');
  await page.selectOption('#rate','0.5');
  assert.equal(await page.locator('video').evaluate(v=>v.playbackRate),.5);
  await page.selectOption('#rate','1');
  if(modes===4){
    const change = i=>page.locator('#modes button').nth(i).click();
    await change(1); await frame(1);
    await clickAt('#chapters',3254);
    await change(2); await frame(1231,1231);
    await clickAt('#events',1713,1231);
    assert(await page.isDisabled('#events [data-g="3327"]'));
    await change(3); await frame(1713);
    assert(await page.isDisabled('#sound'));
    await change(0); await frame(1713);
  }
  await page.goto(url+'#g2138');
  await page.reload();
  await frame(2138);
  assert(await page.locator('#err').isHidden());
  assert.deepEqual(errors,[]);
  await page.close();
  return {width,modes,shots:8,events:20,displayed:marks,errors};
}
async function main(){
  const dir=resolve(process.argv[2]);
  const browser=await chromium.launch({channel:'chrome',headless:true,
    args:['--disable-background-networking','--mute-audio','--disable-gpu']});
  try{
    const report={browser:browser.version(),display:[]};
    for(const width of [1366,390,320]) report.display.push(await trial(browser,dir,width,width<600));
    fs.writeFileSync(join(dir,'trial.json'),JSON.stringify(report,null,2)+'\n');
    console.log(report);
  }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
