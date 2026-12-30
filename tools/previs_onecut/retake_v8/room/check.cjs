/* 実際のファイルを Chrome で開く。外部通信、読み込み、操作、等速再生の検査。 */
const { chromium } = require('playwright');
const { resolve,join,basename } = require('node:path');
const { pathToFileURL } = require('node:url');
const fs = require('node:fs');
const { createHash } = require('node:crypto');
const assert = require('node:assert/strict');

const root = resolve(__dirname,'../../assets/v8_retake_assets');
const [tag,dir,variant='ui'] = process.argv.slice(2);
assert(/^[a-zA-Z0-9_]+$/.test(tag) && dir);
const home = resolve(dir);
const site = pathToFileURL(join(home,'index.html')).href;
const out = join(root,'ui',tag);
const proof = {tag,variant,errors:[]};
fs.mkdirSync(out,{recursive:true});
const record = () => fs.writeFileSync(join(out,variant+'.json'),JSON.stringify(proof,null,2));
const $ = id => '#'+id;

async function sizes(page){
  const errors = [];
  for (const [width,height] of [[1440,950],[1280,800],[1024,768],[820,1024],[390,844],[320,640]]) {
    await page.setViewportSize({width,height});
    const stats = await page.evaluate(async()=>{
      await document.fonts.ready;
      await Promise.all([...document.querySelectorAll('img')].map(n=>n.decode()));
      await new Promise(render=>requestAnimationFrame(()=>requestAnimationFrame(render)));
      const box = e=>e.getBoundingClientRect();
      const observed = [document.documentElement,...document.querySelectorAll('button, .theater, .bar, .panel, .transport, .desk, header, footer, #downloads, #soundCues, #modes')];
      const overflow = observed.filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.id||e.className||e.tagName);
      return {overflow,viewer:box(document.querySelector('#viewer')).toJSON(),width:innerWidth};
    });
    if (stats.overflow.length || Math.abs(stats.viewer.width*9/16-stats.viewer.height)>.25) errors.push(stats);
    proof.viewports.push(stats);
    if ([1440,390,320].includes(width))
      await page.screenshot({path:join(out,'room-'+width+'.png')});
  }
  await page.setViewportSize({width:1366,height:870});
  return errors;
}

