/* ローカルの試写室を起動。試写室の操作と再生処理を止めず終端まで検査。 */
const {chromium}=require('playwright');
const {resolve,join,basename}=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const root=resolve(__dirname,'../../assets/v7_retake_assets');
const [label,src]=process.argv.slice(2);
assert(/^[a-zA-Z0-9_]+$/.test(label) && src);
const input=resolve(src);
const clip=input.endsWith('.mp4');
const site=clip ? input : join(input,'index.html');
const proof={ui:!clip,tag:label,errors:[]};
const dir=join(root,'ui',label);
fs.mkdirSync(dir,{recursive:true});

async function main(){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:[
   '--mute-audio','--disable-background-networking','--disable-gpu','--autoplay-policy=user-gesture-required']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:936},locale:'ja-JP',reducedMotion:'reduce'});
  page.setDefaultTimeout(16000);
  page.on('pageerror',e=>proof.errors.push(e.message));
  await page.route('**/*',r=>{
    if(/^(data|file):/.test(r.request().url())) r.continue();
    else {proof.errors.push('外部通信');r.abort();}
  });
  await page.goto(pathToFileURL(site).href);
  await page.waitForFunction(()=>document.querySelector('video')?.readyState>=1);
  const name=await page.evaluate(()=>decodeURIComponent(document.querySelector('video').currentSrc.split('/').pop()));
  assert.equal(name,clip?basename(input):'Dear_Mars_720p30_mb_v7_sfx.mp4');
  proof.file=name;
  const hash=createHash('sha256');
  for await(const data of fs.createReadStream(clip ? input : join(input,name))) hash.update(data);
  proof.sha256=hash.digest('hex');
  await page.evaluate(async ()=>{
    const v=document.querySelector('video');
    if(v.currentTime>0 || !v.paused){
      v.pause();v.currentTime=0;
      if(v.seeking)await new Promise(ok=>v.addEventListener('seeked',ok,{once:true}));
    }
    const p=window.observation={events:[],frames:0,first:null,last:null,holes:[],checks:[]};
    for(const event of ['play','playing','waiting','pause','seeking','ended','stalled','error','ratechange']){
      v.addEventListener(event,()=>p.events.push({event,media:v.currentTime,wall:performance.now()}));
    }
    const step=(now,frame)=>{
      const g=1+Math.round(frame.mediaTime*30);
      if(p.last!==null&&g!==p.last+1)p.holes.push([p.last,g]);
      if(p.first===null)p.first=g;
      p.last=g;p.frames++;
      if(!p.checks.length||p.checks.at(-1).g+30<=g)
        p.checks.push({g,time:now,media:frame.mediaTime,display:frame.presentedFrames});
      v.requestVideoFrameCallback(step);
    };
    v.requestVideoFrameCallback(step);
    p.initial=v.getVideoPlaybackQuality().droppedVideoFrames;
    p.width=v.videoWidth;p.height=v.videoHeight;p.duration=v.duration;
  });
  if(clip)await page.evaluate(()=>document.querySelector('video').play());
  else await page.locator('#poster').click();
  await page.waitForFunction(()=>document.querySelector('video').ended,undefined,{timeout:145000});
  const report=await page.evaluate(()=>{
    const v=document.querySelector('video'),p=window.observation,q=v.getVideoPlaybackQuality();
    const dt=p.events.find(k=>k.event==='ended').wall-p.events.find(k=>k.event==='playing').wall;
    return {...p,seconds:dt/1000,end:v.currentTime,speed:v.playbackRate,dropped:q.droppedVideoFrames-p.initial,
        browserTotal:q.totalVideoFrames,seek:document.getElementById('seek')?.value};
  });
  Object.assign(proof,report);
  assert(!proof.errors.length);
  const frames=clip ? Math.round(report.duration*30) : 3200;
  assert.equal(report.width,1280); assert.equal(report.height,720);
  assert.equal(report.speed,1);
  assert(Math.abs(report.seconds-frames/30)<.95);
  assert(Math.abs(report.end-frames/30)<.001);
  if(!clip)assert.equal(report.seek,'3200');
  assert(!report.events.some(r=>['seeking','ratechange','error'].includes(r.event)&&r.media>.1));
  assert(report.last>=frames-1);
  console.log('等速上映',name,report.seconds.toFixed(3),frames,'コマ・報告されたコマ落ち',report.dropped,'提示通知',report.frames);
  assert.equal(report.dropped,0);
  proof.passed=true;
 } finally{
  fs.writeFileSync(join(dir,'playthrough.json'),JSON.stringify(proof,null,2)+'\n');
  await browser.close();
 }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
