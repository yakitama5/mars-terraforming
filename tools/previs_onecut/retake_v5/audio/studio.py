"""Gate D。CC0の原音を切り出し、スキルのイベントフィルターからサンプル正確なPCMを作る。"""
import hashlib, subprocess, wave, os
import numpy as np
from public_cc0 import HERE, CACHE, MANIFEST, cli
from sync import *
from score import compose

V=MASTER.parents[1]
D=V/'D/02/studio'
D.mkdir(parents=True,exist_ok=True)
SRC=MASTER.parent/'Dear_Mars_720p30_mb_v5.mp4'
DST=SRC.with_name(SRC.stem+'_sfx.mp4')
CFG=HERE/'audio_cues_v5.json'
R=48000
U=R//FPS
rows=load(MASTER)
g=Clock(rows)
N=len(rows)*U
A=anchors(g,load(V/'scene06/native09/contact.json'))
m=load(MANIFEST)
cues=[]
mix=np.zeros((N,2),dtype=np.float64)
def write(p,x):
    tmp=p.with_suffix('.part')
    tmp.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
    tmp.replace(p)

def ff(*args,raw=None):
    return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-y',*map(str,args)],input=raw)

def stamp(mapping,why):
    for key in mapping.split():
        times[A[key]]=key+' '+why
times={g(s,1):f'master/frames.json・Scene {s} の先頭' for s in range(1,8)}
stamp('flyby pan_peak','v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大')
stamp('bridge','scene01/timing01.py START 終端接続開始')
stamp('field','v4 scene02/final02/frames field_block 初回非ゼロ')
stamp('macro','scene02/measure04/trajectory.json 合焦距離最小')
stamp('strike release swing chase','scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置')
stamp('under','v4 scene02/shot_path.py PATH 接地と追走の間の仰角最大')
stamp('land','v4 scene03/final01/qa/cast.json 初接地上限から旧章尺を引き四捨五入')
stamp('dusk calm sea','v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効')
stamp('draw','v3/drafting.py stroke の始点 → scene04/timing04.py output')
for pair in A['ruler'][:2]:
    for f in pair:times[f]='v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output'
stamp('wire lift built','scene04/timing04.py WIRE・LIFT・BUILT')
for i,f in enumerate(A['countdown']):
    times[f]=f'v4 scene05/final01/qa/countdown.json beat=f。初推力の{5-i}秒前'
