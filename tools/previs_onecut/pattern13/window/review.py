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


def moon_clearance(cards,early=False):
    """入画時の月縁とその外側の円周を調べる。画面外も含む月の方向。"""
    first=2015 if early else 2020
    # 棚を抜けてから、まず月面、その外側の夜空が順に開く。角度は月中心からの半径。
    rings=(.055,.064,.074,.083)
    survey={}
    for g in range(first,2038):
        card=cards[str(g)]
        check(card.get('sky')==[None]*9,f'窓 G{g} 月への視線')
        arc=card.get('rim_arc',{})
        required={2015:1,2016:2,2017:2,2018:3}.get(g,4)
        for radius in rings[:required]:
            check(arc.get(str(radius))=={},f'窓 G{g} 月の周囲 {radius}')
        survey[g]=rings[required-1]
    return dict(G=[first,2037],rays=64,radii_rad=list(rings),clear_through_rad=survey)


def rack(card):
    """遊動する目と接眼環、背後の棚で幾何光学上のぼけの直径を上映画素に換算。"""
    e=card['exposure']
    f,plane=e['focal'],e['focus']
    check(f>0. and 1000.*plane>f and e['sensor']>0. and e['stop']>0.,'窓の合焦距離と絞り')
    infinity=1280.*f*f/(e['sensor']*e['stop']*(1000.*plane-f))
    m=e['matrix']
    def distance(point):
        return sum(m[j][2]*(m[j][3]-point[j]) for j in range(3))
    depths=dict(eye=distance(card['player']['world']['eye.R']),lip=card['pupil'][2],
                shelf=distance((1.632,1.8,1.72)))
    check(min(depths.values())>0.,'窓のピント送りの対象が画面の後ろ')
    return {name:round(infinity*abs(1.-plane/z),4) for name,z in depths.items()}


def focus_rack(rows):
    check(set(rows)==set(range(2107,2146)),'窓 ピント送りの露光が揃わない')
    for g,r in rows.items():
        check(0.<=r['eye']<1. and 0.<=r['lip']<1. and r['shelf']>=6.,
              f'窓 G{g} 目元と接眼環を棚から分ける被写界深度')
    return dict(G=[2107,2145],eye_max=max((r['eye'],g) for g,r in rows.items()),
                lip_max=max((r['lip'],g) for g,r in rows.items()),
                shelf_min=min((r['shelf'],g) for g,r in rows.items()))


def leave_moon(field):
    """月から横顔への移動。月の中心が右端へ近づくまでの画素速度と、その前後差。"""
    check(set(field)==set(range(2137,2149)),'窓 月を送り出す露光')
    step={g:math.dist(field[g-1],field[g]) for g in range(2138,2149)}
    change=max((abs(step[g]-step[g-1]),g) for g in range(2139,2149))
    check(change[0]<20.,f'窓 G{change[1]} 月が急に流れる')
    check(all(field[g][0]>field[g-1][0] for g in range(2141,2149)),'窓 月の逆行')
    check(field[2146][0]<1280. and field[2148][0]>1280.,'窓 月が右端を通る時刻')
    return dict(step_px={g:round(x,4) for g,x in step.items()},
                change_px=[round(change[0],4),change[1]])


def shelf_light(plate,shot,g):
    """目線の後方にあたる書架の同じ点へ投影。手前を顔や接眼部が通れば測光値に含まれる。"""
    check(plate.size==(1280,720) and shot['type']=='PERSP' and shot['shift']==[0.,0.],
          f'窓 G{g} 書架の撮影機')
    e=shot['matrix']
    ray=[p-e[j][3] for j,p in enumerate((1.632,1.8,1.72))]
    a,b,c=(sum(e[j][i]*ray[j] for j in range(3)) for i in range(3))
    check(c<0.,f'窓 G{g} 書架が撮影機の背後')
    f=1280.*shot['focal']/shot['sensor']
    x,y=round(640.-a*f/c),round(360.+b*f/c)
    check(31<=x<1249 and 5<=y<715,f'窓 G{g} 書架の採光位置')
    # 62×11画素。皮膚や下に通る板の反射とは画で見分ける。
    light=plate.crop((x-31,y-5,x+31,y+6)).convert('L')
    values=sorted(light.tobytes())
    return dict(centre=[x,y],mean=round(sum(values)/len(values),2),
                p95=values[int(.95*(len(values)-1))],above_128=sum(v>128 for v in values))


