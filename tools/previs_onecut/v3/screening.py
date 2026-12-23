"""ローカルの試写台。配布済みの同じMP4と原画番号を使い、ブラウザで通信せずに確認する。"""
import json
from run import HERE,OUT
from release import read,digest


def motion():
    folder=OUT/'scene02_720p30_mb_v3'
    skin=read(folder/'skin_motion.json')
    acting=read(folder/'acting.json')
    chase=read(folder.with_name(folder.name+'_chase30')/'motion_metrics.json')
    numbers=list(range(657,719))
    if (skin['verdict']!='PASS' or acting['verdict']!='PASS'
            or [p['source'] for p in chase['luma']]!=numbers or chase['fps']!=30
            or chase['size']!=[1280,720] or not chase['pts_contiguous']
            or chase['sha256']!=digest(OUT/chase['mp4'])):
        raise ValueError('追走の検証用素材が変化')
    poses=[{p['frame']:p for p in person} for person in read(folder/'acting_samples.json')]
    body={q['frame']:q['action'] for q in read(folder/'limbs.json') if q['frame'] in numbers}
    tip=acting['mammoth']['trunk_curve'][-1]['name']
    sequence=[]
    for n in numbers:
        r=body[n]['rotations']
        row=[r['Head_0']['yaw'],r[tip]['local_pitch']]
        row.extend(person[n]['angle_deg'] for person in poses)
        sequence.append([round(v,2) for v in row])
    return dict(samples=sequence,body=skin['stride_stats'],movie=chase['mp4'],start=numbers[0])


NAMES=('AURORA と火星','草原の追走','夕暮れと月の海','設計図から発射台へ','点火と離床','月面の旗','操縦席から火星へ')
COVERS=(117,681,355,187,287,222,148)
FILM='Dear_Mars_720p30_mb_v3.mp4'


def performance():
    review=read(HERE/'scene02/review.json')
    take=review['master']
    root=OUT/take
    checked=review['verified_poses'][take]
    pads=review[checked['same_rig']]['pads']
    checks=checked['same_hashes']
    if (pads['errors'] or not checks.get('column_check.json') or not checks.get('acting.json')
            or any(not ok or digest(root/file)!=digest(OUT/checked['verified_against']/file)
                   for file,ok in checks.items())):
        raise ValueError('接地確認時から動作が変化')
    acting=read(root/'acting.json')
    animal=acting['mammoth']
    lag=[r['lag'] for r in animal['nods']]
    peaks=[s['peak'] for s in animal['trunk_curve']]
    wave=[b-a for a,b in zip(peaks,peaks[1:])]
    limits=pads['ranges']
    links=[('s02legs12/lateral.png','屈曲と着地'),('s02legs12/oblique_axis.png','脚の斜め視点'),
           ('s02hands12c/grips.png','槍と指'),('s02p05.mp4','480p試写'),('s02p05_chase30.mp4','追走の480p30試写')]
    if not all((OUT/k).is_file() for k,_ in links):
        raise ValueError('追走の審査素材の欠落')
    return dict(slide=pads['slide_mm_frame_leg'][0],pivot=acting['pivot_xy_range_mm_start_leg'][0],
                bend=limits['bend_deg'][1],ankle=limits['carpal_deg'][1],yaw=animal['rotations']['Head_0']['yaw'],
                wave=[min(wave),max(wave)],nod=[min(lag),max(lag)],links=links)


