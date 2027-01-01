"""窓の開口、鏡筒内の光路、瞳と指の別計測を実際の露光と照合。"""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from schedule import folder, check, inside, load, once, sha


def moon_margin(card):
    """壁に遮られない月が、上映枠からもはみ出さないか別に確かめる。単位は720pの画素。"""
    shot=card['exposure']
    check(shot['type']=='PERSP' and shot['shift']==[0.,0.],'窓の撮影機')
    axis=card['moon']
    length=math.hypot(*axis)
    check(length>0.,'月への方向')
    x,y,z=axis=tuple(v/length for v in axis)
    d=math.hypot(x,y)
    right=(y/d,-x/d,0.) if d else (1.,0.,0.)
    rx,ry,_=right
    up=(-z*ry,z*rx,x*ry-y*rx)
    ex=shot['matrix']
    f=1280.*shot['focal']/shot['sensor']
    def project(direction):
        a,b,c=(sum(ex[j][i]*direction[j] for j in range(3)) for i in range(3))
        check(c<0.,'月を背にした撮影機')
        return 640.-a*f/c,360.+b*f/c
    check(math.dist(project(axis),card['moon_pixel'][:2])<.02,'月の投影中心')
    margin=360.
    for n in range(64):
        t=n*math.tau/64
        point=[v+math.tan(.055)*(math.cos(t)*a+math.sin(t)*b)
               for v,a,b in zip(axis,right,up)]
        u,v=project(point)
        margin=min(margin,u,v,1280.-u,720.-v)
    return round(margin,3)


def pad_rounding(sample,survey):
    """手を離した後の指別の距離のみ、出力の最終桁で1 µmの丸め差を認める。"""
    grip=sample['grip']['drawtube']
    target=survey['grip']['drawtube']
    if grip['min_mm']<=1. or target['min_mm']<=1.:
        return None
    measured,reference=grip['pad_mm'],target['pad_mm']
    if measured.keys()!=reference.keys():
        return None
    fixed={**grip,'pad_mm':reference}
    if {**sample,'grip':{**sample['grip'],'drawtube':fixed}}!=survey:
        return None
    delta={k:round(1000.*(measured[k]-v),6) for k,v in reference.items() if measured[k]!=v}
    if any(abs(x)>1. for x in delta.values()):
        return None
    return delta


def verify(g,card,room,last=2112,rounding=None):
    # 同じビルドで計測した本メッシュの値を使う。照度や現像結果の合否は含めない。
    for field in ('objective','pupil','player','sample','axis','barrel','moon_pixel'):
        if field=='sample' and g>=2232 and card[field]!=room[field] and rounding is not None:
            delta=pad_rounding(card[field],room[field])
            if delta:
                rounding[g]=delta
                continue
        check(card[field]==room[field],f'窓 G{g} 立体計測と露光の差 {field}')
    if 2038<=g<=last:
        for field in ('sky','behind_objective'):
            check(room[field]==[None]*9,f'窓 G{g} 月と対物の背景 {field}')
        check(room['player']['look_error_deg']<.05,f'窓 G{g} 視線が目標に届かない')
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


def advance(radii):
    """接眼環の投影半径の伸びと、その1コマごとの変化を調べる。"""
    steps={g:100.*(radii[g]/radii[g-1]-1.) for g in range(2242,2260)}
    change=max((abs(steps[g]-steps[g-1]),g) for g in range(2243,2260))
    check(min(steps.values())>3. and max(steps.values())<16.,'接眼部へ入る速度')
    check(change[0]<2.5,f'接眼部へ入る速度の段差 G{change[1]}')
    return dict(percent=steps,max_delta_points=change)