stamp('water ignition liftoff smoke','v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値')
stamp('impact','scene06/native09/contact.json first_frame')
stamp('radio','scene06/biomechanics09/data.json seat.pressure_mm 最初の最大')
stamp('light cabin beacon','v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇')
stamp('outside','master/frames.json 原画の右端6列、RGB平均70超の画素率が機内移行後初めて10%以上')
stamp('window follow','v4 scene07/approach07.py TIMING始点・clockの窓から機体への注視遅れ開始。物理的な窓通過なし')
stamp('title','v4 scene07/final01/frames state.title[2] 非表示解除')
def derive(src,off,rate,duration,hp,lp,trigger,archive=None):
    base=m[src]
    spec=dict(source=src,source_sha=base['sha256'],offset_sec=off,rate=rate,
              samples=round(duration*R),hp=hp,lp=lp,trigger=trigger,version=3 if src in ("beep","grass") else 1)
    if src=='beep':spec.update(loop_source_samples=[487,543])
    if src=='grass':spec.update(clean_end_sec=5.79,crossfade_sec=.42)
    if archive:
        spec=archive
        assert spec['source_sha']==base['sha256']
    key=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
    cue='v5_'+src+'_'+key[:10]
    if cue in m:
        error=cli.problem(CACHE,m[cue])
        if not error:return cue
        if error!='missing':raise ValueError((cue,error))
    assert cli.cc0(base['license']) and not cli.problem(CACHE,base)
    p=CACHE/(key+'.wav')
    data=ff('-ss',off,'-t',duration*rate+.28,'-i',cli.wav_path(CACHE,base),
        '-af',f'asetrate={round(rate*R)},aresample={R},highpass=f={hp},lowpass=f={lp}',
        '-f','f32le','-')
    if 'loop_source_samples' in spec:
        # ピーク周辺の同方向ゼロ交差間の5周期を切り出し、そのまま反復。
        with wave.open(str(cli.wav_path(CACHE,base)),'rb') as w:
            w.setpos(487)
            grain=w.readframes(56)
        data=ff('-f','s16le','-ar',R,'-ac',2,'-i','-',
          '-af',f'asetrate={round(rate*R)},aresample={R},highpass=f={hp},lowpass=f={lp}',
          '-f','f32le','-',raw=grain*(int(duration*R*rate/56)+12))
    x=np.frombuffer(data,dtype='<f4').reshape(-1,2)
    n=spec['samples']
    if 'clean_end_sec' in spec:
        # 風圧の破裂と接触雑音を避け、静かな区間を等電力で重ねる。
        piece=x[:round((spec['clean_end_sec']-off)*R/rate)]
        x=piece
        cross=round(spec['crossfade_sec']*R)
        weight=np.linspace(0,np.pi/2,cross)[:,None]
        while len(x)<n:
            x=np.vstack((x[:-cross],x[-cross:]*np.cos(weight)+piece[:cross]*np.sin(weight),piece[cross:]))
    start=0
    if trigger:
        level=np.max(abs(x[:min(n,R//4)]),axis=1)
        start=int(np.argmax(level>=level.max()*.065))
    y=x[start:start+n]
    if 'loop_source_samples' in spec:
        # 先頭の角を落とし、後半はわずかに減衰。
        y = y*np.exp(-3*np.arange(len(y))[:,None]/R)
    if src=='beep' and spec['version']==2:
        y=y*np.exp(np.minimum(2.2,np.arange(len(y))[:,None]/R*rate*28))
    assert np.max(abs(y))>1.e-6
    size=len(y)
    normalized=y*(.89/np.max(abs(y)))
    with wave.open(str(p),'wb') as w:
        w.setparams((2,2,R,0,'NONE',''))
        w.writeframes(np.rint(normalized*32767).astype('<i2').tobytes())
    m[cue]=dict(cue_id=cue,cache_key=key,sha256=cli.digest(p),duration_sec=size/R,
         provider='cc0_edit',source_cues=[src],source_url=base['source_url'],license=base['license'],
         commercial_ok=True,commercial_review_required=False,attribution_required=False,
         edit=spec,trim_samples=start,query_or_prompt='CC0原音を切り出し、変速、帯域調整、ピーク正規化')
    return cue

def play(src,at,label,off,rate,dur,db,fi,fo,hp,lp,pan=0,trigger=False):
    pole=at==A['impact']
    key=derive(src,off,rate,dur,hp,3200 if pole else lp,trigger)
    row=m[key]
    d=row['duration_sec']
    frame=rows[at-1]
    if label.startswith('走者'):
        actor=label[-1]
        old=next(k for G,h,k in A['runners'] if G==at and h==actor)
        why=f'v4 scene02/final02/qa/continuity.json controls.{actor}.contacts F{old} → timing.output'
    elif label.startswith(('マンモスの足音','足元の砂塵')):
        why='v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output'
    else:why=times[at]
    basis=f"S{frame['scene']} F{frame['frame']}　{why}"
    event=dict(frame=at,cue_id=key,label=label,basis=basis,duration_sec=d,volume_db=round(db,4),
               pan=pan,fade_in=fi,fade_out=min(fo,d-fi))
    if pole:event['lowpass_hz']=lp
    cues.append(event)

def render():
    mix.fill(0)
    args=[]
    graph=[]
    for i,c in enumerate(cues):
        row=m[c['cue_id']]
        chain,delay=cli.filters(c,FPS,row).rsplit(',',1)
        start=(c['frame']-1)*U
        assert delay==f'adelay={start}S:all=1'
        args.extend(['-i',cli.wav_path(CACHE,row)])
        graph.append(f'[{i}:a]aformat=sample_fmts=fltp,{chain},{delay}[s{i}]')
    graph.append(''.join(f'[s{i}]' for i in range(len(cues)))+
                 f'amix=inputs={len(cues)}:normalize=0,atrim=end_sample={N}[mix]')
    raw=ff(*args,'-filter_complex_threads',2,'-filter_complex',';'.join(graph),
           '-map','[mix]','-f','f32le','-')
    mix[:]=np.frombuffer(raw,dtype='<f4').reshape(N,2)
    return 20*np.log10(np.max(abs(mix)))

def build():
    compose(g,SimpleNamespace(**A),play)
    cues.sort(key=lambda c:c['frame'])
    write(MANIFEST,m)
    peak=render()
    adj=min(-.147,float(round(-1.7-peak,4)))  # 前回のゲインを維持。突出する場合だけ下げる。
    for c in cues:c['volume_db']=round(c['volume_db']+adj,4)
    render()
    write(CFG,dict(video_path=os.path.relpath(SRC,HERE),output_path=os.path.relpath(DST,HERE),fps=FPS,cues=cues))
    write(D/'anchors.json',A)
    print('peak',peak,'adjust',adj,'events',len(cues),flush=True)
    for s,frames in g.frames.items():
        y=mix[(frames[0]-1)*U:frames[-1]*U]
        print(s,20*np.log10(np.max(abs(y))),10*np.log10(np.mean(y*y)))
    ff('-f','f32le','-ar',R,'-ac',2,'-i','-','-c:a','pcm_f32le',D/'master.wav',raw=mix.astype('<f4').tobytes())
    ff('-i',SRC,'-i',D/'master.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k',
        '-movie_timescale',R,'-video_track_timescale',15360,DST)

if __name__=='__main__':build()
