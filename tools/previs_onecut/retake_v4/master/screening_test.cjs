// ローカル専用。Chromeの実提示時刻とUIを照合する。
const {chromium}=require('playwright')
const {resolve,join}=require('node:path')
const {pathToFileURL,fileURLToPath}=require('node:url')
const fs=require('node:fs')
const assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const A=resolve(__dirname,'../../assets/v4_retake_assets')
const out=join(A,'master/screening01')
const file=join(A,'Dear_Mars_review_v4.html')
const mode=process.argv[2]||'smoke'
const results={html:createHash('sha256').update(fs.readFileSync(file)).digest('hex'),tests:[],errors:[],mode}
const report=()=>fs.writeFileSync(join(out,mode+'.json'),JSON.stringify(results,null,1))
const put=(s,v)=>{results.tests.push([s,v]);report();console.log(s,JSON.stringify(v).slice(0,220))}
let context
async function setup(w,h,touch=false){
 const p=await context.newPage()
 p.setDefaultTimeout(5000)
 p.on('pageerror',e=>results.errors.push(e.message))
 p.on('console',e=>{if(e.type()==='error')results.errors.push(e.text())})
 p.on('request',r=>{if(!r.url().startsWith('file:'))results.errors.push(r.url())})
 await p.setViewportSize({width:w,height:h})
 if(touch){
   const client=await context.newCDPSession(p)
   await client.send('Emulation.setTouchEmulationEnabled',{enabled:true})
 }
 await p.goto(pathToFileURL(file).href)
 await p.waitForFunction(()=>document.querySelector('video').readyState>=1)
 await p.evaluate(()=>{
   const v=document.querySelector('video')
   window.recent=[]
   function sample(wall,x){
    recent.push({g:Math.round(x.mediaTime*30)+1,f:x.presentedFrames,wall,pts:x.mediaTime})
    v.requestVideoFrameCallback(sample)
   }
   v.requestVideoFrameCallback(sample)
 })
 return p
}
async function shot(p,name){
 await p.waitForTimeout(200)
 const measurement=await p.evaluate(()=>{
  const b=document.querySelector('video').getBoundingClientRect()
  return [innerWidth,innerHeight,document.documentElement.scrollWidth,b.width,b.height]
 })
 put(name,measurement)
 assert.equal(measurement[0],measurement[2])
 await p.screenshot({path:join(out,name+'.png')})
}
async function exact(p,g){
 await p.waitForFunction(g=>!video.seeking&&pending===null&&shown===g&&recent.at(-1)?.g===g,g)
}
async function smoke(p){
 await shot(p,'desktop')
 await p.click('[data-view="2"]')
 await p.click('[data-id="15"]')
 await exact(p,2301)
 await p.keyboard.press('End')
 await exact(p,2330)
 await p.keyboard.press('Home')
 await exact(p,2301)
 await p.click('#repeat')
 await p.click('#play')
 await p.waitForTimeout(2400)
 await p.click('#play')
 await p.waitForTimeout(150)
 put('loop',await p.evaluate(()=>recent.map(x=>x.g)))
 await shot(p,'boundary')
 await p.click('[data-view="1"]')
 await p.click('[data-id="10"]')
 await exact(p,2295)
 await p.locator('.jump').nth(7).click()
 await exact(p,2523)
 await p.keyboard.press('End')
 await exact(p,2735)
 await p.keyboard.press('ArrowLeft')
 await exact(p,2734)
}
async function main(){
 context=await chromium.launchPersistentContext(join(out,'profile'),{
   executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,offline:true,
   args:['--disable-background-networking','--no-first-run','--disable-sync','--disable-component-update','--no-default-browser-check','--disable-default-apps']
 })
 results.version=context.browser().version()
 const p=await setup(1350,850)
 try{
  if(mode==='smoke')await smoke(p)
  if(mode==='controls')await controls(p)
  if(mode==='playback')await playback(p)
  assert.deepEqual(results.errors,[])
  results.ok=true
 }catch(e){
   results.errors.push(String(e))
   put('failed',await p.evaluate(()=>({pending,shown,cover,time:video.currentTime,state:video.readyState,paused:video.paused,seeking:video.seeking,last:recent.slice(-3)})).catch(()=>null))
   throw e
 }
}
main().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{report();await context?.close()})

