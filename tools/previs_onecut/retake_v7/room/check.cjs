/* 同梱ファイルだけを読む試写室の実動検査。外部への接続は遮断。 */
const {chromium}=require('playwright');
const {resolve,join}=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const out=resolve(__dirname,'../../assets/v7_retake_assets');
const tag=process.argv[2] || 'lab';
assert(/^[a-zA-Z0-9_]+$/.test(tag));
const source=resolve(process.argv[3] || join(out,'room_lab'));
const local=join(out,'ui',tag), path=join(source,'index.html');
const digest=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex');
fs.mkdirSync(local,{recursive:true});
const proof={page:digest(path),tests:[],errors:[],screens:[]};
const pass=(message)=>{proof.tests.push(message);console.log(message);};
const save=()=>fs.writeFileSync(join(local,'chrome.json'),JSON.stringify(proof,null,2)+'\n');
async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio','--disable-background-networking','--disable-gpu']});
 try {
  const page=await browser.newPage({viewport:{width:1440,height:936},locale:'ja-JP',reducedMotion:'reduce'});
  page.setDefaultTimeout(12000);
  await page.route('**/*',r=>{
    const u=r.request().url();
    if(u.startsWith('file:')||u.startsWith('data:')) r.continue();
    else {proof.errors.push('network');r.abort();}
  });
  page.on('pageerror',e=>proof.errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')proof.errors.push(m.text().slice(0,210));});
  const query=s=>page.locator(s);
  const click=s=>query(s).click();
  const press=k=>page.keyboard.press(k);
  const snap=async key=>{
    await page.evaluate(async()=>{await document.fonts.ready;await new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)));});
    const dst=join(local,key+'.png');
    await page.screenshot({path:dst,animations:'disabled'});
    proof.screens.push([key,digest(dst)]);
  };
  const wait=async predicate=>page.waitForFunction(predicate);
  const held=async g=>page.waitForFunction(u=>{
    const v=document.querySelector('video');
    return v.paused&&!v.seeking&&v.readyState>=2 && Number(document.querySelector('#seek').value)===u && Math.floor(v.currentTime*30+.0005)+1===u;
  },g);
  const request=async tc=>{
    await click('#stamp'); await query('#cue').fill(tc); await press('Enter');
  };
  await page.goto(pathToFileURL(path).href,{waitUntil:'load'});
  await wait(()=>document.querySelector('video').readyState>=1 && document.querySelector('#poster img').complete);
  assert.equal(await query('#chapters button').count(),7);
  const total=await query('#spots button').count();
  assert.equal(total,14);
  await snap('opening');
  await click('#poster'); await wait(()=>document.querySelector('video').currentTime>.32);
  await press('k'); await wait(()=>document.querySelector('video').paused);
  pass('冒頭から動画を再生・停止');
  await request('00:49:00'); await held(1471);
  await press('ArrowRight'); await held(1472);
  await click('#prev'); await held(1471);
  await click('#next'); await held(1472);
  pass('時刻指定と1コマ送り');
  await press('m'); await wait(()=>document.querySelector('video').muted);
  await press('s'); await wait(()=>document.querySelector('video').playbackRate===.5);
  await press('l'); assert.equal(await query('#loop').getAttribute('aria-pressed'),'true');
  await click('#loop');
  await request('G2053'); await held(2053);
  await click('[data-mode=old]'); await held(2008);
  await click('[data-mode=pair]'); await held(2053);
  await wait(()=>document.querySelector('video').videoWidth/document.querySelector('video').videoHeight>3.5);
  assert(await query('#labels').isVisible());
  const clock=async(a,b)=>{
    const values=(await query('#labels span').allTextContents()).map(str=>str.trim().replace(/\s+/g,' '));
    assert.deepEqual(values,['V6 '+a,'V7 '+b]);
  };
  await clock('01:06:27 G2008','01:08:12 G2053');
  await snap('pair');
  await request('G2221'); await held(2221);
  await clock('01:12:15 G2176','01:14:00 G2221');
  await request('G2280'); await held(2280);
  await clock('01:14:14 G2235','01:15:29 G2280');
  await click('#next'); await held(2281);
  await clock('01:24:16 G2537','01:16:00 G2281');
  await request('G2053'); await held(2053);
  pass('左右版の時計を点火、氷片、発射終端と月面先頭で検算');
  await click('[data-mode=new]'); await held(2053);
  await wait(()=>document.querySelector('video').muted&&document.querySelector('video').playbackRate===.5);
  await request('G2374'); await held(2374);
  await click('[data-mode=old]'); await held(2630);
  await click('[data-mode=new]'); await held(2374);
  await press('m');
  pass('点火と接地でV6、比較、V7を切替。消音と速度を維持');
  for(let i=0;i<5;i++)await click('#speed');
  await wait(()=>document.querySelector('video').playbackRate===1);
  await request('G2280'); await held(2280);
  await click('#loop'); await click('#toggle');
  await wait(()=>document.querySelector('video').currentTime>64.43 && document.querySelector('video').currentTime<66);
  await press('k'); await press('l');
  pass('章リピート');
  for(let j=1;j<=6;j++){
    await click('#joints button:nth-child('+j+')');
    await page.waitForFunction(i=>!document.querySelector('video').paused&&document.querySelector('video').currentTime>i-1, [12,36,46,64,76,88][j-1]);
    await held([360,1084,1384,1933,2280,2640][j-1]+15);
  }
  pass('6境界を各30コマ試写');
  await click('#chapters button:nth-child(6)');
  await wait(()=>!document.querySelector('video').paused && document.querySelector('video').currentTime>76);
  await press('k');
  await click('#full'); await wait(()=>document.fullscreenElement||document.querySelector('#booth').classList.contains('fullscreen'));
  await press('f'); await wait(()=>!document.fullscreenElement&&!document.querySelector('#booth').classList.contains('fullscreen'));
  pass('章指定と全画面、解除');
  await click('#help'); await wait(()=>document.querySelector('#shortcuts').open);
  await press('Escape');
  const stills=new Set();
  for(let i=0;i<total;i++){
    await query('#spots button').nth(i).click();
    const moments=query('#moments button');
    const count=await moments.count();
    for(let j=0;j<Math.max(count,1);j++){
      if(count){
        await moments.nth(j).click();
        assert.equal(await moments.nth(j).getAttribute('aria-pressed'),'true');
        assert.equal(await query('#moments [aria-pressed=true]').count(),1);
      }
      await wait(()=>['#stillOld','#stillNew'].every(s=>{
        const im=document.querySelector(s);
        return im.complete&&im.naturalWidth>0&&im.naturalWidth*9===im.naturalHeight*16;
      }));
      const links=await page.evaluate(()=>['left','right'].map(id=>document.getElementById(id).getAttribute('href')));
      for(const [k,id] of ['#stillOld','#stillNew'].entries()){
        assert.equal(await query(id).getAttribute('src'),links[k]);
        assert(!stills.has(links[k]));
        stills.add(links[k]);
      }
      if(i===2&&j===1){
        assert.deepEqual(links,['stills/flakes-old.jpg','stills/flakes-new.jpg']);
        assert.equal(await query('#left').textContent(),'V6 01:12:15');
        assert.equal(await query('#right').textContent(),'V7 01:14:00');
        await query('#compare').evaluate(e=>e.scrollIntoView({block:'start'}));
        await snap('flakes');
      }
    }
  }
  assert.equal(stills.size,48);
  pass('全'+total+'箇所の新旧24組を表示し、氷片の比較時刻と個別のリンクを照合');
  await click('#spots button:first-child');
  await click('#moments button:last-child');
  await click('#locate'); await held(1544);
  await click('#next'); await held(1545);
  pass('選択した写真から対応する本編のコマを開き、1コマ送る');
  await click('#moments button:first-child');
  await query('#wipe input').focus(); await press('ArrowRight');
  assert.equal(await query('#wipe input').inputValue(),'26');
  await query('#compare').evaluate(e=>e.scrollIntoView({block:'start'}));
  await snap('comparison');
  await click('#showPair');
  await wait(()=>!document.querySelector('video').paused&&document.querySelector('video').currentTime>47.7&&document.querySelector('video').currentTime<52);
  await press('k');
  await click('#count');
  await wait(()=>!document.querySelector('video').paused&&document.querySelector('video').currentTime>64.5);
  await press('k');
  await query('audio').evaluate(a=>a.play());
  await wait(()=>document.querySelector('audio').currentTime>.13);
  await query('audio').evaluate(a=>a.pause());
  pass('全'+total+'件の比較とスライダー、映像への復帰、音声単独再生');
  const links=await page.evaluate(()=>[...document.querySelectorAll('a[download]')].map(a=>a.getAttribute('href')));
  for (const file of links) assert(fs.statSync(join(source,file)).size>0);
  assert.equal(links.length,source===join(out,'room_lab')?5:12);
  assert.equal(new Set(links).size,links.length);
  pass('ダウンロード先の実体');
  await click('#chapters button:last-child');await wait(()=>document.querySelector('video').currentTime>88);
  await press('k');await request('G3200');await held(3200);
  await click('#toggle');await wait(()=>!document.querySelector('video').paused&&document.querySelector('video').currentTime<2);
  await press('k');
  pass('最終コマ、先頭からの再生');
  await page.reload({waitUntil:'load'});
  for(const w of [1280,1050,790,390,320]){
    await page.setViewportSize({width:w,height:w<560?844:800});
    await page.evaluate(()=>window.scrollTo(0,0));
    if (w===390) await page.reload({waitUntil:'load'});
    const errors=await page.evaluate(()=>['body','#deck','#chapters button:first-child','#files','#film','nav','header','.topline'].filter(s=>{
      const e=document.querySelector(s);return e.scrollWidth>e.clientWidth+2;
    }));
    assert.deepEqual(errors,[],'レイアウト '+w+'px '+errors.join(','));
    if([1280,390].includes(w))await snap('viewport'+w);
  }
  await click('[data-mode=pair]'); await request('G2281'); await held(2281);
  await clock('01:24:16 G2537','01:16:00 G2281');
  assert(await page.evaluate(()=>Array.from(document.querySelectorAll('#labels span')).every(
    el=>el.offsetWidth<=document.querySelector('#picture').clientWidth/2
        &&el.getBoundingClientRect().bottom<=document.querySelector('#picture').getBoundingClientRect().top+
           document.querySelector('#picture').offsetHeight/4)));
  await snap('narrowPair');
  pass('幅320〜1440px、比較時計の余白');
  assert.deepEqual(proof.errors,[]);
 } finally {save();await browser.close();}
}
main().catch(e=>{console.error(e);proof.errors.push(String(e));save();process.exitCode=1;});
