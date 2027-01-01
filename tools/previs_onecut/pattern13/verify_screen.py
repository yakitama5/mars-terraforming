"""等速試写の欠落・遅れを模擬し、レビューのシークを先頭からの復号と照合する。"""
import argparse
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import subprocess

import numpy as np

from movie_review import Reel, reply
from projection import clock, correlate
from schedule import once
from clock9 import check, FPS, SPF, RATE, sha
from codec import FF


def refuse(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(fn.__name__+' が検出しなかった')


def simulate():
    first=1291
    count=34
    d=count/FPS
    record=dict(window=True,rate=1,first=first,errors=[],missing=[],dropped=0,total=count,
                unique=count,duration=d,elapsed=d,channels=2,sampleRate=RATE,samples=count*SPF,
                marks=[[first+i,i/FPS+.17,i/FPS,i/FPS] for i in range(count)])
    clock(record,first,count)
    tests={'rate':.99,'samples':count*SPF-1,'unique':count-1,'window':False,'dropped':1,'errors':['x']}
    for name,value in tests.items():
        refuse(clock,dict(record,**{name:value}),first,count)
    for column,shift in enumerate([-1,-.05,.002,.051]):
        test=deepcopy(record)
        test['marks'][16][column]+=shift
        refuse(clock,test,first,count)
    # PTSだけは正しく、壁時計も項目時計も実際より1コマ以上遅れている場合。
    test=deepcopy(record)
    for row in test['marks'][1:]:
        row[1]+=.04
        row[3]+=.04
    refuse(clock,test,first,count)
    samples=np.random.default_rng(94).normal(0.,.022,(count*SPF,2)).astype('<f4')
    samples[RATE:,0]=0.
    rows=correlate(samples,samples.copy(),first)
    check(rows[-1]['G']==1321 and rows[-1]['frames']==4 and rows[-1]['correlation']==[None,1.],'末尾の検査')
    noise=samples.copy()
    noise[-1,0]=.05
    for bad in [samples[:,::-1],np.roll(samples,1,axis=0),samples*.92,noise,samples[:-1]]:
        refuse(correlate,samples,bad,first)
    return dict(clock=len(tests)+5,sound=5)


def seek(reel):
    # 頭出しをしない復号経路で、Gの1コマと2コマの剰余、末尾、長い間隔も全画素比較する。
    a,b=reel.first,reel.last
    check(b-a>=5,'短すぎる試写')
    jobs=[(a,1,1),(a+1,1,1),(a+2,1,1),(b,1,1),(b-4,3,2),
          (a+1,5,min(90,(b-a-1)//4))]
    for g in (1290,1501,1710,2010,2266,2313,2370):
        if a<=g and g+4<=b:
            jobs.append((g,5,1))
    records=[]
    by_width={}
    for g,n,step in jobs:
        rows,_=reel.frames(g,n,step)
        for i,img in enumerate(rows):
            by_width.setdefault(img.shape[1],{})[g+i*step]=sha256(img).hexdigest()
    for width,hashes in sorted(by_width.items()):
        wanted=sorted(hashes)
        height=width*9//16
        which='+'.join(f'eq(n\\,{g-a})' for g in wanted)
        vf=(f'select={which},scale={width}:{height}:'
            'in_color_matrix=bt709:in_range=tv:out_range=pc:flags=lanczos,format=bgr24')
        data=subprocess.check_output([*FF,'-threads','3','-i',str(reel.movie),'-map','0:v:0',
             '-fps_mode','passthrough','-filter_threads','2','-vf',vf,'-f','rawvideo','-'])
        size=width*height*3
        check(len(data)==size*len(wanted),'先頭からの復号枚数')
        for i,g in enumerate(wanted):
            check(sha256(data[i*size:(i+1)*size]).hexdigest()==hashes[g],f'G{g} 頭出しと上映順の差')
            records.append(dict(G=g,width=width,sha256=hashes[g]))
    for g,n,step in [(a-1,1,1),(b,2,1),(True,1,1),(a,1,0),(a,25,1)]:
        response=reply(reel,dict(method='tools/call',params=dict(name='screen',
                       arguments=dict(g=g,count=n,step=step))))
        check(response['isError'],'レビュー範囲の制限')
    check('page=' in reel.page(b,1,1)[0]['text'],'末端の映像と音量')
    return records


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('first',type=int)
    p.add_argument('output',type=Path)
    arg=p.parse_args()
    negative=simulate()
    reel=Reel(arg.movie,arg.first)
    selected=seek(reel)
    once(arg.output,dict(negative=negative,movie=reel.signature,first=reel.first,last=reel.last,
                         reference=selected,code={q:sha(Path(__file__).with_name(q+'.py'))
                         for q in ('movie_review','projection','verify_screen')}))
    print(negative,len(selected),reel.signature[:12])
