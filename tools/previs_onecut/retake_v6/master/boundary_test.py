"""境界の180枚すべてで、実原画と撮影種別の取り違えを検出できるかを検査する。"""
from timeline import *
from continuity import compare
from gates import book


def run(stage, index):
    root = book(stage,index)
    rows = read(root/'order.json') if (root/'order.json').is_file() else None
    checked = []
    def reject(i, rec):
        try:
            compare(i,rec)
        except AssertionError:
            return
        raise AssertionError(('記録の取り違え',rec['G']))
    for i,b in enumerate(HEAD[1:-1],1):
        for g in range(b-14,b+16):
            actual=read(root/f'log/{g:04}.json')
            if rows is not None:assert rows[g-1]==actual
            compare(i,actual)
            reject(i,dict(actual,rendered=not actual['rendered']))
            if actual['rendered']:
                old_g=OLD[i]+g-b
                before=prior()[old_g-1]
                reject(i,dict(actual,input=str(plate(before['scene'],before['frame']).relative_to(BASE)),
                    input_hash=before['source'],rendered=False))
            reject(i,dict(actual,G=g+1))
            checked.append(g)
    assert len(set(checked))==180
    print(stage,len(checked),'VALID')
    dump(root/'boundary_test.json',dict(frames=checked,submitted=rows is not None,
        source=sha(HERE/'continuity.py'),code=sha(Path(__file__)),schedule=sha(HERE/'shots.json'),
        old=sha(V5/'frames.json'),order=sha(root/'order.json') if rows is not None else None))


if __name__=='__main__':run(*sys.argv[1:])
