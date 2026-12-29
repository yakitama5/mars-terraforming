// 6つの境界の再生範囲を画面に提示したメディア時刻から調べる。
const assert=require("node:assert/strict")
const fs=require("node:fs")
const {join,resolve}=require("node:path")
const {pathToFileURL}=require("node:url")
const {chromium}=require("playwright")
const {createHash}=require("node:crypto")
const id=process.argv[2]
assert(/^\d\d$/.test(id))
const base=resolve(__dirname,"../../assets/v5_retake_assets")
const page=join(base,"master/Dear_Mars_review_v5.html")
const out=join(base,"E",id,"ui")
const report={html:createHash("sha256").update(fs.readFileSync(page)).digest("hex"),first:[],edges:[],errors:[]}
async function trace(browser){
  const p=await browser.newPage({viewport:{width:1440,height:915},locale:"ja-JP"})
  p.on("pageerror",e=>report.errors.push(e.message))
  p.on("request",r=>{if(!r.url().startsWith("file:"))report.errors.push(r.url())})
  p.setDefaultTimeout(9500)
  await p.addInitScript(()=>{
    window.presented=[]
    let counter=0
    document.addEventListener("loadstart",e=>{
      const v=e.target
      if(v.id!=="movie")return
      const tag=++counter
      v.requestVideoFrameCallback(function frame(wall,details){
        if(tag!==counter)return
        presented.push({tag,g:Math.round(details.mediaTime*30)+1,index:details.presentedFrames,
                        clock:details.mediaTime,wall,src:v.currentSrc.split("/").at(-1)})
        v.requestVideoFrameCallback(frame)
      })
    },true)
  })
  await p.goto(pathToFileURL(page).href)
  await p.evaluate(()=>{
    window.v=document.querySelector("#movie")
    window.spec=JSON.parse(document.querySelector("#data").textContent)
    window.screenFrame=()=>Number(document.getElementById("scrub").value)
  })
  for(const [key,mode]of [["1","sfx"],["2","silent"],["3","old"],["4","pair"],["1","sfx"]]){
    await p.keyboard.press(key)
    await p.waitForFunction(mode=>v.paused&&!v.seeking&&v.readyState>=2&&v.currentSrc.endsWith(spec.urls[mode])&&
      presented.at(-1)?.src===v.currentSrc.split("/").at(-1)&&presented.at(-1).g===1,mode)
    report.first.push(await p.evaluate(()=>({at:v.currentTime,ui:screenFrame(),display:presented.at(-1)})))
  }
  await p.locator("[data-tab=edits]").click()
  for(const edge of await p.evaluate(()=>spec.edits)){
    await p.locator(".chip").nth(edge.scene-1).click()
    await p.waitForFunction(a=>!v.seeking&&v.paused&&screenFrame()===a&&presented.at(-1)?.g===a,edge.a)
    const beginning=await p.evaluate(()=>presented.length-1)
    await p.keyboard.press("k")
    await p.waitForFunction(b=>v.paused&&!v.seeking&&screenFrame()===b&&presented.at(-1)?.g===b,edge.b)
    await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))))
    const frames=await p.evaluate(i=>presented.slice(i),beginning)
    const shown=frames.map(r=>r.g)
    const outside=shown.filter(g=>g<edge.a||g>edge.b)
    console.log(edge.title,edge.a,edge.b,shown.length,new Set(shown).size,"out",outside)
    report.edges.push({scene:edge.scene,first:edge.a,last:edge.b,frames,outside})
  }
  assert.deepEqual(report.errors,[])
  assert.equal(report.edges.length,6)
  for(const edge of report.edges){
    assert.deepEqual(edge.outside,[])
    assert.deepEqual(edge.frames.map(f=>f.g),Array.from({length:30},(_,i)=>edge.first+i))
  }
  const smoke=report.edges[4]
  await p.locator(".chip").nth(4).click()
  await p.waitForFunction(a=>!v.seeking&&v.paused&&presented.at(-1)?.g===a,smoke.first)
  const mark=await p.evaluate(()=>presented.length-1)
  await p.keyboard.press("l")
  await p.keyboard.press("k")
  await p.waitForFunction(i=>presented.length-i>62,mark)
  await p.keyboard.press("k")
  await p.keyboard.press("l")
  report.loop=await p.evaluate(i=>presented.slice(i,i+61).map(f=>f.g),mark)
  assert.deepEqual(report.loop,Array.from({length:61},(_,i)=>smoke.first+i%30))
  await p.locator("#reset").click()
  await p.keyboard.press("3")
  await p.waitForFunction(()=>v.paused&&!v.seeking&&v.currentSrc.endsWith(spec.urls.old))
  await p.keyboard.press("Home")
  await p.waitForFunction(()=>v.readyState>=2&&v.paused&&!v.seeking&&screenFrame()===1&&presented.at(-1)?.g===1)
  const start=await p.evaluate(()=>presented.length-1)
  await p.keyboard.press("k")
  await p.waitForFunction(()=>v.ended&&v.paused&&screenFrame()===spec.oldMarks.at(-1),null,{timeout:135000})
  report.original=await p.evaluate(i=>{
    const q=v.getVideoPlaybackQuality()
    const frames=presented.slice(i)
    return {first:frames[0],last:frames.at(-1),presented:frames.length,expected:spec.oldMarks.at(-1),
        drift:frames.filter((f,index)=>f.g!==index+1).length,seconds:v.duration,source:v.currentSrc,
        dropped:q.droppedVideoFrames,corrupt:q.corruptedVideoFrames,rate:v.playbackRate}
  },start)
  console.log("v4",report.original)
  assert.equal(report.original.expected,3235)
  assert.equal(report.original.presented,3235)
  assert.equal(report.original.drift,0)
  assert.equal(report.original.dropped+report.original.corrupt,0)
  assert.equal(report.original.rate,1)
  assert.deepEqual(report.errors,[])
  report.complete=true
}
async function test(){
  const browser=await chromium.launch({channel:"chrome",headless:true,args:["--mute-audio","--disable-background-networking"]})
  try{await trace(browser)}
  finally{
    fs.writeFileSync(join(out,"edges.json"),JSON.stringify(report,null,1))
    await browser.close()
  }
}
test().catch(error=>{console.error(error);process.exitCode=1})