def payload():
    meta=read(OUT/'master/verification.json')
    report=read(OUT/'master/master_check.json')
    review=read(HERE/'master/review.json')
    proof=review['proof']
    if (review['verdict']!='PASS' or review['mp4']!=FILM or review['sha256']!=meta['mp4_sha256']
            or proof['verification']!=digest(OUT/'master/verification.json')
            or proof['report']!=digest(OUT/'master/master_check.json')
            or proof['boundaries.json']!=digest(OUT/'master/boundaries.json')
            or proof['Dear_Mars_boundaries_v3.png']!=digest(OUT/'Dear_Mars_boundaries_v3.png')
            or meta['verdict']!='PASS' or meta['mp4_sha256']!=digest(OUT/FILM)
            or meta['mp4_sha256']!=report['sha256'] or len(meta['scenes'])!=7):
        raise ValueError('通しの確認後に発行')
    items=[]
    for i,(name,hero,part,stats) in enumerate(zip(NAMES,COVERS,meta['scenes'],report['scenes'],strict=True)):
        review=HERE/f'scene{i+1:02}/review.json'
        if (digest(review)!=part['review_sha256'] or stats['sha256']!=part['sha256']
                or part['scene']!=i+1 or stats['frames']!=part['frames']):
            raise ValueError('審査時の版と異なる')
        root=part['mp4'][:-4]
        image=f'{root}/{hero:04}.png'
        if digest(OUT/image)!=read((OUT/image).with_suffix('.json'))['sha256']:
            raise ValueError(image)
        items.append(dict(title=name,poster=image,root=root,frame=part['start_frame']-1,
                          count=stats['frames'],still=stats['stills'],motion=stats['motion'],
                          seconds=round(stats['mean_s'],3)))
    pairs=[]
    for i,r in enumerate(read(OUT/'master/boundaries.json')):
        src='_'.join(r['pair'])
        if r['pair']!=[p['root'] for p in items[i:i+2]] or r['exact_hold'] or r['fps']!=30:
            raise ValueError(src)
        pairs.append(dict(root=src,change=round(r['exposure_jump'],3)))
    if len(pairs)!=6:
        raise ValueError('接続検査の欠落')
    for name in [*items,*pairs]:
        for ext in ['.png','.mp4']:
            if not (OUT/(name['root']+ext)).is_file():
                raise ValueError(name)
    pairs_file=OUT/'master/resolution.json'
    extra=pairs_file.exists() and read(pairs_file)['sheet_sha256']==digest(OUT/'Dear_Mars_resolution_v3.png')
    return dict(movie=FILM,chapters=items,borders=pairs,hunt=motion(),act=performance(),
                resolution=extra,frames=meta['timeline']['frames'],
                seconds=report['render_s'],hash=report['sha256'])


def page(data):
    pack=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    return DOCUMENT.replace('__FILM__',pack)


