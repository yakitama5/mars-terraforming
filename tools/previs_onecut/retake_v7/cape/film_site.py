"""実寸の配置とプログラムのハッシュを確認し、書斎と発射を別々に初期化。"""
from pathlib import Path
import json
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE,OLD,OUT
sys.path.insert(0,str(BASE/'retake_v4/scene04'))
import launch04
from basis04 import sha

MASTER=BASE/'assets/v4_retake_assets/scene03/motion01/land.blend'


def frames(spec):
    for part in spec.split(','):
        a,b=map(int,(part.split('..')+[part])[:2])
        assert 1872<=a<=b<=2028
        yield from range(a,b+1)


if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(OLD/'cycles.lock')
    take,spec=sys.argv[1:]
    assert take.isidentifier()
    launch04.LOCAL=HERE
    folder=OUT/'cape'/take
    folder.mkdir(parents=True,exist_ok=True)
    inputs={k:sha(HERE/k) for k in ('recede.py','quay.py','marine.py','film_site.py')}
    identity=folder/'settings.json'
    if identity.is_file():
        assert json.loads(identity.read_text())==inputs
    else:
        identity.write_text(json.dumps(inputs,indent=2)+'\n')
    for s,offset,stop in ((4,1384,1933),(5,1933,2028)):
        sub=folder/f'S{s}'
        todo=[]
        for g in frames(spec):
            if offset<g<=stop:
                f=g-offset
                record=sub/f'frames/{f:04}.json'
                if record.is_file():
                    row=json.loads(record.read_text())
                    assert row['quay']['K']==636+g-1933 and row['sha256']==sha(record.with_suffix('.png'))
                else:
                    todo.append(str(f))
        if todo:
            launch04.work('recede',MASTER,sub,[str(s),'frames:'+','.join(todo)])
