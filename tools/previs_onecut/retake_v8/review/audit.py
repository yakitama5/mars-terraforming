"""最終ムービーの復号結果と原版・比較側の対応・実時間再生を照合する。"""
import argparse
from contextlib import ExitStack,contextmanager
from pathlib import Path
import sys
import subprocess

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'room'))
from media import OUT,tl,clk,FILM,PREVIEW,PAIR,OLD_FILM,EXPECTED,encode,watch,peer,EXCERPTS
watch.HEAD,watch.AFTER,watch.N = clk.HEAD,clk.FRAMES,clk.N
cv2.setNumThreads(1)


def analyze(folder):
    source = folder/FILM
    encoded = tl.read(folder/'encoded.json')
    order = tl.read(folder/'order.json')
    assert encoded['sha256']==tl.sha(source) and encoded['order']==tl.sha(folder/'order.json')
    assert len(order)==clk.N
    rows = [{k:r[k] for k in ('G','scene','frame','peer','PTS','sample','source')} for r in order]
    edges = watch.yuv(folder,source,rows,1280,720)
    watch.rgb(folder,source,rows,1280,720)
    result = watch.diagnostics(folder,rows)
    assert len(edges)==len(result['boundaries'])==6
    assert all(len({r[k] for r in rows})==clk.N for k in ('source','luma','rgb','yuv'))
    tl.dump(folder/'frames.json',rows)
    tl.dump(folder/'qc.json',dict(**result,edges=edges,film=encoded['sha256'],decoded=len(rows),
                                 frames=tl.sha(folder/'frames.json')))
    print('境界',[(d['first'],round(d['ratio'],3)) for d in result['boundaries']])
    print('最小PSNR',result['details']['psnr']['low'],'動きの照合対象',result['alerts'])
    assert min(r['psnr'] for r in rows)>40.