DOCUMENT=r"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<title>Dear Mars　試写室</title>
<style>
:root{color-scheme:dark;--c:#edb994;--ink:#f3f1ee;--mute:#b0b6c2;--rule:#2b313b;--panel:#16191f}
*{box-sizing:border-box}body{margin:0;background:#0d0f13;color:var(--ink);
font:14px/1.65 -apple-system,BlinkMacSystemFont,"Hiragino Kaku Gothic ProN",sans-serif;font-variant-numeric:tabular-nums}
main{width:min(1520px,94%);margin:auto;padding:28px 0 56px}h1,h2,p{margin:0}
h1{font:400 36px/1.16 Georgia,serif;letter-spacing:.025em}
header,.controls,.label,.strip,.mast{display:flex;align-items:center;gap:12px}
header,.label{justify-content:space-between}header{padding:0 0 22px}
small,.quiet{color:var(--mute);font-size:12px}small{letter-spacing:.045em}
a{color:var(--c);text-underline-offset:4px;text-decoration-color:#875e46}
button,select{font:inherit;color:inherit;border:1px solid var(--rule);border-radius:6px;background:var(--panel);
padding:6px 11px;cursor:pointer;font-weight:500;min-height:36px}
button:hover,select:hover{border-color:#87909f}button:focus-visible,a:focus-visible{outline:2px solid var(--c)}
button.on,#play{color:#120e0c;background:var(--c);border-color:var(--c)}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 304px;gap:22px}
#viewer{min-width:0}.screen{position:relative}#cover{position:absolute;inset:0;display:grid;place-items:center;padding:0;
background:linear-gradient(0deg,#03050dbf,transparent 60%),url("scene01_720p30_mb_v3/0117.png") center/cover;
width:100%;height:100%;border:0;border-radius:0}
#cover span{display:flex;align-items:center;gap:10px;position:absolute;bottom:7%;left:5%;
color:#171412;font-size:14px;font-weight:600;background:#edb994;padding:10px 18px;border-radius:24px}
#cover:hover span{background:#f5d4b8}video{width:100%;background:#000;aspect-ratio:16/9;display:block;cursor:pointer}
.controls{gap:7px;flex-wrap:wrap}#play{min-width:74px}
.label{padding:11px 0 2px}#filmname{font-weight:600}output{font:13px ui-monospace,monospace;color:var(--c)}
input{width:100%;margin:8px 0 13px;cursor:pointer;accent-color:var(--c)}
#still{margin-left:auto}.nav{display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px}
.nav button{padding-inline:0}#list{display:grid;gap:4px;margin:10px 0}
#list button{display:grid;grid-template-columns:97px 1fr;gap:11px;align-items:center;text-align:left;
padding:6px;background:none;border-color:transparent;line-height:1.4}
#list button.here{background:#28262a;border-color:#836450}
#list button:hover{background:#24282f}#list img{display:block;width:97px;aspect-ratio:16/9;object-fit:cover}
#list span{font-size:13px}#list small{display:block;font:12px/1.6 ui-monospace,monospace;color:var(--c)}
h2{font-size:16px;font-weight:600;margin-bottom:8px}
section{margin-top:26px;border-top:1px solid var(--rule);padding:21px 0 0}
.strip{gap:18px;flex-wrap:wrap}.strip+div{margin-top:12px}
table{border-collapse:collapse;width:100%;font-size:13px;white-space:nowrap}
th,td{font-weight:400;text-align:right;padding:10px 12px;border-bottom:1px solid var(--rule)}
th{color:var(--mute);font-size:12px}th:first-child,td:first-child{text-align:left;padding-left:0}
td:last-child{padding-right:2px}.scroll{overflow-x:auto}.stats{display:flex;flex-wrap:wrap;gap:8px 20px;margin-top:18px}
.stats b{font:18px ui-monospace,monospace;display:block;color:#c8e4ed}#hunt{padding-top:14px}
#frames{display:flex;gap:5px;flex-wrap:wrap;padding-top:6px}#frames button{font:13px ui-monospace,monospace}
em{font-style:normal;color:var(--c)}footer{margin-top:26px;color:var(--mute);font-size:12px;overflow-wrap:anywhere}
[hidden]{display:none!important}
@media(max-width:960px){.grid{grid-template-columns:minmax(0,1fr);gap:12px}
aside{display:contents}.nav{order:-1}#list{grid-template-columns:repeat(auto-fit,minmax(214px,1fr))}}
@media(max-width:600px){main{padding-top:16px}h1{font-size:28px}.mast small{display:none}
header a{font-size:12px}#filmname,output{font-size:11px}button,select{font-size:12px;padding-inline:8px}
#still{font-size:12px}.strip{gap:9px 16px}.controls{gap:4px}}
</style></head>
<body><main>
<header><div class="mast"><h1>Dear Mars</h1><small>試写室　/　V3</small></div>
<a href="Dear_Mars_720p30_mb_v3.mp4">通し版を開く ↗</a></header>
<div class="grid"><div id="viewer">
<div class="screen"><video id="movie" playsinline preload="auto" aria-label="Dear Mars 試写"></video><button id="cover" hidden><span>▶　全編を再生</span></button></div>
<div class="label"><span id="filmname"></span><output id="clock"></output></div>
<input id="line" type="range" value="0" step="1" min="0" aria-label="コマ位置">
<div class="controls"><button id="play">再生</button>
<button id="prev" aria-label="1コマ戻る">−1</button><button id="next" aria-label="1コマ進む">＋1</button>
<select id="speed" aria-label="再生速度"><option value="1">等速</option><option value=".5">½倍速</option>
<option value=".25">¼倍速</option></select>
<button id="repeat">反復</button><button id="full" hidden>全画面</button><a id="still" target="_blank" rel="noopener">原画 ↗</a></div>
<div id="hunt" hidden>
<div id="frames"></div><div class="stats" id="poses"></div>
<p class="quiet">このコマの頭部ヨー、鼻先の局所ピッチ、3本の槍の仰角を示します。槍はワールド水平面が基準です。</p>
</div>
<p class="quiet" id="hint"></p>
</div><aside>
<div class="nav"><button id="nav-all">全編</button><button id="nav-chase">追走</button>
<button id="nav-edges">つなぎ</button></div><div id="list"></div>
<small>1280 × 720　/　30 fps　/　無音<br>AgX　/　シャッター 0.5　/　Cycles Metal</small></aside></div>
<section><h2>Scene 2　追走の確認</h2>
<div class="strip" id="sheets"></div>
<div id="animal" class="stats"></div>
<p class="quiet">鼻の4節は根元から順に動きます。頷きの遅れは前脚が着地してからの時間です。</p>
<div class="strip" id="posefiles"></div>
<div class="scroll"><table><thead><tr><th>1周期の振れ幅</th><th>槍の仰角</th><th>握りの前後</th>
<th>肩の回旋</th><th>腰の回旋</th><th>頭の上下</th><th>腰の上下</th></tr></thead><tbody id="samples"></tbody></table></div>
<p class="quiet">変形後のメッシュで、頭と腰の上下は一歩、ほかは同じ足が再び着地するまでの一周期を測定。各区間の振れ幅の最小と最大を示します。</p>
</section>
<section><div class="label"><h2>本番と審査記録</h2><a href="Dear_Mars_boundaries_v3.png">全6境界の比較 ↗</a></div>
<div class="scroll"><table><thead><tr><th>シーン</th><th>開始</th><th>原画数</th><th>静止画審査</th><th>試写審査</th>
<th>秒 / 枚</th><th>原画集</th><th>動画</th></tr></thead><tbody id="index"></tbody></table></div>
<footer><p id="digest"></p><a href="master/verification.json">照合記録</a>　<a href="master/master_check.json">全編の集計</a>
　<a href="master/boundaries.json">接続の数値</a><span id="resolution"></span>
<p>天の川　ESO/S. Brunier　The Milky Way panorama（回転、色と明るさを調整）</p></footer></section>
</main><script>
'use strict'
const d=__FILM__
const by=id=>document.getElementById(id)
const v=by('movie'),line=by('line'),chapters=d.chapters
const pad=(x,w=2)=>String(x).padStart(w,'0')
function tc(x){return [Math.floor(x/1800),Math.floor(x/30)%60,x%30].map(x=>pad(x)).join(':')}
function href(t,label){return '<a href="'+t+'" target="_blank" rel="noopener">'+label+'</a>'}
function row(values){return '<tr>'+values.map(x=>'<td>'+x+'</td>').join('')+'</tr>'}
function span(v,u){return v.map(x=>x.toFixed(2)).join('〜')+u}
by('index').innerHTML=chapters.map((p,i)=>row([pad(i+1)+'　'+p.title,tc(p.frame),p.count,p.still+'回',
    p.motion+'回',p.seconds.toFixed(3),href(p.root+'.png','16枚'),href(p.root+'.mp4','MP4')])).join('')
by('samples').innerHTML=d.hunt.body.map((p,i)=>row([['先頭　両手','2人目　投擲','3人目　腰横'][i],
    span(p.pitch_deg,'°'),span(p.grip_cm,' cm'),span(p.shoulder_deg,'°'),span(p.pelvis_deg,'°'),
    span(p.head_cm,' cm'),span(p.hip_cm,' cm')])).join('')
by('sheets').innerHTML=[['resistance.png','マンモスの牽制'],['runners_1.png','三人の追走　1'],
    ['runners_2.png','三人の追走　2'],['motion_graph.png','接地と慣性'],['skin_motion.json','変形後の計測'],
    ['acting.json','演技の記録']].map(([p,t])=>href(chapters[1].root+'/'+p,t)).join('')+href(d.hunt.movie,'追走の動画')
const act=d.act
by('animal').innerHTML=[['頭部のヨー',act.yaw.map(x=>Math.round(x)).join('〜')+'°'],
 ['頷きの遅れ',span(act.nod,' コマ')],['鼻の節ごとの遅れ',span(act.wave,' コマ')],
 ['膝・肘の最大屈曲',act.bend.toFixed(2)+'°'],['足首・手首の最大屈曲',act.ankle.toFixed(2)+'°'],
 ['足底頂点の最大滑り',act.slide.toFixed(5)+' mm'],['支持中心の移動幅',act.pivot.toFixed(5)+' mm']
 ].map(([k,t])=>'<div><small>'+k+'</small><b>'+t+'</b></div>').join('')
by('posefiles').innerHTML=act.links.map(([p,t])=>href(p,t)).join('')
by('digest').textContent=d.frames.toLocaleString('ja-JP')+' コマ　/　'+(d.frames/30).toFixed(3)+' 秒　/　SHA-256　'+d.hash
if(d.resolution)by('resolution').innerHTML='　'+href('Dear_Mars_resolution_v3.png','1440pの比較14枚')+
    '　'+href('master/resolution.json','解像度の検査記録')
let mode='all',pair=0,count=d.frames,pos=0,pending=null,callback=null,loaded=''
function menu(i,poster,code,caption,act){
 const btn=document.createElement('button')
 btn.innerHTML='<img alt="" src="'+poster+'"><span><small>'+code+'</small>'+caption+'</span>'
 btn.id='clip'+i
 btn.onclick=()=>{
  act()
  if(by('movie').getBoundingClientRect().top<0)by('viewer').scrollIntoView({block:'start'})
 }
 by('list').append(btn)
}
function paint(t){
 const n=Math.max(0,Math.min(count-1,Math.floor(t*30+.001)))
 pos=n
 line.value=n
 const frame=mode==='all'?n:mode==='chase'?chapters[1].frame+d.hunt.start-1+n:chapters[pair+1].frame-30+n
 const s=chapters.findLastIndex(x=>x.frame<=frame)
 const c=chapters[s]
 const local='F'+pad(frame-c.frame+1,4)
 by('still').href=c.root+'/'+local.slice(1)+'.png'
 by('filmname').textContent='S'+pad(s+1)+'　'+c.title
 by('clock').textContent=local+'  ·  '+tc(frame)
 line.setAttribute('aria-valuetext',by('clock').textContent)
 const active=mode==='edges'?pair:mode==='chase'?'f'+shots.findLastIndex(([f])=>f<=n+d.hunt.start):s
 for(const btn of by('list').children)btn.classList.toggle('here',btn.id==='clip'+active)
 if(mode==='chase'){
   by('poses').innerHTML=d.hunt.samples[n].map((a,i)=>'<div><small>'+['マンモス頭部','鼻先','先頭の槍','投擲の槍','腰横の槍'][i]+
     '</small><b>'+a.toFixed(2)+'°</b></div>').join('')
   for(const b of by('frames').children)b.classList.toggle('on',b.textContent===local)
 }
}
function ready(){
 if(pending===null || v.readyState<1)return
 const n=pending
 pending=null
 v.currentTime=(n+.18)/30
}
function seek(n){
 by('cover').hidden=true
 v.pause()
 pending=Math.max(0,Math.min(count-1,n))
 paint(pending/30)
 ready()
}
function loop(value){
 v.loop=value
 by('repeat').classList.toggle('on',value)
 by('repeat').setAttribute('aria-pressed',String(value))
}
const shots=[[658,'狩人の進入'],[681,'鼻を振り上げる'],[703,'両手に荷重'],[707,'槍先の跳ね上がり'],[718,'次の景へ']]
function openFilm(section,i=0){
 mode=section
 pair=i
 by('list').replaceChildren()
 by('hunt').hidden=mode!=='chase'
 by('frames').replaceChildren()
 for(const k of ['all','chase','edges'])by('nav-'+k).classList.toggle('on',mode===k)
 let file=d.movie,start=0
 if(mode==='all'){
   count=d.frames
   start=chapters[i].frame
   chapters.forEach((c,j)=>menu(j,c.poster,pad(j+1)+'　'+tc(c.frame),c.title,()=>seek(c.frame)))
   by('hint').textContent='← → で1コマずつ移動。時刻は全編の分・秒・コマ、F番号は各シーン内の原画です。'
 }else if(mode==='chase'){
   count=d.hunt.samples.length
   file=d.hunt.movie
   for(const f of [657,658,669,675,681,683,685,692,703,704,707,718]){
     const b=document.createElement('button')
     b.textContent='F'+pad(f,4)
     b.onclick=()=>seek(f-d.hunt.start)
     by('frames').append(b)
   }
   const owner=chapters[1].root
   shots.forEach(([f,t],j)=>menu('f'+j,owner+'/'+pad(f,4)+'.png','F'+pad(f,4),t,()=>seek(f-d.hunt.start)))
   by('hint').textContent='F0657〜0718の追走を反復できます。コマ別の角度はリグとシャフト、下表は変形後の測定です。'
 }else{
   count=60
   file=d.borders[i].root+'.mp4'
   d.borders.forEach((p,j)=>menu(j,chapters[j+1].root+'/0001.png',pad(j+1)+' → '+pad(j+2),
    '平均輝度差 '+p.change.toFixed(3),()=>openFilm('edges',j)))
   by('hint').innerHTML='前後各1秒。'+href(d.borders[i].root+'.png','境界16枚')+'　'+href(file,'検査用MP4')+
       '　'+href(d.borders[i].root+'.json','数値ログ')+(i===0?'　ここは意図したカットです。':'')
 }
 line.max=count-1
 v.pause()
 if(loaded!==file){
    loaded=file
    v.src=file
    v.load()
 }
 v.playbackRate=Number(by('speed').value)
 loop(mode!=='all')
 seek(start)
}
function toggle(){if(v.paused)v.play().catch(e=>{if(e.name!=='AbortError')by('hint').textContent=e.message});else v.pause()}
function nextFrame(){
 if(!v.requestVideoFrameCallback || callback!==null || v.paused)return
 callback=v.requestVideoFrameCallback((_,f)=>{
  callback=null
  if(!v.seeking && !v.paused)paint(f.mediaTime)
  nextFrame()
 })
}
v.onloadedmetadata=ready
v.onseeked=()=>{ if(!v.seeking && pending===null)paint(v.currentTime) }
v.onplay=()=>{by('cover').hidden=true;by('play').textContent='一時停止';nextFrame()}
v.onpause=()=>{
 if(callback!==null){v.cancelVideoFrameCallback(callback);callback=null}
 by('play').textContent='再生'
 if(!v.seeking && pending===null)paint(v.currentTime)
}
v.onended=()=>paint((count-1)/30)
v.ontimeupdate=()=>{if(!v.requestVideoFrameCallback && !v.seeking && !v.paused)paint(v.currentTime)}
v.onerror=()=>by('hint').textContent='映像を開けません。MP4と試写ページを同じフォルダに置いてください。'
by('cover').onclick=by('play').onclick=toggle
v.onclick=()=>{if(!v.controls)toggle()}
by('repeat').onclick=()=>loop(!v.loop)
by('prev').onclick=()=>seek(pos-1)
by('next').onclick=()=>seek(pos+1)
by('speed').onchange=e=>v.playbackRate=Number(e.target.value)
line.oninput=()=>seek(Number(line.value))
for(const k of ['all','chase','edges'])by('nav-'+k).onclick=()=>openFilm(k)
if(v.requestFullscreen || v.webkitEnterFullscreen){
 by('full').hidden=false
 by('full').onclick=()=>{
   by('cover').hidden=true
   if(v.requestFullscreen)v.requestFullscreen().catch(e=>by('hint').textContent=e.message)
   else v.webkitEnterFullscreen()
 }
}
document.onfullscreenchange=()=>{v.controls=document.fullscreenElement===v}
document.addEventListener('keydown',e=>{
 if(e.metaKey || e.ctrlKey || e.altKey || ['SELECT','INPUT'].includes(e.target.tagName))return
 if(e.key==='ArrowRight')seek(pos+1)
 else if(e.key==='ArrowLeft')seek(pos-1)
 else if(e.key===' ' && e.target.tagName!=='BUTTON')toggle()
 else return
 e.preventDefault()
})
openFilm(location.hash==='#chase'?'chase':location.hash==='#edges'?'edges':'all')
by('cover').hidden=mode!=='all'
</script></body></html>
"""


if __name__=='__main__':
    dest=OUT/'Dear_Mars_review_v3.html'
    dest.write_text(page(payload()),encoding='utf-8')
    print(dest)