def eye_light(plate,eye,g):
    """見えている瞳の代表点を中心に直径13画素の明暗を記録。周囲の瞼や白目も含む。"""
    if not eye or not eye.get('centre'):
        return None
    cx,cy=eye['centre']
    x,y=math.floor(cx),math.floor(cy)
    check(6<=x<1280-6 and 6<=y<720-6 and eye['pupil']>0,f'窓 G{g} 瞳の測光位置')
    values=sorted(plate[x+u,y+v] for u in range(-6,7) for v in range(-6,7) if u*u+v*v<=36)
    return dict(centre=[cx,cy],pupil_samples=eye['pupil'],p10=values[11],p50=values[56],p95=values[106])


def ivory(plate,marks,g):
    """撮影票の印の軸に対し、印の内側とすぐ両脇の濃度差を測る。単位は8ビットの輝度。"""
    from statistics import median
    out={}
    for role in ('fixed','turning'):
        a,b=marks[role]['ends']
        x,y=b[0]-a[0],b[1]-a[1]
        size=math.hypot(x,y)
        check(size>0.,f'窓 G{g} 印の軸')
        def value(k,h):
            u=round(a[0]+k*x-y*h/size)
            v=round(a[1]+k*y+x*h/size)
            check(0<=u<1280 and 0<=v<720,f'窓 G{g} 指標の測光位置')
            return plate[u,v]
        front=[]
        back=[]
        for i in range(4,9):
            front.append(median(value(i*.1,t) for t in (-1,0,1)))
            back.extend(value(i*.1,t) for t in (-9,-8,-7,7,8,9))
        gap=median(front)-median(back)
        check(gap>26.,f'窓 G{g} 指標と周囲の明度差 {role} {gap}')
        out[role]=dict(line=median(front),adjacent=median(back),contrast=gap)
    return out


def witness(cards):
    """接眼の二本の象嵌が指で隠れず、固定線の向こうまで回ってから重なるか。"""
    dates=(2178,2196,2208)
    offsets={}
    stop=cards['2208']['sample']['drive_deg']
    for g in range(2178,2212):
        card=cards[str(g)]
        m=card.get('marks')
        check(m is not None,f'窓 G{g} 合焦の指標の計測がない')
        for role in ('fixed','turning'):
            marks=m[role]['visible']
            check(len(set(marks)&set(range(1,10)))>=6,f'窓 G{g} 指標の遮蔽 {role}')
        expected=card['sample']['drive_deg']-stop
        check(abs(m['difference_deg']-expected)<.05,f'窓 G{g} 指標と環の位相差')
        a,b=m['fixed']['ends']
        c,_=m['turning']['ends']
        x,y=b[0]-a[0],b[1]-a[1]
        size=math.hypot(x,y)
        check(size>=10.,f'窓 G{g} 基準の長さ')
        offsets[g]=((c[1]-a[1])*x-(c[0]-a[0])*y)/size
        if g>=2208:
            check(abs(offsets[g])<1.,f'窓 G{g} 合焦後の目印のずれ')
    check(offsets[2178]>9. and offsets[2196]<-9.,'窓 合焦の行き過ぎが読み取れない')
    return dict(G=list(dates),offset_px=[round(offsets[g],4) for g in dates])


def wrists(cards):
    """前腕から手首へ曲がる亜麻の20段。裏の縫い代を除いた表での最短距離。"""
    result={}
    check(set(cards)=={str(g) for g in range(2011,2261)},'袖口の検査範囲')
    for side in 'LR':
        values=[]
        for key,card in cards.items():
            item=card.get('wrists',{}).get(side)
            check(item and item['inside']==0 and item['overlap']==0 and item['min_mm']>0.,
                  f'窓 G{key} {side} 袖口と皮膚、ひだ同士の交差')
            values.append((item['min_mm'],int(key)))
        result[side]=dict(minimum_mm_G=min(values),frames=len(values))
    return result


