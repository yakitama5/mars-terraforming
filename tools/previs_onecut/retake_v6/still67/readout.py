"""原型に対する照合とは別に、撮影した左手と体の照合を記録する。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from timeline import *
from knuckle40.audit import verify


def check(take):
    src=OUT/('opposition77' if take.startswith('still79') else 'still67')/'probes.json'
    if take.startswith(('still83','still86')):
        src=OUT/'rest81/contact84.json'
    proof=read(src)
    assert proof['version']==sha(SRC/'still67/compare_pose.py')
    for key,value in proof.get('signatures',{}).items():
        assert value==sha(SRC/(key.replace('.','/')+'.py'))
    poses={item['frame']:item for item in proof['rows']}
    assert list(poses)==sorted(int(f.stem)/32 for f in (OUT/'scene04/motion12').glob('0*.npz'))
    dst=OUT/'scene04'/take
    summary=read(dst/'touch.json')
    records=[]
    for file,signature in summary['files'].items():
        path=dst/file
        assert sha(path)==signature
        raw=read(path)
        f=raw['frame']
        if not all(raw['room'][1:3]):continue
        if f not in poses:
            assert raw['mesh_error_mm']is None
            continue
        assert 'mesh_error_mm'in raw and verify(raw['knuckle40'])
        state=raw['mesh_error_mm']
        assert state['xyz']<=.010 and max(state[k]for k in ('pen','rule','band'))<=.001
        record=dict(file=file,frame=f,original_mm=state)
        if f<157:
            marker=raw['thought64']
            assert marker['frame']==f and marker['count']==111079
            assert marker['original']!=marker['revised']==marker['restored']
            assert 0<marker['changed']<5000
            record['changed']=marker['changed']
            record['cpu_match']=poses[f]['probe']['revised']==marker['revised']
            assert record['cpu_match'],(file,marker['revised'],poses[f]['probe']['revised'])
        else:
            assert 'thought64'not in raw
        records.append(record)
    changed=[r for r in records if 'changed'in r]
    assert changed
    if len(summary['files'])>400:
        assert [r['frame']for r in changed]==[f for f in poses if f<157]
    dump(dst/'anatomy.json',dict(input=sha(src),audit=sha(dst/'touch.json'),results=records))
    print('照合',len(records),'運指の切替と復元',len(changed),'非描画と全頂点同一',sum(r['cpu_match']for r in changed))

if __name__=='__main__':check(sys.argv[1])
