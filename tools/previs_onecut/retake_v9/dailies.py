"""上映ファイルから切り出した連続画、撮影票、音の実測をレビュー担当へ渡す。"""
import argparse
from hashlib import sha256
import subprocess
import math
from collections import defaultdict

import cv2 as cv
import numpy as np

from clock9 import (OUT,CUT,EXTRA,SPF,N,FILM,check,save,load,sha,sample,timecode)
from editor import CLIP
import pointing
from codec import FF
from screen import label
from foley import raw,db,rms

PANELS=[
[1231,1238,1245,1251,1256,1261,1265,1269,1275,1280,1285,1290,1296,1307,1317,1320],
[1321,1326,1331,1332,1333,1334,1336,1347,1361,1391,1422,1450,1472,1483,1494,1500],
[1501,1514,1525,1543,1553,1560,1564,1565,1566,1567,1569,1572,1584,1597,1610,1620],
[1621,1636,1651,1666,1681,1696,1703,1708,1712,1713,1714,1720,1728,1734,1739,1740],
[1741,1748,1754,1767,1779,1790,1801,1811,1823,1833,1844,1855,1866,1877,1886,1890],
[1891,1900,1909,1916,1920,1924,1927,1930,1933,1938,1945,1959,1977,1994,2003,2010],
[2011,2035,2065,2095,2115,2120,2125,2130,2135,2140,2145,2155,2175,2201,2247,2280],
[2281,2295,2305,2321,2335,2350,2369,2384,2395,2405,2420,2440,2460,2492,2527,2550]]
JOINS=[[g+j for g in (1321,1501,1621,1741) for j in (-2,-1,0,1)],
       [g+j for g in (1891,2011,2138,2281) for j in (-2,-1,0,1)]]
LAST_RUN=[[x+j for x in (1231,2551) for j in (-12,-6,-2,-1,0,1,5,11)],
          [x+j for x in (1,361,1085,2705) for j in (0,24,64,135)],
          [3031,3137,3176,3177,3207,3237,3267,3297,3323,3326,3327,3328,3396,3453,3524,3585],
          [3657,3675,3677,3678,3679,3680,3698,3709,3756,3831,3945,4059,4060,4112,4380,4504]]


def ridge(image):
    # 風景の明るさに対する感度を変え、孤立した峰と右の地形を結ぶ領域を追う。
    # G2035〜2190 に限り、画面内の峰と右の昼側を使う。二値化だけで演出を評価しない。
    y = cv.GaussianBlur(cv.cvtColor(image,cv.COLOR_BGR2GRAY),(0,0),2.4)
    states = {}
    for limit in (24,40,54,72,88,110):
        _,labels,stats,_ = cv.connectedComponentsWithStats((y>limit).astype("uint8"))
        hits = np.unique(labels[350:372,501:530])
        hits = hits[hits>0]
        edge = area = 0
        if len(hits):
            x,_,w,_,a = stats[hits[np.argmax(stats[hits,4])]]
            edge,area = int(x+w),int(a)
        states[limit] = dict(area=area,right=edge,connected=edge>965)
    return states


def discovery(dest, samples):
    check(list(samples)==list(range(2035,2191)),"山頂の測定コマ")
    entries = []
    for limit in samples[2035]:
        on = [g for g,values in samples.items() if values[limit]["connected"]]
        entries.append(dict(level=limit,first=on[0] if on else None,
            first_time=timecode(on[0]) if on else None,
            lost=[g for g in range(on[0],2191) if g not in on] if on else []))
    save(dest/"summit.json",dict(thresholds=entries,frames=samples))
    print("山頂から昼の側に届く範囲",[(e["level"],e["first"],len(e["lost"])) for e in entries])


def sail(take):
    # 投影した月面のうち、画面内で実際に手前の索・帆に隠れる割合。
    y,x = np.ogrid[:720,:1280]
    cover = {}
    for g in range(1231,1321):
        card = load(take/f"camera/{g}.json")
        path = take/f"raw/{g}.png"
        check(card["G"] == g and card["raw"] == sha(path), f"帆の原撮 G{g}")
        cx,cy,r = card["camera"]["disk"]
        area = (x+.5-cx)**2+(y+.5-cy)**2<r*r
        raw = cv.imread(str(path),cv.IMREAD_UNCHANGED)
        check(area.any() and raw is not None and raw.shape==(720,1280,4) and raw.dtype==np.uint8,
              f"円盤と遮蔽の原板 G{g}")
        cover[g] = float(raw[:,:,3][area].mean()/255.)
    check(len(cover)==90, "帆の原撮90枚")
    return pointing.crossing(cover)


