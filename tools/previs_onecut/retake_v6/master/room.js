'use strict'
const byId=id=>document.getElementById(id), all=q=>Array.from(document.querySelectorAll(q))
const data=JSON.parse(byId('program').textContent)
const five=byId('five'),six=byId('six'),seek=byId('seek'),viewer=byId('viewer')
const reels=data.reels, points=data.points
const limit=(x,l,h)=>Math.min(h,Math.max(l,x)),f2=n=>String(n).padStart(2,'0')
const tc=k=>[Math.floor(k/1800),Math.floor(k/30)%60,Math.floor(k)%30].map(f2).join(':')
const clock=k=>tc(k).slice(0,5)
const icon=(button,symbol,label)=>{
  button.querySelector('use').setAttribute('href','#'+symbol)
  button.setAttribute('aria-label',label)
  button.title=label
}
const text=(id,v)=>{if(byId(id).textContent!==v)byId(id).textContent=v}
const button=(host,label,act,cls='')=>{
  const b=document.createElement('button')
  b.className=cls
  b.textContent=label
  b.addEventListener('click',act)
  host.append(b)
  return b
}
const child=(host,tag,value,cls='')=>{
  const n=document.createElement(tag)
  n.className=cls
  n.textContent=value
  host.append(n)
  return n
}
const pressed=(control,yes)=>control.setAttribute('aria-pressed',String(yes))
let mode='six',active=six,shown=false,tempo=1,current=-1,repeat=false,handle=0
let muting=false,scrubbing=false,again=false,anchor=-1,needsWave=true
const bound=()=>active===five?points.at(-1)[1]:points.at(-1)[0]
const slot=()=>Math.min(bound()-1,Math.max(0,Math.floor(active.currentTime*30+.00001)))
function mapClock(k,old){
  const a=old?1:0,b=1-a
  let j=1
  while(j<points.length-1&&points[j][a]<=k)j++
  const p=points[j-1],q=points[j]
  const rate=(q[b]-p[b])/(q[a]-p[a])
  return {value:p[b]+(k-p[a])*rate,rate}
}
const target=k=>active===five?Math.round(mapClock(k,false).value):k
function getReel(k){
  return reels.findIndex(r=>active===five?k>=r.old&&k<r.past:k>=r.begin&&k<r.end)
}
function show(){
  shown=true
  byId('cover').hidden=byId('start').hidden=true
}
function notify(msg){
  text('notice',msg)
  byId('notice').hidden=!msg
}
function pause(){
  six.pause()
  five.pause()
  cancelAnimationFrame(handle)
  handle=0
  icon(byId('run'),'play','再生')
}
function audioSettings(){
  const gain=Number(byId('level').value)
  for(const player of [six,five]){
    player.volume=gain
    player.muted=muting||gain===0||player!==active
  }
  const silent=active.muted
  icon(byId('speaker'),silent?'mute':'volume',silent?'音を出す':'消音')
  pressed(byId('speaker'),silent)
}
function position(rate,k){
  if(five.seeking&&Math.abs(five.currentTime*30-k)<.9)return
  five.currentTime=(limit(Math.floor(k+.00001),0,points.at(-1)[1]-1)+.36)/30
}
function follower(force=false){
  if(mode!=='split')return
  const exact=limit(six.currentTime*30,0,bound()-1)
  const {value,rate}=mapClock(exact,false)
  const gap=Math.abs(five.currentTime*30-value)
  const speed=rate*tempo
  // 比較用の左画だけが可変速。ブラウザの下限より遅い区間はコマ送りする。
  if(six.paused||scrubbing||speed<.25){
    if(!five.paused)five.pause()
    if(force||Math.floor(five.currentTime*30)!==Math.floor(value))position(rate,value)
  }else{
    if(Math.abs(five.playbackRate-speed)>.0001)five.playbackRate=speed
    if(force||(!five.seeking&&gap>1.65))position(rate,value)
    if(five.paused)five.play().catch(e=>{if(e.name!=='AbortError')notify('v5 を再生できません。ファイルの場所を確認してください。')})
  }
  const status=rate<.999?'　点火・離昇・煙に同期':'　同じ速度'
  text('align','v5 '+tc(Math.floor(value+.00001))+'　／　v6 '+tc(Math.floor(exact))+status)
}
function chapter(i){
  const reel=reels[i]
  if(!reel)return
  current=i
  const boxes=all('#chapters button')
  for(const [n,b]of boxes.entries()){
    b.setAttribute('aria-current',String(i===n))
    b.querySelector('.gauge').textContent=f2(n+1)+'   '+clock(active===five?reels[n].old:reels[n].begin)
  }
  const strip=byId('chapters'),selected=boxes[i]
  if(strip.scrollWidth>strip.clientWidth+6)strip.scrollLeft=selected.offsetLeft-strip.firstChild.offsetLeft-6
  text('chapterCode','SCENE '+f2(i+1))
  text('chapterName',reel.name)
  text('note',reel.note)
  const cues=byId('cues')
  cues.replaceChildren()
  for(const cue of reel.cues){
    const b=button(cues,'',()=>jump(target(cue.k)))
    const marker=tc(target(cue.k))
    child(b,'span',marker)
    b.append(cue.text)
    b.title=marker+'（分・秒・コマ）'
  }
}
function redraw(){
  const k=slot(),size=bound()
  let i=getReel(k)
  if(i<0)i=6
  if(current!==i)chapter(i)
  if(!scrubbing)seek.value=String(k)
  byId('scrub').style.setProperty('--played',k*100/(size-1)+'%')
  text('time',tc(k))
  text('length',tc(size))
  text('frame','G'+String(k+1).padStart(4,'0')+'  ·  F'+String(k+1-(active===five?reels[i].old:reels[i].begin)).padStart(3,'0'))
  seek.setAttribute('aria-valuetext',tc(k))
  if(needsWave){
    needsWave=false
    seek.max=String(size-1)
    byId('scrub').style.setProperty('--wave','url("'+(active===five?data.wave5:data.wave6)+'")')
    const seams=byId('seams')
    seams.replaceChildren()
    for(const r of reels.slice(1)){
      const tag=child(seams,'i','')
      tag.style.left=100*(active===five?r.old:r.begin)/size+'%'
    }
  }
}
function tick(){
  if(active.paused){handle=0;return}
  if(repeat&&anchor>=0){
    const r=reels[anchor]
    const end=active===five?r.past:r.end
    if(active.currentTime*30>=end-.02)active.currentTime=(active===five?r.old:r.begin)/30
  }
  follower()
  redraw()
  handle=requestAnimationFrame(tick)
}
function play(){
  if(active.error){notify('映像を開けません。試写室と動画を同じフォルダ構成で開いてください。');return}
  if(active.ended||active.currentTime*30>=bound()-.4)active.currentTime=0
  notify('')
  show()
  active.playbackRate=tempo
  audioSettings()
  if(repeat)anchor=Math.max(0,getReel(slot()))
  const which=active
  active.play().then(()=>{
    if(which!==active||which.paused)return
    icon(byId('run'),'pause','一時停止')
    cancelAnimationFrame(handle)
    tick()
  }).catch(e=>{
    if(e.name!=='AbortError'&&which===active)notify('再生できません。ご利用のブラウザと動画ファイルをご確認ください。')
  })
}
function toggle(){if(active.paused)play();else pause()}
function jump(k){
  show()
  k=limit(Math.round(k),0,bound()-1)
  active.currentTime=(k+.36)/30
  if(repeat)anchor=getReel(k)
  follower(true)
  redraw()
}
function step(delta){pause();jump(slot()+delta)}
function wipe(){
  const value=byId('wipe').value
  byId('divide').style.setProperty('--cut',value+'%')
  five.style.clipPath=mode==='split'?'inset(0 '+(100-value)+'% 0 0)':'none'
}
function setMode(next){
  if(next===mode)return
  const playing=!active.paused
  const k=slot(),old=active===five
  pause()
  mode=next
  active=next==='five'?five:six
  const stay=old===(active===five)
  for(const b of all('#modes button'))pressed(b,b.dataset.mode===mode)
  five.hidden=mode==='six'
  six.hidden=mode==='five'
  byId('divide').hidden=byId('mapping').hidden=mode!=='split'
  needsWave=true
  current=-1
  active.playbackRate=tempo
  audioSettings()
  wipe()
  jump(stay?k:mapClock(k,old).value)
  if(playing)play()
}
async function full(){
  if(document.fullscreenElement){await document.exitFullscreen();return}
  if(viewer.classList.contains('expanded')){viewer.classList.remove('expanded');return}
  try{await viewer.requestFullscreen()}catch{viewer.classList.add('expanded')}
}
function cycle(){
  repeat=!repeat
  anchor=repeat?current:-1
  pressed(byId('cycle'),repeat)
}
function volume(){
  muting=!muting
  if(!+byId('level').value){byId('level').value=.65;muting=false}
  audioSettings()
}
function begin(){
  byId('trial').hidden=!data.trial
  if(data.trial)text('spec','操作検証用　30 fps')
  for(const [id,item]of [['sound',data.six],['original',data.five],['silent',data.master]]){
    byId(id).href=item.url
    byId(id).querySelector('span').textContent=item.size
  }
  byId('cover').style.backgroundImage='url("'+data.poster+'")'
  for(const r of reels){
    const b=button(byId('chapters'),'',()=>jump(active===five?r.old:r.begin),'chapter')
    const pic=child(b,'img','')
    pic.src=r.photo
    pic.alt=''
    const group=child(b,'div','')
    child(group,'span','','gauge')
    child(group,'strong',r.name)
  }
  five.hidden=true
  for(const vid of [six,five]){
    vid.addEventListener('error',()=>notify((vid===five?'v5':'v6')+' を読み込めません。ファイルの場所をご確認ください。'))
    vid.addEventListener('ended',()=>{
      if(vid!==active)return
      if(repeat){jump(active===five?reels[anchor].old:reels[anchor].begin);play()}
      else{pause();redraw()}
    })
    vid.addEventListener('seeked',()=>{if(vid===active&&vid.paused){follower(false);redraw()}})
    vid.addEventListener('pause',()=>{if(vid===active&&vid.paused){five.pause();redraw();icon(byId('run'),'play','再生')}})
    vid.addEventListener('loadedmetadata',()=>{
      const expected=points.at(-1)[vid===five?1:0]
      if(Math.abs(vid.duration*30-expected)>.8)notify('上映ファイルと記録の尺が違います。')
    })
    vid.src=data[vid.id].url
  }
  for(const b of all('#modes button'))b.onclick=()=>setMode(b.dataset.mode)
  byId('run').onclick=toggle
  byId('back').onclick=()=>step(-1)
  byId('forward').onclick=()=>step(1)
  byId('screen').onclick=e=>{if(!e.target.closest('#divide')&&!e.target.closest('#notice'))toggle()}
  byId('wipe').oninput=wipe
  byId('full').onclick=full
  byId('speaker').onclick=volume
  byId('cycle').onclick=cycle
  byId('level').oninput=()=>{muting=false;audioSettings()}
  byId('speed').onchange=e=>{tempo=Number(e.target.value);active.playbackRate=tempo;follower()}
  seek.onpointerdown=e=>{
    scrubbing=true;again=!active.paused;pause()
    if(seek.setPointerCapture)seek.setPointerCapture(e.pointerId)
  }
  function endScrub(){
    if(!scrubbing)return
    scrubbing=false
    jump(+seek.value)
    if(again)play()
  }
  seek.oninput=()=>jump(+seek.value)
  seek.onpointerup=seek.onpointercancel=seek.onlostpointercapture=endScrub
  seek.onpointermove=e=>{
    const area=seek.getBoundingClientRect(),x=limit(e.clientX-area.x,0,area.width)
    const label=byId('hoverTC')
    label.hidden=false
    label.style.left=limit(x,42,area.width-42)+'px'
    label.textContent=tc(Math.round(x/area.width*(bound()-1)))
  }
  seek.onpointerleave=()=>byId('hoverTC').hidden=true
  audioSettings()
  redraw()
}
const dialog=byId('dialog')
function notes(host,content){
  const body=child(host,'article','','notes')
  for(const raw of content.split('\n')){
    const line=raw.trim()
    if(!line||/^\|[\-\s|:]+\|$/.test(line)||line.startsWith('```'))continue
    const title=line.match(/^#{1,5}\s+/)
    const verdict=/^(?:CUT\s|VERDICT|Gate [A-E] )/.test(line)
    const el=child(body,title?'h3':'p','',verdict?'vote':line.startsWith('|')?'line':'')
    const s=line.replace(/^#{1,5}\s+/,'').replace(/^[-*] /,'•　').replace(/!?(?:\[([^\]]+)\])\([^)]*\)/g,'$1')
    for(const chunk of s.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)){
      if(chunk.startsWith('**')&&chunk.endsWith('**'))child(el,'strong',chunk.slice(2,-2))
      else if(chunk.startsWith('`')&&chunk.endsWith('`'))child(el,'code',chunk.slice(1,-1))
      else el.append(document.createTextNode(chunk))
    }
  }
}
function pop(title,content,isPic=false){
  pause()
  dialog.classList.toggle('wide',isPic)
  if(document.fullscreenElement===viewer)viewer.append(dialog)
  else document.body.append(dialog)
  text('dialogTitle',title)
  const host=byId('dialogBody')
  host.replaceChildren()
  if(isPic){
    const pic=child(host,'img','')
    pic.alt=title
    pic.src=content
    pic.onclick=()=>pic.classList.toggle('actual')
  }else if(title==='操作キー')child(host,'pre',content)
  else notes(host,content)
  dialog.showModal()
  dialog.scrollTop=host.scrollLeft=0
}
byId('dismiss').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().left)dialog.close()}
function keys(){
  pop('操作キー',
    'スペース または K　　再生・一時停止\n←　→　　　　　　　1 コマ戻る・進む\nShift ＋ ←　→　　　 1 秒戻る・進む\n1 〜 7　　　　　　　各章の先頭\nV　　　　　　　　　 v6・v5 の切り替え\nC　　　　　　　　　 左右比較の切り替え\nL　　　　　　　　　 この章をリピート\nM　　　　　　　　　 消音・音を出す\nF　　　　　　　　　 全画面\nEsc　　　　　　　　 閉じる\n\n時刻は分・秒・コマの順です。G は通し番号、F は章内の番号で、最初のコマは 1 です。比較画面は中央のつまみを左右に動かせます。第5章だけは v5 の時間を伸縮します。音は右の v6 です。')
}
byId('keysBtn').onclick=keys
window.addEventListener('keydown',e=>{
  if(e.metaKey||e.altKey||e.ctrlKey||dialog.open||e.target.matches('select,textarea'))return
  if(e.target.matches('input')&&['ArrowRight','ArrowLeft',' '].includes(e.key))return
  if(e.target.matches('button')&&e.key===' ')return
  const k=e.key.toLowerCase()
  if(/^[1-7]$/.test(k)){
    const r=reels[+k-1]
    jump(active===five?r.old:r.begin)
  }else{
    const actions={' ':toggle,k:toggle,arrowleft:()=>step(e.shiftKey?-30:-1),
      arrowright:()=>step(e.shiftKey?30:1),m:volume,l:cycle,f:full,
      escape:()=>viewer.classList.remove('expanded'),c:()=>setMode(mode==='split'?'six':'split'),
      v:()=>setMode(mode==='five'?'six':'five'),'?':keys}
    if(!actions[k])return
    actions[k]()
  }
  e.preventDefault()
})
let entry=null,sample=null,fine=true
function detailPane(){
  const picture=byId('comparison'),crop=byId('focusView'),switcher=byId('frameSize')
  switcher.hidden=!sample.box
  switcher.textContent=fine?'全景に戻す':'細部を見る'
  switcher.setAttribute('aria-pressed',String(fine))
  const ready=sample.box&&fine&&picture.complete&&picture.naturalWidth&&picture.src===new URL(sample.url,document.baseURI).href
  crop.hidden=!ready
  picture.hidden=!!ready
  if(!ready)return
  const fields=twinCrop(picture.naturalWidth,picture.naturalHeight,sample.box)
  crop.width=2*sample.box[2]
  crop.height=sample.box[3]
  const ctx=crop.getContext('2d')
  ctx.imageSmoothingEnabled=false
  for(const region of fields)ctx.drawImage(picture,...region)
}
function sampleControls(i){
  const rows=entry.pairs.map(p=>({k:p.k,group:p.group||''}))
  const nav=makeFrameNav(rows,i), kinds=byId('sampleKinds')
  byId('sampleNav').hidden=rows.length<=1
  kinds.hidden=nav.groups.length<2
  if(kinds.childElementCount!==nav.groups.length){
    kinds.replaceChildren()
    for(const g of nav.groups)button(kinds,g.name,()=>{},'minor')
  }
  for(const [n,g]of nav.groups.entries()){
    const el=kinds.children[n]
    pressed(el,g.name===nav.active)
    el.onclick=()=>sampleAt(g.nearest)
  }
  const strip=byId('samples')
  if(strip.dataset.group!==nav.active){
    strip.dataset.group=nav.active
    strip.replaceChildren()
    entry.pairs.forEach((p,j)=>{
      if(rows[j].group!==nav.active)return
      const name=p.group?p.text.slice(p.group.length+1):p.text
      button(strip,name,()=>sampleAt(j)).dataset.pos=j
    })
  }
  all('#samples button').forEach(el=>pressed(el,+el.dataset.pos===i))
  const selected=strip.querySelector('[aria-pressed=true]')
  const sy=selected.getBoundingClientRect(),box=strip.getBoundingClientRect()
  if(sy.top<box.top||sy.bottom>box.bottom)
    strip.scrollTop+=sy.top-box.top-(box.height-sy.height)/2
  text('sampleCount',nav.ordinal+' / '+nav.count)
  for(const [id,j]of [['samplePrev',nav.prev],['sampleNext',nav.next]]){
    const b=byId(id)
    b.disabled=j===null
    b.onclick=j===null?null:()=>sampleAt(j)
  }
}
function sampleAt(i){
  sample=entry.pairs[i]
  text('beforeLabel','変更前　'+sample.takes[0])
  text('afterLabel','変更後　'+sample.takes[1])
  const photo=byId('comparison')
  photo.alt=entry.title+'　'+sample.text+'　左が変更前、右が変更後'
  photo.onload=detailPane
  photo.src=sample.url
  detailPane()
  sampleControls(i)
}
function pick(r){
  entry=r
  all('#rail button').forEach(b=>pressed(b,b.dataset.id===r.id))
  text('roundName',r.id+'　'+r.title)
  text('change',r.change)
  text('decision',r.status)
  byId('decision').className=r.status.toLowerCase()
  text('comment',r.next)
  text('kit','nanolize　'+r.kit)
  byId('sampleKinds').replaceChildren()
  delete byId('samples').dataset.group
  fine=true
  const hero=r.pairs.findIndex(p=>p.k===r.jump)
  sampleAt(hero<0?0:hero)
}
function filter(){
  const key=byId('filter').value
  const items=data.edits.filter(r=>key==='all'||(key==='last'?r.latest:r.status==='FAIL')).sort((a,b)=>a.id.localeCompare(b.id))
  const rail=byId('rail')
  rail.replaceChildren()
  for(const r of items){
    const b=button(rail,'',()=>pick(r))
    b.dataset.id=r.id
    child(b,'span',r.id)
    b.append(r.title)
    child(b,'em',r.status,r.status.toLowerCase())
  }
  if(!items.length)return
  const first=items.find(r=>r.latest&&r.id.startsWith('I01'))||items[0]
  pick(items.includes(entry)?entry:first)
}
function diary(){
  text('rounds',data.edits.length)
  text('summary',data.edits.filter(r=>r.latest).length+' テーマ　／　'+data.edits.length+' 回の独立審査　／　'+data.edits.reduce((n,r)=>n+r.pairs.length,0)+' 組の比較')
  byId('frameSize').onclick=()=>{fine=!fine;detailPane()}
  byId('filter').onchange=filter
  filter()
  byId('read').onclick=()=>pop(entry.id+'　独立審査',entry.review)
  byId('zoom').onclick=()=>pop(entry.id+'　'+sample.text+'　左が変更前、右が変更後',sample.url,true)
  byId('jump').onclick=()=>{
    pause()
    if(active===five)setMode('six')
    jump(sample.k)
    byId('watch').scrollIntoView({block:'start'})
  }
  for(const g of data.reports){
    const b=button(byId('reports'),'',()=>pop('Gate '+g.key+'　'+g.label,g.text))
    child(b,'span','GATE '+g.key+(g.count?'　× '+g.count:''),'gauge')
    b.append(g.label)
    child(b,'strong',g.status,g.count?g.status.toLowerCase():'pending')
    b.disabled=!g.count
  }
  text('audit',data.audit)
}
function cueIndex(sources, events, frameCount) {
  const check = (ok, message) => {
    if (!ok) throw new TypeError(message)
  }
  const isText = (v) => typeof v === 'string' && v.trim() !== ''
  const isPositiveInt = (v) => Number.isSafeInteger(v) && v > 0
  const isObject = (v) => typeof v === 'object' && v !== null

  check(isPositiveInt(frameCount), 'frameCount は正整数が必要です')
  check(Array.isArray(sources) && sources.length > 0, 'sources は空でない配列が必要です')
  check(Array.isArray(events) && events.length > 0, 'events は空でない配列が必要です')

  // for...of は配列の穴を undefined として返すため、isObject で拒否される
  const table = new Map()
  for (const item of sources) {
    check(isObject(item), 'sources に穴または不正な要素があります')
    const { key, count } = item
    check(isText(key), 'key は空白以外を含む文字列が必要です')
    check(isPositiveInt(count), `count は正整数が必要です　${key}`)
    check(!table.has(key), `音源名が重複しています: ${key}`)
    table.set(key, { count, uses: [] })
  }
  for (const item of events) {
    check(isObject(item), 'events に穴または不正な要素があります')
    const { source, frame, label } = item
    check(isText(source), 'source は空白以外を含む文字列が必要です')
    check(table.has(source), `未登録の音源です　${source}`)
    check(isPositiveInt(frame) && frame <= frameCount, `frame が不正または範囲外です　${source}`)
    check(isText(label), `label は空白以外を含む文字列が必要です　${source}`)
    table.get(source).uses.push({ k: frame - 1, label })
  }
  return Array.from(table, ([key, { count, uses }]) => {
    check(uses.length === count, `回数不一致　${key} (期待 ${count}, 実際 ${uses.length})`)
    return { key, uses: uses.sort((a, b) => a.k - b.k) }
  })
}
function soundLibrary(){
  const {sources,events}=data.credits
  const groups=cueIndex(sources,events,points.at(-1)[0])
  const origin=byId('origin'), uses=byId('useTime')
  text('ledgerCount','Freesoundの原音'+sources.length+'件を加工し、'+events.length+'回使いました。全原音がCC0 1.0です。同時に鳴る音は本編のミックスで聴けます。')
  sources.forEach((source,i)=>origin.add(new Option(source.name+'　'+source.count+'回',String(i))))
  function update(){
    const i=origin.selectedIndex, source=sources[i]
    text('creditLine',source.title+'　／　'+source.author)
    text('creditPath',source.url)
    uses.replaceChildren()
    groups[i].uses.forEach(item=>uses.add(new Option(tc(item.k)+'　'+item.label,String(item.k))))
  }
  function selectUse(hear){
    pause()
    setMode('six')
    jump(Math.max(0,Number(uses.value)-(hear?15:0)))
    byId('watch').scrollIntoView({block:'start'})
    if(hear)play()
  }
  origin.onchange=update
  byId('seekUse').onclick=()=>selectUse(false)
  byId('hearUse').onclick=()=>selectUse(true)
  update()
}
begin()
diary()
soundLibrary()
for(const item of data.graphs){
  const host=document.createElement('div')
  byId('signals').append(host)
  signalGraph(host,item,f=>{
    pause()
    setMode('six')
    jump(f-1)
    byId('watch').scrollIntoView({block:'start'})
  })
}
