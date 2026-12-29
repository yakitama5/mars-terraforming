"""旧撮影と共通のMetalロックを取得してから景観テイクを作る。"""
from pathlib import Path
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE,OLD,OUT
sys.path.insert(0,str(BASE/'retake_v4/scene04'))
import launch04


if __name__=='__main__':
    assert os.environ['MARS_SERIAL_LOCK']==str(OLD/'cycles.lock')
    take,spec=sys.argv[1:]
    assert take.isidentifier()
    launch04.LOCAL=HERE
    launch04.work('valley',BASE/'assets/v4_retake_assets/scene02/motion01/stage.blend',
                  OUT/'basin'/take,[spec])
