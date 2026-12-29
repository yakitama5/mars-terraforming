"""口頭カウントや手を下ろす動きを、上映時計を維持した音声入りの抜粋で確認する。"""
from pathlib import Path
import argparse
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'finish'))
import master
from master import tl,clk,encode,watch,clockcheck,OUT
from edit import file_code

CLIPS={
    'Window':(1401,1624),
    'Launch':(1934,2157),
    'Ice':(2158,2317),
    'Moon':(2309,2660),
}


def cut(take,name,testing=False):
    if not take.isidentifier():
        raise ValueError(take)
    first,last=CLIPS[name]
    n=last-first+1
    assert n%16==0
    root=OUT/('color' if testing else 'prints')/take
    seq=range(first,last+1)
    if testing:
        frames=[tl.read(root/f'log/{k:04}.json') for k in seq]
    else:
        validated=tl.read(root/'frames.json')
        frames=validated[first-1:last]
    assert all(r['G']==g and tl.sha(root/'plates'/file_code(g))==r['source']
               and not r.get('omitted') and not r.get('omitted_sky')
               for g,r in zip(seq,frames,strict=True))
    home=OUT/('tests' if testing else 'review')/take/'clips'
    home.mkdir(parents=True,exist_ok=True)
    label=f'Dear_Mars_v7_{name}'
    picture=home/(label+'.silent.mp4')
    audio=home/(label+'.m4a')
    output=home/(label+'.mp4')
    if not picture.exists():
        encode.render(root/'plates',first,n,False,picture)
    original=OUT/'sound/master.wav'
    start,end=clk.sample(first),clk.sample(last+1)
    proc=f'atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS'
    subprocess.run([*encode.VIDEO,'-y','-i',str(original),'-af',proc,'-c:a','aac','-b:a','288k',
                    '-movie_timescale','48000','-movflags','+faststart',str(audio)],check=True)
    master.mux(picture,audio,output)
    result=encode.inspect(output,n,False,True)
    check=home/(label+'.clock.json')
    clockcheck.run(output,n,check)
    qa=tl.read(check)
    hashes=[watch.digest(buf) for buf in watch.frames(output,1280,720,n)]
    assert len(set(hashes))==n
    assert qa['checks']['audio']['decoded']==end-start
    assert qa['diagnosis']['audio']['drift_samples']=='0'
    record=dict(first=first,last=last,frames=n,fps=30,start_sample=start,samples=end-start,
                source_sound=tl.sha(original),file=output,sha256=result['sha256'],unique=len(set(hashes)),
                picture=[x['source'] for x in frames],clockcheck=tl.sha(check),testing=testing)
    tl.dump(output.with_suffix('.json'),record)
    print(name,first,last,n,end-start,result['sha256'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('take')
    parser.add_argument('name',choices=[*CLIPS,'all'])
    parser.add_argument('--testing',action='store_true')
    args=parser.parse_args()
    for clip in CLIPS if args.name=='all' else (args.name,):
        cut(args.take,clip,args.testing)
