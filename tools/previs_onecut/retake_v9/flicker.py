"""実上映ファイルの1枚だけ明暗が反転する局所を探す。運動と影の確認候補も含む。"""
import argparse
from collections import deque
import subprocess

import cv2 as cv
import numpy as np

from clock9 import OUT,CUT,LAST,START,N,FILM,CHAPTERS,check,save,sha
from editor import CLIP
from codec import FF

cv.setNumThreads(1)


def detect(a,b,c):
    a,b,c=a.astype(np.int16),b.astype(np.int16),c.astype(np.int16)
    d1,d2=b-a,b-c
    # 前後2枚が似ていて中間だけ明暗が反転する部分を数える。
    spike=(abs(d1)+abs(d2)-abs(a-c))*.5
    strength=np.maximum(0.,spike-.74*abs(a-c)-5.).astype("f")
    score=cv.boxFilter(strength,-1,(25,25))
    _,value,_,pos=cv.minMaxLoc(score)
    return dict(score=round(value,3),xy=pos,area=int((strength>47).sum()))


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--final",action="store_true")
    a=cli.parse_args()
    path=OUT/a.tag/(FILM if a.final else CLIP)
    low,high=(1,N) if a.final else (CUT+1,LAST)
    out=path.parent/'review'
    cmd=[*FF,"-threads","5","-i",str(path),"-map","0:v:0","-vf",
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=gray",
         "-filter_threads","2","-f","rawvideo","pipe:1"]
    recent=deque(maxlen=3)
    rows=[]
    edits=sorted({*CHAPTERS,*START,LAST+1})
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for g in range(low,high+1):
            buf=proc.stdout.read(1280*720)
            recent.append(np.frombuffer(buf,'uint8').reshape(720,1280)[::2,::2])
            if len(recent)<3:
                continue
            info=detect(*recent)
            x,y=info["xy"]
            info["xy"]=[x*2,y*2]
            rows.append(dict(G=g-1,edit=g in edits or g-1 in edits,**info))
        check(not proc.stdout.read(1),"枚数")
    check(proc.returncode==0 and len(rows)==high-low-1,"全コマ")
    def top(items,k=10):
        return sorted(items,key=lambda v:v['score'],reverse=True)[:k]
    for n,begin in enumerate(START):
        sub=[d for d in rows if not d['edit'] and begin<=d['G']<(*START,LAST+1)[n+1]]
        print(n+1,[(r['G'],r['score'],r['xy']) for r in top(sub,4)])
    for i,row in enumerate(rows):
        near=[r['score'] for j,r in enumerate(rows[max(0,i-3):i+4],max(0,i-3))
              if i!=j and not r['edit']]
        if len(near)>=3:
            row["ratio"]=round((row['score']+1.)/(float(np.median(near))+1.),3)
    ranked=sorted([r for r in rows if not r['edit'] and 'ratio' in r],
                  key=lambda r:r['ratio'],reverse=True)
    print("局所的な明暗反転",[(v['G'],v['ratio']) for v in ranked[:8]])
    save(out/'flicker.json',dict(sha256=sha(path),first=low,last=high,rows=rows,top=ranked[:24]))


if __name__=="__main__":
    main()
