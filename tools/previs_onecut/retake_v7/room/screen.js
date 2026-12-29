'use strict';
(() => {
  const $ = q => document.querySelector(q);
  const all = q => Array.from(document.querySelectorAll(q));
  const cfg = JSON.parse($('#data').textContent);
  const v = $('#reel'), seek = $('#seek'), booth = $('#booth'), sound = $('audio');
  const pad = (n, count=2) => String(n).padStart(count, '0');
  const tc = frames => [Math.floor(frames/1800), Math.floor(frames/30)%60, frames%30].map(x=>pad(x)).join(':');
  const fmt = g => tc(g-1);
  const clamp = (x,a,b) => Math.min(b,Math.max(a,x));
  const fps = 30;
  const svg = name => '<svg aria-hidden="true"><use href="#'+name+'"/></svg>';
  let mode = 'new', g = 1, chapter = -1, spot = 0, speed = 1;
  let segment = null, repeating = false, pending = null, token = 0, running = false;
  let drag = false, resume = false, lastUpdate = 0;
  const sizes = {new:3200, pair:3200, old:3456};
  const limits = () => mode==='old' ? cfg.legacy : cfg.head;
  const visible = () => !$('#poster').hidden;
  const mediaFrame = time => clamp(Math.floor(time*fps+.0005)+1,1,sizes[mode]);
  const reference = frame => cfg.before[frame-1];
  const clocks = all('#labels span');
  const tag = frame => fmt(frame)+'  G'+pad(frame,4);
  const project = old => {
    if (old<=1933) return old;
    if (old<2008) return clamp(1933+Math.round((old-1933)*120/75),1934,2052);
    if (old<=2235) return old+45;
    if (old<=2536) return 2280;
    return old-256;
  };
  const resetClip = () => {
    segment=null;
    all('#joints button').forEach(b=>b.setAttribute('aria-pressed','false'));
  };
  function press(id, active) {
    $(id).setAttribute('aria-pressed',String(active));
  }
  function showError(message) {
    $('#notice').hidden=!message;
    $('#notice').textContent=message;
  }
  function paint(value) {
    g=clamp(value,1,sizes[mode]);
    seek.value=g;
    seek.setAttribute('aria-valuetext',fmt(g)+'、G'+g);
    $('.track').style.setProperty('--played',100*(g-1)/(sizes[mode]-1)+'%');
    $('#stamp b').textContent=fmt(g);
    $('#frame').textContent='G'+pad(g,4);
    if (mode==='pair') {
      clocks[0].textContent='V6  '+tag(reference(g));
      clocks[1].textContent='V7  '+tag(g);
    }
    const at=limits().slice(1).findIndex(x=>g<=x);
    if (at===chapter) return;
    chapter=at;
    const buttons=all('#chapters button');
    buttons.forEach((b,i)=>b.setAttribute('aria-current',String(i===at)));
    const el=buttons[at], rail=$('#chapters');
    if(el && rail.scrollWidth>rail.clientWidth+2) {
      const off=el.getBoundingClientRect().left-rail.getBoundingClientRect().left;
      if(off<0 || off+el.clientWidth>rail.clientWidth) rail.scrollLeft+=off-3;
    }
    const text=mode==='pair'? (at===4 || at===5 ?
               '点火と離床を合わせ、左の V6 は発射後半の301コマを省いて月面に移ります。音声は V7。':
               '左が V6、右と音声が V7。上に各版の時刻を表示します。下の操作は V7 基準です。'):
               mode==='old'? 'V6 のオリジナル尺。画面は試写用の縮小版です。':
               cfg.chapters[at].note;
    $('#caption').textContent=text;
  }
  function controls() {
    const paused=v.paused&&!running;
    $('#toggle').innerHTML=svg(paused?'play':'pause');
    $('#toggle').setAttribute('aria-label',paused?'再生':'停止');
    $('#speaker').innerHTML=svg(v.muted?'mute':'sound');
    $('#speaker').setAttribute('aria-label',v.muted?'消音解除':'消音');
    $('#speed').textContent=speed+'×';
    press('#loop',repeating);
  }
  function pause() {
    running=false;
    if (pending) pending.resume=false;
    v.pause();
    controls();
  }
  async function play() {
    sound.pause();
    $('#poster').hidden=true;
    if (pending) {
      pending.resume=true;
      return;
    }
    if (v.ended || (g===sizes[mode] && v.paused)) {
      jump(1,true);
      return;
    }
    const check=token;
    running=true;
    controls();
    try { await v.play(); }
    catch(e) {
      if (check===token && e.name!=='AbortError') {
        pause();
        showError(e.name==='NotAllowedError'?'再生ボタンを押してください。':'再生できません。ZIP を展開し、動画を同じフォルダに置いてください。');
      }
    }
  }
  function toggle() {
    if (!v.paused || running || pending?.resume) pause();
    else play();
  }
  function settled() {
    if (!pending || v.seeking || v.readyState<1) return;
    if (mediaFrame(v.currentTime)!==pending.g) return;
    const dest=pending;
    pending=null;
    paint(dest.g);
    if (dest.resume) play();
    else controls();
  }
  function seekReady() {
    if (!pending || v.readyState<1) return;
    const at=pending.g;
    // コマ中央の標本を選び、丸めで直前の画像へ戻ることを防ぐ。
    const time=at===1?0:(at-.5)/fps;
    if (Math.abs(v.currentTime-time)<.0001 && !v.seeking) settled();
    else v.currentTime=time;
  }
  function jump(target,auto=false) {
    pause();
    $('#poster').hidden=true;
    const frame=clamp(Math.round(target),1,sizes[mode]);
    pending={g:frame,resume:auto};
    paint(frame);
    seekReady();
  }
  function scrub(target,auto=false) {
    resetClip();
    jump(target,auto);
  }
  function modeSet(next,target,auto=false) {
    const keepPoster=visible() && target===undefined && !auto;
    const position=target ?? (next==='old' ? reference(g) : mode==='old' ? project(g) : g);
    if (mode===next && v.hasAttribute('src')) {
      if(target!==undefined) scrub(target,auto);
      return;
    }
    pause(); resetClip(); pending=null; ++token;
    mode=next; chapter=-1; showError('');
    v.src=cfg.files[mode]; v.playbackRate=speed; v.defaultPlaybackRate=speed;
    $('#labels').hidden=mode!=='pair';
    $('#format').textContent=({new:'1280 × 720',old:'960 × 540',pair:'1920 × 540'})[mode]+'  /  30 fps';
    all('[data-mode]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.mode===mode)));
    $('#stamp span').textContent='/ '+tc(sizes[mode]);
    seek.max=sizes[mode];
    $('#markers').innerHTML=limits().slice(1,-1).map(n=>'<i style="left:'+100*n/sizes[mode]+'%"></i>').join('');
    all('#chapters .mono').forEach((span,i)=>span.textContent=tc(limits()[i]).slice(0,5));
    if (keepPoster && mode==='new') {
      paint(1);
      $('#poster').hidden=false;
    } else jump(position,auto);
    controls();
  }
  function tick(time) {
    if (pending || drag || v.paused || visible()) return;
    const frame=mediaFrame(time);
    const out=segment?.end ?? (repeating ? limits()[chapter+1] : null);
    if (out!==null && frame>out) {
      if(repeating) jump(segment?.start ?? limits()[chapter]+1,true);
      else { resetClip(); jump(out); }
      return;
    }
    if(g!==frame) paint(frame);
  }
  function videoFrame(now,meta) {
    lastUpdate=performance.now();
    tick(meta.mediaTime);
    v.requestVideoFrameCallback(videoFrame);
  }
  if(v.requestVideoFrameCallback) v.requestVideoFrameCallback(videoFrame);
  v.addEventListener('timeupdate',()=>{
    if(performance.now()-lastUpdate>180) tick(v.currentTime);
  });
  v.addEventListener('ended',()=>{
    if(repeating) return jump(segment?.start ?? limits()[chapter]+1,true);
    pause(); resetClip(); paint(sizes[mode]);
  });
  v.addEventListener('loadedmetadata',seekReady);
  v.addEventListener('seeked',settled);
  v.addEventListener('canplay',settled);
  v.addEventListener('playing',()=>{running=true;showError('');controls();});
  v.addEventListener('pause',()=>{if(v.paused){running=false; controls();}});
  v.addEventListener('volumechange',controls);
  v.addEventListener('error',()=>showError('動画を開けません。ZIP を展開し、index.html と同じ場所に MP4 を置いてください。'));
  sound.addEventListener('play',pause);
  const step=add=>scrub(g+add);
  function cycleRate() {
    const speeds=[1,.5,.25,1.25,1.5,2];
    speed=speeds[(speeds.indexOf(speed)+1)%speeds.length];
    v.defaultPlaybackRate=v.playbackRate=speed;
    controls();
  }
  function cycle() { repeating=!repeating; controls(); }
  function toggleAudio() { v.muted=!v.muted; controls(); }
  async function full() {
    if (document.fullscreenElement) await document.exitFullscreen();
    else if (booth.classList.contains('fullscreen')) booth.classList.remove('fullscreen');
    else if (booth.requestFullscreen) {
      try { await booth.requestFullscreen(); }
      catch { booth.classList.add('fullscreen'); }
    } else booth.classList.add('fullscreen');
  }
  function segmentStart(start,end) {
    repeating=false; resetClip();
    segment={start,end};
    jump(start,true);
  }
  function spotStart(i,which) {
    const c=cfg.notes[i];
    modeSet(which,c.start,false);
    repeating=false;
    segment={start:c.start,end:c.stop};
    $('#film').scrollIntoView({block:'start'});
    play();
  }
  function guide(index) {
    spot=index;
    const row=cfg.notes[index];
    all('#spots button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
    $('#look').textContent=row.heading;
    const controls=$('#moments');
    controls.replaceChildren();
    const choices=cfg.moments[row.key] || [];
    choices.forEach((frame,n)=>{
      const option=document.createElement('button');
      option.textContent=frame.label;
      option.onclick=()=>showStill(frame,n);
      controls.append(option);
    });
    showStill(row,0);
  }
  function showStill(row,n) {
    const hand=cfg.notes[spot].key==='hand';
    all('#moments button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===n)));
    $('#point').textContent=pad(spot+1)+'   /   G'+pad(row.new,4);
    $('#locate').onclick=()=>{
      modeSet('new',row.new,false);
      $('#film').scrollIntoView({block:'start'});
      $('#next').focus({preventScroll:true});
    };
    $('#detail').textContent=row.detail;
    for (const [id,key,image] of [['left','old','stillOld'],['right','new','stillNew']]) {
      const src='stills/'+row.key+'-'+key+'.jpg';
      $('#'+id).href=src;
      $('#'+image).src=src;
      $('#'+image).alt=(key==='old'?'V6 ':'V7 ')+cfg.notes[spot].name+' '+(row.label||'')+' '+fmt(row[key]);
      $('#'+id).textContent=(key==='old'?'V6 ':'V7 ')+fmt(row[key]);
    }
    const divider=hand?25:50;
    $('#wipe input').value=divider;
    $('#wipe').style.setProperty('--cut',divider+'%');
  }
  function go() {
    const dialog=$('#go');
    if(document.fullscreenElement || booth.classList.contains('fullscreen')) booth.append(dialog);
    else document.body.append(dialog);
    pause();
    $('#cueError').textContent='';
    $('#cue').value=fmt(g);
    dialog.showModal();
    $('#cue').select();
  }
  $('#goForm').onsubmit=e=>{
    e.preventDefault();
    const value=$('#cue').value.trim();
    const explicit=/^g?(\d{1,4})$/i.exec(value);
    const t=/^(\d{1,2}):([0-5]\d)(?::([0-2]\d))?$/.exec(value);
    let at=explicit ? +explicit[1] : (t ? (+t[1]*60+ +t[2])*fps+Number(t[3]||0)+1 : 0);
    if(at<1 || at>sizes[mode]) {
      $('#cueError').textContent='00:00:00 〜 '+fmt(sizes[mode])+' または G1 〜 G'+sizes[mode];
      return;
    }
    $('#go').close(); scrub(at);
  };
  $('#poster').onclick=()=>scrub(1,true);
  $('#picture video').onclick=toggle;
  $('#toggle').onclick=toggle;
  $('#prev').onclick=()=>step(-1);
  $('#next').onclick=()=>step(1);
  $('#speaker').onclick=toggleAudio;
  $('#speed').onclick=cycleRate;
  $('#loop').onclick=cycle;
  $('#full').onclick=full;
  $('#stamp').onclick=go;
  $('#jump').onclick=()=>spotStart(spot,'new');
  $('#showPair').onclick=()=>spotStart(spot,'pair');
  $('#count').onclick=()=>spotStart(1,'new');
  $('#wipe input').oninput=e=>$('#wipe').style.setProperty('--cut',e.target.value+'%');
  $('#help').onclick=()=>$('#shortcuts').showModal();
  all('dialog .close').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  all('[data-mode]').forEach(b=>b.onclick=()=>modeSet(b.dataset.mode,undefined,!v.paused || pending?.resume));
  seek.addEventListener('pointerdown',()=>{
    resume=!v.paused; drag=true; pause();
  });
  seek.addEventListener('input',e=>scrub(Number(e.target.value)));
  function finishDrag() {
    if (!drag) return;
    drag=false;
    if (resume) play();
  }
  window.addEventListener('pointerup',finishDrag);
  window.addEventListener('pointercancel',finishDrag);
  window.addEventListener('blur',finishDrag);
  window.addEventListener('keydown',e=>{
    if (e.altKey || e.ctrlKey || e.metaKey || $('dialog[open]') || e.target.matches('input,audio')) return;
    if(e.key===' ' && e.target.matches('button,a')) return;
    const key=e.key.toLowerCase();
    const action=({k:toggle,' ':toggle,arrowleft:()=>step(-1),arrowright:()=>step(1),
       m:toggleAudio,s:cycleRate,f:full,l:cycle,j:go,escape:()=>booth.classList.remove('fullscreen')})[key];
    if (typeof action==='function') { e.preventDefault(); if (!e.repeat || key.startsWith('arrow')) action(); }
  });
  cfg.chapters.forEach((r,i)=>{
    const button=document.createElement('button');
    button.innerHTML='<img alt="" src="stills/ch'+(i+1)+'.jpg"><span><b></b><span class="mono" data-index="'+pad(i+1)+'"></span></span>';
    button.querySelector('b').textContent=r.name;
    button.onclick=()=>scrub(limits()[i]+1,true);
    $('#chapters').append(button);
    if(i===6) return;
    const cut=document.createElement('button');
    cut.textContent=(i+1)+'→'+(i+2);
    cut.setAttribute('aria-label','第'+(i+1)+'章から第'+(i+2)+'章を再生');
    cut.onclick=()=>{
      const n=limits()[i+1];
      segmentStart(n-14,n+15);
      cut.setAttribute('aria-pressed','true');
    };
    $('#joints div').append(cut);
  });
  cfg.notes.forEach((r,i)=>{
    const button=document.createElement('button');
    button.innerHTML='<span>'+fmt(r.new).slice(0,5)+'</span>';
    button.append(r.name);
    button.onclick=()=>guide(i);
    $('#spots').append(button);
  });
  cfg.downloads.forEach(row=>{
    const a=document.createElement('a');
    a.download=''; a.href=row.file;
    a.append(row.name);
    const label=document.createElement('small');
    label.textContent=row.size;
    a.append(label);
    a.insertAdjacentHTML('beforeend',svg('down'));
    $('#links').append(a);
  });
  cfg.proof.forEach(item=>{
    const span=document.createElement('span');
    span.textContent=item;
    $('#summary').append(span);
  });
  modeSet('new');
  guide(0);
})();
