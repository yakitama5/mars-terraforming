"""V8の撮影票と挿入原画の順序を照合。連番を複製せず、一度だけ上映原版へ圧縮。"""
import argparse
import hashlib
from pathlib import Path
import subprocess

from clock9 import (BASE,OUT,FILM,LIGHT,MUTE,FPS,CUT,LAST,N,V8_N,CHAPTERS,
                    prior,source,load,save,check,sha,sample,cut_frame)
from codec import FF,RGB,TAGS,SCALE,probe

V8_KEY="082321edf1f6ca7f01997f1e5993cbf681f6e56c0dc03923a3995229c1365b45"
PRIOR_KEY="c636f3046899d4f82abf3eea5a858557282399c25768dde78a1fc45207b7d9cb"
CHAPTER_NAMES=["火星へ","草原を駆ける","月の出、航海と天体観測","窓辺の研究者","打ち上げ",
               "月に旗を立てる","新たな航路"]
CLIP="Dear_Mars_v9_voyage.mp4"
SILENT="Voyage_silent.mp4"
BEGIN=[*FF,"-n","-threads","6"]
END=["-movflags","+faststart",*SCALE]


def video_index(records):
    check(sha(records)==V8_KEY,str(records))
    old=load(records)
    check(len(old)==V8_N and all(r['G']==g and r['PTS']==(g-1)*512 and r["sample"]==sample(g)
          for g,r in enumerate(old,1)), "V8原画の順序")
    return old


def index(folder,records):
    old=video_index(records)
    rows={}
    for p in sorted(folder.glob("[0-9][0-9][0-9][0-9]_*.json")):
        data=load(p)
        for item in data['frames']:
            g=item["G"]
            check(g not in rows and tuple([item['cut'],item['F']])==cut_frame(g),f"挿入の原画番号 G{g}")
            rows[g]=item["sha256"]
    check(sorted(rows)==list(range(CUT+1,LAST+1)), "挿入原画の不足")
    order=[]
    for g in range(1,N+1):
        vintage=prior(g)
        key=old[vintage-1]['source'] if vintage else rows[g]
        cut,k=(None,None) if vintage else cut_frame(g)
        order.append(dict(G=g,v8=vintage,cut=cut,F=k,sha256=key,pts=(g-1)*512,sample=sample(g)))
    check(len({r['sha256'] for r in order})==N,"同一の原画ファイル")
    check([r['v8'] for r in order if r['v8']]==list(range(1,V8_N+1)),"V8映像の抜け")
    return order