def panels(movie,dest,first,count,series):
    dest.mkdir(parents=True,exist_ok=True)
    keys=defaultdict(list)
    w,h=384,216
    plates=[]
    samples={}
    silver={}
    for i,items in enumerate(series):
        plates.append(np.zeros(((h+19)*4,w*4,3),np.uint8))
        for j,g in enumerate(items):
            keys[g].append((i,j))
    cmd=[*FF,"-threads","5","-i",str(movie),"-map","0:v:0","-vf",
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24",
         "-filter_threads","2","-f","rawvideo","pipe:1"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for g in range(first,first+count):
            v=proc.stdout.read(1280*720*3)
            check(len(v)==1280*720*3,f"復号 G{g}")
            if 1321<=g<=1500:
                # 船が横断する銀の帯のうち、水平線に近い領域。船尾灯の暖色を除く。
                water = np.frombuffer(v,"uint8").reshape(720,1280,3)[495:623,557:723]
                y = cv.cvtColor(water,cv.COLOR_BGR2GRAY)
                silver[g] = int(np.count_nonzero((y>144)&(water[:,:,0]>=water[:,:,2])))
            if 2035<=g<=2190:
                samples[g] = ridge(np.frombuffer(v,"uint8").reshape(720,1280,3))
            if g not in keys:
                continue
            frame=np.frombuffer(v,'uint8').reshape(720,1280,3)
            tile=cv.resize(frame,(w,h),interpolation=cv.INTER_AREA)
            for i,j in keys.pop(g):
                x,y=j%4*w,j//4*(h+19)
                plates[i][y:y+h,x:x+w]=tile
                label(plates[i][y+h:y+h+18,x:x+w],f"G{g}   {timecode(g)}")
        check(not proc.stdout.read(1),"長さ")
    check(proc.returncode==0 and not keys,"復号完了")
    for i,sheet in enumerate(plates):
        file=dest/f"panel{i+1:02}.png"
        check(cv.imwrite(str(file),sheet,[cv.IMWRITE_PNG_COMPRESSION,2]),file.name)
    # パネルの異なる位置に重ねて載せる絵は、配布用画像の復号後もバイト単位で照合。
    seen=defaultdict(list)
    for i,items in enumerate(series):
        file=dest/f"panel{i+1:02}.png"
        board=cv.imread(str(file))
        for j,g in enumerate(items):
            x,y=j%4*w,j//4*(h+19)
            data=board[y:y+h,x:x+w].tobytes()
            seen[g].append([file.name,j+1,sha256(data).hexdigest()])
    repeated={g:v for g,v in seen.items() if len(v)>1}
    for g,items in repeated.items():
        check(len({entry[2] for entry in items})==1,f"パネルの画像 G{g}")
    save(dest/"repeated.json",repeated)
    discovery(dest,samples)
    bands = [(1340,1358),(1415,1455),(1486,1500)]
    medians = [float(np.median([silver[g] for g in range(a,b+1)])) for a,b in bands]
    check(medians[1]<.5*min(medians[0],medians[2]),"水際の月光")
    save(dest/"silver.json",dict(roi=[557,495,723,623],ranges=bands,medians=medians,pixels=silver))


def axis(a,b):
    m=(b[1]-a[1])/(b[0]-a[0])
    return dict(angle=math.degrees(math.atan(m)),at_center=a[1]+(640.-a[0])*m)


def rule(card):
    # 二つの穴、実カメラと軸から、真鍮定規正面の罫線を復元。
    camera=card["view"]
    eye=np.array(camera['eye'])
    transform=np.array(camera['rotation']).reshape(3,3)
    f=camera['focal']
    x,y,d=card["center"]
    center=eye+d*(transform@np.array([(x-640)/f,(360-y)/f,-1.]))
    dx=np.array(card['ray'])
    a,b=np.array(card['aperture'])
    p=a+.084*dx-center
    h=.0233*.705
    length=.0181+.0233*math.sqrt(1.-.705**2)
    normal=(p*length+h*np.cross(dx,p))/(length**2+h*h)
    check(abs(np.linalg.norm(normal)-1.)<.0001,"定規の法線")
    mid=center+.01514*normal
    def project(pt):
        x,y,z=(pt-eye)@transform
        return [640.-x*f/z,360.+y*f/z]
    return axis(project(mid-.08*dx),project(mid))


def details(take,listen,first):
    def camera(g):
        return load(take/f"camera/{g}.json")["camera"]
    def point(g,key):
        return camera(g)[key][:2]
    def norm(a,b):
        return float(np.linalg.norm(np.subtract(a,b)))
    water=[camera(g) for g in range(1321,1501)]
    ship={name:1321+int(np.argmin([abs(v[name][0]-640.) for v in water])) for name in ['bow','stern','lamp']}
    ship["clearance_m"]=min(v["clearance"] for v in water)
    stay=[]
    for g in [1500,1501]:
        a,b=camera(g)['rope']
        m=(b[0]-a[0])/(b[1]-a[1])
        stay.append(dict(G=g,at_mid=a[0]+(360-a[1])*m,dx_dy=m))
    check(abs(stay[0]["dx_dy"]-stay[1]["dx_dy"])<1.e-4 and abs(stay[0]["at_mid"]-stay[1]["at_mid"])<2.,
          "手前の索")
    direction=[camera(g) for g in range(1501,1621)]
    star=[(n+1501,round(d["error_px"],4),round(d["error_degrees"],6)) for n,d in enumerate(direction)]
    alignment = pointing.verify(direction)
    target=direction[65]
    sight={k:target[k] for k in ["near","far","pole","elevation","error_px","error_degrees"]}
    sight["alignment"]=alignment
    sight["error_G_px_degrees"]=[p for p in star if p[0] in [1501,1525,1551,1580] or 1562<=p[0]<=1570]
    chart=[camera(g) for g in range(1621,1741)]
    for g,a in enumerate(chart,1621):
        check(a["other"]==0. and norm(a["fixed"],a["marks"][1])<.002,"固定針")
        check((a["altitude"]==0.)==(g>=1713),"左針の接触")
        check(g<1713 or norm(a["tip"],a["marks"][0])<.002,"海図の交点")
    legs=dict(rule=rule(direction[-1]),divider=axis(chart[0]['tip'],chart[0]['pivot']),
        contact=1713,hinge_max_m=max(max(v["hinge_error"]) for v in chart))
    targets=[(1740,'tip'),(1741,'tip'),(1890,'peak'),(1891,'peak'),(2010,'pupil'),(2011,'peak')]
    focus={g:point(g,key) for g,key in targets}
    check(max(norm(p,[512.,360.]) for p in focus.values())<.01,"白点の位置")
    z=raw(listen)
    def dbfs(g,n):
        a=sample(g)-sample(first)
        return round(db(rms(z[a:a+SPF*n])),2)
    audio={f"{g}+{n}f":dbfs(g,n) for g,n in [(1551,5),(1563,6),(1581,5),(1706,6),(1713,3),
           (1748,8),(1755,9),(2007,10),(2115,6),(2137,6),(2261,8),(2364,9),(2520,11)]}
    return dict(sail=sail(take),ship=ship,rope=stay,sight=sight,legs=legs,focus=focus,decoded_dbfs=audio)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--take",default="PlateR3")
    cli.add_argument("--final",action="store_true")
    args=cli.parse_args()
    folder=OUT/args.tag
    movie=folder/(FILM if args.final else CLIP)
    view=folder/"view"/movie.stem
    dest=folder/"review"
    deck=load(view/"decode.json")
    watch=load(view/"player.json")
    live=watch['playback']
    count=N if args.final else EXTRA
    first=1 if args.final else CUT+1
    check(deck["sha256"]==watch["sha256"]==sha(movie),"試写ファイルの一致")
    check(deck["unique"]==deck["frames"]==live["total"]==count and live['dropped']==0 and
          deck['live'] and live["rate"]==1 and live['audioBytes']>0,"検査対象")
    info=dict(file=movie.name,sha256=deck["sha256"],G=[first,first+count-1],unique=count,
        fps=deck["fps"],PTS_step=deck["pts_step"],live_seconds=deck["seconds"],player=watch['browser'],
        player_seconds=live["elapsed"],dropped=live["dropped"],callbacks=len(live["marks"]),holes=live['holes'],
        measured=details(OUT/args.take,view/'listen.wav',first))
    save(dest/"measured.json",info)
    panels(movie,dest,first,count,(LAST_RUN if args.final else [])+PANELS+JOINS)
    print(movie.name,info['measured']['legs'],info['measured']['decoded_dbfs'])


if __name__=="__main__":
    main()
