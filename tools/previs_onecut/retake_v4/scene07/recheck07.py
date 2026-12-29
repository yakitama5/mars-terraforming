from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""本番の再起動で全時刻を実セットから測り直す。比較処理は撮影コードと分離。"""
from shoot07_local import *
import camera_c1 as c1
def check(folder):
    accepted=CACHE/'still01'
    shot=Stage(folder,True)
    prepare(shot)
    reference=read(accepted/'source.json')
    oracle=read(folder/'source.json')
    assert set(oracle['source'])-set(reference['source'])=={version(Path(__file__).resolve())}
    oracle['source'].pop(version(Path(__file__).resolve()))
    assert oracle==reference
    reference=sha(accepted/'source.json')
    for k in ['guard/channels.json','entry.json','membership.json','breathing.json']:
        assert sha(folder/k)==sha(accepted/k)
    trace={p['frame']:p for p in read(CACHE/'motion04/trace.json')['samples']}
    rows=[];approved=[]
    for f in range(561):
        state=apply(shot,f,'main')
        state['setting']=profile(shot,f,'main')
        state['view']=capture(shot,f,state)
        digest=c1.fingerprint(state)
        view=c1.fingerprint(state['view'])
        assert all(trace[f][k]==v for k,v in state['view']['camera'].items())
        path=accepted/f'main/{f:04}.json'
        record=dict(f=f,G=F0+f,state=digest,view=view)
        if path.exists():
            row=read(path)
            assert row['state_sha']==digest and row['after_sha']==view and row['source']==reference,(f,[k for k,v in state.items()if v!=row['state'][k]])
            assert row['mode']==row['group']=='main'and row['frame']==f and row['G']==F0+f and row['exposure']==[f-.25,f+.25]
            record['accepted']=row['sha256'];approved.append(f)
        rows.append(record)
        if f%50==0:print('REPLAY',f,len(approved),flush=True)
    assert len(approved)==382
    seal(folder/'evaluated.json',dict(source=reference,accepted=approved,rows=rows,script=sha(Path(__file__))))
    matrix={}
    for t in [559.,559.75,559.875,560.,560.125,560.25,560.5,561.]:
        shot.sc.frame_set(int(t),subframe=t-int(t))
        bpy.context.view_layer.update()
        actual=camera_trace.sample(shot.sc,t,0,F0)
        assert all(trace[t][k]==v for k,v in actual.items()),t
        dg=bpy.context.evaluated_depsgraph_get()
        root=shot.ship.pilot.evaluated_get(dg)
        transforms={o.name:mat(o.evaluated_get(dg).matrix_world)for o in shot.layers[1].objects}
        pilot={pb.name:mat(root.matrix_world@pb.matrix)for pb in root.pose.bones}
        matrix[str(t)]=dict(f=t,objects=transforms,bones=pilot,camera=actual)
    # 終端は暗転、次の場面なし。C1への書換えを加えず、末尾線形キーの左右実接線を別々に保存。
    terminal=c1.measured(c1.controls(shot.cam),560.,.125,30,trace[560])
    dump(folder/'terminal.json',dict(samples=matrix,terminal=terminal,reference=trace[560]))
    print('VERIFIED terminal',len(transforms),len(pilot),terminal['delta'],flush=True)
if __name__=='__main__':check(start()[0])
