"""非描画。原型の監査と撮影対象の監査を同じ評価グラフで順に照合する。"""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'pressure65/test.py'
start,tail=source.read_text().split('    from thought64 import gesture\n')
rest=tail[tail.index('    raise Done()'):]
test="""
    from still67 import compare_pose
    from pressure65 import load
    from turnback09 import ROOT
    import frame04
    compare_pose.install(sh)
    load.install(sh)
    rows=[]
    dates=sorted(int(p.stem)/32 for p in (ROOT/'motion12').glob('0*.npz'))
    for f in dates:
        at(f)
        previous=frame04.mesh_probe(sh,f)
        assert previous is not None
        row=fingers.measure(sh)
        audit.verify(row)
        result=sh.pose_comparison
        if f<157:
            assert result['changed']>0 and result['original']!=result['revised']
        rows.append(dict(frame=f,base=previous,probe=result,actual=row))
        print('VERIFIED baseline+revision',f,flush=True)
    dump(OUT/'probes.json',dict(rows=rows,version=sha(Path(compare_pose.__file__))))
"""
modified=start.replace('OUT=check.OUT/"pressure65"','OUT=check.OUT/"still67"')+test+rest
exec(compile(modified,str(source),'exec'),dict(__file__=str(source),__name__='__main__'))
