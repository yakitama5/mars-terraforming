"""高地の主要な衝突孔。中心のX、Yと半径はkm。風化の係数と崩落方向の位相を添える。"""

BASINS = ((90.,-54.,14.1,.919,2.58), (131.,-16.,21.4,.671,-.6),
          (59.8,-40.2,17.77,.887,.23), (62.1,-67.4,5.46,.73,4.4),
          (120.1,-77.1,11.62,.839,-1.24), (81.,4.,9.1,.72,.22))
FOREGROUND = BASINS[4]


def check_flight(summary):
    """地平線と設計円を見渡し、手前の壁を越えても火口底を残す。"""
    from clock9 import check
    def continuous(d):
        return d and d==list(range(d[0],d[-1]+1))
    frames=summary['horizon']
    check(continuous(frames),'地平線が途中で切れる')
    check(summary['nearest'] in frames,'最接近の地平線')
    # 近づくときは遠、中、近の三段が一緒に見える。頭上を通るときは
    # 視線を下へ送り、空を上端に逃がして火口底と対岸を保つ。
    trio=summary['three_rims_500']
    check(continuous(trio) and len(trio)>=8,'最接近前後に三つの孔を見渡せる時間')
    low=summary['floor_visible']
    check(not summary['centre_passage'],'手前の火口の中央丘が消えた')
    check(continuous(low) and len(low)>=9 and low[0]==trio[-1]+1,'手前の環壁から底と対岸へ')
    check(low[0]<=frames[-1]<low[-1],'火口へ俯いた後に地平線が戻った')
    near=summary['wall_pass']
    check(continuous(near) and len(near)>=5 and low[0] in near,
          '前進中に南縁を追える時間')
    check(summary['northward']==list(range(2341,2349)),'上昇の最初に画面奥から後退した')
    check(summary['exit_log_step'] and summary['exit_log_step'][0]<.24,
          '上昇時の環壁の縮みが急')
