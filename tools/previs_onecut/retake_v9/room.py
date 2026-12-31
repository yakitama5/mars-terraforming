"""監督用試写室。縮小写真と音量の表示は実動画由来。オンライン素材に依存しない。"""
import argparse
import base64
import json
from pathlib import Path
import os

import cv2 as cv
import numpy as np

from clock9 import (HERE, OUT, FILM, LIGHT, MUTE, N, CUT, LAST, START, CHAPTERS, SPF, TITLES,
                    check, sha)
from editor import CLIP
from foley import raw

POINTS = [
    (1186,"狩りのあと、月が昇る"),(1230,"満月の引きから帆へ"),(1361,"銀の道を切る船首"),
    (1566,"照準と北極星"),(1713,"針が紙に触れる"),(1741,"海図から月の素描へ"),
    (1891,"紙から望遠鏡へ"),(2011,"接眼部に映った光"),(2138,"白点と山腹がつながる"),
    (2384,"上弦から満月へ"),(2492,"手前を横切る雲"),(2551,"海へ戻る引き"),
    (2705,"窓の向こうに設計図"),(3177,"管制の five"),(3327,"点火の強勢と光"),
    (3453,"固定解除"),(3678,"竿が砂に触れる"),(3709,"旗竿を押し込む"),
    (3945,"バイザーから操縦席へ"),(4060,"スイッチの音と動き")]
CHAPTERS_JA = ["星空と火星","低空から草原へ","月の出と航海","窓辺と設計図","射場と発射","月面","新たな航路"]
PICTURES = [1275,1396,1566,1640,1855,1955,2138,2415]


def jpeg(path,w):
    original = cv.imread(str(path))
    check(original is not None,path.name)
    tile = cv.resize(original,(w,w*9//16),interpolation=cv.INTER_AREA)
    ok,encoded = cv.imencode(".jpg",tile,[cv.IMWRITE_JPEG_QUALITY,92])
    check(ok,"写真")
    return "data:image/jpeg;base64,"+base64.b64encode(encoded).decode()


def build(folder, dest, compact=False):
    dest.mkdir(exist_ok=True,parents=True)
    view = folder/"view"/Path(FILM).stem
    def photo(g,w):
        return jpeg(view/f"G{g:04}.png",w)
    decoded = raw(view/"listen.wav").reshape(N,SPF*2)
    levels = np.sqrt(np.mean(decoded.astype("f")**2,axis=1))
    wave = np.rint(np.clip((20*np.log10(np.maximum(levels,1.e-5))+74)/62.,0,1)*100).astype(int)
    modes = [[LIGHT,"軽量版",1,N]]
    if not compact:
        modes = [[FILM,"本編",1,N],*modes,[CLIP,"追加44秒",CUT+1,LAST],[MUTE,"無音",1,N]]
    data = dict(modes=modes,chapters=list(zip(CHAPTERS,CHAPTERS_JA)),
                shots=[[g,f"{i:02}",name,photo(frame,208)] for i,(g,name,frame) in
                       enumerate(zip(START,TITLES,PICTURES,strict=True),1)],
                events=POINTS,level=wave.tolist(),last=LAST,cut=CUT)
    template = (HERE/"room.html").read_text()
    template = template.replace("__DATA__",json.dumps(data,ensure_ascii=False,separators=(",",":")))
    template = template.replace("__POSTER__",photo(1396,1280))
    template = template.replace("__FILE__",modes[0][0])
    template = template.replace("__SCRIPT__",(HERE/"player.js").read_text())
    (dest/"index.html").write_text(template)
    print(dest.name,sha(dest/"index.html"))


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("--clip",default="CutR3")
    cli.add_argument("--sound",default="FoleyR1")
    args = cli.parse_args()
    folder = OUT/args.tag
    for target,src in ((folder/CLIP,OUT/args.clip/CLIP),(folder/"credits.txt",OUT/args.sound/"credits.txt")):
        if not target.exists():
            os.link(src,target)
        check(sha(target)==sha(src),"試写素材")
    build(folder,folder)
    build(folder,folder/"portable",True)