def encode(path,order,plates,original,*,patches=None,size=(1280,720)):
    width,height=size
    check(width*9==height*16 and width%2==height%2==0 and height>0,"16:9の偶数画寸")
    patches={} if patches is None else patches
    temporary=path.with_suffix('.writing.mp4')
    params='keyint=120:scenecut=30:mbtree=0:ipratio=1.15:pbratio=1.08:aq-mode=3'
    # 最大帯域の制限下では複数スレッド間の進み方で画が変わる。原版と44秒も同じ条件に固定。
    level="5.0" if width<=2560 else "5.1" if width<=4096 else "6.2"
    cmd=[*BEGIN,"-f","image2pipe","-framerate","30","-c:v","png","-i","pipe:0","-an","-vf",RGB,
          "-c:v","libx264","-threads:v","1","-preset","medium","-crf","8","-level:v",level,
          "-x264-params",params,"-maxrate","144M","-bufsize","165M",*TAGS,*END,str(temporary)]
    check(not path.exists() and not path.is_symlink(),f"撮り直しは新しい出力先へ {path.name}")
    check(not temporary.exists() and not temporary.is_symlink(), f"作成中のファイルを保持 {temporary.name}")
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for row in order:
            g=row["G"]
            file=patches[g] if g in patches else source(g,plates,original)
            data=file.read_bytes()
            check(hashlib.sha256(data).hexdigest()==row["sha256"],f"原画照合 G{g}")
            check(data[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(data[16:20],'big')==width and
                  int.from_bytes(data[20:24],'big')==height and data[24:26]==b'\x08\x02',f"RGB G{g}")
            proc.stdin.write(data)
    check(proc.returncode==0,"映像の圧縮")
    video,=probe(temporary,"-show_streams")['streams']
    check(int(video['nb_frames'])==len(order) and video['duration_ts']==512*len(order)
          and video['width']==width and video['height']==height,"書き出し時計")
    temporary.replace(path)
    print(path.name,len(order),sha(path),flush=True)


def run(path,params):
    check(not path.exists() and not path.is_symlink(),f"別名を使用 {path.name}")
    part=path.with_name(path.stem+".writing"+path.suffix)
    check(not part.exists() and not part.is_symlink(),f"作成中のファイルを保持 {part.name}")
    subprocess.run([*BEGIN,*params,*END,str(part)],check=True)
    part.replace(path)
    print(path.name,path.stat().st_size,sha(path),flush=True)


def mux(video,wav,dest):
    run(dest,["-i",str(video),"-i",str(wav),"-map","0:v:0","-map","1:a:0",
              "-c:v","copy","-c:a","aac","-b:a","320k","-map_metadata","-1"])


def preview(movie):
    meta=movie.parent/"chapters.ffmeta"
    dest=movie.parent/LIGHT
    check(not dest.exists(),f"別名を使用 {dest.name}")
    entries=[";FFMETADATA1","title=Dear Mars • Opening V9 R1"]
    check(len(CHAPTER_NAMES)==len(CHAPTERS), "章数")
    for title,start,end in zip(CHAPTER_NAMES,CHAPTERS,(*CHAPTERS[1:],N+1)):
        entries+=["[CHAPTER]","TIMEBASE=1/30",f"START={start-1}",f"END={end-1}","title="+title]
    text="\n".join(entries)+"\n"
    if not meta.exists():
        meta.write_text(text,encoding="utf-8")
    check(meta.read_text(encoding="utf-8")==text,"章情報の版")
    keys=','.join(f'{(g-1)/FPS:.09f}' for g in CHAPTERS)
    # 帯域を制限した軽量版の並列圧縮で、同じ入力を再出力しても一部のGで差が出た。
    # 音と上映時計は保持し、軽量版の映像だけを1スレッドに固定する。
    run(dest,["-i",str(movie),"-f","ffmetadata","-i",str(meta),
        "-map","0:v:0","-map","0:a:0","-map_chapters","1","-map_metadata","1",
        "-c:v","libx264","-crf","18","-maxrate","6200k","-bufsize","11000k",
        "-preset","slow","-threads:v","1","-profile:v","high","-level:v","4.1",
        "-g","60","-pix_fmt","yuv420p","-force_key_frames",keys,*TAGS,"-c:a","copy"])


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("step",choices=["picture","sound","preview"])
    cli.add_argument("--edition",default="PrintR3")
    cli.add_argument("--sound",default="FoleyR1")
    cli.add_argument("--clip",action="store_true")
    cli.add_argument("--base",type=Path,default=BASE)
    cli.add_argument("--prior",type=Path,default=BASE.parent/"order.json")
    args=cli.parse_args()
    home=OUT/args.tag
    home.mkdir(parents=True,exist_ok=True)
    silent=home/(SILENT if args.clip else MUTE)
    movie=home/(CLIP if args.clip else FILM)
    if args.step=="picture":
        folder=OUT/args.edition
        order=index(folder,args.prior)
        if args.clip:
            order=order[CUT:LAST]
        encode(silent,order,folder/'plates',args.base)
        save(home/"order.json",order)
    elif args.step=="sound":
        pcm=OUT/args.sound/("insert.wav" if args.clip else "master.wav")
        mux(silent,pcm,movie)
    else:
        check(not args.clip,"軽量版は全編のみ")
        preview(movie)


if __name__=="__main__":
    main()
