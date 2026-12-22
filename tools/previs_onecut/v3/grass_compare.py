"""Scene 2の草の照りを陰影込みで照合する。入力は同じ時刻のPNG。"""
import json
import subprocess
import sys

import numpy as np
from encode import command,digest
from run import OUT,HERE


def measure(path):
    raw=subprocess.check_output(command('-i',path,'-vf','scale=320:180','-f','rawvideo','-pix_fmt','gray','-'))
    v=np.frombuffer(raw,'uint8').reshape(3,60,320).astype(float)
    return dict(sha256=digest(path),mean=float(v.mean()),bands=v.mean(axis=(1,2)).tolist(),
                contrast=v.std(axis=(1,2)).tolist())


def compare(reference,take):
    delta=np.abs(np.subtract(reference['bands'],take['bands']))
    contrast=np.abs(np.subtract(reference['contrast'],take['contrast']))
    return dict(max_delta=float(delta.max()),max_contrast_delta=float(contrast.max()),
                ok=bool(delta.max()<=4 and contrast.max()<=5))


def check_one(folder,frame):
    """前倒しで撮る照明確認用の原画も本編と全く同じ条件で照合する。"""
    frame='%04d'%frame
    samples=json.loads((HERE/'scene02'/'design_plan_v3.json').read_text())['field_light']['samples']
    if frame not in samples:
        return
    sample=measure(folder/(frame+'.png'))
    result=compare(samples[frame],sample)
    print('FIELD_CHECK',frame,result,flush=True)
    if not result['ok']:
        report=dict(frame=frame,verdict='FAIL',sample=sample,**result)
        (folder/'light_failure.json').write_text(json.dumps(report,indent=2))
        raise ValueError('草原の影が審査基準から外れた '+frame)


def inspect(folder):
    design=json.loads((HERE/'scene02'/'design_plan_v3.json').read_text())
    references=design['field_light']['samples']
    cfg=json.loads((folder/'settings.json').read_text())
    rows=[]
    for frame,ref in references.items():
        if cfg['mode']=='preview' and int(frame)%2==0:
            continue
        path=folder/(frame+'.png')
        take=measure(path)
        if take['sha256']!=json.loads(path.with_suffix('.json').read_text())['sha256']:
            raise ValueError('原画の差し替え '+frame)
        rows.append(dict(frame=int(frame),sample=take,**compare(ref,take)))
    if len(rows)<6:
        raise ValueError('検査対象不足')
    errors=[r['frame'] for r in rows if not r['ok']]
    report=dict(reference=design['field_light']['reference'],verdict='FAIL' if errors else 'PASS',
                errors=errors,rows=rows)
    (folder/'field_light.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    for r in rows:
        print(r['frame'],r['ok'],round(r['max_delta'],2),round(r['max_contrast_delta'],2))
    if errors:
        raise ValueError('草と照明の照合に失敗 '+str(errors))


if __name__=='__main__':
    inspect(OUT/sys.argv[1])
