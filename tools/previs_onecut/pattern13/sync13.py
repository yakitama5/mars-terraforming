"""効果音を同じ制作機で再計算し、物に触れるコマと音の山を比較する。"""
import argparse
from copy import deepcopy
import json
import math

from schedule import folder, inside, once, sha, load, check
from clock9 import sample


def replay(root):
    import numpy as np
    from sound13 import Voyage, raw, SPLICE, EXTENT, R1, FIRST, NEXT
    session=Voyage()
    session.cue()
    meta=load(inside(root,'cues.json'))
    check(meta['pcm']==sha(inside(root,'master.wav')),'音声と編集票')
    wave=raw(root/'master.wav')
    prior=raw(R1/'master.wav')
    check(wave.shape==prior.shape and np.array_equal(wave[:sample(FIRST)],prior[:sample(FIRST)])
          and np.array_equal(wave[sample(NEXT):],prior[sample(NEXT):]),'36秒外の音')
    check(np.array_equal(wave[SPLICE:SPLICE+EXTENT],session.audio.astype('<f4')),
          '元の録音・接触音から再計算したステレオ標本')
    events=sorted(session.log,key=lambda t:t['G'])
    # 編集票にはJSONの配列として記録する。時間順に整列し、同じコマの重ね順は変えない。
    check(json.loads(json.dumps(events))==meta['insert'],'音源と接触音の配置')
    check(session.levels==meta['duck'],'環境音を引く区間')
    return events


def breakaway(bench,cue):
    """ガラス下端が水を含む砂床の近くで一度止まり、0.5 mmの範囲を抜ける時刻。"""
    height={g:bench[str(g)]['bed']['sand_mm'] for g in range(1953,1964)}
    check(all(math.isfinite(v) for v in height.values()),'砂床との距離')
    separated=[g for g,v in height.items() if v>.5]
    check(separated and separated==list(range(separated[0],1964)),'離床後に砂床へ戻る')
    g=separated[0]
    check(g>1953 and g==cue['peak_G'] and cue['G']==g-7 and height[g]-height[g-1]>2.,
          '濡れた縁が離れる動きと音の山')
    return g,height[g-1],height[g]


