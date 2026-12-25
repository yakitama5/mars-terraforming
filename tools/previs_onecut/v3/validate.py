"""出力ゲートの整合検査。審査を代替しない。"""
import json
from pathlib import Path
import sys


STORYBOARD = (4,6,3,5,4,3,6)


def verify(history, stages=('stills','motion')):
    scene = history.get('scene')
    if scene is not None and scene not in range(1,8):
        raise ValueError(scene)
    for kind in stages:
        items = history[kind]
        if not 1 <= len(items) <= 50:
            raise ValueError(kind)
        fails = 0
        for i,item in enumerate(items,1):
            if item['iteration']!=i:
                raise ValueError(f'{kind}: {i}')
            if fails==5:
                if not item.get('redesign'):
                    raise ValueError('構造変更と資料の再調査が必要')
                fails=0
            if item['verdict']=='PASS':
                if not item['cuts'] or set(item['cuts'])!={'PASS'}:
                    raise ValueError('未合格カット')
                if scene and len(item['cuts'])!=STORYBOARD[scene-1]:
                    raise ValueError('絵コンテv5の審査カット数と不一致')
                fails = 0
            else:
                fails += 1
        if items[-1]['verdict']!='PASS' or items[-1].get('superseded'):
            raise ValueError(f'{kind} 未合格')


if __name__=='__main__':
    verify(json.loads((Path(__file__).parent/sys.argv[1]/'review.json').read_text()))
