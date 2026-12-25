"""Scene 2の作業原本から延長した走行を一度だけ焼き、夕景の撮影で共有する。"""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from run import OUT, BASE
import hunt
from retime import curves

OFFSET=718
DURATION=135
INPUT=BASE/'scene02/colab_bundle/scene02.blend'


def fingerprint(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def spec():
    source=OUT/'scene02_720p30_mb_v3'
    files=list(json.loads((source/'settings.json').read_text())['scripts'])
    return dict(source=fingerprint(INPUT),start=OFFSET,last=OFFSET+DURATION,
                handoff=fingerprint(source/'handoff.json'),
                scripts={k:fingerprint(HERE/k) for k in files+['running_bank.py']})


def directory():
    token=hashlib.sha256(json.dumps(spec(),sort_keys=True).encode()).hexdigest()[:16]
    return OUT/('extended_run_'+token)


def advance(sc):
    """追い上げの水平速度を維持して、縦は支持と蹴りから後段で再計算。"""
    for i,letter in enumerate('ABC'):
        root=sc.objects['Hunter '+letter]
        import stride, math
        from flight import key,curve
        arm=sc.objects[f'Armature.{i+1:03}']
        phase_start, period=arm['run_clock']
        for f in range(721,sc.frame_end+3):
            t=(stride.motion_clock(arm,f)-phase_start)*math.tau/period
            flight=max(0., (abs(math.sin(t+.12))-.74)/.26)
            side=(0.,.26,-.21)[i]
            close=0 if i!=2 else -.87+1.53*curve(f,613,122)
            key(root,f,delta_location=(side+.2*close,-.11*side+.98*close,.009+.058*flight**1.4))
        for fc in curves(root.animation_data.action):
            if fc.data_path!='location' or fc.array_index==2:
                continue
            t=OFFSET
            end=fc.evaluate(t)
            before=end-fc.evaluate(t-1)
            mean=(end-fc.evaluate(t-13))/13
            # 終端の一瞬の横揺れが長い距離にわたって累積しないよう減衰させる。
            # 追走の前半は背後へ迫り、足元を蹴る間に距離を置き直す。
            # 尾を振り下ろしても先頭の槍先と画面上で一体化させない。
            speed=((.021,.119),(.017,.118),(.019,.121))[i][fc.array_index]
            store=[]
            for n in range(1,sc.frame_end-t+18):
                w=1-np.exp(-(n-1)/8.)
                y=end+before*n+(speed-before)*(n-1-8*w)
                y+=(mean-before)*w*(1.-w)*min(n,7.)
                store.append((t+n,y))
            pts=fc.keyframe_points
            # 旧原画の露光終端は動かさない。
            last=pts[-1]
            last.interpolation='LINEAR'
            pts.insert(t+.25,end,options={'FAST'}).interpolation='LINEAR'
            for f,loc in store:
                pts.insert(f,loc,options={'FAST'}).interpolation='LINEAR'
            fc.update()


def extend_clock(sc,field):
    from flight import curve
    from flight import key
    import math
    for i in range(4):
        owner=sc.objects[f'Steppe {i}'].data.shape_keys
        for j,phase in enumerate((0.,math.pi/2)):
            block=owner.key_blocks[f'Wind {j}']
            fc=next(c for c in curves(owner.animation_data.action) if c.data_path==block.path_from_id('value'))
            start=[(t/4,fc.evaluate(t/4)) for t in range(2864,2881)]
            for f in range(724,sc.frame_end+6,4):
                key(block,f,value=.7*math.sin(f*.104+phase)+.24*math.cos(f*.23-phase))
            for f,value in start:
                key(block,f,value=value)
    # 土煙のうち、境界に露光された12個は撮影済みのワールド変換を保持する。
    for row in field['shutter']:
        for name,sample in row['dust'].items():
            ob=sc.objects[name]
            if ob.parent:
                raise ValueError(('土煙の座標変換',name))
            key(ob,row['frame'],location=sample['xyz'],scale=sample['scale'])
            ob.color[3]=sample['alpha']
            ob.keyframe_insert('color',index=3,frame=row['frame'])
    for item in field['clocks']:
        group=bpy.data.node_groups[item['group']]
        fc=next(fc for fc in curves(group.animation_data.action) if fc.data_path==item['property'])
        t=field['times']
        values=item['values']
        if max(abs(fc.evaluate(f)-v) for f,v in zip(t,values))>.0005:
            raise ValueError('草の時刻が引き渡し値と異なる')
        # 最後のベジェ補間を毎1/4コマの実測値で保持し、その後は同じ実時間で風を送る。
        x=np.arange(716.,724.125,.25)
        y=[fc.evaluate(float(f)) for f in x]
        fc.keyframe_points.clear()
        for f,v in zip(x,y,strict=True):
            fc.keyframe_points.insert(f,v,options={'FAST'}).interpolation='LINEAR'
        s=y[-1]
        for n in range(1,DURATION+10):
            s+=.32*curve(n,0,8)
            fc.keyframe_points.insert(724+n,s,options={'FAST'}).interpolation='LINEAR'
        fc.update()


def prepare():
    import fields, column, column_check, huntqa, handoff, rail, contact_audit
    from render import metal
    sc=bpy.context.scene
    if Path(bpy.data.filepath)!=INPUT:
        raise ValueError(bpy.data.filepath)
    metal(sc)
    root=directory()
    print('RUN_CACHE',root,flush=True)
    root.mkdir(exist_ok=True)
    if (root/'ready.json').exists():
        print('焼き込み済み')
        return
    state,base=handoff.read(2)
    sc['continue_to']=OFFSET+DURATION
    sc.render.fps=30
    sc.render.fps_base=1
    sc.render.resolution_x,sc.render.resolution_y=1280,720
    sc.render.resolution_percentage=100
    fields.far_sward(sc)
    sc['sward_prepared']=True
    hunt.build(sc)
    rail.extend(sc)
    extend_clock(sc,state['field_evaluated'])
    sc.frame_set(718)
    sc['measurements']=json.dumps(column.SHAPES)
    bank=root/'chase.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(bank),copy=True,compress=False,relative_remap=True)
    print('RUN_BAKED',flush=True)
    column_check.inspect(sc,root)
    if not contact_audit.measure(root):
        raise RuntimeError('地表と足底の接点に異常')
    huntqa.scan(sc,root,False)
    sc.frame_set(718)
    rail.envelope(sc,root)
    report=json.loads((root/'camera.json').read_text())
    if report['hits'] or report['axial_mm']>.1 or report['wrist_mm']>.1:
        raise ValueError('握りの検査 '+str(report['hits'][:3]))
    import overlap03
    overlap03.verify(root,state,root)
    (root/'ready.json').write_text(json.dumps(dict(source=spec(),bank=fingerprint(bank)),indent=2))
    print('RUN_READY',root,flush=True)


if __name__=='__main__':
    prepare()
