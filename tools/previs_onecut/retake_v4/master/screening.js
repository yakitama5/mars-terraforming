'use strict'
const $ = id => document.getElementById(id)
const icons = {
 play:'<path d="M6 3L21 12L6 21Z"/>',
 pause:'<path d="M5 3h5v18H5zM14 3h5v18h-5z"/>',
 key:'<rect x="1" y="5" width="22" height="14" rx="2"/><path d="M5 9h.1M9 9h.1M13 9h.1M17 9h.1M5 12h.1M9 12h.1M13 12h.1M17 12h.1M8 15h8"/>',
 down:'<path d="M12 2v14m-5-5 5 5 5-5M4 18v3h16v-3"/>',
 next:'<path d="M5 5l10 7-10 7zM19 5v14"/>',
 prev:'<path d="M19 5 9 12l10 7zM5 5v14"/>',
 full:'<path d="M3 9V3h6m6 0h6v6m0 6v6h-6M9 21H3v-6"/>',
 repeat:'<path d="m15 2 4 4-4 4M3 12V9q0-3 3-3h13M9 22l-4-4 4-4m12-2v3q0 3-3 3H5"/>',
 zoom:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M10 7v6M7 10h6"/>'
}
const svg = k => '<svg aria-hidden="true" viewBox="0 0 24 24">'+icons[k]+'</svg>'
document.querySelectorAll('[data-icon]').forEach(n=>n.innerHTML=svg(n.dataset.icon))
const video=$('screen'), seek=$('seek'), panes=data.panels
let active=0, pane=panes[0], view=0, cut=-1, shown=1, pending=null, wants=false, loop=false
let picture=null, cover=true, generation=0
const pad=n=>String(n).padStart(2,'0')
const time=g=>[Math.floor((g-1)/1800),Math.floor((g-1)/30)%60,(g-1)%30].map(pad).join(':')
const scene=g=>panes.findIndex((s,i)=>i>=1&&i<=7&&s.end>=g)
const clamp=g=>Math.min(pane.end,Math.max(pane.start,g))
const frames=g=>Math.round(g*30)+1
const rangeText=s=>time(s.start)+' – '+time(s.end)
const note=$('error')
function warn(text){
 note.hidden=false
 note.textContent=text
}
function playing(on){
 if(on===wants)return
 wants=on
 $('play').innerHTML='<i>'+svg(on?'pause':'play')+'</i>'
 const name=on?'一時停止':'再生'
 $('play').setAttribute('aria-label',name)
 $('play').title=name+'（空白）'
}
function display(g){
 shown=g
 const n=scene(g), current=panes[n]
 $('clock').textContent=time(g)
 $('counter').textContent='G'+String(g).padStart(4,'0')+'  ·  S'+pad(n)+'  F'+String(g-current.start+1).padStart(3,'0')
 seek.value=g
 seek.style.setProperty('--progress',((g-pane.start)/(pane.end-pane.start))*100+'%')
 seek.setAttribute('aria-valuetext',time(g)+'  G'+g)
 $('prev').disabled=g===pane.start
 $('next').disabled=g===pane.end
}
function play(){
 const id=generation
 playing(true)
 video.play().catch(e=>{
   if(id!==generation || e.name==='AbortError')return
   playing(false)
   warn('再生できませんでした。MP4を再生できるブラウザで開いてください。')
 })
}
function pause(){
 playing(false)
 video.pause()
}
function go(target,resume=false){
 const g=clamp(target)
 cover=false
 generation++
 video.pause()
 playing(resume)
 pending=g
 $('prev').disabled=g===pane.start
 $('next').disabled=g===pane.end
 // 区間境界の浮動小数誤差を避け、目的の表示期間内へ移動する。
 video.currentTime=(g-1+.08)/30
}
function step(d){go((pending??shown)+d)}
function toggle(){
 if(wants){pause();return}
 if(pending!==null){playing(true);return}
 if(shown>=pane.end){go(pane.start,true);return}
 cover=false
 play()
}
function finish(){
 if(loop)go(pane.start,true)
 else if(shown!==pane.end)go(pane.end)
 else pause()
}
function presented(g){
 if(g<1||g>3235)return
 if(pending!==null){
   if(g!==pending)return
   pending=null
   display(g)
   if(wants)play()
   return
 }
 if(cover)return
 if(g>=pane.start&&g<=pane.end)display(g)
 if(wants&&g>=pane.end)finish()
}
if(video.requestVideoFrameCallback){
 const tick=(_,meta)=>{
   video.requestVideoFrameCallback(tick)
   presented(frames(meta.mediaTime))
 }
 video.requestVideoFrameCallback(tick)
}else{
 video.ontimeupdate=()=>presented(Math.min(3235,Math.floor(video.currentTime*30)+1))
}
video.onseeked=()=>{
 const key=generation
 if(pending===null)return
 // 既に表示中の同じコマを指定した場合、Chrome は新しい提示を通知しないことがある。
 if(!video.requestVideoFrameCallback || (pending===shown && video.readyState>=2)){
   requestAnimationFrame(()=>requestAnimationFrame(()=>{
     if(key===generation && !video.seeking && pending===Math.floor(video.currentTime*30)+1)presented(pending)
   }))
 }
}
video.onended=()=>{if(wants&&pending===null)finish()}
video.onerror=()=>warn('本編を読み込めません。同じフォルダのMP4を確認してください。')
video.poster=data.poster
video.src=data.film
video.onclick=$('play').onclick=toggle
$('prev').onclick=()=>step(-1)
$('next').onclick=()=>step(1)
seek.oninput=()=>go(Number(seek.value))
$('speed').onclick=()=>{
 video.playbackRate=video.playbackRate===.25?1:video.playbackRate/2
 $('speed').textContent=video.playbackRate+'×'
}
$('repeat').onclick=()=>{
 loop=!loop
 $('repeat').setAttribute('aria-pressed',String(loop))
}
$('full').onclick=async()=>{
 try{
  if(document.fullscreenElement) await document.exitFullscreen()
  else if($('stage').requestFullscreen)await $('stage').requestFullscreen()
  else if(video.webkitEnterFullscreen)video.webkitEnterFullscreen()
  else warn('このブラウザは全画面表示に対応していません。')
 }catch(e){warn('全画面表示を開始できません。')}
}
function reveal(){
 const rect=$('stage').getBoundingClientRect()
 if(rect.top<0 || rect.bottom>innerHeight)$('stage').scrollIntoView({block:'start'})
}
function select(id,g=panes[id].start,chosen=-1){
 active=id
 pane=panes[id]
 cut=chosen
 seek.min=pane.start
 seek.max=pane.end
 go(g)
 highlight()
 details()
 reveal()
}
function highlight(){
 for(const n of $('list').children){
  const now=view===3?cut===Number(n.dataset.cut):cut<0&&active===Number(n.dataset.id)
  n.setAttribute('aria-current',String(now))
 }
}
function list(n){
 view=n
 document.querySelectorAll('[data-view]').forEach(e=>e.setAttribute('aria-pressed',String(Number(e.dataset.view)===n)))
 const root=$('list')
 root.replaceChildren()
 root.scrollTo(0,0)
 const entries=n===3?data.cuts:panes.slice([0,8,11][n],[8,11,17][n])
 entries.forEach((row,k)=>{
   const id=n===3?scene(row.g):panes.indexOf(row)
   const label=n===3?row.name:row.title
   const index=n===3?pad(k+1):n===2?(k+1)+'→'+(k+2):id===0?'':pad(k+(n===1?1:0))
   const button=document.createElement('button')
   button.className='row'
   button.dataset.id=id
   button.dataset.cut=n===3?k:-1
   const img=row.thumb
   button.innerHTML='<img alt="" loading="lazy" src="'+img+'"><span><strong><span class="index">'+index+'</span>'+label+'</strong><span class="time">'+(n===3?time(row.g)+' · G'+row.g:rangeText(row))+'</span></span>'
   button.onclick=()=>select(id,n===3?row.g:row.start,n===3?k:-1)
   root.append(button)
 })
 highlight()
 const checked=root.querySelector('[aria-current="true"]')
 if(checked){
   if(root.scrollWidth>root.clientWidth)root.scrollLeft=checked.offsetLeft-root.firstElementChild.offsetLeft
   if(root.scrollHeight>root.clientHeight)root.scrollTop=checked.offsetTop-root.firstElementChild.offsetTop
 }
}
function details(){
 const chosen=data.cuts[cut]
 const title=chosen?'CUT '+pad(cut+1)+'　'+chosen.name:pane.title
 const entries=chosen?[{label:'絵コンテと比較',path:chosen.sheet,g:chosen.g},{label:'前作 G'+chosen.old,path:chosen.v3,g:chosen.g},{label:'本編 G'+chosen.g,path:chosen.v4,g:chosen.g}]:pane.details
 let text=pane.note
 if(chosen)text='左から絵コンテ v5、前作 v3、通し本編 v4。画の主題に合わせて代表時刻を選定。再生範囲は第'+active+'章です。'
 const root=$('detail')
 root.innerHTML='<div class="heading"><h1>'+title+'</h1><span class="range">'+(active?'G'+pane.start+' – '+pane.end+'　':'1280 × 720　30 fps　')+(pane.end-pane.start+1).toLocaleString('ja-JP')+' コマ</span></div><p>'+text+'</p>'
 if(!active){
   root.innerHTML+='<p>全7章　1分47.83秒　音声なし</p>'
 }
 if(active===8){
  root.innerHTML+='<details><summary>ゾウの実写と足順の比較</summary><p>Hutchinson ほかの実写2本、359コマを参照。映像1のk24〜44が一周期の候補。実写で左右や支持率を特定できない箇所は欠測とした。</p><p>移植元の03_Runは26コマ周期で、左後・左前・右後・右前の支持開始候補は0・7・13・20。支持候補は各13コマ。移植後は22コマ周期、前47.5%、後41%。肩は右前支持で36 mm上がり、腰は左後支持で79 mm下がる。支持足の水平移動は0.04112 mm未満。</p></details>'
 }
 if(active===9)root.innerHTML+='<p>手首の掌背屈は左 −16.31〜20.02°、右 −20.60〜10.83°。軸ねじれは左 −0.57〜1.62°、右 −1.72〜0.21°。各指の角度は左右別の図を参照。</p>'
 if(pane.extra)root.innerHTML+='<a href="'+pane.extra+'" download>可逆動画を保存 ↓</a><p>前後15コマずつの1秒間。可逆H.264非対応の環境では上の本編で確認できます。</p>'
 if(!entries.length)return
 const grid=document.createElement('div')
 grid.className='grid'
 root.append(grid)
 entries.forEach(x=>{
   const box=document.createElement('div')
   box.innerHTML='<button class="tile" aria-label="'+x.label+'を拡大"><img alt="" loading="lazy" src="'+x.path+'"><i>'+svg('zoom')+'</i></button><div class="thumbFooter"><span>'+x.label+'</span><button class="jump" aria-label="本編のG'+x.g+'へ">G'+x.g+' ↗</button></div>'
   box.querySelector('.tile').onclick=()=>show(x)
   box.querySelector('.jump').onclick=()=>{go(x.g);reveal()}
   grid.append(box)
 })
}
function show(x){
 pause()
 picture=x
 $('caption').textContent=x.label
 $('back').textContent='本編 G'+x.g+' ↗'
 $('large').src=x.path
 $('large').alt=x.label
 $('large').classList.remove('zoom')
 $('zoom').textContent='原寸'
 $('viewer').showModal()
 $('pan').scrollTo(0,0)
}
$('zoom').onclick=$('large').onclick=()=>{
 $('zoom').textContent=$('large').classList.toggle('zoom')?'全体':'原寸'
}
$('back').onclick=()=>{
 $('viewer').close()
 go(picture.g)
 reveal()
}
$('help').onclick=()=>{pause();$('manual').showModal()}
document.querySelectorAll('.close').forEach(b=>b.onclick=()=>b.closest('dialog').close())
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>list(Number(b.dataset.view)))
document.addEventListener('keydown',e=>{
 if(e.metaKey||e.altKey||e.ctrlKey||e.isComposing||document.querySelector('dialog[open]'))return
 const key=e.key.toLowerCase()
 if(key===' '&&e.target.matches('button,summary,a'))return
 const action={
   ' ':toggle,k:toggle,arrowleft:()=>step(-1),arrowright:()=>step(1),
   home:()=>go(pane.start),end:()=>go(pane.end),s:()=>$('speed').click(),
   l:()=>$('repeat').click(),f:()=>$('full').click(),'?':()=>$('help').click(),
   enter:()=>{if(e.target===video)toggle()}
 }[key]
 if(!action||(key==='enter'&&e.target!==video))return
 e.preventDefault()
 if(!e.repeat||key.startsWith('arrow'))action()
})
$('timing').textContent='章別の平均秒数　'+data.timing.map((t,i)=>'S'+pad(i+1)+' '+t.toFixed(3)).join(' ／ ')
$('credits').innerHTML=data.credit.replace(/https:\/\/[^\s]+/g,url=>'<a target="_blank" rel="noopener noreferrer" href="'+url+'">'+url+'</a>')
list(0)
details()
display(1)
$('counter').textContent='表紙　·　再生は G0001 から'
