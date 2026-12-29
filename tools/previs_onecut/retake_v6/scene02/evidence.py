"""nanolize の実キットで、上下動、画面内移動、材質ごとの露出、肩と柄の相対運動を二重検査。"""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1]))
import nanokit
hashes=nanokit.enable()
import proofs
from people import routing


def read(p):return json.loads(p.read_text())


def run(name):
    root=nanokit.OUT/'scene02'/name
    out=root/'qa'
    out.mkdir(exist_ok=True)
    data=dict(commit=nanokit.PIN,sources={k:hashes[k]for k in ('proofs.py','telemetry.py','people/routing.py')})
    if name.startswith('oat'):
        tr={r['frame']:r['position'][2]for r in read(root/'trajectory.json')['rows']}
        damped={}
        end=read(root/'steps.json')['fixed_range'][1]
        for f in read(root/'steps.json')['frames']:
            y=[(tr[f+i/8]-tr[f])*1000 for i in range(121)if f+i/8<=end]
            if len(y)<60:continue
            r=proofs.ringdown(y,240,keep=False)
            damped[f]={k:v for k,v in r.items() if k in ('hz','hz_damped','zeta','decay','r2','says','one_mode','decrement')}
        data['vertical_mm_240Hz']=damped
    else:
        data['figure_route']=routing.route(dict(action='hand',visible=['skin','fingers'],px=2160),frames=724,fps=30)
    boxes={'tree':[.09,.04,.30,.38],'center':[.32,.14,.68,.86],'right':[.66,.1,.98,.65]}
    paths=sorted(p for p in (root/'frames').glob('*.png')if p.with_suffix('.json').exists())
    data.update(boxes=boxes,shift_px={},regions={})
    prev=None
    for path in paths:
        f=int(path.stem)
        cur=np.asarray(Image.open(path).convert('L'),dtype=float)
        h,w=cur.shape
        data['shift_px'][f]={}
        data['regions'][f]={}
        for k,(l,t,r,b)in boxes.items():
            s=np.s_[round(t*h):round(b*h),round(l*w):round(r*w)]
            a=cur[s]
            if prev and prev[0]==f-1:data['shift_px'][f][k]=proofs.shift(prev[1][s],a)
            data['regions'][f][k]=[np.mean(a),np.std(a),np.mean(a<=5),np.mean(a>=249)]
        prev=(f,cur)
    if (root/'grip.json').exists():
        seq=read(root/'grip.json')
        if isinstance(seq,dict):seq=seq['rows']
        held=[r for r in seq if r['frame']<687]
        channels=type('Channels',(dict,),{'rate':30})()
        table=[]
        for k,lo,hi,unit in [('hits',0,0,'pairs'),('slip_mm',0,.5,'mm'),('gap_mm',0,.5,'mm'),('wrist_from_rest_deg',0,90,'deg')]:
            channels[k]=[r[k]for r in held]
            table.append(dict(channel=k,measure='absmax',between=[lo,hi],unit=unit))
        data['hold']=proofs.ranges(channels,table,keep=False)
    (out/'nanolize.json').write_text(json.dumps(data,indent=2,default=float,allow_nan=False))
    print(name,data.get('vertical_mm_240Hz',{}).get(397),data.get('hold',{}).get('ok'))


if __name__=='__main__':
    for item in sys.argv[1:]:run(item)
