"""上映原版・章付き軽量版・同じ動作で比較する映像と音付き抜粋を作る。"""
import argparse
from fractions import Fraction
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from catalog import HERE,clk,CHAPTERS,EXCERPTS,FILM,SILENT,PREVIEW,PAIR,OLD_FILM
sys.path.insert(0,str(HERE.parent/'finish'))
from cut import tl,OUT,peer,validate,bind
import encode
import watch
import clockcheck

EXPECTED = '9f2c09a763f7132d074c2a00bef6b9e977377c8d20f0bfaaa80afb14f3aec58d'
MIX = OUT/'sound/master.m4a'
START = [*encode.VIDEO,'-y','-threads','4']
TAIL = ['-movflags','+faststart',*encode.TIMESCALE]
TAGS = 'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709'
FILTER = (f'[0:v]{TAGS},scale=960:540:flags=lanczos,setsar=1[left];'
          '[1:v]scale=960:540:flags=lanczos,setsar=1[right];'
          '[left][right]hstack=inputs=2:shortest=1[pair];'
          f'[2:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,{TAGS}[ribbon];'
          f'[ribbon][pair]vstack=inputs=2,{TAGS}[out]')
FONTS = Path('/System/Library/Fonts')


def audio(path):
    args = [*START,'-i',str(path),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-']
    return subprocess.check_output(args).decode().strip().split('=')[1]


def write(path,cmd):
    tmp = path.with_suffix('.writing.mp4')
    subprocess.run([*START,*cmd,*TAIL,str(tmp)],check=True)
    tmp.replace(path)


def clips(path):
    folder = path.parent/'clips'
    folder.mkdir(exist_ok=True)
    reports = []
    for key,title,first,last in EXCERPTS:
        n = last-first+1
        assert n%16==0
        dest = folder/(key+'.mp4')
        start,stop = clk.sample(first),clk.sample(last+1)
        # 旗の接地直前にカメラが止まる。微細な砂の凹凸を前後のコマから
        # 補うと隣の露光に寄るため、この短い区間だけ符号量を増やす。
        params = []
        if key=='Landing':
            contact = clk.EVENTS['planting']-first
            assert 23<=contact<n-3
            params = ['-x264-params',f'zones={contact-23},{contact+3},b=2']
        # 音は復号標本を正確に切る。抜粋だけ AAC を再符号化する。
        write(dest,['-i',str(path),'-vf',f'trim=start_frame={first-1}:end_frame={last},setpts=PTS-STARTPTS',
           '-af',f'atrim=start_sample={start}:end_sample={stop},asetpts=PTS-STARTPTS',
           '-c:v','libx264','-crf','13',*params,'-g','45','-preset','medium','-threads:v','5',
           '-profile:v','high','-level:v','4.1','-pix_fmt','yuv420p',*encode.FLAGS,
           '-map_metadata','-1','-c:a','aac','-b:a','320k'])
        rec = check(dest,1280,720,n)
        rec.update(label=title,first=first,last=last,start=start,stop=stop)
        reports.append(rec)
    tl.dump(path.parent/'excerpts.json',reports)


def check(path,w,h,n,ref=None):
    p = encode.probe(path,'-show_streams','-show_chapters','-select_streams','v:0',
                     '-show_entries','frame=pts,key_frame,duration')
    s, = p['streams']
    assert (s['width'],s['height'],s['time_base'],s['codec_name'])==(w,h,'1/15360','h264')
    assert (s['start_pts'],s['duration_ts'],s['avg_frame_rate'])==(0,n*512,'30/1')
    assert encode.COLOR.items()<=s.items() and s['sample_aspect_ratio']=='1:1'
    assert [r['pts'] for r in p['frames']]==list(range(0,n*512,512))
    assert all(r['duration']==512 for r in p['frames'])
    if path.name==PREVIEW:
        for i,(ch,(title,_)) in enumerate(zip(p['chapters'],CHAPTERS,strict=True)):
            assert ch['tags']['title']==title and p['frames'][clk.HEAD[i]]['key_frame']
            for j,key in enumerate(('start','end')):
                assert abs(Fraction(ch['time_base'])*ch[key]-Fraction(clk.HEAD[i+j],30))<=.001
    if ref:
        assert audio(path)==audio(ref)
    hashes = set(watch.digest(raw) for raw in watch.frames(path,w,h,n))
    assert len(hashes)==n, (path,n,len(hashes))
    clockcheck.run(path,n,path.with_suffix('.pts.json'))
    return dict(file=path.name,width=w,height=h,unique=len(hashes),frames=n,
                bytes=path.stat().st_size,sha256=tl.sha(path),aac=audio(path))


def master(home):
    assert tl.read(OUT/'sound/mix.json')['measured']
    assert tl.read(OUT/'sound/mix.json')['aac_sha']==tl.sha(MIX)
    bind(home,[validate(home,g) for g in range(1,clk.N+1)])
    silent,film = home/SILENT,home/FILM
    stamp = tl.sha(home/'order.json')
    master = encode.render(home/'plates',1,clk.N,False,silent)
    write(film,['-i',str(silent),'-i',str(MIX),'-map','0:v:0','-map','1:a:0',
                '-c','copy','-map_metadata','-1'])
    final = encode.inspect(film,clk.N,False,True)
    assert final['video_payload']==master['video_payload']
    report = check(film,1280,720,clk.N,MIX)
    report.update(order=stamp,video=final['video_payload'],peak_mbit=final['peak_mbit'],
                  silent=master['sha256'],ffmpeg=master['ffmpeg'])
    tl.dump(home/'encoded.json',report)
    print(report,flush=True)


def preview(path):
    meta = path.parent/'chapters.ffmeta'
    entries = [';FFMETADATA1','title=Dear Mars • Opening V8']
    for i,(title,_) in enumerate(CHAPTERS):
        entries.extend(['[CHAPTER]','TIMEBASE=1/30',f'START={clk.HEAD[i]}',f'END={clk.HEAD[i+1]}',
                        'title='+title])
    meta.write_text('\n'.join(entries)+'\n')
    points = ','.join(f'{x/30:.09f}' for x in clk.HEAD[:-1])
    dest = path.parent/PREVIEW
    write(dest,['-i',str(path),'-f','ffmetadata','-i',str(meta),'-map','0:v:0','-map','0:a:0',
          '-map_chapters','1','-map_metadata','1','-c:v','libx264','-crf','18','-maxrate','6200k',
          '-bufsize','11000k','-preset','slow','-threads:v','5','-profile:v','high','-level:v','4.1',
          '-g','60','-pix_fmt','yuv420p','-force_key_frames',points,*encode.FLAGS,'-c:a','copy'])
    tl.dump(path.parent/'light.json',check(dest,1280,720,clk.N,path))


def lettering(image):
    ink = ImageDraw.Draw(image)
    japan = next(FONTS.glob('*角*シック W5.ttc'),None) or next(FONTS.glob('* W5.ttc'))
    def put(x,y,text,point,c='#f0eeeb',num=False,anchor='lm'):
        font = ImageFont.truetype(str(FONTS/'Menlo.ttc' if num else japan),point)
        ink.text((x,y),text,font=font,fill=c,anchor=anchor)
    return put,ink


def title(path):
    image = Image.new('RGB',(1920,60),'#121417')
    put,ink = lettering(image)
    put(34,30,'V7',24,'#dee4ea',True)
    put(101,30,'比較用',19,'#b2bac3')
    put(994,30,'V8',24,'#ffac81',True)
    put(1061,30,'試写版　音声付き',19,'#fff2e4')
    put(1884,30,'DEAR MARS     /     30 FPS',19,'#a5abb6',True,'rm')
    ink.line((960,16,960,44),fill='#41444c')
    image.save(path)


def plate(j,heights):
    image = Image.new('RGB',(1280,720),'#111317')
    put,ink = lettering(image)
    gold,dim = '#ffb78c','#b8c1cd'
    put(142,110,'V8 で追加した上昇',39)
    put(1138,110,f'{j:02} / 30',32,gold,True,'rm')
    put(142,211,f'{heights[j]:05.2f} m',65,gold,True)
    put(1140,218,f'+{j/30:0.3f} s',32,dim,True,'rm')
    for y in [328,434,540]:
        ink.line((148,y,1132,y),fill='#363c43',width=2)
    points = [(148+i*984/30,540-212*(z-heights[0])/(heights[-1]-heights[0]))
              for i,z in enumerate(heights)]
    ink.line(points,fill='#555f69',width=4)
    ink.line(points[:j+1],fill=gold,width=6)
    x,y = points[j]
    ink.ellipse((x-10,y-10,x+10,y+10),fill=gold)
    put(143,608,'離床時を基準にした機体の高さ',26,dim)
    put(1140,608,'+1.000 s',24,dim,True,'rm')
    return image


def extension(order):
    start = clk.COVER-1-clk.EXTRA
    rows = order[start-1:clk.COVER-1]
    assert rows[0]['peer']==2277 and [r['peer'] for r in rows[1:]]==[None]*30
    heights = [r['capture']['height'] for r in rows]
    assert len(heights)==31 and all(x<y for x,y in zip(heights,heights[1:]))
    frames = b''.join(plate(i,heights).tobytes() for i in range(1,31))
    cmd = [*START,'-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-i','-',
           '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-f','rawvideo','-']
    buf = subprocess.check_output(cmd,input=frames)
    size = 1280*720*3//2
    assert len(buf)==30*size
    return {start+1+i:buf[i*size:(i+1)*size] for i in range(30)}


def comparison(path):
    assert tl.sha(OLD_FILM)==EXPECTED
    ribbon = path.parent/'ribbon.png'
    title(ribbon)
    dest = path.parent/PAIR
    temp = dest.with_suffix('.writing.mp4')
    frames = tl.read(path.parent/'order.json')
    extra = extension(frames)
    cmd = [*START,'-f','rawvideo','-pixel_format','yuv420p','-video_size','1280x720','-framerate','30',
           '-i','-','-threads','3','-i',str(path),'-framerate','30','-i',str(ribbon),
           '-filter_complex_threads','2','-filter_complex',FILTER,'-map','[out]','-map','1:a:0',
           '-c:v','libx264','-preset','medium','-threads:v','5','-crf','14','-profile:v','high',
           '-level:v','4.2','-g','60','-pix_fmt','yuv420p',*encode.FLAGS,'-c:a','copy',
           '-map_metadata','-1',*TAIL,str(temp)]
    it = enumerate(watch.frames(OLD_FILM,1280,720,3200),1)
    proof = []
    k = 0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        try:
            for r in frames:
                g = r['G']
                assert r['peer']==peer(g)
                if r['peer']:
                    assert k<r['peer']
                    while k<r['peer']:
                        k,left = next(it)
                else:
                    left = extra[g]
                proof.append(dict(G=g,v7=r['peer'],yuv420p=watch.digest(left)))
                encoder.stdin.write(left)
            assert k==3200 and next(it,None) is None
            encoder.stdin.close()
            assert encoder.wait()==0
        except BaseException:
            encoder.kill()
            raise
    temp.replace(dest)
    report = check(dest,1920,600,clk.N,path)
    report.update(left=proof,source=EXPECTED)
    tl.dump(path.parent/'comparison.json',report)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('version')
    parser.add_argument('actions',nargs='*')
    args = parser.parse_args()
    assert args.version.isidentifier()
    home = OUT/'prints'/args.version
    for task in args.actions or ['main','light','pair','clips']:
        if task=='main':
            master(home)
        else:
            assert tl.read(home/'encoded.json')['sha256']==tl.sha(home/FILM)
            {'light':preview,'pair':comparison,'clips':clips}[task](home/FILM)