def contact(cards):
    """凸部を均した近似断面では指先が接したように見えても、刻みの谷に隙間が空く場合がある。"""
    report={}
    for finger in ('index','thumb'):
        depth=[]
        for g in range(2011,2209):
            item=cards[str(g)].get('pressure',{}).get(finger)
            check(item is not None and item['surface'] and 0<item['hits']<=item['samples']
                  and -.5<=item['mm']<=0.,f'窓 G{g} 送り環の実形状と {finger}')
            depth.append(item['mm'])
        for g in (2216,2217):
            final=cards[str(g)]['pressure'][finger]
            check(final is None or final['hits']==0 and final['mm']>0.,f'窓 G{g} 送り環を離れない {finger}')
        report[finger]=dict(range_mm=[min(depth),max(depth)],frames=len(depth))
    return report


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


def repeat_survey(a,b,report):
    """別のプロセスで組んだ250姿勢を全項目で照合する。露光票の丸め差も許容しない。"""
    check(not a.samefile(b),'窓 同じ計測票')
    check(sha(a)==report['survey'] and not report['released_pad_rounding_um'],
          '窓 露光と計測の一致')
    first,second=load(a),load(b)
    check(set(first)==set(second)=={str(g) for g in range(2011,2261)},'窓 再計測区間')
    for g in first:
        check(first[g]==second[g],f'窓 G{g} 再計測の不一致')
    return dict(G=[2011,2260],count=len(first),survey=sha(a),repeat=sha(b))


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
    contrast={}
    eyes={}
    shelf={}
    circles={}
    setting={}
    for g in measured:
        source=inside(root,f'camera/{g}.json')
        item=load(source)
        check(item['G']==item['F']==g,g)
        verify(g,item['camera'],cards[str(g)],last,rounding)
        if 2038<=g<=last:
            margins[g]=moon_margin(item['camera'])
            check(margins[g]>0.,f'窓 G{g} 月の見切れ')
        if last>2112 and 2137<=g<=2148:
            setting[g]=item['camera']['moon_pixel'][:2]
        if last>2112 and 2107<=g<=2145:
            circles[g]=rack(item['camera'])
        if last>2112 and 2079<=g<=2103:
            from PIL import Image
            raw=inside(root,f'raw/{g}.png')
            check(sha(raw)==item['raw'],f'窓 G{g} 書架の露光原画')
            with Image.open(raw) as im:
                shelf[g]=shelf_light(im,item['camera']['exposure'],g)
        if last>2112 and 2154<=g<=2237:
            from PIL import Image
            raw=inside(root,f'raw/{g}.png')
            check(sha(raw)==item['raw'],f'窓 G{g} 露光原画')
            with Image.open(raw) as im:
                check(im.mode=='RGBA' and im.size==(1280,720),f'窓 G{g} 不透明度がない原画')
                width=wall_width(g,shots)
                if 2178<=g<=2237:
                    plate=im.convert('L')
                    if g<=2211 and cards[str(g)].get('marks'):
                        contrast[g]=ivory(plate.load(),cards[str(g)]['marks'],g)
                    if g>=2180:
                        eyes[g]=eye_light(plate.load(),cards[str(g)].get('visible_eye'),g)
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
                rack_px=focus_rack(circles) if circles else None,
                departure=leave_moon(setting) if setting else None,
                approach=advance(radii) if radii else None,
                wall=dict(G=[2154,2237],full=[2157,2236],window_edge=opening,max_px=max((v,g) for g,v in wall.items())) if wall else None,
                clearance_mm=clearance,grip_mm=grip,ivory=contrast,visible_eye_light=eyes,shelf_light=shelf,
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
    parser.add_argument('--entry',action='store_true',help='柱の通過直後、G2015から月と窓枠の間を検査')
    parser.add_argument('--repeat',metavar='ROOM',help='別の計測と全250姿勢を照合する')
    args=parser.parse_args()
    check(not args.entry or args.adjust,'早い入画は --adjust と併用')
    root=folder('Window',args.take)
    source=inside(folder('Window',args.survey),'theatre.json')
    report=run(root,source,2145 if args.hold else 2112)
    if args.repeat:
        report['repeat']=repeat_survey(source,inside(folder('Window',args.repeat),'theatre.json'),report)
    if args.adjust:
        cards=load(inside(folder('Window',args.survey),'theatre.json'))
        report['approach_sky']=moon_clearance(cards,args.entry)
        report['adjustment']=adjustment(cards)
        report['witness']=witness(cards)
        report['contact']=contact(cards)
        report['wrists']=wrists(cards)
    once(inside(root,'optical_check.json'),report)
    print(len(report['receipts']),report['pupil_mm'],report['release_mm'])
