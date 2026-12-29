"""CPU検査。新姿勢での接触・曲線と、原型92点の照合を両立する。"""
from pathlib import Path
src=Path(__file__).resolve().parents[1]
fixture=src/'thought64/test.py'
prefix,tail=fixture.read_text().split('    def inspect(f):')
check="""
    from opposition77 import angles,thumb
    from fingers76 import grip
    from pressure65 import load
    from still67 import compare_pose
    from thenar75 import tissue
    from turnback09 import ROOT
    import frame04
    thumb.position()
    compare_pose.install(sh)
    load.install(sh)
    grip.install(sh)
    tissue.install(sh)
    dates=set(int(p.stem)/32 for p in (ROOT/'motion12').glob('0*.npz'))
    rows=[]
    tracked=[]
    samples={}
    for f in sorted(dates|set(range(80,162))|set(np.arange(129.25,139.,.5).tolist())):
        at(f)
        if f in dates:
            comparison=frame04.mesh_probe(sh,f)
            assert comparison is not None
            actual=fingers.measure(sh)
            audit.verify(actual)
            marker=sh.pose_comparison
            if f<157:assert marker['original']!=marker['revised']==marker['restored']
            rows.append(dict(frame=f,base=comparison,probe=marker,actual=actual))
            print('BOTH',f,flush=True)
        if f<=161:
            x,_,gaps,trees=sample(body,sh,fingers,groups,parts,Matrix.Identity(4))
            hits=gaps_check(x,parts,trees)
            assert not hits,(f,hits)
            note=dict(frame=f,gaps=gaps,hits=hits)
            if f in [110,120]:
                data=screen(x,tag,parts,trees,OUT.parent/f'scene04/still67A3/frames/{int(f):04}.json')
                note['screen']=data
                print('PROFILE',f,data,flush=True)
                assert data['gap_px']>1.,data
            if f==int(f):
                for j in (1,2,3):
                    mat=rig.matrix_world@rig.pose.bones[f'L_Thumb{j}'].matrix
                    samples.setdefault(str(j),[]).append(list(mat.to_quaternion()))
            tracked.append(note)
    measures={k:angles.angular_trace(v,30)for k,v in samples.items()}
    print('BENDS',measures,flush=True)
    dump(OUT/'probes.json',dict(rows=rows,checks=tracked,joint_angles=measures,version=sha(Path(compare_pose.__file__)),
        signatures={m.__name__:sha(Path(m.__file__))for m in (angles,thumb,grip,load,tissue)}))
"""
modified=prefix.replace('OUT=check.OUT/"thought64"','OUT=check.OUT/"opposition77"')+check+tail[tail.index('    raise Done()'):]
exec(compile(modified,str(fixture),'exec'),dict(__file__=str(fixture),__name__='__main__'))