async function controls(p){
 const content=await p.evaluate(()=>({
   panes:data.panels,cuts:data.cuts,urls:[...document.querySelectorAll('a')].map(a=>a.href),
   media:[data.film,data.poster,...data.panels.flatMap(x=>[x.thumb,x.extra,...x.details.map(y=>y.path)]),
      ...data.cuts.flatMap(x=>[x.sheet,x.v3,x.v4,x.thumb])].filter(Boolean)
 }))
 const paths=new Set([...content.media.map(x=>resolve(A,x)),...content.urls.filter(x=>x.startsWith('file:')).map(x=>fileURLToPath(x))])
 for(const path of paths){
   assert(path.startsWith(A+'/')&&!path.includes('study_only'))
   assert(fs.statSync(path).size>0,path)
 }
 assert.equal(content.urls.filter(x=>x.startsWith('https:')).length,9)
 put('links',paths.size)
 await shot(p,'desktop')
 await p.keyboard.press('Tab')
 assert.equal(await p.evaluate(()=>document.activeElement.tagName),'A')
 await p.keyboard.press('?')
 assert(await p.locator('#manual').isVisible())
 await p.keyboard.press('Escape')
 for(const [i,s]of content.panes.entries()){
   const tab=i<8?0:i<11?1:2
   await p.click('[data-view="'+tab+'"]')
   await p.click('[data-id="'+i+'"]')
   await exact(p,s.start)
   await p.keyboard.press('End')
   await exact(p,s.end)
   await p.keyboard.press('ArrowLeft')
   await exact(p,s.end-1)
   await p.click('#next')
   await exact(p,s.end)
   await p.keyboard.press('Home')
   await exact(p,s.start)
   const x=await p.evaluate(()=>[active,shown,document.getElementById('clock').textContent])
   assert.equal(x[0],i)
   put('segment',x)
   if(i===9)await shot(p,'focus')
   if(i===15)await shot(p,'boundary')
 }
 for(const i of [8,9,10]){
   const pane=content.panes[i]
   await p.click('[data-view="1"]')
   await p.click('[data-id="'+i+'"]')
   await exact(p,pane.start)
   for(const [j,x]of pane.details.entries()){
     await p.locator('.tile').nth(j).click()
     await p.waitForFunction(()=>document.getElementById('large').complete&&document.getElementById('large').naturalWidth>0)
     if(!j){
       await p.click('#zoom')
       assert(await p.locator('#large.zoom').count())
       await p.click('#zoom')
     }
     await p.click('#back')
     await exact(p,x.g)
   }
   put('focus',pane.details.length)
 }
 await p.click('[data-view="3"]')
 for(const [i,x]of content.cuts.entries()){
   await p.click('[data-cut="'+i+'"]')
   await exact(p,x.g)
 }
 put('cuts',content.cuts.length)
 await p.click('[data-view="0"]')
 await p.click('[data-id="6"]')
 await exact(p,2316)
 await p.keyboard.press('End')
 await exact(p,2675)
 await p.evaluate(()=>{
   for(let k=0;k<14;k++)document.getElementById('prev').click()
   for(let k=0;k<9;k++)document.getElementById('next').click()
 })
 await exact(p,2670)
 await p.evaluate(()=>{
  const el=document.querySelector('input')
  for(const g of [2580,2330,2665,2488,2673,2352,2600,2468]){
    el.value=g;el.dispatchEvent(new Event('input'))
  }
 })
 await exact(p,2468)
 put('rapid',await p.evaluate(()=>recent.slice(-1)))
 for(const [key,value] of [['s',.5],['s',.25],['s',1]]){
   await p.keyboard.press(key)
   assert.equal(await p.evaluate(()=>video.playbackRate),value)
 }
 await p.click('[data-view="2"]')
 for(let i=11;i<=16;i++){
   const s=content.panes[i]
   await p.click('[data-id="'+i+'"]')
   await exact(p,s.start)
   await p.evaluate(()=>{recent.splice(0,recent.length-1)})
   await p.keyboard.press('l')
   await p.keyboard.press('k')
   await p.waitForFunction(g=>recent.filter(x=>x.g===g).length>=2,s.start)
   await p.keyboard.press('k')
   await p.keyboard.press('l')
   const gs=await p.evaluate(()=>recent.map(x=>x.g))
   assert(gs.every(g=>g>=s.start&&g<=s.end)&&gs.includes(s.end),JSON.stringify(gs))
   put('loop',gs)
 }
 await p.keyboard.press('s')
 await p.keyboard.press('s')
 await p.keyboard.press('k')
 await p.waitForFunction(()=>!wants && !video.seeking && shown===2690)
 await exact(p,2690)
 await p.keyboard.press('s')
 put('quarter',await p.evaluate(()=>recent.slice(-30).map(r=>r.g)))
 await p.click('[data-view="0"]')
 await p.click('[data-id="0"]')
 await exact(p,1)
 await p.keyboard.press('End')
 await exact(p,3235)
 await p.click('#play')
 await p.waitForFunction(()=>shown>1&&shown<20)
 await p.click('#play')
 await p.click('#full')
 await p.waitForFunction(()=>document.fullscreenElement)
 await p.click('#full')
 await p.waitForFunction(()=>!document.fullscreenElement)
 put('fullscreen',true)
 const m=await setup(412,800,true)
 await shot(m,'mobile')
 const cdp=await context.newCDPSession(m)
 async function tap(selector){
   const element=m.locator(selector)
   await element.scrollIntoViewIfNeeded()
   const rect=await element.boundingBox()
   await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:rect.x+rect.width/2,y:rect.y+rect.height/2}]})
   await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
   await m.waitForTimeout(90)
 }
 await tap('[data-view="1"]')
 await tap('[data-id="9"]')
 await exact(m,1503)
 await tap('#next')
 await exact(m,1504)
 await tap('#speed')
 assert.equal(await m.evaluate(()=>video.playbackRate),.5)
 await tap('#play')
 await m.waitForFunction(()=>shown>1510)
 await tap('#play')
 await m.waitForTimeout(150)
 await shot(m,'touch')
 await tap('.tile >> nth=3')
 await shot(m,'viewer')
 await tap('#back')
 await exact(m,1612)
 await m.setViewportSize({width:850,height:390})
 await tap('[data-id="10"]')
 await exact(m,2295)
 await shot(m,'landscape')
 await m.setViewportSize({width:320,height:700})
 await m.evaluate(()=>scrollTo(0,0))
 await shot(m,'narrow')
 await m.close()
}

async function playback(p){
 await p.click('#play')
 await p.waitForFunction(()=>video.ended||(!wants&&shown===3235),undefined,{timeout:140000})
 await p.waitForTimeout(180)
 const info=await p.evaluate(()=>{
   const q=video.getVideoPlaybackQuality()
   return {dropped:q.droppedVideoFrames,total:q.totalVideoFrames,shown,clock:document.querySelector('#clock').textContent,
           last:recent.at(-1),elapsed:(recent.at(-1).wall-recent[0].wall)/1000,callbacks:recent}
 })
 const gs=new Set(info.callbacks.map(x=>x.g))
 const missing=Array.from({length:3235},(_,i)=>i+1).filter(i=>!gs.has(i))
 fs.writeFileSync(join(out,'presentation.json'),JSON.stringify(info.callbacks))
 delete info.callbacks
 put('playback',{...info,missing})
 assert.equal(info.shown,3235)
 assert.equal(info.last.g,3235)
 assert.equal(info.clock,'01:47:24')
 assert(Math.abs(info.elapsed-107.8)<1)
}
