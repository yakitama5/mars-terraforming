"""窓の開口、鏡筒内の光路、瞳と指の別計測を実際の露光と照合。"""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import folder, check, inside, load, once, sha


def verify(g,card,room):
    # 同じビルドで計測した本メッシュの値を使う。照度や現像結果の合否は含めない。
    for field in ('objective','pupil','player','sample','axis','barrel','moon_pixel'):
        check(card[field]==room[field],f'窓 G{g} 立体計測と露光の差 {field}')
    if 2038<=g<=2112:
        for field in ('sky','behind_objective'):
            check(room[field]==[None]*9,f'窓 G{g} 月と対物の背景 {field}')
    if g>=2110:
        path=room['optical_path']
        check(card['optical_path']==path and path['rays']==17 and not path['obstructions'],
              f'窓 G{g} 光軸と開口')
    if 2217<=g<=2239:
        eye=room['visible_eye']
        check(eye and 0<eye['pupil']<=eye['iris']<=eye['globe'],f'窓 G{g} 離れる瞳')
    sample=room['sample']
    for field in ('tube_mm','camera_mm','R_cuff_mm','L_cuff_mm'):
        check(sample[field]>0.,f'窓 G{g} 接触 {field}')
    for side in ('LeftHand','RightHand'):
        check(abs(room['player'][side]['scale']-1.)<1e-5,f'窓 G{g} 腕の伸縮 {side}')
    check(min(r['min_mm'] for r in sample['grip'].values())>=-.5,f'窓 G{g} 指腹の圧縮')
    if 2216<=g<=2240:
        check(sample['grip']['drawtube']['min_mm']>0.,f'窓 G{g} 金具から離れた指')
    if 2135<=g<=2208:
        check(offset(room)<.01,f'窓 G{g} 観測中の瞳')


def offset(room):
    # 第3軸は接眼部から眼球までの距離。
    return math.hypot(*room['player']['pupil_mm'][:2])


def run(root,path):
    cards=load(path)
    measured=range(2011,2261)
    records={}
    for g in measured:
        source=inside(root,f'camera/{g}.json')
        item=load(source)
        check(item['G']==item['F']==g,g)
        verify(g,item['camera'],cards[str(g)])
        records[str(g)]=sha(source)
    def limits(fn,span=measured):
        points=[(fn(cards[str(g)]),g) for g in span]
        return dict(minimum=min(points),maximum=max(points))
    clearance={k:limits(lambda d:d['sample'][k]) for k in
               ('tube_mm','camera_mm','R_cuff_mm','L_cuff_mm')}
    grip={k:limits(lambda d:d['sample']['grip'][k]['min_mm']) for k in ('drawtube','lever')}
    return dict(take=sha(root/'take.json'),survey=sha(path),receipts=records,
                sky=dict(G=[2038,2112],rays=9),optic=dict(G=[2110,2260],rays=17),
                clearance_mm=clearance,grip_mm=grip,
                pupil_mm=limits(offset,range(2135,2209)),
                pupil_samples=limits(lambda d:d['visible_eye']['pupil'],range(2217,2240)),
                release_mm=limits(lambda d:d['sample']['grip']['drawtube']['min_mm'],
                                  range(2216,2241)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('take')
    parser.add_argument('survey')
    args=parser.parse_args()
    root=folder('Window',args.take)
    report=run(root,inside(folder('Window',args.survey),'theatre.json'))
    once(inside(root,'optical_check.json'),report)
    print(len(report['receipts']),report['pupil_mm'],report['release_mm'])
