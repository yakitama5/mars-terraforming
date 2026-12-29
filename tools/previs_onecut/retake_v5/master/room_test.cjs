// 専用の一時プロファイルでローカル配信を検査。ファイル以外のリクエストは通さない。
const {chromium}=require("playwright")
const fs=require("node:fs")
const {resolve,join}=require("node:path")
const {pathToFileURL}=require("node:url")
const {createHash}=require("node:crypto")
const assert=require("node:assert/strict")
const vault=resolve(__dirname,"../../assets/v5_retake_assets")
const attempt=process.argv[2]||"test"
const rehearsal=attempt==="test"
const extracted=process.argv[3]
assert(rehearsal||/^[0-9]{2}$/.test(attempt))
assert(!extracted||!rehearsal)
const out=join(vault,rehearsal?"baseline/ui":"E/"+attempt+(extracted?"/unpacked":"/ui"))
const movie=extracted ? resolve(extracted,"Dear_Mars_review_v5.html") :
  join(vault,rehearsal?"baseline/ui/test.html":"master/Dear_Mars_review_v5.html")
const hash=file=>createHash("sha256").update(fs.readFileSync(file)).digest("hex")
const status={html:hash(movie),trial:rehearsal,archive:Boolean(extracted),tests:[],errors:[]}
if(!rehearsal){
  const report=JSON.parse(fs.readFileSync(join(vault,"E",attempt,"room.json")))
  assert.equal(report.html,status.html)
}
function record(name,data){
  status.tests.push({name,data})
  fs.writeFileSync(join(out,"browser.json"),JSON.stringify(status,null,1))
  console.log(name,JSON.stringify(data).slice(0,140))
}
async function page(browser,w,h){
  const p=await browser.newPage({viewport:{width:w,height:h},locale:"ja-JP",deviceScaleFactor:1})
  p.setDefaultTimeout(6800)
  p.on("pageerror",e=>status.errors.push(e.message))
  await p.route("**/*",r=>{
    if(r.request().url().startsWith("file:"))return r.continue()
    status.errors.push(r.request().url())
    return r.abort()
  })
  await p.goto(pathToFileURL(movie).href)
  await p.evaluate(()=>{
    window.spec=JSON.parse(document.querySelector("#data").textContent)
    window.observed=[]
    window.v=document.querySelector("video")
    window.bar=document.querySelector("#scrub")
    v.requestVideoFrameCallback(function frame(now,x){
      window.observed.push({clock:now,g:Math.round(30*x.mediaTime)+1,displayed:x.presentedFrames,source:v.currentSrc})
      v.requestVideoFrameCallback(frame)
    })
  })
  await p.waitForFunction(()=>v.readyState>=2&&!v.seeking)
  return p
}
async function snapshot(p,key){
  await p.evaluate(()=>document.fonts.ready)
  await p.screenshot({path:join(out,key+".png"),fullPage:true})
  let layout=await p.evaluate(()=>({
    width:document.documentElement.scrollWidth,viewport:innerWidth,height:document.documentElement.scrollHeight,
    overflow:Array.from(document.querySelectorAll(".card,.chip,.bar,header,main,footer,.source,.infobar,#tabs,#versions,#cueTools"))
      .filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.className||x.id||x.tagName)
  }))
  record(key,layout)
  assert.equal(layout.width,layout.viewport)
  assert.deepEqual(layout.overflow,[])
}
async function waitFrame(p,g,physical=true){
  await p.waitForFunction(k=>v.paused&&!v.seeking&&v.readyState>=2&&Number(bar.value)===k&&
    Math.abs(v.currentTime*30-k+1)<.8,g)
  if(physical)await p.waitForFunction(k=>observed.at(-1)?.g===k&&observed.at(-1).source===v.currentSrc,g)
}
const tap=(p,query,n=0)=>p.locator(query).nth(n).click()
async function ui(browser){
  const p=await page(browser,1440,900)
  await snapshot(p,"desktop")
  await tap(p,"#begin")
  await p.waitForFunction(()=>!v.paused&&+bar.value>5)
  await tap(p,"#toggle")
  await p.waitForFunction(()=>v.paused)
  await tap(p,"[data-tab=notes]")
  assert(await p.locator("#sheets").isVisible())
  const sheets=await p.locator("#sheets a").evaluateAll(nodes=>nodes.map(n=>n.getAttribute("href")))
  assert.deepEqual(sheets,["media/changes-1.png","media/changes-2.png"])
  if(!rehearsal){
    for(const path of sheets){
      const size=await p.evaluate(async url=>{
        const sheet=new Image()
        sheet.src=url
        await sheet.decode()
        return [sheet.naturalWidth,sheet.naturalHeight]
      },path)
      assert.deepEqual(size,[1820,2644])
    }
  }
  await tap(p,".frame",1)
  await waitFrame(p,901)
  await p.keyboard.press("Space")
  await p.waitForFunction(()=>!v.paused&&+bar.value>903)
  await p.keyboard.press("Space")
  await p.waitForFunction(()=>v.paused)
  await tap(p,".frame",1)
  await waitFrame(p,901)
  await snapshot(p,"grass")
  await tap(p,"#step")
  await waitFrame(p,902)
  await p.keyboard.press("ArrowLeft")
  await waitFrame(p,901)
  await tap(p,".frame",3)
  await waitFrame(p,1048)
  await tap(p,"[data-mode=old]")
  await waitFrame(p,1080)
  await tap(p,"[data-mode=silent]")
  await waitFrame(p,1048)
  assert(await p.locator("#audio").isDisabled())
  await tap(p,"[data-mode=pair]")
  await waitFrame(p,1048)
  if(!rehearsal){
    assert.equal(await p.evaluate(()=>v.videoWidth),2560)
    await snapshot(p,"pair")
  }
  await tap(p,"[data-mode=sfx]")
  await waitFrame(p,1048)
  await tap(p,"#audio")
  assert(await p.evaluate(()=>v.muted))
  await p.keyboard.press("m")
  assert(!(await p.evaluate(()=>v.muted)))
  await p.selectOption("#speed","0.5")
  assert.equal(await p.evaluate(()=>v.playbackRate),.5)
  await p.selectOption("#speed","1")
  await tap(p,"[data-tab=edits]")
  assert(!await p.locator("#sheets").isVisible())
  await tap(p,".chip",4)
  await waitFrame(p,2182)
  await tap(p,"#toggle")
  await waitFrame(p,2211)
  for(const speed of [.5,.25,1]){
    await p.keyboard.press("s")
    assert.equal(await p.evaluate(()=>v.playbackRate),speed)
  }
  await tap(p,"#loop")
  await p.keyboard.press("k")
  await p.waitForFunction(()=>+bar.value>2195&&!v.paused)
  await p.waitForFunction(()=>+bar.value<2193&&!v.paused)
  await tap(p,"#toggle")
  await tap(p,"#loop")
  await tap(p,"#reset")
  await tap(p,"#help")
  assert(await p.locator("dialog").isVisible())
  await p.keyboard.press("Escape")
  await tap(p,"[data-tab=sounds]")
  const markers=await p.evaluate(()=>spec.sounds.map(e=>e.g))
  if(!rehearsal){
    const groups=await p.evaluate(()=>spec.scenes.map((_,i)=>spec.sounds.filter(s=>s.scene===i+1).length))
    for(const [j,count] of groups.entries()){
      await p.selectOption("#cueScene",String(j+1))
      assert.equal(await p.locator(".frame").count(),count)
    }
    record("SE-by-chapter",groups)
    await p.selectOption("#cueScene","6")
    const radio=await p.evaluate(()=>spec.sounds.filter(e=>e.scene===6).findIndex(e=>e.g===2408))
    assert(radio>=0)
    await tap(p,"[data-mode=old]")
    await tap(p,".frame",radio)
    await waitFrame(p,2408)
    assert(await p.evaluate(()=>v.currentSrc.endsWith(spec.urls.sfx)))
    await snapshot(p,"radio")
    await tap(p,"#nearby")
    assert.equal(await p.locator(".frame").count(),markers.length)
    assert(await p.evaluate(()=>{
      const item=document.querySelector(".cue.active").getBoundingClientRect()
      const box=document.getElementById("cards").getBoundingClientRect()
      return item.top>=box.top-1&&item.bottom<=box.bottom+1
    }))
  }
  for(const [j,g]of markers.entries()){
    await tap(p,".frame",j)
    await waitFrame(p,g,j!==0)
  }
  await snapshot(p,"sounds")
  record("SE",markers)
  await tap(p,"[data-tab=scenes]")
  const scenes=await p.evaluate(()=>spec.scenes.map(e=>e.a))
  for(const [j,g]of scenes.entries()){
    await tap(p,".chip",j)
    await waitFrame(p,g,j!==0)
  }
  record("scenes",scenes)
  await p.close()
  for(const [w,h]of [[1120,770],[921,770],[820,1024],[390,844],[320,667]]){
    const mobile=await page(browser,w,h)
    await snapshot(mobile,"width"+w)
    if(w===390){
      await tap(mobile,"[data-tab=notes]")
      await tap(mobile,".frame",6)
      await waitFrame(mobile,2408)
      await snapshot(mobile,"phone")
    }
    if(w===320&&!rehearsal){
      await tap(mobile,"[data-tab=sounds]")
      await mobile.selectOption("#cueScene","6")
      await snapshot(mobile,"phone-sounds")
    }
    await mobile.close()
  }
}
async function main(){
  fs.mkdirSync(out,{recursive:true})
  const browser=await chromium.launch({channel:"chrome",headless:true,args:["--mute-audio","--disable-background-networking"]})
  try{
    await ui(browser)
    assert.deepEqual(status.errors,[])
    record("complete",{browser:browser.version(),headless:true})
  }catch(error){
    record("error",String(error))
    console.error(error, status.errors.slice(0,5))
    process.exitCode=1
  }finally{
    await browser.close()
  }
}
main().catch(e=>{console.error(e);process.exitCode=1})