async function controls(page){
  proof.viewports = [];
  proof.overflow = await sizes(page);
  const data = await page.evaluate(()=>window.screeningData);
  assert.equal(data.length,3184);
  assert.equal(data.chapters.length,7);
  assert.equal(data.peer.filter(x=>x==null).length,30);
  assert.equal(data.peer[2006],2053);
  assert.equal(data.peer[2357],2374);
  assert.equal(data.peer.at(-1),3200);
  const current = ()=>page.evaluate(()=>{
    const v = document.querySelector('video');
    return {time:v.currentTime,ready:v.readyState,g:Number(document.querySelector('#frame').textContent.slice(1)),
      paused:v.paused,speed:v.playbackRate,sound:!v.muted && v.volume>0,file:v.currentSrc.split('/').pop()};
  });
  const seek = async(g,starts=false)=>{
    await page.waitForFunction(([g,start])=>{
      const v = document.querySelector('video');
      if (v.seeking || v.readyState<2 || v.paused===start) return false;
      const shown = Number(document.querySelector('#frame').textContent.slice(1));
      return start ? v.currentTime>=(g-1)/30 && v.currentTime<(g-1)/30+4 :
        Math.floor(v.currentTime*30+.00001)+1===g && shown===g;
    },[g,starts]);
    if (starts) {
      await page.waitForTimeout(135);
      await page.locator('#toggle').click();
    }
    proof.checks.push(await current());
  };
  proof.checks = [];
  await page.click('#start');
  await seek(1,true);
  for (let i=0;i<7;i++) {
    await page.locator('#chapters button').nth(i).click();
    await seek(data.heads[i]+1,true);
  }
  await page.click('#cues button[data-g="2007"]');
  await seek(2007,true);
  await page.locator('#seek').evaluate(n=>{n.value=2007;n.dispatchEvent(new Event('input'));});
  await seek(2007);
  await page.keyboard.press('ArrowLeft');
  await seek(2006);
  await page.keyboard.press('ArrowRight');
  await seek(2007);
  await page.click('#next'); await seek(2008);
  await page.click('#prev'); await seek(2007);
  await page.click('[data-version="prior"]'); await seek(2053);
  assert.equal((await current()).file,data.versions.prior.file);
  await page.getByRole('button',{name:/five/}).click(); await seek(1951,true);
  assert.equal(await page.locator('#cues [data-g="2232"]').count(),0);
  await page.locator('#seek').evaluate(n=>{n.value=2053;n.dispatchEvent(new Event('input'));});
  await seek(2053);
  await page.click('[data-version="pair"]'); await seek(2007);
  await page.getByRole('button',{name:/five/}).click(); await seek(1857,true);
  await page.locator('#seek').evaluate(n=>{n.value=1857;n.dispatchEvent(new Event('input'));});
  await seek(1857);
  await page.click('[data-version="prior"]'); await seek(1857);
  await page.click('[data-version="pair"]'); await seek(1857);
  await page.locator('#seek').evaluate(n=>{n.value=2246;n.dispatchEvent(new Event('input'));});
  await seek(2246);
  assert.match(await page.textContent('#caption'),/15 \/ 30/);
  await page.click('[data-version="light"]'); await seek(2246);
  await page.selectOption('#speed','.5');
  assert.equal((await current()).speed,.5);
  await page.click('#mute'); assert(!(await current()).sound);
  await page.click('#mute'); assert((await current()).sound);
  await page.selectOption('#speed','1');
  await page.click('#full');
  await page.waitForFunction(()=>document.fullscreenElement===document.querySelector('video') &&
    document.querySelector('video').controls);
  await page.evaluate(()=>document.exitFullscreen());
  await page.waitForFunction(()=>!document.fullscreenElement && !document.querySelector('video').controls);
  proof.fullscreen = true;
  await page.setViewportSize({width:320,height:640});
  await page.locator('#cues button[data-g="2358"]').evaluate(n=>n.scrollIntoView({block:'start'}));
  await page.locator('#cues button[data-g="2358"]').click();
  await seek(2358,true);
  const frame = await page.locator('video').boundingBox();
  assert(frame.y>=-1 && frame.y+frame.height<=641);
  proof.mobile = frame;
  await page.setViewportSize({width:1366,height:870});
  await page.locator('#split').evaluate(n=>{n.value=32;n.dispatchEvent(new Event('input'));});
  assert.equal(await page.locator('#wipe').evaluate(n=>n.style.getPropertyValue('--at')),'32%');
  await page.locator('#contact').scrollIntoViewIfNeeded();
  await page.screenshot({path:join(out,'comparison.png')});
  proof.photos = [];
  for (const [i,item] of data.pictures.entries()) {
    await page.selectOption('#still',String(i));
    for (const [j,d] of item.takes.entries()) {
      if (j) await page.locator('#angles button').nth(j).click();
      const [a,b] = await page.evaluate(async()=>{
        const pics = [document.querySelector('#old'),document.querySelector('#new')];
        await Promise.all(pics.map(n=>n.decode()));
        return pics.map(n=>[n.src.split('/').pop(),n.naturalWidth,n.naturalHeight]);
      });
      assert.deepEqual(a,['V7_'+d.prior+'.png',1280,720]);
      assert.deepEqual(b,['V8_'+d.now+'.png',1280,720]);
      proof.photos.push([a[0],b[0]]);
    }
  }
  await page.click('#locate');
  await seek(data.pictures.at(-1).takes.at(-1).now);
  for (let j=0;j<data.sound.length;j++) {
    await page.locator('#soundCues button').nth(j).click();
    await seek(data.sound[j][2],true);
    assert.equal((await current()).file,data.versions[data.sound[j][1]].file);
  }
  const paths = await page.evaluate(()=>[...document.querySelectorAll('a[href],img,script[src],link')].map(n=>n.getAttribute('href')||n.getAttribute('src')));
  proof.links = paths;
  for (const path of paths) {
    if (path.startsWith('#')) continue;
    assert(!path.startsWith('/') && !path.includes('..') && !path.includes(':') && fs.statSync(join(home,path)).size);
  }
  assert.deepEqual(proof.overflow,[]);
}

