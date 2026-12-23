"""上映用ファイルの実時間軸、各原画と両GPUログ、全境界の出所を確認する。"""
from fractions import Fraction
import hashlib
import json
import re
import subprocess
import sys

from encode import command
import handoff
from pickup import logs
from release import digest,read
from run import HERE,OUT,dimensions
from validate import verify

GEOMETRY=r'n:\s*(\d+) pts:\s*(-?\d+) pts_time:\S+\s+duration:\s*(\d+) duration_time:\S+ fmt:(\S+) cl:\S+ sar:(\S+) s:(\S+) i:(\S+)'
TAGS='color_range:tv color_space:bt709 color_primaries:bt709 color_trc:iec61966-2-1'


def timestamps(output,count,size=(1280,720)):
    # フレーム番号に正規化する前のコンテナ由来の時間単位を使う。
    cfg=re.findall(r'config in time_base: (\d+/\d+), frame_rate: (\d+/\d+)',output)
    if len(cfg)!=1 or Fraction(cfg[0][1])!=30:
        raise ValueError(('時基準',cfg))
    base=Fraction(cfg[0][0])
    tick=1/(30*base)
    if tick.denominator!=1:
        raise ValueError('30fpsの時刻を表せない')
    rows=re.findall(GEOMETRY,output)
    if len(rows)!=count or output.count(TAGS)!=count:
        raise ValueError(('復号枚数または色の指定',len(rows),output.count(TAGS),count))
    for i,(n,pts,span,*data) in enumerate(rows):
        if ([int(n),int(pts),int(span)]!=[i,i*tick,tick] or
                data!=['yuv420p','1/1','%dx%d'%size,'P']):
            raise ValueError(('提示時刻または画素の条件',i,n,pts,span,data))
    return dict(frames=count,base=str(base),step=int(tick),first=0,last=(count-1)*int(tick),
                duration_s=float(Fraction(count,30)),color=TAGS,sar='1/1',progressive=True)


def timeline(source,count,size=(1280,720)):
    args=command('-hide_banner','-loglevel','info','-copyts','-i',source,
                 '-vf','showinfo=checksum=0','-fps_mode','passthrough','-f','null','-')
    data=subprocess.check_output(args,stderr=subprocess.STDOUT).decode()
    return timestamps(data,count,size)


