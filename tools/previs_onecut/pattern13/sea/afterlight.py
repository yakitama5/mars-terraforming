"""帆に入る光の重心、月の海の階調と、船首の泡の露光経路を現像画で追う。"""
import argparse
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent.parent/'retake_v9')]
from clock9 import check, load, save, sha
from film import OUT
from sea import froth, sky
import tide


def highlight(g,image):
    luma=cv.cvtColor(cv.resize(image,(256,144),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
    grey=cv.GaussianBlur(luma,(0,0),13.)
    peak=int(grey.max())
    weight=np.maximum(grey.astype(float)-.85*peak,0.)
    area=cv.moments(weight)
    check(area['m00']>0.,f'透過光 G{g}')
    center=[5.*area[x]/area['m00'] for x in ['m10','m01']]
    tone=np.average(image.reshape(-1,3),axis=0,weights=cv.resize(weight,(1280,720)).ravel())
    return dict(G=g,peak=peak,center=center,bgr=tone.tolist())


def crossing(rows,cards):
    """縄梯子の前後で透過光が同じ月に追従し、明るさが急変しないことを照合。"""
    check([p['G'] for p in rows]==list(range(1319,1332)),'縄梯子の区間')
    samples=[]
    for row in rows:
        g=row['G']
        card=cards[g]
        a,b,c=np.array(card['view']['rotation']).reshape(3,3).T@card['moon']
        check(c<0.,g)
        f=card['view']['focal']/-c
        center=np.array([640.+a*f,360.-b*f])
        radius=.061*f
        gap=float(np.linalg.norm(center-row['center'])/radius)
        # 手前で月を隠す索の分だけ重心はずれる。ずれを見かけの月半径で比較する。
        check(gap<=1.2,f'帆を透過した月の重心 G{g}')
        samples.append(dict(G=g,moon=center.tolist(),radius=radius,error=gap))
    peak=[p['peak'] for p in rows]
    step=int(max(abs(np.diff(peak))))
    check(step<=12 and min(peak)>=.8*max(peak) and min(peak)>=108,'索の背後で透過光が途切れた')
    return dict(step=step,spread=[min(peak),max(peak)],projected=samples)


def disc(image,x,y,radius):
    y0,x0=np.ogrid[:720,:1280]
    r=np.hypot(y0+.5-y,x0+.5-x)/radius
    color=image[r<.84]
    check(len(color)>.60*np.pi*radius**2,"月の中心の測定範囲")
    grey=cv.cvtColor(image,cv.COLOR_BGR2GRAY)
    return dict(bgr=np.mean(color,axis=0).tolist(),luma=np.percentile(grey[r<.84],[10,50,90]).tolist())


def exposure(cards):
    _,origin,velocity,area=froth.shower()
    clear=1.
    stop=2.*np.max(velocity[:,2])/9.81
    for t in np.arange(0.,stop+.01,.01):
        x,y,_=(origin+velocity*t).T
        clear=min(clear,np.min(y-tide.half_beam(x)))
    def project(g):
        view=cards[g]['view']
        a,b,c=([9.,3.69,1.32]-np.array(view['eye']))@np.array(view['rotation']).reshape(3,3)
        return np.array([a,-b])*view['focal']/-c+np.array(view['center'])*[1280,720]
    errors=[]
    for g in range(1335,1402):
        motion=(project(g+1)-project(g-1))*.5
        error=np.linalg.norm(froth.stroke(g)-motion)*cards[g]['shutter']*.5
        errors.append((float(error),g))
    return dict(packets=len(area),hull_m=float(clear),shutter_px=max(errors))


def inspect(printing):
    home=OUT/'Print'/printing
    check(home.resolve().is_relative_to(OUT/'Print'),printing)
    cards={}
    frames=[]
    def read(g):
        plate=home/f'plates/{g}.png'
        receipt=load(home/f'camera/{g}.json')
        check(receipt['G']==g and receipt['sha256']==sha(plate),plate)
        frames.append([g,receipt['sha256']])
        image=cv.imread(str(plate))
        check(image.shape==(720,1280,3),plate)
        return image
    cloth=[highlight(g,read(g)) for g in range(1291,1319)]
    rope=[highlight(g,read(g)) for g in range(1319,1332)]
    for g in range(1319,1403):
        receipt=load(home/f'camera/{g}.json')
        ref=receipt['sources']['sea']
        path=OUT/ref['take']/f'camera/{g}.json'
        check(path.resolve().is_relative_to(OUT/'Sea') and receipt['G']==g and
              ref['camera']==sha(path),g)
        cards[g]=receipt['camera']['sea']
        check(cards[g]==load(path)['camera'],g)
    sprays=exposure(cards)
    before=OUT.parent/'PrintR3/plates/1261.png'
    # 旧G1261の円の内側だけを測る。舷側の索と月縁は測らない。
    reference=disc(cv.imread(str(before)),662.,291.,183.)
    c=cards[1349]
    a,b,d=np.array(c['view']['rotation']).reshape(3,3).T@c['moon']
    f=c['view']['focal']/-d
    after=disc(read(1349),640.+a*f,360.-b*f,.061*f)
    ray=sky.projection(c,1280)[0][0]
    peak=[r['peak'] for r in cloth]
    check(np.max(np.abs(ray-[-14.112,-48.981,3.176]))<.001,'雲の基準視点')
    check(sprays['shutter_px'][0]<.5 and sprays['hull_m']>.20,'船首の飛沫')
    check(max(abs(np.diff(peak)))<=16 and min(peak)>=94,'透過光の途切れ')
    check(max(abs(np.subtract(reference['bgr'],after['bgr'])))<=12,'月の色')
    return dict(printing=printing,sha256=dict(inputs=frames,reference=sha(before),
                code={p.name:sha(p) for p in (Path(__file__),HERE/'sky.py',HERE/'deck_light.py',HERE/'froth.py',HERE/'tradewind.py')}),
                cloth=cloth,crossing=crossing(rope,cards),rope=rope,moon=dict(G1261=reference,G1349=after),spray=sprays)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('printing')
    args=cli.parse_args()
    cv.setNumThreads(1)
    result=inspect(args.printing)
    name=OUT/'Print'/args.printing/'afterlight.json'
    check(not name.exists(),'同じ現像画の検査結果を維持')
    save(name,result)
    print('透過光',min(r['peak'] for r in result['cloth']),result['moon'],result['spray'])
