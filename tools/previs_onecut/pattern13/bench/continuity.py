"""新05〜07。実際の撮影票と別プロセスで動かした同じ手の採寸が一致するか調べる。"""
import math

from clock9 import FPS, check


def verify_cell(a,b):
    """同じ受けの面数・保証半径。親の座標変換に伴う丸めだけを許す。"""
    for obj in (a,b):
        check(obj['triangles']==sum(part['triangles'] for part in obj['parts'])>0 and
              obj['radius_mm']==min(part['radius_mm'] for part in obj['parts'])>32.,
              '開口の記録')
    # 他の小物と同じ名前を持つ留めねじには、撮影セット固有の連番が付く。
    def sort(obj):
        return sorted((part['name'].split('.')[0],part['triangles'],part['radius_mm'])
                      for part in obj['parts'])
    aa,bb=sort(a),sort(b)
    check(len(aa)==len(bb)>=16 and all(
        left[:2]==right[:2] and abs(left[2]-right[2])<.005
        for left,right in zip(aa,bb)), '撮影票と仮組み用の受けが一致しない')


def inspection_acceleration(contact):
    """掌と玉を一緒に上げる区間。等間隔の中央差分で手首の飛びを見つける。"""
    def wrist(g):
        return contact[g]["posture"]["LeftHand"]["wrist"]
    def acceleration(g):
        center=tuple(.5*(a+b) for a,b in zip(wrist(g-1),wrist(g+1)))
        return 2.*FPS**2*math.dist(center,wrist(g))
    peak,g=max((acceleration(g),g) for g in range(1765,1803))
    # この芝居で直したG1780の飛びは24.6 m/s²。変更後の10.5 m/s²を基準にする。
    check(peak<13.,f"工房 G{g} 検品する手首の飛び")
    return dict(G=g,m_s2=peak)


def verify(g,frame,measured):
    # 同じ関節の姿勢でも、異なる時刻の原画や別のテイクを混ぜない。
    a,b=frame["lens"],measured["lens"]
    check(len(a)==len(b)==4 and all(len(u)==len(v)==4 and
          all(abs(x-y)<1.e-5 for x,y in zip(u,v)) for u,v in zip(a,b)),f"工房 G{g} 玉の角度・位置")
    notes=frame["performer"]
    for hand in ("LeftHand","RightHand"):
        hem=measured['hems'][hand[0]]
        samples=frame['hem_trace_mm'][hand[0]]
        truth=measured['hem_trace_mm'][hand[0]]
        check(len(samples)==len(truth)==64 and max(math.dist(p,q) for p,q in zip(samples,truth))<.01,
              f"工房 G{g} {hand} 撮影と採寸の袖口")
        check(hem['min_mm']>=0. and hem['inside']==0 and hem['overlap']==0,
              f"工房 G{g} {hand} 手首とシャツのひだ")
        take=notes["state"][hand]
        sample=measured["posture"][hand]
        check(abs(take["scale"]-1.)<1.e-5 and math.isclose(take["scale"],sample["scale"]),
              f"工房 G{g} {hand} 腕の伸縮")
        for joint in ("elbow","wrist"):
            check(math.dist(take[joint],sample[joint])<1.e-5,f"工房 G{g} {hand} {joint} の位置")
    for side in ("L","R"):
        check(math.dist(notes["points"]["eye."+side],measured["pupils"][side])<1.e-5,
              f"工房 G{g} 瞳 {side}")
    for finger in ("thumb","index","other"):
        grip=frame["contact_mm"][finger]
        check(abs(grip-measured["grip"][finger])<.01,f"工房 G{g} {finger} 指とガラスの距離")
        # 窓辺と同じく、変形させていない指腹の重なりは半ミリまでを接触と扱う。
        check(grip>=-.5,f"工房 G{g} {finger} 指の沈み")
        if finger!="other" and g<=1985:
            check(grip<=0.,f"工房 G{g} {finger} 玉が手を離れた")
        if g>=1992:
            check(grip>0.,f"工房 G{g} {finger} 置いた玉に触れている")
    check(measured['robe']['roll']['mm']>0.,f"工房 G{g} 袖と図面の干渉")
    if 1780<=g<=1865:
        check(measured["face"]["line"]["visible"],f"工房 G{g} 検品する眼が手で隠れた")
    if 1866<=g<=2002:
        gap=measured['rag']
        for key in ('rim_mm','table_mm','sand_mm'):
            check(gap[key] is None or gap[key]>=0.,f'工房 G{g} 布と研磨台の干渉 {key}')
    if 1902<=g<=1948:
        check(-.5<=measured["rag_to_glass_mm"]<=0.,f"工房 G{g} 布の押し込み")
    if 1863<=g<=1987:
        hold=measured["pad_to_hold"]
        if 1902<=g<=1948:
            check(hold is not None,f"工房 G{g} 布と指の採寸なし")
        check(hold is None or hold["mm"]>0.,f"工房 G{g} 反対の手が布に潜った")
    if 1909<=g<=1941:
        check(frame["contact_mm"]["other"]<=0.,f"工房 G{g} 研磨中の押さえ指が浮いた")
    if g>=1950:
        tube=measured["tube"]
        check(tube["skin"]["mm"]>0. and tube["bearing_hand"]>0.,f"工房 G{g} 手と受けの干渉")
        if g>=1985:
            seat=tube["offer"]
            check(abs(tube["bearing_glass"])<.01 and seat["lateral_mm"]<.01 and seat["angle_deg"]<.01,
                  f"工房 G{g} 下受けのずれ")