@contextmanager
def luma(path,w,h,n,scaled=False):
    # scale の出力形式を比較版と同じ 4:2:0 に固定してから、輝度面だけを抜く。
    vf = ('scale=960:540:flags=lanczos,' if scaled else '')+'format=yuv420p,extractplanes=y'
    cmd = [*encode.VIDEO,'-threads','3','-i',str(path),'-filter_threads','2','-map','0:v:0','-vf',vf,
           '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        def feed():
            for g in range(1,n+1):
                raw = p.stdout.read(w*h)
                if len(raw)!=w*h:
                    raise ValueError(f'{path.name} G{g} 輝度面が不足 {len(raw)} / {w*h}')
                yield np.frombuffer(raw,np.uint8).reshape(h,w)
        try:
            yield feed()
            assert not p.stdout.read(1)
            assert p.wait()==0
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


def pairs(folder):
    # 再圧縮後の比較映像の左右を、対応する時刻で縮小した旧・新原画と照合。
    assert tl.sha(OLD_FILM)==EXPECTED
    report = tl.read(folder/'comparison.json')
    assert tl.sha(folder/PAIR)==report['sha256']
    with (luma(OLD_FILM,960,540,3200,True) as old,
          luma(folder/FILM,960,540,clk.N,True) as new,
          luma(folder/PAIR,1920,600,clk.N) as shown):
        k,rows = 0,[]
        for g,(actual,source,stamp) in enumerate(zip(shown,new,report['left'],strict=True),1):
            desired = peer(g)
            assert stamp['G']==g and stamp['v7']==desired
            a,b = actual[60:,:960],actual[60:,960:]
            if desired:
                while k<desired:
                    previous = next(old)
                    k += 1
                assert k==desired
                left = cv2.PSNR(a,previous)
            else:
                left = None
            rows.append(dict(G=g,peer=desired,old_psnr=left,new_psnr=cv2.PSNR(b,source)))
        assert k==3200 and next(old,None) is None
    with (luma(folder/FILM,1280,720,clk.N) as new,
          luma(folder/PREVIEW,1280,720,clk.N) as mobile):
        for r,a,b in zip(rows,new,mobile,strict=True):
            r['light_psnr'] = cv2.PSNR(a,b)
    summary = {key:min((r[key],r['G']) for r in rows if r[key] is not None)
               for key in ('old_psnr','new_psnr','light_psnr')}
    print('左右と軽量版の最小PSNR',summary)
    tl.dump(folder/'registration.json',dict(minimum=summary,frames=rows))
    assert len(rows)==clk.N and min(s[0] for s in summary.values())>28.


def excerpts(folder):
    # 章の途中からの抜粋は映像と AAC の両方を再圧縮する。
    # 写真の比較だけでは音の切り出し位置を検査できない。
    def audio(path):
        raw = subprocess.check_output([*encode.VIDEO,'-i',str(path),'-map','0:a:0','-f','f32le','-'])
        return np.frombuffer(raw,'<f4').reshape(-1,2)

    src = folder/FILM
    source = tl.sha(src)
    assert source==tl.read(folder/'encoded.json')['sha256']
    mix = audio(src)
    assert len(mix)==clk.N*clk.SAMPLES
    checks = []
    # Ascent と Landing は煙の前後で重複する。本編を1回だけ読み、該当する両方に渡す。
    with ExitStack() as scope:
        records = tl.read(folder/'excerpts.json')
        active = []
        for (key,_,first,last),rec in zip(EXCERPTS,records,strict=True):
            piece = folder/'clips'/(key+'.mp4')
            assert rec['file']==piece.name and rec['sha256']==tl.sha(piece)
            assert (rec['first'],rec['last'])==(first,last)
            start,stop = clk.sample(first),clk.sample(last+1)
            track = audio(piece)
            assert len(track)==stop-start and (rec['start'],rec['stop'])==(start,stop)
            points = []
            width,pad = clk.RATE//4,clk.SAMPLES*2
            offsets = set(range(0,len(track)-width,clk.RATE//2))|{len(track)-width}
            for offset in sorted(offsets):
                i = start+offset
                for channel in (0,1):
                    window = track[offset:offset+width,channel].copy()
                    assert window.std()>1.e-6
                    base = mix[i-pad:i+width+pad,channel].copy()
                    match = cv2.matchTemplate(base,window,cv2.TM_CCOEFF_NORMED)
                    points.append(dict(offset=offset,channel=channel,lag=int(match.argmax())-pad,
                                       correlation=float(match.max())))
            assert all(p['lag']==0 and p['correlation']>.99 for p in points),key
            images = scope.enter_context(luma(piece,1280,720,last-first+1))
            tests = []
            checks.append(dict(file=piece.name,sha256=rec['sha256'],frames=tests,windows=points))
            active.append((first,last,images,tests))
        with luma(src,1280,720,clk.N) as film:
            earlier,current = next(film),next(film)
            for g,later in enumerate(film,2):
                for first,last,images,tests in active:
                    if first<=g<=last:
                        pic = next(images)
                        score = cv2.PSNR(current,pic)
                        margin = score-max(cv2.PSNR(t,pic) for t in (earlier,later))
                        tests.append(dict(G=g,psnr=score,margin=margin))
                earlier,current = current,later
    for item,rec in zip(checks,records,strict=True):
        pictures = item['frames']
        assert len(pictures)==rec['frames']
        print(item['file'],len(pictures),min(p['psnr'] for p in pictures),
              min(p['margin'] for p in pictures),min(p['correlation'] for p in item['windows']))
        assert all(p['margin']>0 for p in pictures),item['file']
    tl.dump(folder/'clip_alignment.json',dict(film=source,clips=checks))


def playback(folder):
    for path in (folder/FILM,folder/PREVIEW,folder/PAIR,OLD_FILM):
        n = 3200 if path==OLD_FILM else clk.N
        result = watch.timed(path,n)
        result.pop('command')
        tl.dump(folder/(path.stem+'.play.json'),result)
        print('等速復号',path.name,n,round(result['seconds'],3),flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('modes',nargs='*')
    args = cli.parse_args()
    assert args.take.isidentifier()
    for task in args.modes or ['decode','pairs','excerpts','live']:
        {'decode':analyze,'pairs':pairs,'excerpts':excerpts,'live':playback}[task](OUT/'prints'/args.take)