async function through(page,mode){
  const version = await page.evaluate(key=>window.screeningData.versions[key],mode);
  proof.media = version.file;
  const hash = createHash('sha256');
  for await (const bytes of fs.createReadStream(join(home,version.file))) hash.update(bytes);
  proof.sha256 = hash.digest('hex');
  if (mode!=='main') await page.click('[data-version="'+mode+'"]');
  await page.waitForFunction(file=>{
    const v = document.querySelector('video');
    return v.currentSrc.endsWith(file) && !v.seeking && v.readyState>=2;
  },version.file);
  await page.evaluate(()=>{
    const v = document.querySelector('video');
    const p = window.log = {events:[],marks:[],holes:[],last:0,decodedBefore:v.webkitDecodedFrameCount};
    for (const key of ['playing','waiting','seeking','stalled','ended','error','ratechange','pause']) {
      v.addEventListener(key,()=>p.events.push({key,media:v.currentTime,wall:performance.now()}));
    }
    const read = (wall,frame)=>{
      const g = 1+Math.round(frame.mediaTime*30);
      if (g>p.last+1) p.holes.push([p.last,g]);
      if (g%30===1 || (g>=1854 && g<=2010) || (g>=2180 && g<=2285) || (g>=2353 && g<=2364) || (g>=1036 && g<=1052) || (g>=2387 && g<=2408)) {
        p.marks.push([g,wall,frame.mediaTime,frame.presentedFrames,v.currentTime,v.webkitAudioDecodedByteCount]);
      }
      p.last = g;
      v.requestVideoFrameCallback(read);
    };
    v.requestVideoFrameCallback(read);
    p.start = performance.now();
  });
  await page.click('#toggle');
  await page.waitForFunction(()=>document.querySelector('video').ended,null,{timeout:145000});
  const p = proof.playback = await page.evaluate(()=>{
    const v = document.querySelector('video');
    return {...window.log,duration:v.duration,rate:v.playbackRate,volume:v.volume,muted:v.muted,
      stats:{totalVideoFrames:v.getVideoPlaybackQuality().totalVideoFrames,droppedVideoFrames:v.getVideoPlaybackQuality().droppedVideoFrames},audioBytes:v.webkitAudioDecodedByteCount,
      frames:v.webkitDecodedFrameCount,source:v.currentSrc.split('/').pop(),error:v.error?.message||null,
      final:document.querySelector('#frame').textContent};
  });
  const n = mode==='prior'?3200:3184;
  const first = p.events.find(e=>e.key==='playing');
  const last = p.events.find(e=>e.key==='ended');
  p.elapsed = (last.wall-first.wall)/1000;
  assert.equal(p.rate,1);
  assert(!p.muted && p.volume>0 && p.audioBytes>0 && p.error===null);
  assert(Math.abs(p.elapsed-n/30)<.8 && Math.abs(p.duration-n/30)<.002);
  assert.equal(p.source,version.file);
  assert.equal(p.final,'G'+n);
  assert.equal(p.stats.totalVideoFrames,n);
  assert.equal(p.stats.droppedVideoFrames,0);
  assert(!p.events.some(e=>e.wall>first.wall && ['stalled','waiting','error','ratechange','seeking'].includes(e.key)));
}

async function main(){
  const browser = await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio',
    '--disable-background-networking','--disable-gpu','--autoplay-policy=user-gesture-required']});
  proof.browser = browser.version();
  try {
    const page = await browser.newPage({viewport:{width:1440,height:950},locale:'ja-JP',reducedMotion:'reduce'});
    page.setDefaultTimeout(15000);
    page.on('pageerror',e=>proof.errors.push(e.message));
    page.on('console',m=>{if (m.type()==='error') proof.errors.push(m.text().slice(0,200));});
    await page.route('**/*',r=>{
      if (/^(file:|data:)/.test(r.request().url())) return r.continue();
      proof.errors.push('外部通信');
      return r.abort();
    });
    await page.goto(site);
    await page.waitForFunction(()=>document.querySelector('#movie')?.readyState>=1 && window.screeningData);
    if (variant==='ui') await controls(page);
    else await through(page,variant);
    assert.deepEqual(proof.errors,[]);
    proof.ok = true;
  } finally {
    record();
    await browser.close();
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
