"""shoot.pyのpreset 7入口。撮影に使う新旧両方の入力を確認する。"""
if __package__:
    from .ready08 import await_input as verify08
else:
    from ready08 import await_input as verify08


import json
import time
from pathlib import Path

def await_input(timeout=240):
    here=Path(__file__).resolve().parent
    folder=here.parents[1]/'assets/v6_retake_assets/scene04/motion07'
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
        raise ValueError('motion07: invalid contact sequence')
    line=[r['guide_mm']for r in rows if 269<=r['f']<=307.5]
    if len(line)!=393 or min(line)<.015 or max(line)>.14:raise ValueError('motion07: guide')
    for key in ('guide04.py','guide_blade.py','candidate.py','rehearsal.py','fingertip.py','turnback.py'):
        if (here/key).read_bytes()!=(folder/key).read_bytes():raise ValueError(key)
    for f in (120,230,270,290,307,307.5,312,315,325,350):
        if not (folder/f'{int(f*32):07}.npz').is_file():raise ValueError(f)
    verify08(timeout)
    print('VERIFIED motion07',len(rows),len(line),min(line),max(line),flush=True)

if __name__=='__main__':await_input()
