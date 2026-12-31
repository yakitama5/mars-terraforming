"""仮撮影の比較。再生時刻、ピント移動、露出、月面の隣接差を復号映像から残す。"""
import argparse

import cv2 as cv
import numpy as np
from clock9 import OUT, load,save,sha,check


def review(rush,take):
    folder = OUT/rush/'view'
    brief = {}
    for stem in ['Discovery','Return']:
        root = folder/stem
        movie = OUT/rush/(stem+'.mp4')
        media = load(root/'decode.json')
        player = load(root/'player.json')
        p = player['playback']
        n = media['frames']
        check(media['sha256']==sha(movie)==player['sha256'],stem)
        check(media['unique']==n==p['total'] and p['dropped']==0 and p['rate']==1.,"再生")
        if "unique" in p:  # AVPlayer は提示された時刻を数える
            check(p["unique"]==n and not p["holes"] and not p["missing"], "提示")
        check(abs(p['elapsed']-n/30)<.5 and abs(media['seconds']-n/30)<1.1,"時間")
        check(not media['sound'] and not p['audioBytes'],"仮撮影の音")
        brief[stem] = dict(sha256=media['sha256'],G=[media['first'],media['last']],frames=n,
                 duration=p['duration'],fps=media['fps'],silent=True,unique=media['unique'],
                 playerTime=p['elapsed'],player=player['browser'],decoded=media['frames'],
                 playerDecoded=p.get('decoded'),presented=p.get('unique'),dropped=p['dropped'],
                 callback=len(p['marks']),holes=p['holes'],rate=p['rate'])
    def read(g):
        return load(OUT/take/f"camera/{g}.json")
    stops = [(1741,'tip'),(1890,'peak'),(1891,'peak'),(2010,'pupil'),(2011,'peak')]
    brief['focus1280']={str(g):read(g)['camera'][point][:2] for g,point in stops}
    crop = []
    for g in [2546,2550,2551,2552,2556]:
        frame = cv.imread(str(root/f'G{g}.png'),0)
        check(frame is not None, str(g))
        box = frame[110:230,260:380].astype("f")
        crop.append([g,float(np.mean(np.abs(np.diff(box,axis=1)))),float(box.mean())])
    brief['center_dx_luma_120px'] = crop
    brief['pupil_move_max_at_640'] = {}
    for name in dict.fromkeys([take,'Proof02']):
        if name!=take and not (OUT/name/'camera/1919.json').exists():
            continue
        track=np.array([load(OUT/name/f'camera/{g}.json')['camera']['pupil'][:2]
                        for g in range(1919,1936)])*.5
        brief['pupil_move_max_at_640'][name]=float(np.max(np.linalg.norm(np.diff(track,axis=0),axis=1)))
    return brief


def compare(a,b):
    # 前後を同じ絶対時刻で並べる。表には撮影時間を載せ、動画には焼き込まない。
    frames=[1890,1891,1916,1931,2011,2116,2138,2162,2201,2281,2321,2335,2426,2550,2551]
    root = OUT/b[0]/'view'
    for i in range(0,len(frames),4):
        strips=[]
        for g in frames[i:i+4]:
            row=[]
            for name,take in (a,b):
                card=OUT/take/f'camera/{g}.json'
                frame=cv.imread(str(OUT/name/f'view/Return/G{g}.png'))
                check(frame is not None,str(g))
                text=f'{name}   G{g}  '
                if card.is_file():
                    text+=str(load(card)['seconds'])+' s'
                else:
                    text+='V8'
                frame = cv.copyMakeBorder(frame,0,21,0,0,cv.BORDER_CONSTANT,value=(18,13,10))
                cv.putText(frame,text,(10,frame.shape[0]-5),cv.FONT_HERSHEY_SIMPLEX,.48,(202,213,242),1,cv.LINE_AA)
                row.append(frame)
            strips.append(np.hstack(row))
        cv.imwrite(str(root/f'compare{i//4+1}.png'),np.vstack(strips))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("rush")
    parser.add_argument("take")
    args=parser.parse_args()
    brief=review(args.rush,args.take)
    if args.rush!="Rush02" and (OUT/"Rush02/view/Return/G1890.png").exists():
        compare(("Rush02","Proof02"),(args.rush,args.take))
    save(OUT/args.rush/"view/report.json",brief)
    print(brief)