def jamb_x(shot):
    """奥側の開口を包む範囲の左端。厚み方向の欠けと施工のばらつきを含む。"""
    # bench.masonry.arch と window.lookout.stage の位置と向き。
    # 採寸を撮影コードから独立させるため、開口の半幅に1 cm、厚みに32 mmの余裕を取る。
    radius=.72*1.653
    x=2.849+(.4-radius)/math.sqrt(2.)
    y=1.321+(.4+radius)/math.sqrt(2.)
    ex=shot['matrix']
    f=1280.*shot['focal']/shot['sensor']
    left=[]
    for z in (.84,2.89):
        ray=[v-ex[j][3] for j,v in enumerate((x,y,z))]
        a,b,c=(sum(ex[j][i]*ray[j] for j in range(3)) for i in range(3))
        check(c<0.,'窓の出口を見通せない')
        left.append(640.-a*f/c)
    return min(left)


def wall_width(g,shots):
    """アーチが退出する3コマ、戻り始めの1コマだけ、石枠より左を検査する。"""
    if 2157<=g<=2236:
        return 1280
    exposure=shots[g]
    x=jamb_x(exposure)
    # 開閉時間内の横移動と、遠方の点に対する錯乱円の半径。単位は上映時の画素。
    speed=max(abs(jamb_x(shots[k])-x) for k in (g-1,g+1))
    f=exposure['focal']
    radius=640.*f*f/(exposure['sensor']*exposure['stop']*(1000.*exposure['focus']-f))
    width=min(1280,math.floor(x-.5*exposure['shutter']*speed-radius))
    check(width>0,f'窓 G{g} 壁の見える範囲がない')
    return width


def backdrop(histogram,g,width=1280):
    """窓のない南壁が背後に来る区間。透明面の合計を面積換算で測る。"""
    check(0<width<=1280 and len(histogram)==256 and sum(histogram)==720*width,f'窓 G{g} 原画のアルファ')
    missing=sum((255-i)*n for i,n in enumerate(histogram))/255.
    check(missing<1.,f'窓 G{g} 壁の抜け {missing:.2f}px')
    return round(missing,4)


def adjustment(cards):
    """送りねじの動きが指と連動し、接眼から筒内へ移る前に止まるか。"""
    take,crest,lock=2178,2196,2208
    def measure(g):
        return cards[str(g)]['sample']
    def travel(g):
        return measure(g)['travel_mm']
    def angle(g):
        return measure(g)['drive_deg']
    check(abs(angle(take))<1.e-4 and angle(crest)<-18.,'窓 合焦環の初動')
    check(-18.<angle(lock)<-8. and abs(travel(lock))<1.e-4,'窓 送りねじの停止位置')
    check(3.<travel(crest)-travel(take)<4.,'窓 合焦の送り幅')
    pitch=(travel(crest)-travel(take))/(angle(crest)-angle(take))
    # 独立に測った掌の軸を環と比較し、送り音だけ鳴って手が滑る場合も落とす。
    def phase(g):
        return measure(g)['grip_angle']-angle(g)
    slip=max(abs(math.remainder(phase(g)-phase(take),360.)) for g in range(take,lock+1))
    check(slip<.01,'窓 右手と合焦環の滑り')
    for g in range(take,2261):
        check(abs(pitch*(angle(g)-angle(lock))-travel(g))<.00015,f'窓 G{g} 環と接眼筒のずれ')
        if g<=lock:
            fingers=measure(g)['grip']['drawtube']
            check(-.5<=fingers['min_mm']<=0.,f'窓 G{g} 合焦中の指')
            for name in ('thumb','index'):
                check(-.5<=fingers['pad_mm'][name]<=0.,f'窓 G{g} 合焦環に接する {name}')
        if g<lock:
            delta=angle(g+1)-angle(g)
            check(0.<(delta if g>=crest else -delta)<3.1,f'窓 G{g} 送りの逆転')
        else:
            check(abs(angle(g)-angle(lock))<1.e-4 and abs(travel(g))<1.e-4,f'窓 G{g} 接眼部が動いた')
    before=cards[str(crest)]['player']['blink']['R']
    after=cards[str(lock+3)]['player']['blink']['R']
    check(before-after>.16 and after<.12,'窓 合焦に応じて右眼が開かない')
    return dict(G=[take,crest,lock],slip_deg=slip,drive_deg=[angle(g) for g in (take,crest,lock)],
                travel_mm=[travel(g) for g in (take,crest,lock)],blink_right=[before,after])


