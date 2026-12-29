"""監督試写のための数値。音はブラウザへ渡すファイルを再度デコードする。"""
import subprocess
import numpy as np
from timeline import HERE, OUT, SR, FPS, read, ascent
from director.cut import N, frame as number, SHIFT

BLUE='#8ac6e8'
GOLD='#ecb36b'

def launch_tail():
    """音源の加工時の設定値。復号AACの周波数ごとの実効値とは分ける。"""
    sounds=OUT/'rescore'
    table=read(sounds/'sfx_cache/sfx_manifest.json')
    step=SR//FPS
    end=(number(6,1)-1)*step
    tracks=[]
    for row in read(sounds/'placements.json'):
        k=row['event']['cue_id']
        edit=table[k].get('edit',{})
        if not edit.get('vacuum_frames'):continue
        assert edit['vacuum_frames']==45
        assert row['start_sample']+edit['samples']==end
        tracks.append(k)
    assert len(tracks)==len(set(tracks))==6
    notes=[]
    for f in range(511,604):
        if f<559:
            notes.append('轟音の余韻　減衰前')
            continue
        t=(f-559)*step/(45*step-1)
        frequency=20500*(55/20500)**(t*(2-t))
        gain=60*np.log10(np.cos(np.pi*t/2))
        notes.append(f'轟音の6音源　低域通過2段の設定 {frequency:,.0f} Hz　音量補正 {gain:+.1f} dB')
    return notes

def bandpowers(wave, first, last):
    count=SR//FPS
    # 各コマ中央の前後50 ms。チャンネルを加算せず、左右の電力を平均。
    width=count*3
    win=np.hanning(width)
    scale=(win@win)*width
    freq=np.fft.rfftfreq(width,1/SR)
    bands=[(freq>=30)&(freq<90),(freq>=2500)&(freq<9000)]
    out=[[],[]]
    for g in range(first,last+1):
        x=wave[(g-2)*count:(g+1)*count]
        assert len(x)==width
        power=abs(np.fft.rfft(x*win[:,None],axis=0))**2
        for signal,bins in zip(out,bands):
            signal.append(round(10.*np.log10(max(1e-12,power[bins].sum()/scale)),2))
    return out

def meter(sound,trial):
    audio=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(sound),'-map','0:a:0',
                                  '-vn','-ac','2','-ar',str(SR),'-f','f32le','-'])
    wave=np.frombuffer(audio,'<f4').reshape(-1,2)
    assert N*SR//FPS<=len(wave)<N*SR//FPS+1024
    result=[]
    def add(title,desc,s,start,end,unit,lo,hi,pins,series=None):
        first=number(s,start)
        last=number(s,end)
        graph=dict(title=title,desc=desc,first=first,last=last,unit=unit,min=lo,max=hi)
        graph['pins']=[dict(frame=number(s,f),label=label)for f,label in pins]
        if series is None:
            bass,crack=bandpowers(wave,first,last)
            series=[('30–90 Hz',GOLD,bass),('2.5–9 kHz',BLUE,crack)]
            graph['min']=min(-80,10*int(np.floor(min(min(bass),min(crack))/10)))
        assert all(len(a)==last-first+1 for _,_,a in series)
        graph['traces']=[dict(label=key,values=values,color=color)for key,color,values in series]
        result.append(graph)
    def folder(s):
        n=read(HERE/'shots.json')[str(s)]['C']
        return OUT/f'scene{s:02}'/f'masterV6_{n:02}'
    wind=OUT/'scene02'/'breeze01' if trial else OUT/'scene02'/read(OUT/'director/selection.json')['wind']
    impacts=read(wind/'steps.json')
    beats=[(f,f'足音 {i+1}'if i<5 else '踏み込み')for i,f in enumerate(impacts['frames'])]
    add('近づく足音','六つの足取りを音で追う。最後の衝撃は30秒ちょうど。',2,391,556,'dBFS',-90,0,beats)
    camera=read(wind/'shake22.json')
    assert camera['fields'][1]=='offset_y_720'
    axis=[round(float(r[1]),3) for r in camera['rows'] if int(r[0])==r[0]and 391<=r[0]<=555]
    add('フレーム全体の縦揺れ','固定画角に加えたカメラの振動。画面中央で、下方向を正として測った移動量です。',2,391,555,'px',-15,10,
        beats,[('光軸の上下動',BLUE,axis)])
    record=OUT/'scene05'/('previewJet06'if trial else folder(5).name)/'qa/rail.json'
    beacon=read(record)['surveyed_beacon'][2]
    height=[round(ascent.height(f),3)for f in range(201+SHIFT,562+SHIFT)]
    add('離床から発射塔の上まで',f'ノズル下端が発射塔の灯火の高さ {beacon:.2f} m に達するのは離床の {ascent.solve(beacon)["seconds"]:.3f} 秒後。',5,201,561,'m',0,150,
        [(201,'離床'),(261,'2秒後'),(351,'5秒後'),(501,'10秒後'),(545,'塔を抜ける')],
        [('上昇距離',GOLD,height),('塔の高さ',BLUE,[round(beacon,3)]*len(height))])
    add('轟音が煙の向こうへ','高音から弱まり、1.50秒後に呼吸が残る。線は再生音の実測値。下に各コマの先頭での処理設定を示す。',5,511,603,'dBFS',-90,0,
        [(545,'塔を通過'),(559,'減衰開始'),(581,'煙の中'),(603,'月面の直前')])
    result[-1]['notes']=launch_tail()
    return result
