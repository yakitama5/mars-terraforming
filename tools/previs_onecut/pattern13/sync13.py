"""効果音を同じ制作機で再計算し、物に触れるコマと音の山を比較する。"""
import argparse
import json

import numpy as np

from schedule import folder, inside, once, sha, load, check
from clock9 import sample
from sound13 import Voyage, raw, SPLICE, EXTENT, R1, FIRST, NEXT


def replay(root):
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


def compare(events,sea,bench,room):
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
    # 擦る音は手が動いている時間の中で聴く。指離れは指が最後の金具を通り越すまで。
    result['slurry']=align('slurry',find(1896,1955,lambda g:row(bench,g)['rag_to_glass_mm']<=0.))
    def separating(g):
        grip=row(room,g)['sample']['grip']['drawtube']
        return 0.<grip['min_mm']<5. and max(grip['pad_mm'].values())>3.
    result['lift']=align('lift',find(2210,2232,separating))
    return result


def report(sound,ship,bench,room):
    tests=dict(sea=inside(folder('Sea',ship),'audit.json'),
               bench=inside(folder('Bench',bench),'contacts.json'),
               window=inside(folder('Window',room),'theatre.json'))
    a,b,w=map(load,tests.values())
    check(a['full_mesh'] and not a['rehearse'] and not b['draft'],'本メッシュの測定')
    root=folder('Sound',sound)
    events=replay(root)
    sources=dict(tests,cues=root/'cues.json',pcm=root/'master.wav')
    return dict(inputs={k:sha(p) for k,p in sources.items()},events=len(events),
                contacts=compare(events,a['rows'],b['rows'],w))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('sound','ship','bench','room','report'):
        cli.add_argument(key)
    a=cli.parse_args()
    data=report(a.sound,a.ship,a.bench,a.room)
    once(inside(folder('Check',a.report),'sync.json'),data)
    print(data['events'],{k:(x['first'],x['peak']) for k,x in data['contacts'].items()})
