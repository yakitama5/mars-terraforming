"""第3章の36秒と必要な差し替えを、改訂1の原画から全7章の別テイクにする。"""
import argparse
from fractions import Fraction
from pathlib import Path
import sys

from schedule import (ROOT, FIRST, NEXT, name, folder, inside, baseline, scene_number,
                      BASELINE)
from clock9 import (check, load, sha, save, ASSETS, BASE, CHAPTERS, FPS, N, RATE, SPF, source)
from editor import encode, mux, run, CHAPTER_NAMES
from codec import TAGS, probe

sys.path.insert(0,str(ROOT/'current'))
import edit

MASTER='Dear_Mars_V9_R2_720p30_sfx.mp4'
MUTE='Dear_Mars_V9_R2_720p30.mp4'
LIGHT='Dear_Mars_V9_R2_preview.mp4'


def viewable(movie):
    """全7章の開始時刻でシークできる、同じ音声の軽量版。"""
    meta=movie.parent/'chapters.ffmeta'
    entries=[';FFMETADATA1','title=Dear Mars • Opening V9 R2']
    check(len(CHAPTER_NAMES)==len(CHAPTERS)==7,'全7章')
    for title,start,end in zip(CHAPTER_NAMES,CHAPTERS,(*CHAPTERS[1:],N+1)):
        entries+=['[CHAPTER]','TIMEBASE=1/30',f'START={start-1}',f'END={end-1}','title='+title]
    with meta.open('x',encoding='utf8') as f:
        f.write('\n'.join(entries)+'\n')
    keys=','.join(f'{(g-1)/FPS:.09f}' for g in CHAPTERS)
    dest=movie.parent/LIGHT
    run(dest,['-i',str(movie),'-f','ffmetadata','-i',str(meta),'-map','0:v:0','-map','0:a:0',
        '-map_chapters','1','-map_metadata','1','-c:v','libx264','-crf','18','-maxrate','6200k',
        '-bufsize','11000k','-preset','slow','-threads:v','1','-profile:v','high','-level:v','4.1',
        '-g','60','-pix_fmt','yuv420p','-force_key_frames',keys,*TAGS,'-c:a','copy'])
    check_preview(dest)


def check_preview(movie):
    # MP4の章トラックは別ストリームなので本編と分ける。章はms精度。
    info=probe(movie,'-show_streams','-show_chapters','-show_format')
    a,v=[next(s for s in info['streams'] if s['codec_type']==kind) for kind in ('audio','video')]
    check((v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'])==(1280,720,N,'30/1')
          and v['start_pts']==0 and v['duration_ts']==N*512 and v['time_base']=='1/15360','軽量版の映像')
    check(a['time_base']==f'1/{RATE}' and a['start_pts']==0 and a['duration_ts']==N*SPF
          and a['channels']==2 and a['codec_name']=='aac','軽量版の音')
    check(info['format']['tags']['title'].endswith('V9 R2'),'軽量版の版')
    chapters=info['chapters']
    check(len(chapters)==7,'章数')
    for ch,first,end,title in zip(chapters,CHAPTERS,(*CHAPTERS[1:],N+1),CHAPTER_NAMES):
        unit=Fraction(ch['time_base'])
        check(abs(ch['start']*unit-Fraction(first-1,FPS))<=.001 and
              abs(ch['end']*unit-Fraction(end-1,FPS))<=.001 and ch['tags']['title']==title,title)


def part(take):
    return inside(folder('Print',take),'index.json')


def allocation(path,extra,fixes,identity):
    table=load(path)
    check([r['G'] for r in table['frames']]==list(range(FIRST,NEXT)),
          'パターン13の本体は途中の抜けのない1,080コマ')
    marks={}
    files,records=edit.combine([path,*extra],fixes,identity,marks)
    check(all(g in files for g in range(FIRST,NEXT)),'対象の全コマを登録')
    return files,records,marks


def revised(order,plates,files):
    """上映表の元の8区分を引き継がず、差し替えた区間だけを新01〜12に振り直す。"""
    for g,row in enumerate(order,1):
        path=files[g] if g in files else source(g,plates,BASE)
        row['image']=path.relative_to(ROOT).as_posix()
        if FIRST<=g<NEXT:
            row['cut'],row['F']=scene_number(g)
            row['pattern']=13
    return order


def freeze(print_take,sound,extra=(),fixes=()):
    identity=baseline()
    plates,_,order,model=edit.open_cut()
    check(model==BASELINE,'元の試写の照合')
    files,records,marks=allocation(part(print_take),extra,fixes,identity)
    wav=inside(folder('Sound',sound),'master.wav')
    pcm=edit.audio(wav)
    book=load(wav.parent/'cues.json')
    check(book['pcm']==pcm and book['revision']==2 and book['interval']==[FIRST,NEXT-1],'音の編集票')
    old,size=edit.select(order,plates,files,marks)
    revised(order,plates,files)
    check(sha(edit.SETTINGS)==identity and len(old)==len(files),'上映表を照合')
    report=dict(revision=2,reference=BASELINE,edition=identity,frames=N,fps=FPS,size=list(size),
                chapters=CHAPTERS,images=print_take,sound=sound,pcm=pcm,cues=sha(wav.parent/'cues.json'),
                indices=records,old=old,order=order)
    print(f'{N} コマ　{len(old)} 枚差替　{size[0]}×{size[1]}　{FPS}fps　{sound}　{pcm}',flush=True)
    return report,files,plates,wav


def screen(home,plan,patches,plates,wav,light=True):
    check(not home.exists(),'試写先を別名にする')
    home.mkdir(parents=True,exist_ok=False)
    size=tuple(plan['size'])
    check(not light or size==(1280,720),'章付き版は720p')
    film,negative=home/MASTER,home/MUTE
    if size!=(1280,720):
        film,negative=[home/m.name.replace('720p',f'{size[1]}p') for m in (film,negative)]
    encode(negative,plan['order'],plates,BASE,patches=patches,size=size)
    edit.check_edition(plan['edition'])
    check(sha(wav)==plan['pcm'],'結合前の音声')
    mux(negative,wav,film)
    edit.check_movie(film,size)
    movies=[film,negative]
    if light:
        viewable(film)
        movies.append(home/LIGHT)
    edit.check_edition(plan['edition'])
    check(sha(wav)==plan['pcm'] and sha(wav.parent/'cues.json')==plan['cues'],'結合後の音声')
    plan['movies']={m.name:sha(m) for m in movies}
    plan['movie']=plan['movies'][film.name]
    save(home/'edit.json',plan)
    print(home.relative_to(ROOT),plan['movie'],flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('show',type=name)
    p.add_argument('print_take',type=name)
    p.add_argument('sound',type=name)
    p.add_argument('--other',action='append',type=Path,default=[],help='他区間の上映表を追加')
    p.add_argument('--replace',action='append',type=Path,default=[],help='指定した上映表のGだけを再修正')
    p.add_argument('--no-preview',action='store_true')
    p.add_argument('--run',action='store_true',help='省略時は照合のみ')
    a=p.parse_args()
    home=folder('Show',a.show)
    check(not home.exists(),f'新しい出力名を指定 {home.name}')
    plan=freeze(a.print_take,a.sound,a.other,a.replace)
    if a.run:
        screen(home,*plan,light=not a.no_preview)


if __name__=='__main__':
    main()