def compare(events,sea,bench,room):
    import numpy as np
    from acoustics import turn,cloth,slide

    def row(data,g):
        return data[str(g)]

    def find(first,last,fn):
        hit=[g for g in range(first,last+1) if fn(g)]
        check(hit,f'動作なし G{first}〜{last}')
        return hit

    def event(material):
        picks=[t for t in events if t['source']==material]
        check(len(picks)==1,material)
        return picks[0]

    def align(material,frames):
        cue=event(material)
        g=cue['peak_G']
        gap=min(abs(g-k) for k in frames)
        check(gap<=1,f"{material} 音と接触のずれ {gap}コマ")
        return dict(label=cue['label'],first=frames[0],last=frames[-1],peak=g,gap=gap)

    result={}
    # 距離の符号は皮膚と布の圧縮を含む。硬いガラスが受けに着く瞬間を別に判定。
    strikes=[
        ('index',find(1537,1555,lambda g:row(sea,g)['hand_test']['L']['pointer']['distance_mm']<=0.)),
        ('grindstone',find(1888,1903,lambda g:row(bench,g)['bed']['sand_mm']<=0.)),
        ('cell',find(1978,1995,lambda g:row(bench,g)['tube']['bearing_glass']<=.001))]
    for material,hits in strikes:
        result[material]=align(material,hits[:1])
    # 盤面は回っていても、指の位置は目盛りの角度で比較できる。
    touch=result['index']['first']
    start=event('index')['G']
    check((start,touch)==(1534,1546) and result['index']['gap']==0,'指針の擦れと接触の時刻')
    run=np.arange(start,touch+1)
    seen=np.array([row(sea,g)['slide_deg'] for g in run])
    error=float(np.max(np.abs(seen-slide(run))))
    check(error<.002,'目盛りをなぞる指と音の角度')
    result['index'].update(start=start,trace_deg=round(error,6),samples=len(run))
    # 擦る音は手が動いている時間の中で聴く。指離れは指が最後の金具を通り越すまで。
    # 布全体が外周の外にあると、レンズへの垂線を下ろせない。
    contact=find(1896,1955,lambda g:(gap:=row(bench,g)['rag_to_glass_mm']) is not None and gap<=0.)
    cue=event('slurry')
    check(contact==list(range(contact[0],contact[-1]+1)) and 0<=cue['G']-contact[0]<=1
          and 0<=cue['G']+cue['frames']-contact[-1]<=4,'研磨の始点・離れ・途中の浮き')
    result['slurry']=align('slurry',contact)
    # 着地と離脱の合間、皿に荷重がかかっている全周で音の圧点と実際の布を照合。
    stamps=np.arange(1902,1949)
    _,x,y=cloth(stamps)
    positions=np.array([row(bench,g)['cloth_mm'] for g in stamps])
    error=np.linalg.norm(np.stack([x,y],1)*1000.-positions,axis=1).max()
    check(error<.001,'研磨音と布の軌跡のずれ')
    result['slurry'].update(trace_mm=round(float(error),6),samples=len(stamps))
    air,before,after=breakaway(bench,event('meniscus'))
    result['meniscus']=align('meniscus',[air])
    result['meniscus'].update(edge_mm=[before,after])
    def separating(g):
        grip=row(room,g)['sample']['grip']['drawtube']
        return 0.<grip['min_mm']<5. and max(grip['pad_mm'].values())>3.
    # 送り・戻しは別の動作。撮影側の関数を呼ばず、測り直した位置から
    # 毎コマの変位を求め、初動と最大速付近に音を当てたかを照合する。
    for material,a,b,direction in (('advance',2178,2196,1.),('settle',2196,2208,-1.)):
        at=event(material)
        x=np.array([row(room,g)['sample']['travel_mm'] for g in range(a,b+1)])
        v=direction*np.diff(x)
        check(bool(np.all(v>=0.)) and v.max()>.1,f"{material} 接眼筒の動き")
        check(at['G']==a and at['frames']>=b-a,f"{material} 合焦音の始点・長さ")
        near=[a+i for i,speed in enumerate(v) if speed>=.76*v.max()]
        result[material]=align(material,near)
        # 微動を止めた間も含めて撮影時の実測値と同じ角度で擦れを作ったか。
        fraction,angle=turn(np.arange(b-a+1),direction>0.)
        drive=np.array([row(room,g)['sample']['drive_deg'] for g in range(a,b+1)])
        delta=np.abs(drive-drive[0]+direction*angle*fraction).max()
        check(delta<.0002,f"{material} 音と送り環の角度")
        result[material].update(start=a,stop=b,travel_mm=round(float(x[-1]-x[0]),4),
                                trace_deg=round(float(delta),6))
    # 近似断面の離隔だけでは、息を吸った後の鈍い音にも合格し得る。
    # 盛り上がった実物の送り環で指腹が離れる瞬間を取り直す。
    released={}
    for digit in ('thumb','index'):
        held=[]
        for g in range(2208,2218):
            v=row(room,g)['pressure'][digit]
            if v is not None:
                check(bool(v['hits'])==(v['mm']<=0.),f'{digit} 送り環の接触')
            if v and v['hits']:
                held.append(g)
        check(held and held==list(range(2208,held[-1]+1)) and held[-1]<2217,
              f'{digit} 指の離れと再接触')
        released[digit]=held[-1]+1
    cue=event('lift')
    check(released['thumb']<released['index'] and 0<=released['thumb']-cue['G']<=2,
          '親指から離れる動作と擦れ音の始点')
    result['lift']=align('lift',find(2210,2232,separating))
    check(abs(cue['peak_G']-released['index'])<=1,'示指の離れと擦れ音の山')
    result['lift'].update(released=released)
    return result


