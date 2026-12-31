"""同じGの撮り直し前後。処理時間は撮影票、画は各44秒の上映MP4から取る。"""
import argparse
import subprocess

import cv2 as cv
import numpy as np

from clock9 import OUT, CUT, check, load, save, sha
from codec import FF
from editor import CLIP
from detail import caption, grid


def crop(path,g,box):
    command = [*FF,"-threads","4","-ss",f"{(g-CUT-1)/30:.9f}","-i",str(path),
               "-map","0:v:0","-frames:v","1","-vf",
               "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24",
               "-filter_threads","2","-f","rawvideo","pipe:1"]
    source = np.frombuffer(subprocess.check_output(command),np.uint8).reshape(720,1280,3)
    x,y,w,h = box
    if w==512:
        return source[y:y+h,x:x+w]
    return cv.resize(source,(512,288),interpolation=cv.INTER_AREA)


def review(dest,prior,current,groups):
    receipt = {}
    images = []
    for tag,take in (prior,current):
        clip = OUT/tag/CLIP
        key = sha(clip)
        check(key==load(OUT/tag/"review/measured.json")["sha256"], tag)
        receipt[tag] = dict(sha256=key,frames=[])
        tiles = []
        for g,x,y in groups:
            box = [x,y,512,288] if x>=0 else [0,0,1280,720]
            image = crop(clip,g,box)
            card = load(OUT/take/f"camera/{g}.json")
            stamp,seconds = card["stamp"],card["seconds"]
            n = stamp["samples"]
            receipt[tag]["frames"].append(dict(G=g,crop=box,seconds=seconds,samples=n))
            tiles.append(caption(image,g,f"{tag}   {seconds:.2f}s    {n} spp"))
        images.append(tiles)
    grid(dest,list(zip(*images,strict=True)))
    return receipt


def main():
    p = argparse.ArgumentParser()
    p.add_argument("clip")
    p.add_argument("take")
    args = p.parse_args()
    folder = OUT/args.clip/"review"
    prev = ("CutB","PlateB")
    third = ("CutC","PlateC")
    now = (args.clip,args.take)
    groups = [
        ("needle",("CutA","PlateA"),prev,[(1361,-1,0),(1566,-1,0)]+[(g,370,40) for g in range(1713,1716)]),
        ("moon",prev,now,[(1275,-1,0),(2035,629,387),(2138,643,5),(2201,0,104),(2247,0,104)]),
        ("phase",prev,now,[(2138,-1,0),(2247,-1,0),(2321,-1,0),(2415,-1,0),(2492,-1,0)])]
    if now!=third:
        groups.extend([
            ("light",third,now,[(1286,-1,0),(1332,64,30),(1568,70,9),(1741,296,164),(1916,-1,0)]),
            ("detail",third,now,[(2035,768,78),(2201,0,98),(2247,0,98),(2405,60,194),(2415,-1,0)])])
    fourth = ("CutD","PlateD")
    if now!=third and now!=fourth:
        groups.extend([
            ("swell",fourth,now,[(1297,-1,0),(1329,216,0),(1332,85,53),(1333,112,54),(1361,-1,0)]),
            ("instrument",fourth,now,[(1566,-1,0),(1713,365,149),(1741,268,201),(1755,268,201),(1918,-1,0)]),
            ("eyepiece",fourth,now,[(g,756,344) for g in range(2008,2014)]),
            ("shade",fourth,now,[(2201,244,215),(2247,244,215),(2321,739,382),(2346,739,382),(2550,281,220)])])
    records = {}
    for name,left,right,points in groups:
        records[name] = review(folder/(name+"_compare.png"),left,right,points)
    save(folder/"revisions.json",records)


if __name__=="__main__":
    main()
