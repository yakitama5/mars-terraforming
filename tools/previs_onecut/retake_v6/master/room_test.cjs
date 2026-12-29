/* 試写ページだけを一時プロファイルで確認。ファイル外の接続は遮断する。 */
const {chromium}=require('playwright')
const fs=require('node:fs')
const {resolve,join}=require('node:path')
const {fileURLToPath,pathToFileURL}=require('node:url')
const {createHash}=require('node:crypto')
const assert=require('node:assert/strict')
const out=resolve(__dirname,'../../assets/v6_retake_assets')
const stage=process.argv[2]||'trial'
assert(stage==='trial'||/^(?:screen|final|unpacked)[0-9]{2}$/.test(stage))
const trial=stage==='trial'
const exhibit=join(out,trial?'master_tests/room/checks':'E/'+stage.slice(-2)+'/ui/'+stage)
const home=process.argv[3]?resolve(process.argv[3]):join(out,trial?'master_tests/room':'master')
const html=join(home,'index.html')
fs.mkdirSync(exhibit,{recursive:true})
const sum=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex')
const result={stage,html:sum(html),tests:[],failed:[],images:[]}
const save=()=>fs.writeFileSync(join(exhibit,'checks.json'),JSON.stringify(result,null,2)+'\n')
const url=pathToFileURL(html).href
function ok(name){result.tests.push(name);console.log('VERIFIED',name)}
function switchCases(rows, start) {
  // group内でkに最も近い行の元添字(同距離はk小、同kは配列で先)
  const nearest = (group, k) =>
    rows
      .map((r, i) => ({ g: r.group, k: r.k, i, d: Math.abs(r.k - k) }))
      .filter((r) => r.g === group)
      .sort((a, b) => a.d - b.d || a.k - b.k || a.i - b.i)[0].i;

  const origin = rows[start];
  const names = [...new Set(rows.map((r) => r.group))].filter((g) => g !== origin.group);

  return names.map((name) => {
    const hit = nearest(name, origin.k);
    const members = rows.map((_, i) => i).filter((i) => rows[i].group === name);
    const pos = members.indexOf(hit);
    // 次の行、末尾なら前の行、1件だけならnull
    const step = members[pos + 1] ?? members[pos - 1] ?? null;
    // 移動後はhitに戻っているので、hitのkを基準に元のgroupを選ぶ
    const back = nearest(origin.group, rows[hit].k);
    return { name, hit, step, back };
  });
}
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true,
    args:['--mute-audio','--disable-background-networking','--disable-gpu']})
  try{
    const p=await browser.newPage({viewport:{width:1420,height:990},locale:'ja-JP',reducedMotion:'reduce'})
    p.setDefaultTimeout(8500)
    await p.route('**/*',r=>{
      const uri=r.request().url()
      if(uri.startsWith('file:')||uri.startsWith('data:'))r.continue()
      else{result.failed.push('network '+uri);r.abort()}
    })
    p.on('pageerror',e=>result.failed.push(e.message))
    p.on('console',msg=>{if(msg.type()==='error')result.failed.push(msg.text().slice(0,180))})
    const click=q=>p.locator(q).click()
    async function snap(name){
      const path=join(exhibit,name+'.png')
      await p.screenshot({path,animations:'disabled'})
      result.images.push([name,sum(path)])
    }
    async function pos(edition,k,fig=null){
      await p.waitForFunction(({edition,k,fig})=>{
        const v=document.getElementById(edition)
        return !v.seeking&&v.readyState>=2&&Math.floor(v.currentTime*30+.0001)===k&&
          (fig==null||(!five.seeking&&Math.abs(five.currentTime*30-fig)<1))
      },{edition,k,fig})
    }
    await p.goto(url,{waitUntil:'load',timeout:35000})
    await p.waitForFunction(()=>six.readyState>=1&&five.readyState>=1)
    const r=await p.evaluate(()=>JSON.parse(document.getElementById('program').textContent))
    assert.equal(r.trial,trial)
    assert.equal(r.reels.length,7)
    assert.equal(r.reports.length,5)
    if(!trial){
      assert(r.reports.slice(0,stage.startsWith('screen')?4:5).every(x=>x.status==='PASS'))
      assert(r.edits.filter(t=>t.latest).length>=10)
      assert(r.edits.filter(t=>t.latest).every(t=>t.status==='PASS'))
    }
    for(const item of [r.master,r.five,r.six,...r.edits.flatMap(t=>t.pairs)]){
      const file=fileURLToPath(new URL(item.url,url))
      assert(fs.statSync(file).size>100,file)
    }
    const lengths=await p.evaluate(()=>[six.duration*30,five.duration*30].map(Math.round))
    assert.deepEqual(lengths,[3456,3116])
    assert.equal(await p.locator('#chapters button').count(),7)
    assert.equal(await p.locator('#seams i').count(),6)
    assert.equal(await p.locator('#reports button').count(),5)
    ok('映像2本・音声・7章・全比較ファイルの参照')
    await snap('home')
    await click('#start')
    await p.waitForFunction(()=>!six.paused&&six.currentTime>.16&&!six.muted&&five.muted)
    await click('#run')
    await p.waitForFunction(()=>six.paused)
    await click('#speaker')
    assert(await p.evaluate(()=>six.muted&&five.muted))
    await click('#speaker')
    await p.selectOption('#speed','.5')
    assert.equal(await p.evaluate(()=>six.playbackRate),.5)
    await p.selectOption('#speed','1')
    ok('再生・一時停止・消音・速度')
    await click('#chapters button:nth-child(2)')
    await click('#cues button:nth-child(4)')
    await pos('six',900)
    await click('#forward')
    await pos('six',901)
    await click('#back')
    await pos('six',900)
    assert.equal(await p.textContent('#time'),'00:30:00')
    await click('[data-mode="five"]')
    await pos('five',900)
    assert(await p.evaluate(()=>six.muted&&!five.muted))
    await click('#run')
    await p.waitForFunction(()=>!five.paused&&five.currentTime>30.15)
    await click('#run')
    await click('[data-mode="split"]')
    assert(await p.evaluate(()=>!six.muted&&five.muted))
    await click('#chapters button:nth-child(5)')
    await click('#cues button:nth-child(3)')
    await pos('six',2133,2084)
    await click('#run')
    await p.waitForFunction(()=>!six.paused&&!five.paused&&six.currentTime>71.35)
    await click('#run')
    await click('#cues button:nth-child(2)')
    await pos('six',2007,2076)
    await click('#run')
    await p.waitForFunction(()=>!six.paused&&five.paused&&six.currentTime>67.15)
    await click('#run')
    await click('#cues button:nth-child(5)')
    await pos('six',2477,2170)
    await p.focus('#wipe')
    await p.keyboard.press('ArrowLeft')
    assert.equal(await p.inputValue('#wipe'),'49')
    await p.evaluate(()=>scrollTo(0,0))
    await snap('split')
    await click('#chapters button:nth-child(6)')
    await pos('six',2536,2196)
    await click('#cues button:nth-child(2)')
    await pos('six',2629,2289)
    await click('[data-mode="five"]')
    await pos('five',2289)
    await click('[data-mode="six"]')
    await pos('six',2629)
    ok('接地・離昇・塔頂・月面の同期、左右比較、コマ送り')
    await click('#cycle')
    assert.equal(await p.getAttribute('#cycle','aria-pressed'),'true')
    await p.evaluate(()=>{six.currentTime=2893.4/30})
    await click('#run')
    await p.waitForFunction(()=>!six.paused&&six.currentTime<85&&six.currentTime>=2536/30)
    await click('#run')
    await click('#cycle')
    await click('#full')
    await p.waitForFunction(()=>document.fullscreenElement||viewer.classList.contains('expanded'))
    await click('#full')
    await p.waitForFunction(()=>!document.fullscreenElement&&!viewer.classList.contains('expanded'))
    await p.keyboard.press('7')
    await pos('six',2896)
    ok('章の反復、全画面、数字キー')
    await p.selectOption('#filter','fail')
    assert.equal(await p.locator('#rail button').count(),r.edits.filter(t=>t.status==='FAIL').length)
    await p.selectOption('#filter','last')
    assert.equal(await p.locator('#rail button').count(),r.edits.filter(t=>t.latest).length)
    await p.selectOption('#filter','all')
    // 別章の同一装備を比較する場合には完全に同じ撮影時刻がない。
    for(const e of r.edits.filter(e=>e.checks?.length)){
      const start=Math.max(0,e.pairs.findIndex(t=>t.k===e.jump))
      const settings=switchCases(e.pairs,start)
      assert.equal(settings.length,e.checks.length)
      const check=async i=>{
        const q=e.pairs[i]
        await p.waitForFunction(src=>{const image=document.getElementById('comparison')
          return image.src===new URL(src,document.baseURI).href&&image.complete&&image.naturalWidth>0
        },q.url)
        assert.equal(await p.getAttribute('#samples [aria-pressed=true]','data-pos'),String(i))
        assert.equal(await p.textContent('#sampleKinds [aria-pressed=true]'),q.group)
      }
      for(const {name,hit,step,back} of settings){
        await click('#rail [data-id="'+e.id+'"]')
        await check(start)
        const kinds=p.locator('#sampleKinds button')
        const names=await kinds.allTextContents()
        assert.deepEqual(names,[...new Set(e.pairs.map(t=>t.group))])
        await kinds.nth(names.indexOf(name)).click()
        await check(hit)
        if(step!==null){
          await click(step>hit?'#sampleNext':'#samplePrev')
          await check(step)
          await click(step>hit?'#samplePrev':'#sampleNext')
          await check(hit)
        }else{
          assert(await p.isDisabled('#samplePrev')&&await p.isDisabled('#sampleNext'))
        }
        await kinds.nth(names.indexOf(e.pairs[start].group)).click()
        await check(back)
      }
      ok(e.id+' 各比較に切り替え、最寄りのコマと前後移動を照合')
    }
    const optical=r.edits.filter(e=>e.pairs.some(t=>t.box))
    for(const e of optical){
      await click('#rail [data-id="'+e.id+'"]')
      const q=e.pairs.find(t=>t.k===e.jump&&t.box)||e.pairs.find(t=>t.box)
      assert(q&&q.box)
      const tabs=p.locator('#sampleKinds button')
      const groups=await tabs.allTextContents()
      if(groups.length>1)await tabs.nth(groups.indexOf(q.group)).click()
      await click('#samples button[data-pos="'+e.pairs.indexOf(q)+'"]')
      await p.waitForFunction(q=>{
        const c=document.getElementById('focusView')
        const img=document.getElementById('comparison')
        return c&&!c.hidden&&c.width===q.box[2]*2&&c.height===q.box[3]&&img.complete&&img.hidden&&
          img.src===new URL(q.url,document.baseURI).href
      },q)
      const short=x=>x.group?x.text.slice(x.group.length+1):x.text
      assert.equal(await p.textContent('#samples [aria-pressed=true]'),short(q))
      await p.locator('#diary').scrollIntoViewIfNeeded()
      await snap('optics'+e.id)
      await click('#frameSize')
      assert(await p.isVisible('#comparison'))
      assert(!await p.isVisible('#focusView'))
      await click('#frameSize')
      assert(await p.isVisible('#focusView'))
    }
    if(optical.length)ok('全景と同一箇所の拡大、対象時刻の選択')
    await click('#rail button:last-child')
    await click('#samples button:last-child')
    await p.locator('#diary').scrollIntoViewIfNeeded()
    await p.waitForFunction(()=>document.getElementById('comparison').naturalWidth>480)
    await p.evaluate(()=>document.getElementById('diary').scrollIntoView())
    await snap('journal')
    await click('#zoom')
    await p.waitForFunction(()=>document.querySelector('#dialog[open] img')?.naturalWidth>480)
    await click('#dialog img')
    assert.equal(await p.locator('#dialog img.actual').count(),1)
    await p.keyboard.press('Escape')
    await click('#read')
    assert((await p.textContent('#dialogBody')).length>80)
    await click('#dismiss')
    await click('#jump')
    await click('#keysBtn')
    assert((await p.textContent('#dialogBody')).includes('全画面'))
    await click('#dismiss')
    if(!trial){
      for(const item of r.reports.filter(g=>g.count)){
        await click('#reports button:nth-child('+('ABCDE'.indexOf(item.key)+1)+')')
        assert((await p.textContent('#dialogBody')).includes('Gate '+item.key))
        await click('#dismiss')
      }
    }
    ok('審査一覧、比較コマ、拡大、原寸、記録と本編の行き来')
    await click('#meters summary')
    assert.equal(r.graphs.length,4)
    await p.waitForFunction(()=>document.querySelectorAll('#signals rect').length===data.graphs.length)
    for(const [idx,item]of r.graphs.entries()){
      const host='#signals>div:nth-child('+(idx+1)+')'
      assert.equal(await p.locator(host+' path').count(),item.traces.length)
      const buttons=p.locator(host+' button')
      await buttons.last().click()
      assert.equal(+(await p.locator(host+' input').inputValue()),item.pins.at(-1).frame)
      if(item.notes) {
        assert.equal(item.notes.length,item.last-item.first+1)
        assert.match(item.notes[559-511],/20,500 Hz/)
        assert.equal(await p.locator(host+' .signal-note').textContent(),item.notes.at(-1))
        assert.match(item.notes.at(-1),/55 Hz/)
      }
      await buttons.first().click()
      await pos('six',item.pins.at(-1).frame-1)
      await click(host+' rect')
      const selected=+(await p.locator(host+' input').inputValue())
      const box=await p.locator(host+' rect').boundingBox()
      assert(Math.abs((item.first+item.last)/2-selected)<=.5+(item.last-item.first)/box.width)
      await pos('six',selected-1)
    }
    await p.evaluate(()=>document.getElementById('meters').scrollIntoView())
    await snap('graphs')
    ok('足音、上昇と減衰の測定から該当コマに移動')
    await click('#credits summary')
    assert.equal(r.credits.sources.length,23)
    assert.equal(r.credits.events.length,203)
    assert.match(await p.textContent('#ledgerCount'),/CC0 1\.0/)
    for(const [i,source] of r.credits.sources.entries()){
      await p.selectOption('#origin',String(i))
      assert.equal(await p.textContent('#creditPath'),source.url)
      assert.equal(await p.textContent('#creditLine'),source.title+'　／　'+source.author)
      const selected=r.credits.events.filter(x=>x.source===source.key).sort((a,b)=>a.frame-b.frame)
      const options=await p.locator('#useTime option').evaluateAll(arr=>arr.map(el=>[+el.value,el.textContent.slice(9)]))
      assert.equal(options.length,source.count)
      assert.deepEqual(options,selected.map(x=>[x.frame-1,x.label]))
    }
    await p.selectOption('#origin',String(r.credits.sources.findIndex(s=>s.key==='crackle')))
    await p.selectOption('#useTime',{index:0})
    const k0=Number(await p.inputValue('#useTime'))
    assert(k0>15)
    await p.locator('#credits').scrollIntoViewIfNeeded()
    await snap('credits')
    await click('#seekUse')
    await pos('six',k0)
    await click('#hearUse')
    await p.waitForFunction(()=>!six.paused&&!six.seeking)
    assert(await p.evaluate(k=>six.currentTime*30>=k-15&&six.currentTime*30<k+7,k0))
    await click('#run')
    await p.waitForFunction(()=>six.paused)
    ok('CC0原音23件の作者と出典、全203キュー、発音位置への移動と0.5秒前からの再生')
    for(const [width,height]of [[1280,800],[1024,768],[820,1180],[620,850],[390,844],[320,568]]){
      await p.setViewportSize({width,height})
      await p.evaluate(()=>new Promise(done=>{
        scrollTo(0,0)
        requestAnimationFrame(()=>requestAnimationFrame(()=>done()))
      }))
      const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      if(overflow>1)console.warn(await p.evaluate(()=>[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1).map(el=>[el.tagName,el.id,el.className?.toString()]).slice(-5)))
      assert(overflow<=1,width+'px はみ出し '+overflow)
      if(width===390||width===1280)await snap('layout'+width)
    }
    assert.equal(await p.locator('#notice:visible').count(),0)
    assert.deepEqual(result.failed,[])
    ok('横幅320〜1420px、外部接続0、読込エラー0')
  }finally{save();await browser.close()}
}
run().catch(e=>{result.failed.push(String(e));save();console.error(e);process.exitCode=1})
