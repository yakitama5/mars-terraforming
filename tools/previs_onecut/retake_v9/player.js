'use strict';
const $ = id => document.getElementById(id);
const movie = $('movie');
const seek = $('seek');
const num = $('frame');
const pad = n => String(n).padStart(2,'0');
const time = g => [Math.floor((g-1)/1800),Math.floor((g-1)/30)%60,(g-1)%30].map(pad).join(':');
let mode=0, current=1, first=1, end=4504;
movie.controls=false;

function button(parent, name, action, css=''){
  const b=document.createElement('button');
  b.className=css;
  b.innerHTML=name;
  b.addEventListener('click',action);
  $(parent).append(b);
  return b;
}
function mark(parent,g,name,css){
  const b=button(parent,name,()=>{
    seekTo(g);
    if ($('movie').getBoundingClientRect().top<0) $('show').scrollIntoView({block:'start'});
  },css);
  b.dataset.g=g;
  b.title='G'+g+'　'+time(g);
  return b;
}
for (const [i,row] of film.modes.entries()) {
  const b=button('modes',row[1],()=>{if(i!==mode) select(i);});
  b.setAttribute('aria-pressed',i===0);
}
for (const [i,[g,name]] of film.chapters.entries()) mark('chapters',g,pad(i+1)+'　'+name);
for (const [g,id,title,img] of film.shots){
  mark('rail',g,'<img src="'+img+'" alt=""><span><time><span class="num">'+id+'</span>'+time(g)+'</time><strong>'+title+'</strong></span>','shot');
}
for (const [g,title] of film.events){
  mark('events',g,'<time>'+time(g)+' <small>G'+g+'</small></time>'+title);
}

