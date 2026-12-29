"""旧版での代替撮影を防ぐ。入力が揃うまで最長4分、CPU検査完了を待つ。"""
import json
import time
import hashlib
from pathlib import Path

def await_input(timeout=240):
    here=Path(__file__).resolve().parent
    folder=here.parents[1]/'assets/v6_retake_assets/scene04/motion09'
    path=folder/'report.json'
    stop=time.monotonic()+timeout
    while True:
        try:
            rows=json.loads(path.read_text())
            break
        except (FileNotFoundError,json.JSONDecodeError):
            if time.monotonic()>=stop:raise TimeoutError(path)
            time.sleep(2.)
    if len(rows)!=1610 or any(r['issues'] or any(r['inside'].values())for r in rows):
        raise ValueError('motion09: invalid contact sequence')
    if any(hits for r in rows if 247<=r['f']<=320 for hits,d in r['free09'].values()):
        raise ValueError('motion09: crossed fingers')
    line=[r['guide_mm']for r in rows if 269<=r['f']<=307.5]
    if len(line)!=393 or min(line)<.015 or max(line)>.14:raise ValueError('motion09: guide')
    for key in ('guide04.py','guide_blade.py','repose08.py','candidate.py','rehearsal.py','fingertip.py','turnback09.py','acting09.py','release09.py'):
        if (here/key).read_bytes()!=(folder/key).read_bytes():raise ValueError(key)
    for key,digest in json.loads((here/'input09.json').read_text()).items():
        source=folder.parent/key
        if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError(key)
    for f in (110,120,130,230,270,280,285,286,287,290,307,307.5,312,315,318,325,350,360,365):
        if not (folder/f'{int(f*32):07}.npz').is_file():raise ValueError(f)
    print('VERIFIED motion09',len(rows),len(line),min(line),max(line),flush=True)

if __name__=='__main__':await_input()
