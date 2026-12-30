'use strict';
(() => {
  const el = id => document.getElementById(id);
  const v = el('movie'), seek = el('seek'), show = window.screeningData;
  const records = show.versions;
  const pad = (n,d=2) => String(n).padStart(d,'0');
  const tc = f => [Math.floor(f / 1800),Math.floor(f / 30) % 60,f % 30].map(x=>pad(x)).join(':');
  const icon = (button,name) => button.querySelector('use').setAttribute('href','#' + name);
  function node(tag,parent,text,cl){
    const n = document.createElement(tag);
    if (text) n.textContent = text;
    if (cl) n.className = cl;
    parent.appendChild(n);
    return n;
  }
  function button(parent,label,action,cl){
    const b = node('button',parent,label,cl);
    b.type = 'button';
    b.addEventListener('click',action);
    return b;
  }
  const error = message => {
    el('error').hidden = !message;
    el('error').textContent = message;
  };
  let mode = 'main', g = 1, chapter = -1, untouched = true, pending = null;
  const isOld = key => key === 'prior';
  const total = () => isOld(mode) ? show.priorLength : show.length;
  const heads = () => isOld(mode) ? show.priorHeads : show.heads;
  const clamp = q => Math.min(total(),Math.max(1,Math.round(q)));
  const paired = f => show.peer[f-1] || show.cover7;
  function toNew(f){
    let a = 1, b = show.length;
    while (a < b) {
      const m = (a+b) >> 1;
      if (paired(m) < f) a = m+1;
      else b = m;
    }
    if (f === show.cover7) return show.cover8;
    if (a > 1 && paired(a)-f > f-paired(a-1)) a--;
    return a;
  }
  const choice = key => isOld(key) ? paired : x => x;
  const position = t => clamp(Math.floor(t*30+0.00001)+1);
  function progress(n){
    n.style.setProperty('--pos',((n.valueAsNumber-Number(n.min))/(n.max-n.min)*100) + '%');
  }
  const versions = Object.entries(records).map(([key,rec]) => {
    const b = button(el('modes'),rec.title,()=>switchTo(key));
    b.dataset.version = key;
    return b;
  });
  const chapters = show.chapters.map((row,i)=>{
    const n = button(el('chapters'),'',()=>playFrom(heads()[i]+1),'shot');
    const img = node('img',n);
    img.src = row.thumb;
    img.alt = '';
    const text = node('div',n);
    node('b',text,row.name);
    node('span',text,'','digits');
    return n;
  });
  function display(next,force=false){
    next = clamp(next);
    if (!force && g === next) return;
    g = next;
    seek.value = g;
    progress(seek);
    el('code').textContent = tc(g-1);
    el('frame').textContent = 'G' + pad(g,4);
    seek.setAttribute('aria-valuetext',tc(g-1) + '  G' + g);
    const i = heads().reduce((a,h,j)=>h<g ? j : a,0);
    if (i !== chapter || force) {
      chapter = i;
      chapters.forEach((c,j)=>c.setAttribute('aria-current',String(j===i)));
      const list = el('chapters');
      if (list.scrollWidth>list.clientWidth) list.scrollLeft = chapters[i].offsetLeft-list.offsetLeft-8;
    }
    let msg = pad(i+1) + '　' + show.chapters[i].name;
    if (mode === 'pair') {
      msg += show.peer[g-1] ? '　左 V7  G' + pad(paired(g),4) + '　右 V8  G' + pad(g,4) :
        '　V8 追加撮影　' + pad(31 + g-show.cover8) + ' / 30';
    }
    el('caption').textContent = msg;
  }
  function controls(){
    versions.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.version === mode)));
    chapters.forEach((c,j)=>c.querySelector('span').textContent = pad(j+1) + '  /  ' + tc(heads()[j]));
    el('format').textContent = records[mode].details;
    el('notice').textContent = records[mode].note;
    seek.max = total();
    el('duration').textContent = '/ ' + tc(total());
    el('ticks').replaceChildren();
    heads().slice(1).forEach(h=>node('i',el('ticks')).style.left = (100*h/(total()-1))+'%');
    el('cues').replaceChildren();
    const cues = isOld(mode) ? show.priorCues : show.cues;
    cues.forEach(([label,f])=>{
      const b = button(el('cues'),'',()=>playFrom(f));
      b.dataset.g = f;
      node('span',b,tc(f-1),'digits');
      b.append(label);
    });
  }
  async function play(){
    error('');
    if (pending) { pending.start = true; return; }
    try { await v.play(); }
    catch (e) {
      if (e.name !== 'AbortError') error('再生を開始できません。下の保存用ファイルから動画を開いてください。');
    }
  }
  function showImage(){
    if (!untouched) return;
    untouched = false;
    v.removeAttribute('poster');
    el('start').hidden = true;
  }
  function jump(f,start=false){
    showImage();
    const target = clamp(f);
    if (v.readyState === 0 || pending) {
      pending = { target,start };
      display(target,true);
      return;
    }
    if (!start) v.pause();
    v.currentTime = target===1 ? 0 : (target-1+.18)/30;
    display(target,true);
    if (start) play();
  }
  function switchTo(key,target,start){
    const v8 = isOld(mode) ? toNew(g) : g;
    if (target === undefined) target = choice(key)(v8);
    if (start === undefined) start = pending ? pending.start : !v.paused;
    if (mode !== key) {
      error('');
      showImage();
      v.pause();
      mode = key;
      pending = {target,start};
      v.src = records[key].file;
      controls();
      display(target,true);
      v.load();
    } else jump(target,start);
  }
  function focusPlayer(){
    el('screening').scrollIntoView({block:'start'});
    el('toggle').focus({preventScroll:true});
  }
  function playFrom(f){
    jump(f,true);
    // 小さい画面で下までスクロールして頭出しした場合は、再生中の画を見せる。
    const box = v.getBoundingClientRect();
    if (box.top<0 || box.bottom>innerHeight) v.scrollIntoView({block:'start'});
  }
  function toggle(){
    if (pending) pending.start = !pending.start;
    else if (v.paused || v.ended) play();
    else v.pause();
  }
  function sound(){
    const quiet = v.muted || !v.volume;
    icon(el('mute'),quiet ? 'quiet' : 'speaker');
    el('mute').setAttribute('aria-label',quiet ? '消音を解除' : '消音');
    el('volume').value = quiet ? 0 : v.volume;
    progress(el('volume'));
  }
  function voice(){
    if (v.volume === 0) { v.volume = .6; v.muted = false; }
    else v.muted = !v.muted;
    sound();
  }
  function refresh(){
    icon(el('toggle'),v.paused ? 'play' : 'pause');
    el('toggle').setAttribute('aria-label',v.paused ? '再生' : '一時停止');
  }
  function speed(){ v.defaultPlaybackRate = v.playbackRate = Number(el('speed').value); }
  async function full(){
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (v.requestFullscreen) await v.requestFullscreen();
      else if (v.webkitEnterFullscreen) v.webkitEnterFullscreen();
      else if (v.webkitRequestFullscreen) v.webkitRequestFullscreen();
    } catch { el('notice').textContent = '全画面表示は保存用ファイルからも利用できます。'; }
  }
  el('start').onclick = play;
  v.onclick = () => { if (!document.fullscreenElement) toggle(); };
  el('toggle').onclick = toggle;
  el('prev').onclick = ()=>jump(g-1);
  el('next').onclick = ()=>jump(g+1);
  el('speed').onchange = speed;
  el('full').onclick = full;
  // 全画面では下の操作列が隠れるため、動画自体に再生・シーク・終了操作を出す。
  document.addEventListener('fullscreenchange',()=>{v.controls = document.fullscreenElement===v;});
  el('mute').onclick = voice;
  el('volume').oninput = e => {v.volume = e.target.valueAsNumber;v.muted = false;sound();};
  seek.oninput = ()=>jump(seek.valueAsNumber);
  v.onloadedmetadata = () => {
    speed();
    if (pending) {
      const {target,start} = pending;
      pending = null;
      jump(target,start);
    }
  };
  v.onvolumechange = sound;
  v.onplay = () => {showImage();refresh();};
  v.onpause = refresh;
  v.onended = () => {display(total(),true);refresh();};
  v.ontimeupdate = () => {
    if (!pending && !v.seeking && !v.ended && (v.paused || !v.requestVideoFrameCallback))
      display(position(v.currentTime));
  };
  if (v.requestVideoFrameCallback) {
    const step = (_,frame) => {
      if (!v.seeking && !pending && !v.paused && !v.ended) display(position(frame.mediaTime));
      v.requestVideoFrameCallback(step);
    };
    v.requestVideoFrameCallback(step);
  }
  v.onerror = () => error('動画を読み込めませんでした。ZIPをフォルダごと展開してから index.html を開いてください。');
  document.addEventListener('keydown',e=>{
    if (e.metaKey || e.ctrlKey || e.altKey || e.target.matches('input,select,textarea') || document.fullscreenElement) return;
    if (e.code==='Space' && e.target.closest('button,a')) return;
    const act = {Space:toggle,KeyK:toggle,KeyM:voice,KeyF:full,ArrowLeft:()=>jump(g-1),ArrowRight:()=>jump(g+1)}[e.code];
    if (act) {e.preventDefault();act();}
  });
  show.sound.forEach(([label,key,f])=>{
    const b = button(el('soundCues'),'',()=>{switchTo(key,f,true);focusPlayer();});
    node('b',b,key==='main' ? 'V8' : 'V7');
    b.append(label);
    node('span',b,'▶ ' + tc(f-1));
  });
  show.files.forEach(([label,path,text])=>{
    const a = node('a',el('downloads'),'','link');
    a.download = path.split('/').pop();
    a.href = path;
    const content = node('span',a,label);
    node('small',content,text);
    const arrow = el('full').firstElementChild.cloneNode(true);
    arrow.firstElementChild.setAttribute('href','#download');
    a.append(arrow);
  });
  function still(i,j){
    const item = show.pictures[i], pair = item.takes[j];
    el('stillText').textContent = item.note;
    el('angles').replaceChildren();
    item.takes.forEach((angle,k)=>{
      const b = button(el('angles'),angle.label,()=>still(i,k));
      b.setAttribute('aria-pressed',String(k===j));
    });
    el('angles').hidden = item.takes.length<2;
    for (const [side,id,key,frame] of [['old','before','V7',pair.prior],['new','after','V8',pair.now]]) {
      const img = el(side), a = el(id);
      a.href = img.src = 'stills/'+key+'_'+frame+'.png';
      a.textContent = key + '  G' + pad(frame,4) + '　原寸 ↗';
    }
    el('locate').onclick = ()=>{switchTo('main',pair.now,false);focusPlayer();};
    el('split').value = 50;
    split();
  }
  function split(){
    el('wipe').style.setProperty('--at',el('split').value+'%');
    el('split').setAttribute('aria-valuetext','V7  ' + el('split').value + '％');
  }
  show.pictures.forEach((item,i)=>node('option',el('still'),pad(i+1)+'　'+item.name).value = i);
  el('still').onchange = () => still(+el('still').value,0);
  el('split').oninput = split;
  still(0,0);
  v.controls = false;
  controls();
  refresh();
  sound();
  display(1,true);
})();