def edition_clock(height):
    if height!='1440':
        raise ValueError(height)
    root=OUT/'master_1440'
    record=read(root/'master_check.json')
    original=read(OUT/'master/verification.json')
    source=OUT/'Dear_Mars_1440p30_mb_v3.mp4'
    frames=original['timeline']['frames']
    if (record['frames']!=frames or record['unique']!=frames or record['sha256']!=digest(source)
            or [s['frames'] for s in record['scenes']]!=[s['frames'] for s in original['scenes']]):
        raise ValueError('承認した尺と異なるか、結合後に動画が変化')
    result=timeline(source,frames,dimensions('final',height))
    (root/'timeline.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


def scene(index):
    review=read(HERE/f'scene{index:02}/review.json')
    verify(review)
    state,_=handoff.read(index)
    folder=OUT/review['master']
    md=read(folder/'motion_metrics.json')
    cfg=read(folder/'settings.json')
    count=md['frames']
    if (md['sha256']!=state['mp4_sha256'] or digest(folder/'decoded_end.png')!=state['decoded_end_sha256']
            or count!=md['unique'] or count!=review['render']['frames']
            or cfg['mode']!='final' or cfg['size']!=[1280,720] or cfg['fps']!=30 or cfg['shutter']!=.5
            or (index>1 and (cfg!=review['render']['settings'] or not review['render']['motion_blur']))):
        raise ValueError(('審査時の状態と異なる',index))
    rows=read(folder/'camera.json')['rows']
    if ([i['frame'] for i in rows if float(i['frame']).is_integer()]!=list(range(1,count+1))
            or any(x['view_transform']!='AgX' or x['shutter_frames']!=.5 or x['fps']!=30 for x in rows)):
        raise ValueError(('カメラと露光',index))
    originals=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
    if len(originals)!=count:
        raise ValueError(('原画数',index))
    logs(folder,originals)
    running=hashlib.sha256()
    total=0.
    for n,path in enumerate(originals,1):
        rec=read(path.with_suffix('.json'))
        sha=digest(path)
        if n!=int(path.stem) or n!=rec['frame'] or sha!=rec['sha256'] or not rec['seconds']>0.:
            raise ValueError(('原画検査',index,n))
        total+=rec['seconds']
        running.update(bytes.fromhex(sha))
    if abs(total-md['total_render_s'])>.001:
        raise ValueError(('計測時間',index))
    return dict(scene=index,mp4=md['mp4'],sha256=md['sha256'],png_digest_chain=running.hexdigest(),
                frames=count,camera_samples=len(rows),metal_path_and_denoise=count,
                settings_sha256=digest(folder/'settings.json'),handoff_sha256=digest(folder/'handoff.json'),
                review_sha256=digest(HERE/f'scene{index:02}/review.json'),render_s=total)


def closing(approval,exposed):
    """奇数コマ試写と併せ、承認した同寸法の偶数・奇数の原画を本番で照合する。"""
    from crosscheck import measure
    keys=OUT/approval
    movie=OUT/exposed
    config=read(keys/'settings.json')
    if config['mode']!='keys' or dict(config,mode='final')!=read(movie/'settings.json'):
        raise ValueError('静止画と本番の設定が不一致')
    for name in ('camera','optical_path','camera_entry','end_state'):
        if digest(keys/(name+'.json'))!=digest(movie/(name+'.json')):
            raise ValueError(('軌道・境界・光路の変化',name))
    report=[]
    frames=sorted(keys.glob('[0-9][0-9][0-9][0-9].png'))
    declared=read(HERE/'scene07/design_plan_v3.json')['gates']['key_frames']
    if [int(p.stem) for p in frames]!=declared or declared[0]!=0 or declared[-1]!=600:
        raise ValueError('審査原画の欠落')
    for a in frames[1:]:
        b=movie/a.name
        shot=measure(a,b)
        pair=[read(p.with_suffix('.json')) for p in (a,b)]
        if (shot['sha256']!=[r['sha256'] for r in pair] or
                any(pair[0][k]!=pair[1][k] for k in ('frame','samples','hidden'))):
            raise ValueError(('審査時の光路・サンプルまたは原画の差し替え',a))
        report.append(shot)
    failures=[s['frame'] for s in report if not (abs(s['mean'])<.55 and s['max80']<4.
              and s['mad']<1.85 and abs(s['max_patch'][0])<10.)]
    result=dict(verdict='FAIL' if failures else 'PASS',reference=approval,failed=failures,
                frames=len(report),max_mad=max(s['mad'] for s in report),
                max_patch=max(abs(s['max_patch'][0]) for s in report),pairs=report)
    (movie/'key_fidelity.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    if failures:
        raise ValueError(('撮影順で画が変化',failures))
    return {k:v for k,v in result.items() if k!='pairs'}


def main():
    master=OUT/'master'
    film=OUT/'Dear_Mars_720p30_mb_v3.mp4'
    records=read(master/'master_check.json')
    info=[scene(i) for i in range(1,8)]
    boundaries=read(master/'boundaries.json')
    n=0
    for i,row in enumerate(info):
        if i:
            pair=boundaries[i-1]
            if (pair['source_hashes']!=[info[i-1]['sha256'],row['sha256']] or pair['exact_hold']
                    or pair['pair']!=[r['mp4'][:-4] for r in info[i-1:i+1]]):
                raise ValueError(('境界',i))
        row['start_frame']=n+1
        row['start_s']=n/30.
        n+=row['frames']
        row['end_frame']=n
    if (n!=records['frames'] or n!=records['unique'] or records['sha256']!=digest(film)
            or len(boundaries)!=6 or [x['sha256'] for x in records['scenes']]!=[x['sha256'] for x in info]):
        raise ValueError('通しの版または枚数')
    time=timeline(film,n)
    last=read(HERE/'scene07/review.json')
    fidelity=closing(last['stills'][-1]['approved_take'],last['master'])
    result=dict(verdict='PASS',scenes=info,boundaries=len(boundaries),timeline=time,closing=fidelity,
                mp4_sha256=records['sha256'],
                hashes={p.name:digest(p) for p in (master/'boundaries.json',master/'decode.framemd5',
                                                 OUT/'Dear_Mars_boundaries_v3.png')})
    (master/'verification.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
    print(result['verdict'],time)


if __name__=='__main__':
    if sys.argv[1:2]==['--timeline']:
        edition_clock(*sys.argv[2:])
    elif sys.argv[1:]:
        for arg in sys.argv[1:]:
            print(scene(int(arg)),flush=True)
    else:
        main()
