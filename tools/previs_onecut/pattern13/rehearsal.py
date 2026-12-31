"""改訂区間に現行の前後を付け、30fpsのまま試写する。番号の焼込みは比較ボードのみ。"""
import argparse
import subprocess

import cv2 as cv
from film import OUT, clock
from codec import FF, TAGS, SCALE, RGB
from screen import reel
from clock9 import check, load, sha
from develop13 import START, NEXT


def expose(home,a,b,wav=None):
    width=load_dimension(home,max(a,START[0]))
    h=width*9//16
    target=home/f"G{a}-{b}{'-sound' if wav else ''}.mp4"
    temp=target.with_suffix(".writing.mp4")
    cmd=[*FF,'-y','-f','rawvideo','-pixel_format','bgr24','-video_size',f'{width}x{h}',
         '-framerate','30','-i','pipe:0']
    if wav is not None:
        cmd+=['-i',str(wav),'-map','0:v:0','-map','1:a:0','-af',
              f'atrim=start_sample={1600*(a-1)}:end_sample={1600*b},asetpts=PTS-STARTPTS',
              '-ar','48000','-c:a','aac','-b:a','256k']
    else:
        cmd+=['-an']
    cmd+=['-vf',RGB,'-c:v','libx264','-preset','fast','-crf','11','-threads','5',
          '-g','30','-movflags','+faststart',*TAGS,*SCALE,str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for g in range(a,b+1):
            if START[0]<=g<NEXT:
                frame=home/f'plates/{g}.png'
                check(sha(frame)==load(home/f'camera/{g}.json')['sha256'],f'現像票 G{g}')
            else:
                frame=clock.source(g,clock.OUT/"PrintR3/plates")
            image=cv.imread(str(frame))
            check(image is not None and image.shape[1]>=width,frame)
            if image.shape[1]!=width:
                image=cv.resize(image,(width,h),interpolation=cv.INTER_AREA)
            proc.stdin.write(image.tobytes())
    check(proc.returncode==0,'圧縮')
    if target.exists():
        check(sha(target)==sha(temp),'試写変更は新しいテイクを指定')
        temp.unlink()
    else:
        temp.replace(target)
    return target


def load_dimension(home,g):
    first=cv.imread(str(home/f'plates/{g}.png'))
    check(first is not None,f'先頭の現像が必要 G{g}')
    return first.shape[1]


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('name')
    cli.add_argument('first',type=int)
    cli.add_argument('last',type=int)
    cli.add_argument('--wav',type=clock.Path)
    args=cli.parse_args()
    folder=OUT/'Print'/args.name
    check(folder.resolve().is_relative_to(OUT),'試写の保管先')
    movie=expose(folder,args.first,args.last,args.wav)
    reel(movie,args.first,args.last-args.first+1,live=True,columns=6,step=7,size=240)


if __name__=='__main__':
    main()
