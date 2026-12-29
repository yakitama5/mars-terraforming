"""人物が机の前にいる時刻は変形後の形状と接触を、退避後は非表示を照合。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from timeline import *
from knuckle40.audit import check
def validate(take):
    dest=OUT/'scene04'/take
    first=OUT/'scene04/masterV6_01/frames'
    manifest=dest/'recipe.json'
    recipe=read(manifest)
    for path,digest in recipe['sources'].items():assert sha(BASE/path)==digest,path
    records={}
    on=off=0
    for p in sorted(dest.glob('*/*.json')):
        if not p.stem.isdecimal():continue
        row=read(p)
        if 'output_frame' not in row:continue
        assert check(p) and sha(manifest)==row['recipe']
        f=row['output_frame']
        data=read(first/f'{f:04}.json')
        assert data['room']==row['room'] and f==int(p.stem)
        if p.parent.name=='frames':
            assert data['camera']==row['camera'] and data['lights']==row['lights']
        if not all(row['room'][1:3]):
            assert row['outside40']==dict(actor=row['room'][1],props=row['room'][2])
            off+=1
        else:on+=1
        records[p.relative_to(dest).as_posix()]=sha(p)
    assert on+off==len(list((dest/'frames').glob('*.json')))+sum(1 for k in records if not k.startswith('frames/'))
    assert on>0
    dump(dest/'touch.json',dict(visible=on,hidden=off,files=records,recipe=sha(manifest),audit=sha(SRC/'knuckle40/audit.py')))
    print('手と机',on,'退避',off,len(records))
if __name__=='__main__':validate(sys.argv[1])
