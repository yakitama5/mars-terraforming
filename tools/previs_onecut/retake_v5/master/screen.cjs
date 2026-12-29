// 完成したHTMLから実際のマスターを再生し、メディア時刻、描画、UIの追従を照合。
const {chromium}=require("playwright")
const fs=require("node:fs")
const {resolve,join}=require("node:path")
const {pathToFileURL}=require("node:url")
const {createHash}=require("node:crypto")
const assert=require("node:assert/strict")

const root=resolve(__dirname,"../../assets/v5_retake_assets")
const file=join(root,"master/Dear_Mars_review_v5.html")
const iteration=process.argv[2]
assert(/^[0-9]{2}$/.test(iteration))
const out=join(root,"E",iteration,"ui")
const digest=file=>createHash("sha256").update(fs.readFileSync(file)).digest("hex")
const ref=JSON.parse(fs.readFileSync(join(root,"E",iteration,"room.json")))
assert.equal(digest(file),ref.html)
fs.mkdirSync(out,{recursive:true})

async function play(browser,mode){
  const p=await browser.newPage({viewport:{width:1440,height:960},locale:"ja-JP"})
  const errors=[]
  p.on("pageerror",e=>errors.push(e.message))
  p.on("request",request=>{if(!request.url().startsWith("file:"))errors.push(request.url())})
  // 再生ボタンを押す前に提示されるG1も、読み込み開始から監視して実測する。
  await p.addInitScript(()=>{
    document.addEventListener("loadstart",({target:v})=>{
      if(v.id!=="movie")return
      window.cued=null
      v.requestVideoFrameCallback((wall,meta)=>{
        window.cued={g:Math.round(meta.mediaTime*30)+1,clock:meta.mediaTime,index:meta.presentedFrames,
                     ui:Number(document.getElementById("scrub").value),wall,url:v.currentSrc}
      })
    },true)
  })
  await p.goto(pathToFileURL(file).href)
  await p.waitForFunction(()=>document.querySelector("video").readyState>=2)
  if(mode!=="sfx")await p.locator('[data-mode="'+mode+'"]').click()
  await p.waitForFunction(mode=>{
    const data=JSON.parse(document.querySelector("#data").textContent)
    const v=document.querySelector("#movie")
    return v.readyState>=2&&!v.seeking&&v.currentSrc.endsWith(data.urls[mode])&&window.cued?.url===v.currentSrc
  },mode)
  await p.evaluate(()=>{
    const v=document.getElementById("movie")
    const bar=document.getElementById("scrub")
    const data=window.movieRun={start:0,stop:0,frames:[window.cued],events:[],quality:{}}
    for(const name of ["playing","waiting","pause","seeking","seeked","stalled","ended","abort","error"]){
      v.addEventListener(name,()=>{
        if(name==="playing"&&!data.start)data.start=performance.now()
        if(name==="ended"){
          data.stop=performance.now()
          data.quality=v.getVideoPlaybackQuality().toJSON?.()||{...Object.fromEntries(["totalVideoFrames","droppedVideoFrames","corruptedVideoFrames"].map(k=>[k,v.getVideoPlaybackQuality()[k]]))}
        }
        data.events.push({evt:name,at:v.currentTime,wall:performance.now()})
      })
    }
    v.requestVideoFrameCallback(function seen(wall,detail){
      if(!v.paused&&v.currentTime>0&&detail.presentedFrames!==data.frames.at(-1)?.index){
        data.frames.push({g:Math.round(detail.mediaTime*30)+1,clock:detail.mediaTime,index:detail.presentedFrames,ui:Number(bar.value),wall})
      }
      if(!v.ended)v.requestVideoFrameCallback(seen)
    })
  })
  await p.locator("#toggle").click()
  await p.waitForFunction(()=>window.movieRun.stop>0,null,{timeout:135000})
  const results=await p.evaluate(()=>{
    const v=document.getElementById("movie")
    return {...window.movieRun,metadata:{url:v.currentSrc,duration:v.duration,width:v.videoWidth,height:v.videoHeight,
      lastLabel:document.getElementById("counter").textContent,lastFrame:Number(document.getElementById("scrub").value),
      audioBytes:v.webkitAudioDecodedByteCount||0,rate:v.playbackRate}}
  })
  await p.close()
  const {frames,metadata,events,quality}=results
  const steps=frames.slice(1).map((f,i)=>f.g-frames[i].g)
  const n=3116
  const summary={
    html:ref.html,mode,sha256:ref.movies[mode],browser:browser.version(),errors,events,metadata,quality,
    first:frames[0],last:frames.at(-1),elapsed:(results.stop-results.start)/1000,reportedFrames:frames.length,
    backwards:steps.filter(d=>d<0).length,maxGap:Math.max(...steps),
    maxPositionDiff:Math.max(...frames.map(r=>Math.abs(r.g-r.ui))),
    waiting:events.filter(r=>r.evt==="waiting"&&r.at>.06).length
  }
  fs.writeFileSync(join(out,"clock-"+mode+".json"),JSON.stringify({summary,frames},null,1))
  console.log(mode,summary.elapsed,summary.first?.g,summary.last?.g,summary.maxGap,quality)
  assert.deepEqual(errors,[])
  assert.equal(metadata.lastFrame,n)
  assert.equal(metadata.rate,1)
  assert.equal(metadata.height,720)
  assert.equal(metadata.width,mode==="pair"?2560:1280)
  assert(Math.abs(metadata.duration-n/30)<.001)
  assert(Math.abs(summary.elapsed-metadata.duration)<1.5)
  assert.equal(summary.backwards,0)
  assert(!events.some(r=>["stalled","abort","error"].includes(r.evt)))
  assert.equal(quality.corruptedVideoFrames,0)
  assert.equal(summary.waiting,0)
  assert.equal(summary.first.g,1)
  assert.equal(summary.first.clock,0)
  assert.equal(summary.last.g,n)
  assert.equal(quality.totalVideoFrames,n)
  assert.equal(quality.droppedVideoFrames,0)
  assert(summary.maxPositionDiff<=4)
  if(mode==="silent")assert.equal(metadata.audioBytes,0)
  return summary
}
async function project(){
  const browser=await chromium.launch({channel:"chrome",headless:true,args:["--mute-audio","--disable-background-networking"]})
  try{
    const logs=[]
    for(const mode of ["sfx","silent","pair"])logs.push(await play(browser,mode))
    fs.writeFileSync(join(out,"projection.json"),JSON.stringify(logs,null,2))
  } finally {await browser.close()}
}
project().catch(e=>{console.error(e);process.exitCode=1})
