/* 本編をローカル Chrome で頭から再生する。映像の実時間と復号枚数を別に検査する。 */
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {basename, dirname, join, resolve} = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');

async function through(browser, file, first, count, sound) {
  const movie = resolve(file);
  const hash = createHash('sha256');
  for await (const bytes of fs.createReadStream(movie)) hash.update(bytes);
  const proof = {browser: browser.version(), name:basename(file), sha256:hash.digest('hex'),
                 first, count, sound, errors:[]};
  const page = await browser.newPage({viewport:{width:1366,height:816}, locale:'ja-JP'});
  page.on('pageerror', e => proof.errors.push(String(e)));
  page.on('console', m => { if (m.type()==='error') proof.errors.push(m.text().slice(0,200)); });
  await page.route('**/*',r => {
    if (/^(file:|data:)/.test(r.request().url())) return r.continue();
    proof.errors.push('外部通信');
    return r.abort();
  });
  const out = join(dirname(movie),'view',basename(file,'.mp4'));
  fs.mkdirSync(out,{recursive:true});
  const wrapper = join(out,'watch.html');
  fs.writeFileSync(wrapper,'<!doctype html><html lang="ja"><meta charset="utf-8"><title>Dear Mars</title>'+
    '<body style="background:#06070b;margin:0;display:grid;place-items:center;height:100vh">'+
    '<video controls preload="none" style="max-width:100%" src="../../'+encodeURIComponent(basename(movie))+'"></video></body></html>');
  await page.goto(pathToFileURL(wrapper).href,{waitUntil:'domcontentloaded'});
  await page.evaluate(async start => {
    const v = document.querySelector('video');
    v.controls = false;
    const data = window.check = {events:[],marks:[],holes:[],last:start-1};
    for (const key of ['playing','waiting','seeking','stalled','ended','error','ratechange','pause'])
      v.addEventListener(key,()=>data.events.push([key,performance.now(),v.currentTime]));
    data.before = v.getVideoPlaybackQuality().totalVideoFrames;
    const read = (wall,frame)=>{
      const g = start+Math.round(frame.mediaTime*30);
      if (g > data.last+1) data.holes.push([data.last,g]);
      data.marks.push([g,wall,frame.mediaTime,frame.presentedFrames,v.currentTime,v.webkitAudioDecodedByteCount]);
      data.last = g;
      v.requestVideoFrameCallback(read);
    };
    v.requestVideoFrameCallback(read);
    await v.play();
  },first);
  await page.waitForFunction(()=>document.querySelector('video').ended,null,{timeout:count*1000/30+20000});
  const p = proof.playback = await page.evaluate(()=>{
    const v=document.querySelector('video');
    const q=v.getVideoPlaybackQuality();
    return {...window.check,duration:v.duration,rate:v.playbackRate,volume:v.volume,muted:v.muted,
      total:q.totalVideoFrames,dropped:q.droppedVideoFrames,audioBytes:v.webkitAudioDecodedByteCount,
      decoded:v.webkitDecodedFrameCount,error:v.error?.message||null};
  });
  const play = p.events.find(e=>e[0]==='playing');
  const end = p.events.find(e=>e[0]==='ended');
  p.elapsed = (end[1]-play[1])/1000;
  fs.writeFileSync(join(out,'player.json'),JSON.stringify(proof,null,2)+'\n');
  console.log(basename(movie), p.elapsed,p.duration,p.before,p.total,p.decoded,p.dropped,p.holes.length,p.audioBytes);
  assert.equal(p.rate,1);
  assert(p.error===null && !proof.errors.length && !p.muted && p.volume>0);
  assert.equal(p.audioBytes>0,sound);
  assert(Math.abs(p.elapsed-count/30)<.5 && Math.abs(p.duration-count/30)<.002);
  assert.equal(p.total,count);
  assert.equal(p.dropped,0);
  assert(!p.events.some(e=>e[1]>play[1] && ['stalled','waiting','error','ratechange','seeking'].includes(e[0])));
  await page.close();
}
async function main(){
  const browser = await chromium.launch({channel:'chrome',headless:true,args:['--mute-audio',
    '--disable-background-networking','--disable-gpu','--autoplay-policy=user-gesture-required']});
  try {
    for(let i=2;i<process.argv.length;i+=4) {
      const [file,first,count,sound]=process.argv.slice(i,i+4);
      await through(browser,file,Number(first),Number(count),sound==='sound');
    }
  } finally {
    await browser.close();
  }
}
main().catch(e=>{ console.error(e); process.exitCode=1; });