def challenges(events,sea,bench,room,good):
    """書き出した原本はそのまま、複製した検査値でずれの取りこぼしを調べる。"""
    caught={}
    def reject(key,audio=events,stage=room,table=bench,deck=sea):
        try:
            compare(audio,deck,table,stage)
        except ValueError as error:
            caught[key]=str(error)
        else:
            raise ValueError(f"{key} 同期の異常を検出できなかった")
    for key,record in good.items():
        late=deepcopy(events)
        next(row for row in late if row['source']==key)['peak_G']=record['last']+3
        reject(key,late)
    for key in ('advance','settle'):
        late=deepcopy(events)
        next(row for row in late if row['source']==key)['G']+=1
        reject(key+'_start',late)
        # 途中の一コマを先に進めすぎて次の瞬間だけ逆行させる。
        g=good[key]['start']+6
        earlier=room[str(g)]
        wrong=dict(earlier,sample=dict(earlier['sample'],travel_mm=room[str(g+3)]['sample']['travel_mm']))
        reverse=room.copy()
        reverse[str(g)]=wrong
        reject(key+'_reverse',stage=reverse)
        reverse[str(g)]=dict(earlier,sample=dict(earlier['sample'],drive_deg=room[str(g+1)]['sample']['drive_deg']))
        reject(key+'_angle',stage=reverse)
    for name,change in [('slurry_break',dict(rag_to_glass_mm=None)),
                        ('slurry_trace',dict(cloth_mm=bench['1926']['cloth_mm']))]:
        table=bench.copy()
        table['1925']=dict(bench['1925'],**change)
        reject(name,table=table)
    for name,field,jump in [('lift_index','peak_G',3),('lift_thumb','G',-2)]:
        late=deepcopy(events)
        next(r for r in late if r['source']=='lift')[field]+=jump
        reject(name,late)
    # 他の測定値は同じまま、離れた示指が一度だけ金属へ戻る場合。
    g=good['lift']['released']['index']+1
    stage=room.copy()
    dropped=room[str(g)]
    stage[str(g)]=dict(dropped,pressure=dict(dropped['pressure'],index=room['2208']['pressure']['index']))
    reject('lift_return',stage=stage)
    late=deepcopy(events)
    next(row for row in late if row['source']=='index')['G']+=1
    reject('index_start',late)
    wrong=sea.copy()
    wrong['1540']=dict(sea['1540'],slide_deg=sea['1541']['slide_deg'])
    reject('index_angle',deck=wrong)
    late=deepcopy(events)
    next(row for row in late if row['source']=='meniscus')['G']+=1
    reject('meniscus_start',late)
    touched=bench.copy()
    edge=good['meniscus']['peak']
    touched[str(edge+1)]=dict(bench[str(edge+1)],bed=bench[str(edge-1)]['bed'])
    reject('meniscus_return',table=touched)
    check(len(caught)==23,"同期の異常試験数")
    return caught


def report(sound,ship,bench,room):
    tests=dict(sea=inside(folder('Sea',ship),'audit.json'),
               bench=inside(folder('Bench',bench),'contacts.json'),
               window=inside(folder('Window',room),'theatre.json'))
    a,b,w=map(load,tests.values())
    check(a['full_mesh'] and not a['rehearse'] and not b['draft'],'本メッシュの測定')
    root=folder('Sound',sound)
    events=replay(root)
    sources=dict(tests,cues=root/'cues.json',pcm=root/'master.wav')
    shots=a['rows'],b['rows'],w
    good=compare(events,*shots)
    return dict(inputs={k:sha(p) for k,p in sources.items()},events=len(events),
                contacts=good,rejected=challenges(events,*shots,good))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('sound','ship','bench','room','report'):
        cli.add_argument(key)
    a=cli.parse_args()
    data=report(a.sound,a.ship,a.bench,a.room)
    once(inside(folder('Check',a.report),'sync.json'),data)
    print(data['events'],{k:(x['first'],x['peak']) for k,x in data['contacts'].items()})
