(() => {
  "use strict"
  const byId = id => document.getElementById(id)
  const data = JSON.parse(byId("data").textContent)
  const $ = {}
  for (const element of document.querySelectorAll("[id]")) $[element.id] = element
  const video = $.movie
  const {match,marks,oldMarks} = data
  const modes = ["sfx","silent","old","pair"]
  const interactive = "input,button,select,textarea,a"
  const hint = {
    scenes:"章を選ぶと先頭で停止します",
    notes:"右端の矢印で修正したコマに移動します",
    edits:"境界の前後を15コマずつ再生します",
    sounds:"右端の矢印で効果音の開始コマに移動します"
  }
  const number = (n,length=2) => String(n).padStart(length,"0")
  const clock = frames => [Math.floor(frames/1800),Math.floor(frames/30)%60,frames%30].map(n=>number(n)).join(":")
  const clamp = (x,a,b) => Math.max(a,Math.min(b,x))
  const old = () => mode==="old"
  const effective = g => old() ? match[g-1] : g
  const length = () => old() ? oldMarks.at(-1) : marks.at(-1)
  const convert = k => {
    let l=0, r=match.length-1
    while(l<r) {
      const m=(l+r)>>1
      if(match[m]<k) l=m+1
      else r=m
    }
    return l>0 && k-match[l-1]<=match[l]-k ? l : l+1
  }
  const activeVersion = () => old() ? convert(frame) : frame
  const bounds = () => selected ? [effective(selected.a),effective(selected.b)] : [1,length()]
  const section = g => data.scenes.findIndex(item=>item.b>=g)
  const phase = n => 100*(n-1)/(length()-1)+"%"
  const icon = (button,name,label) => {
    button.querySelector("use").setAttribute("href","#"+name)
    button.setAttribute("aria-label",label)
  }
  const setOn = (node,value) => node.setAttribute("aria-pressed",String(value))
  const buttons = (parent,attr,key) => {
    for(const b of parent.querySelectorAll("button")) setOn(b,b.dataset[attr]===key)
  }
  const create = (tag,cls,text) => {
    const element=document.createElement(tag)
    if(cls) element.className=cls
    if(text!==undefined) element.textContent=text
    return element
  }
  const viewport = window.matchMedia("(max-width: 920px)")
  let mode="sfx", frame=1, tab="scenes", selected=null, first=true, loop=false, loading=false
  let request=0, idleID, stopAt=false, target=null, lastShot=-1, cards=[]
  const choices = {...data}
  choices.sounds = data.sounds.map((s,i)=>({
    ...s,scene:s.scene,a:Math.max(1,s.g-15),b:Math.min(marks.at(-1),s.end+15),frame:s.g,
    title:s.name,index:i+1,note:"SE "+number(i+1)+"  ·  "+s.volume+" dB"
  }))
  $.cueScene.add(new Option("すべての効果音　"+choices.sounds.length+"件","0"))
  data.scenes.forEach(({title},i)=>{
    const count=choices.sounds.filter(s=>s.scene===i+1).length
    $.cueScene.add(new Option(number(i+1)+"　"+title+"　"+count+"件",String(i+1)))
  })
  function closestCue(){
    if(tab!=="sounds"||!cards.length)return
    const g=activeVersion()
    const [entry]=cards.reduce((best,cur)=>Math.abs(cur[1].g-g)<Math.abs(best[1].g-g)?cur:best)
    const list=$.cards
    list.scrollTop+=entry.getBoundingClientRect().top-list.getBoundingClientRect().top
       -(list.clientHeight-entry.clientHeight)/2
  }
  $.cueScene.onchange=()=>index("sounds")
  $.nearby.onclick=()=>{
    $.cueScene.value="0"
    index("sounds")
    closestCue()
  }
  function audioStatus(){
    const hasSound=mode==="pair"||mode==="sfx"
    $.audio.disabled=$.level.disabled=!hasSound
    const silent=!hasSound||video.muted||video.volume===0
    icon($.audio,silent?"mute":"sound",hasSound?(silent?"消音を解除":"消音"):"音声なし")
    $.level.value=silent?0:Math.round(video.volume*100)
  }
  function toggleAudio(){
    if($.audio.disabled)return
    if(video.volume===0){video.volume=.55;video.muted=false}
    else video.muted=!video.muted
    audioStatus()
  }
  function screen(shown){
    $.cover.hidden=$.begin.hidden=!shown
    first=shown
  }
  function fail(message) {
    screen(false)
    $.error.hidden=false
    $.error.textContent=message
  }
  function updateScene(g){
    const j=section(g)
    if(j===lastShot)return
    lastShot=j
    const scene=data.scenes[j]
    $.sectionTag.textContent=selected && selected.kind==="sounds"
      ? selected.note+"   /   SCENE "+number(j+1)
      : "SCENE "+number(j+1)+"   /   07"
    $.caption.textContent=selected?.title || scene.title
    const extra=[]
    if(mode==="pair")extra.push("左が v4、右が v5。v5 の動作と効果音に合わせて比較します。")
    if(selected){
      if(selected.kind==="sounds"){
        const band=selected.band
        extra.push("開始 "+clock(selected.frame-1)+(band[0]?"　ハイパス "+band[0]+" Hz":"")+
          (band[1]?"　ローパス "+band[1]+" Hz":""))
        if(old()||mode==="silent") extra.push("この版は無音です。")
      }else if(selected.kind!=="scenes")extra.push(selected.note)
      extra.push(clock(effective(selected.a)-1)+" – "+clock(effective(selected.b)-1))
    }else if(mode!=="pair"){
      if(first)extra.push("再生すると、冒頭から全7章が流れます。")
      else extra.push("全編を再生　／　"+(old()?"v4 オリジナル":mode==="sfx"?"v5 効果音版":"v5 無音版"))
    }
    $.explain.textContent=extra.join("　")
    $.reset.hidden=!selected
  }
  function display(value,force=false){
    const next=clamp(value,1,length())
    if(frame===next&&!force)return
    frame=next
    const g=activeVersion()
    const scene=section(g)
    const marksHere=old()?oldMarks:marks
    $.counter.textContent=clock(frame-1)
    $.scrub.value=frame
    $.scrub.setAttribute("aria-valuetext",clock(frame-1)+"　"+frame+"コマ目")
    $.ink.style.width=phase(frame)
    $.readout.textContent=mode==="pair" ?
       "v4  "+clock(match[g-1]-1)+"　/　v5  "+clock(g-1) :
       (old()?"v4   ":"")+"G"+number(frame,4)+"   /   S"+number(scene+1)+"  F"+number(frame-marksHere[scene],3)
    $.back.disabled=frame<=bounds()[0]
    $.step.disabled=frame>=bounds()[1]
    const outside=selected&&selected.kind!==tab
    for(const [node,item]of cards){
      const current=tab==="sounds" ? item.g<=g&&g<=item.end : item.a<=g&&g<=item.b
      node.classList.toggle("current",current)
      if(!selected||outside)node.classList.toggle("active",!outside&&tab==="scenes"&&current)
    }
    updateScene(g)
  }
  function meter(){
    $.duration.textContent=clock(length())
    $.scrub.max=length()
    const [a,b]=bounds()
    $.range.hidden=!selected
    $.range.style.left=phase(a)
    $.range.style.width=phase(b-a+1)
    $.ticks.replaceChildren()
    for(const edge of (old()?oldMarks:marks).slice(1,-1)){
      const tick=create("div","tick")
      tick.style.left=phase(edge+1)
      $.ticks.append(tick)
    }
    lastShot=-1
    for(const [node,item]of cards)node.classList.toggle("active",selected===item)
    display(frame,true)
  }
  function pause(){
    video.pause()
    playingState()
  }
  function showFrame(k){
    target=k
    if(!loading&&video.readyState>=1){
      const seekTime=(k-1+.10)/30
      video.currentTime=seekTime
      if(!video.seeking)target=null
    }
    display(k,true)
  }
  function seek(k,manual=true){
    if(manual)pause()
    stopAt=false
    screen(false)
    lastShot=-1
    showFrame(clamp(k,...bounds()))
  }
  function marker(el,cssClass,text){
    const element=create("span",cssClass,text)
    el.append(element)
    return element
  }
  function choose(item,focus){
    selected=item
    if(tab==="sounds"&&(old()||mode==="silent")) switchMode("sfx",false)
    meter()
    seek(effective(focus?item.frame:item.a))
    if(viewport.matches&&$.monitor.getBoundingClientRect().top<0){
      $.monitor.scrollIntoView({block:"start",behavior:"instant"})
    }
  }
  function index(name){
    const opening=name==="sounds"&&tab!==name
    tab=name
    if(opening)$.cueScene.value="0"
    $.cueTools.hidden=tab!=="sounds"
    const chapter=Number($.cueScene.value)
    buttons($.tabs,"tab",tab)
    $.hint.textContent=hint[tab]
    $.sheets.hidden=tab!=="notes"
    cards=[]
    $.cards.replaceChildren()
    for(const item of choices[tab]){
      if(tab==="sounds"&&chapter&&item.scene!==chapter)continue
      item.kind=tab
      const focus=tab==="notes"||tab==="sounds"
      const entry=create("div","card"+(focus?" hasframe":"")+(tab==="sounds"?" cue":""))
      const button=create("button","chip")
      button.type="button"
      if(item.thumb){
        const img=create("img")
        img.alt=""
        img.src=item.thumb
        button.append(img)
      }else marker(button,"symbol",number(item.index))
      const info=marker(button)
      info.append(create("small","",tab==="edits"?"0"+item.scene+" → 0"+(item.scene+1):"SCENE "+number(item.scene)))
      info.append(create("strong","",item.title))
      marker(info,"stamp",clock((item.g??effective(item.a))-1)+(tab==="sounds"?"   "+item.volume+" dB":""))
      button.onclick=()=>choose(item,false)
      entry.append(button)
      if(focus){
        const arrow=create("button","frame")
        arrow.innerHTML='<svg aria-hidden="true"><use href="#go"/></svg>'
        arrow.title=item.title+"　"+clock((item.g??effective(item.frame))-1)+" へ"
        arrow.setAttribute("aria-label",arrow.title)
        arrow.onclick=()=>choose(item,true)
        entry.append(arrow)
      }
      $.cards.append(entry)
      cards.push([entry,item])
    }
    $.cards.scrollTop=0
    meter()
    if(opening)closestCue()
  }
  function playingState(){
    const going=!video.paused&&!video.ended
    icon($.toggle,going?"pause":"play",going?"停止":"再生")
    $.monitor.classList.toggle("playing",going)
  }
  function run(){
    screen(false)
    lastShot=-1
    display(frame,true)
    const token=request
    video.play().catch(e=>{
      if(token===request&&e.name!=="AbortError"){
        if(e.name==="NotAllowedError")pause()
        else fail("再生できませんでした。動画ファイルとブラウザの対応形式をご確認ください。")
      }
    })
  }
  function toggle(){
    if(!video.paused&&!video.ended){pause();return}
    const [a,b]=bounds()
    if(stopAt||frame>=b||video.ended)seek(a,false)
    run()
  }
  function finish(shown){
    const [a,b]=bounds()
    if(loop){
      seek(a,false)
      if(video.paused||video.ended)run()
    }else{
      stopAt=true
      pause()
      if(selected&&shown!==b)showFrame(b)
      else display(b,true)
    }
  }
  function progress(k){
    if(loading||target!==null||video.seeking||video.paused||stopAt||first)return
    const [a,b]=bounds()
    if(k<a-1)return
    // 次のコマの通知まで待つと、指定した区間の外を一瞬表示してしまう。
    if(selected&&k>=b){finish(k);return}
    display(clamp(k,a,b))
  }
  function watch(){
    const token=request
    if(video.requestVideoFrameCallback){
      video.requestVideoFrameCallback(function sample(_,detail){
        if(token!==request)return
        progress(Math.round(detail.mediaTime*30)+1)
        video.requestVideoFrameCallback(sample)
      })
    }else{
      requestAnimationFrame(function sample(){
        if(token!==request)return
        progress(Math.floor(video.currentTime*30)+1)
        requestAnimationFrame(sample)
      })
    }
  }
  function switchMode(next,resume=true){
    const wasRunning=resume&&!video.paused&&!video.ended
    const g=activeVersion()
    const firstLoad=!request
    request++
    pause()
    mode=next
    frame=effective(g)
    stopAt=false
    loading=true
    target=frame
    if(!firstLoad)screen(false)
    $.monitor.classList.toggle("pair",mode==="pair")
    $.error.hidden=true
    buttons($.versions,"mode",mode)
    const previousScroll=$.cards.scrollTop
    index(tab)
    $.cards.scrollTop=previousScroll
    video.src=data.urls[mode]
    video.load()
    video.playbackRate=Number($.speed.value)
    audioStatus()
    watch()
    if(wasRunning)run()
  }
  function fullscreen(){
    if(document.fullscreenElement)document.exitFullscreen()
    else if($.monitor.requestFullscreen)$.monitor.requestFullscreen()
    else if(video.webkitEnterFullscreen)video.webkitEnterFullscreen()
  }
  function repeat(){
    loop=!loop
    setOn($.loop,loop)
  }
  function returnToFilm(){
    selected=null
    stopAt=false
    meter()
  }
  video.addEventListener("loadedmetadata",()=>{
    loading=false
    video.playbackRate=Number($.speed.value)
    if(target!==null)showFrame(target)
  })
  video.addEventListener("seeked",()=>{
    if(!loading&&!video.seeking&&target!==null&&Math.abs(30*video.currentTime-(target-1))<1) target=null
  })
  video.addEventListener("play",playingState)
  video.addEventListener("pause",playingState)
  video.addEventListener("ended",finish)
  video.addEventListener("volumechange",audioStatus)
  video.addEventListener("error",()=>fail("動画を開けません。HTMLと動画、media フォルダを同じ場所に置いてください。"))
  $.speed.onchange=()=>{video.playbackRate=Number($.speed.value)}
  $.level.oninput=()=>{video.volume=Number($.level.value)/100; video.muted=video.volume===0}
  $.audio.onclick=toggleAudio
  $.scrub.oninput=()=>{
    const desired=Number($.scrub.value)
    if(desired<bounds()[0]||desired>bounds()[1])returnToFilm()
    seek(desired)
  }
  $.back.onclick=()=>seek(frame-1)
  $.step.onclick=()=>seek(frame+1)
  $.loop.onclick=repeat
  $.reset.onclick=returnToFilm
  $.toggle.onclick=$.projection.onclick=toggle
  $.full.onclick=fullscreen
  $.help.onclick=()=>$.instructions.showModal()
  $.instructions.addEventListener("click",event=>{if(event.target===$.instructions)$.instructions.close()})
  for(const b of $.versions.children)b.onclick=()=>{if(mode!==b.dataset.mode)switchMode(b.dataset.mode)}
  for(const b of $.tabs.children)b.onclick=()=>index(b.dataset.tab)
  document.addEventListener("click",e=>{
    // マウスで目次へ移動した直後も Space で選んだ場面を再生する。
    // Tab から来た場合はボタンのキーボード操作とフォーカスを残す。
    if(e.detail>0&&document.activeElement===e.target.closest("button")&&!$.instructions.open)document.activeElement.blur()
  })
  document.addEventListener("keydown",e=>{
    if(e.isComposing||$.instructions.open||e.altKey||e.metaKey||e.ctrlKey||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return
    const key=e.key.toLowerCase()
    if(e.key===" "&&e.target.matches(interactive)&&e.target.matches(":focus-visible"))return
    if(key===" "||key==="k"){if(!e.repeat)toggle()}
    else if(key==="s"){
      if(!e.repeat){
        const rate=Number($.speed.value)
        $.speed.value=String(rate===1 ? .5 : rate===.5 ? .25 : 1)
        video.playbackRate=Number($.speed.value)
      }
    }
    else if(key==="arrowleft"||key==="arrowright")seek(frame+(key==="arrowleft"?-1:1)*(e.shiftKey?30:1))
    else if(key==="home"||key==="end")seek(bounds()[key==="home"?0:1])
    else if(key==="l")repeat()
    else if(key==="m")toggleAudio()
    else if(key==="f")fullscreen()
    else if(key==="?")$.instructions.showModal()
    else if(/^[1234]$/.test(key)){const next=modes[Number(key)-1];if(next!==mode)switchMode(next)}
    else return
    e.preventDefault()
  })
  $.monitor.addEventListener("pointermove",()=>{
    $.monitor.classList.remove("still")
    clearTimeout(idleID)
    idleID=setTimeout(()=>$.monitor.classList.add("still"),2600)
  })
  $.cover.src=data.cover
  video.volume=.55
  switchMode("sfx")
})()