const range = n => Math.min(end,Math.max(first,n));
const indexAt = (g,arr) => arr.filter(row=>row[0]<=g).length-1;
const restrict = g => g>film.cut && g<=film.last;
function display(g){
  current=range(g);
  const ch=indexAt(current,film.chapters);
  const it=restrict(current)?indexAt(current,film.shots):-1;
  $('clock').textContent=time(current);
  if(document.activeElement!==num) num.value=current;
  seek.value=current;
  seek.setAttribute('aria-valuetext',time(current)+'　G'+current);
  $('prev').disabled=current===first;
  $('next').disabled=current===end;
  $('where').textContent=it<0 ? '第'+(ch+1)+'章　'+film.chapters[ch][1] :
        'A'+pad(it+1)+'　'+film.shots[it][2]+'　F'+(current-film.shots[it][0]+1);
  $('context').textContent=it<0 ? 'V8　G'+(current>film.last?current-(film.last-film.cut):current) :
        '追加分　'+time(current-film.cut)+' / 00:44:00';
  for (const [id,idx] of [['chapters',ch],['rail',it]]){
    Array.from($(id).children).forEach((b,k)=>{
      if(b.getAttribute('aria-current')!==String(k===idx)) b.setAttribute('aria-current',k===idx);
    });
  }
}
function track(){
  const c=document.querySelector('canvas');
  const w=c.width=c.clientWidth*2,h=c.height=c.clientHeight*2;
  const ctx=c.getContext('2d');
  const ratio=(end-first+1)/w;
  for(let i=0;i<w;i+=4){
    const g=first+Math.floor(i*ratio);
    const slice=film.level.slice(g-1,Math.min(end,g+Math.floor(4*ratio)));
    const height=Math.max(2,Math.max(...slice)*h/100);
    ctx.fillStyle=restrict(g)?'#d0a56c':'#637d8f';
    ctx.fillRect(i,(h-height)/2,2.8,height);
  }
}
function select(i){
  let old=current;
  mode=i;
  const [link,title,a,b]=film.modes[i];
  first=a;end=b;
  seek.min=a;seek.max=b;
  const at=(old<a||old>b)?a:old;
  $('start').hidden=true;
  $('err').hidden=true;
  $('direct').href=link;
  movie.pause();
  movie.src=link;
  movie.load();
  Array.from($('modes').children).forEach((x,j)=>x.setAttribute('aria-pressed',j===i));
  document.querySelectorAll('[data-g]').forEach(x=>x.disabled=Number(x.dataset.g)<a || Number(x.dataset.g)>b);
  $('sound').disabled=title==='無音';
  seekTo(at);
  track();
}
function seekTo(g){
  movie.pause();
  $('start').hidden=true;
  display(range(g));
  movie.currentTime=(current-first+.12)/30;
}
function toggle(){
  if(!movie.paused) movie.pause();
  else {
    $('start').hidden=true;
    if(current===end) seekTo(first);
    movie.play().catch(e=>{if(e.name!=='AbortError') $('err').hidden=false;});
  }
}
function state(){
  $('icon').setAttribute('href',movie.paused?'#triangle':'#bars');
  $('toggle').setAttribute('aria-label',movie.paused?'再生':'一時停止');
}
function tick(now,frame){
  if(!movie.paused && !movie.seeking) display(first+Math.round(frame.mediaTime*30));
  movie.requestVideoFrameCallback(tick);
}
if(movie.requestVideoFrameCallback) movie.requestVideoFrameCallback(tick);
else movie.addEventListener('timeupdate',()=>{
  if(!movie.paused) display(first+Math.floor(movie.currentTime*30+0.0001));
});
movie.addEventListener('ended',()=>display(end));
movie.addEventListener('play',state);
movie.addEventListener('pause',state);
movie.addEventListener('error',()=>{$('err').hidden=false;});
movie.addEventListener('loadedmetadata',()=>{
  movie.playbackRate=Number($('rate').value);
  if(Math.abs(movie.duration-(end-first+1)/30)>.002) $('err').hidden=false;
});
movie.addEventListener('volumechange',()=>$('sound').setAttribute('aria-pressed',movie.muted));
for(const id of ['start','toggle','movie']) $(id).addEventListener('click',toggle);
$('go').addEventListener('submit',e=>{
  e.preventDefault();
  const g=Number(num.value);
  num.blur();
  seekTo(g);
});
num.addEventListener('focus',()=>num.select());
num.addEventListener('blur',()=>num.value=current);
$('rate').addEventListener('change',e=>movie.playbackRate=Number(e.target.value));
$('sound').addEventListener('click',()=>movie.muted=!movie.muted);
$('home').addEventListener('click',()=>seekTo(first));
$('prev').addEventListener('click',()=>seekTo(current-1));
$('next').addEventListener('click',()=>seekTo(current+1));
$('expand').addEventListener('click',async()=>{
  if($('expand').dataset.standalone) { location.href=$('direct').href; return; }
  if(document.fullscreenElement) return document.exitFullscreen();
  try {
    if(movie.requestFullscreen) await movie.requestFullscreen();
    else if(movie.webkitEnterFullscreen) movie.webkitEnterFullscreen();
    else location.href=$('direct').href;
  } catch {
    $('expand').textContent='動画を直接開く';
    $('expand').title='全画面にできないため、次に押すとMP4を直接開きます';
    $('expand').dataset.standalone='yes';
  }
});
movie.addEventListener('fullscreenchange',()=>movie.controls=!!document.fullscreenElement);
seek.addEventListener('input',()=>seekTo(Number(seek.value)));
window.addEventListener('keydown',e=>{
  if(e.target.matches('input,select,textarea')||e.altKey||e.metaKey||e.ctrlKey) return;
  if(e.key.toLowerCase()==='k'||(e.key===' '&&!e.target.closest('a,button,video'))){e.preventDefault();toggle();}
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
    e.preventDefault();seekTo(current+(e.shiftKey?30:1)*(e.key==='ArrowRight'?1:-1));
  }
});
window.addEventListener('resize',track);
display(1);
track();
const requested = /^#g(\d{1,4})$/i.exec(location.hash);
if(requested) seekTo(Number(requested[1]));