def run(root,path,last=2112):
    cards=load(path)
    measured=range(2011,2261)
    records={}
    margins={}
    wall={}
    opening={}
    shots={g:load(inside(root,f'camera/{g}.json'))['camera']['exposure']
           for g in (2153,2154,2155,2156,2157,2236,2237,2238)} if last>2112 else {}
    radii={}
    rounding={}
    for g in measured:
        source=inside(root,f'camera/{g}.json')
        item=load(source)
        check(item['G']==item['F']==g,g)
        verify(g,item['camera'],cards[str(g)],last,rounding)
        if 2038<=g<=last:
            margins[g]=moon_margin(item['camera'])
            check(margins[g]>0.,f'窓 G{g} 月の見切れ')
        if last>2112 and 2154<=g<=2237:
            from PIL import Image
            raw=inside(root,f'raw/{g}.png')
            check(sha(raw)==item['raw'],f'窓 G{g} 露光原画')
            with Image.open(raw) as im:
                check(im.mode=='RGBA' and im.size==(1280,720),f'窓 G{g} 不透明度がない原画')
                width=wall_width(g,shots)
                alpha=im.getchannel('A')
                wall[g]=backdrop(alpha.crop((0,0,width,720)).histogram(),g,width)
                if width<1280:
                    area=sum((255-i)*n for i,n in enumerate(alpha.crop((width,0,1280,720)).histogram()))/255.
                    opening[g]=dict(wall_width=width,sky_px=round(area,3))
        if last>2112 and 2241<=g<=2259:
            c=item['camera']
            check(c['collar']==cards[str(g)]['collar'],f'窓 G{g} 接眼環の外縁')
            radii[g]=math.dist(c['pupil'][:2],c['collar'][:2])
            check(radii[g]>0.,f'窓 G{g} 接眼環の投影')
        records[str(g)]=sha(source)
    def limits(fn,span=measured):
        points=[(fn(cards[str(g)]),g) for g in span]
        return dict(minimum=min(points),maximum=max(points))
    clearance={k:limits(lambda d:d['sample'][k]) for k in
               ('tube_mm','camera_mm','R_cuff_mm','L_cuff_mm')}
    grip={k:limits(lambda d:d['sample']['grip'][k]['min_mm']) for k in ('drawtube','lever')}
    return dict(take=sha(root/'take.json'),survey=sha(path),receipts=records,
                sky=dict(G=[2038,last],rays=9,edge_points=64,
                         margin_px=min((v,g) for g,v in margins.items())),optic=dict(G=[2110,2260],rays=17),
                released_pad_rounding_um=rounding,
                approach=advance(radii) if radii else None,
                wall=dict(G=[2154,2237],full=[2157,2236],window_edge=opening,max_px=max((v,g) for g,v in wall.items())) if wall else None,
                clearance_mm=clearance,grip_mm=grip,
                pupil_mm=limits(offset,range(2135,2209)),
                pupil_samples=limits(lambda d:d['visible_eye']['pupil'],range(2217,2240)),
                release_mm=limits(lambda d:d['sample']['grip']['drawtube']['min_mm'],
                                  range(2216,2241)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('take')
    parser.add_argument('survey')
    parser.add_argument('--hold',action='store_true',help='接眼後のG2145までの月の全周と背景、南壁の抜けを検査')
    parser.add_argument('--adjust',action='store_true',help='合焦環と接眼筒の追従と停止後の開瞼を照合')
    args=parser.parse_args()
    root=folder('Window',args.take)
    report=run(root,inside(folder('Window',args.survey),'theatre.json'),2145 if args.hold else 2112)
    if args.adjust:
        report['adjustment']=adjustment(load(inside(folder('Window',args.survey),'theatre.json')))
    once(inside(root,'optical_check.json'),report)
    print(len(report['receipts']),report['pupil_mm'],report['release_mm'])
