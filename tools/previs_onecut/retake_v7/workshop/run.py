"""tools/previs_onecut から retake_v6/serial.py 経由で撮影する。"""
from pathlib import Path
import hashlib
import json
import os
import re
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ASSETS = BASE/'assets'
REF = ASSETS/'v6_retake_assets'
STORE = ASSETS/'v7_retake_assets/workshop'


def main(take, shots):
    if os.environ.get('MARS_SERIAL_LOCK') != str(REF/'cycles.lock'):
        raise RuntimeError('GPU の排他が必要です')
    if not take.isidentifier() or not re.fullmatch(r'(frames|jaw|rear):[0-9.,]+(;'
                                                  r'(frames|jaw|rear):[0-9.,]+)*', shots):
        raise ValueError((take, shots))
    dest = STORE/take
    dest.mkdir(parents=True, exist_ok=True)
    receipt = dest/'rig.json'
    sources = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
               for p in [HERE/'run.py', HERE/'capture.py', HERE/'chin_support.py', HERE/'skin_bounce.py']}
    if receipt.exists():
        if json.loads(receipt.read_text()) != sources:
            raise ValueError('手首・運指の設定が異なるため別名で撮影してください')
    else:
        receipt.write_text(json.dumps(sources, indent=2)+'\n')
    sys.path.insert(0, str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('capture', source, dest, ['7', shots])


if __name__=='__main__':
    main(*sys.argv[1:])
