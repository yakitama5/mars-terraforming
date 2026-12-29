"""撮影ログの監査後に全枚復号、30fps等速読みと6→7可逆境界を検証。"""
from rate07 import *
from stream06 import inspect_stream,decode,timed,frames,md5
def encode(folder,preset):
    qa=folder/'qa';w,h=dims(folder);count=560
    ledger=read(qa/'ledger.json')
    assert ledger['capture']==sha(qa/'capture.json')and ledger['actual']==sha(qa/'actual.json')
    actual=read(qa/'actual.json')
    for p in actual:assert sha(folder/f"frames/{p['f']:04}.png")==p['sha']
    cmd=chain(folder,candidates()[preset])
    target=folder/f'scene07_{h}p30_{folder.name}.mp4'
    if not target.exists():
        pending=folder/'pending.mp4'
        dump(qa/'encode.json',dict(command=cmd,source=sha(Path(movie.FF)),recipe=preset,script=sha(Path(__file__))))
        subprocess.run(cmd,check=True)
        rows=decode(pending,folder,[w,h],count,folder/'frames/%04d.png')
        info=dict(mp4=target.name,sha256=sha(pending),size=[w,h],fps=30,duration_s=count/30,
                  count=count,unique=len(set(s['md5'] for s in rows)),color='bt709 matrix and primaries, iec61966-2-1 transfer, tv yuv420p',
                  pts_contiguous=True,crf=8,mean_mae=np.mean([s['mae']for s in rows]),seconds_per_frame=ledger['mean'],
                  end_sha256=actual[-1]['sha'],decode_sha256=sha(qa/'decoded.json'),capture_sha256=ledger['capture'])
        dump(folder/'movie.json',info);pending.replace(target)
    info=read(folder/'movie.json')
    assert cmd==read(qa/'encode.json')['command']
    assert sha(target)==info['sha256']and sha(qa/'decoded.json')==info['decode_sha256'] and info['capture_sha256']==ledger['capture']
    rows=read(qa/'decoded.json')
    for f,row in enumerate(rows,1):
        assert row['frame']==f and row['source']==actual[f]['sha'] and sha(folder/f'decoded/{f-1:04}.png')==row['png']
        assert row['rgb_sha256']==hashlib.sha256(get(folder,f,'decoded').tobytes()).hexdigest()
    assert len({p['rgb_sha256']for p in rows})==len({p['md5']for p in rows})==560
    dump(qa/'keys.json',dict(key=[r['frame']for r in rows if r['key']],classes={k:sum(r['kind']==k for r in rows)for k in 'IPB'}))
    print(info,flush=True)
    timed(target,qa,'decode')

def edge(take):
    qa=take/'qa'
    size=list(dims(take))
    LAST=previous(take)
    w,h=size
    sar=Fraction(16*h,9*w)
    keys=[]
    planes=[]
    recipe=[]
    for src,first in [(LAST,346),(take,1)]:
        mov=read(src/'movie.json')
        source=src/mov['mp4']
        assert sha(source)==mov['sha256'] and sha(src/'qa/decoded.json')==mov['decode_sha256']
        assert sha(src/'qa/capture.json')==mov['capture_sha256']
        track=read(src/'qa/decoded.json')
        samples,cmd=frames(source,first-1,first+14,mov['size'])
        recipe.append(dict(path=str(source.relative_to(BASE)),sha256=mov['sha256'],command=cmd))
        normalized=samples
        assert mov['size']==size
        for i,(b,c)in enumerate(zip(samples,normalized)):
            f=first+i
            assert md5(b)==track[f-1]['md5']
            keys.append(dict(scene=6 if src==LAST else 7,frame=f,G=F0+f-(360 if src==LAST else 0),hash=sha(src/f'frames/{f:04}.png'),
                        input_yuv=md5(b),normalized=md5(c)))
            planes.append(c)
    target=qa/'boundary.mp4'
    cmd=[*FFMPEG,'-s',f'{w}x{h}','-pix_fmt','yuv420p','-r','30','-f','rawvideo','-i','-',
         '-vf',f'setparams=range=tv:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,setsar=ratio={sar.numerator}/{sar.denominator}:max=10000','-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
         '-color_trc','iec61966-2-1','-c:v','libx264','-preset','medium','-crf','0','-movflags','+faststart',target]
    subprocess.run(cmd,input=b''.join(planes),check=True)
    rows=inspect_stream(target,qa,'edge',size,30)
    assert [k['G']for k in keys]==list(range(2661,2691))
    rgb=subprocess.run([*FFMPEG,'-i',target,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],
                       capture_output=True,check=True).stdout
    framebytes=w*h*3
    assert len(rgb)==30*framebytes
    before=None;entries=[]
    for j,m in enumerate(rows):
        assert keys[j]['normalized']==m['md5']
        cur=Image.frombytes('RGB',size,rgb[j*framebytes:(j+1)*framebytes])
        src=keys[j]
        entries.append((f"S{src['scene']} F{src['frame']}   G{src['G']}",cur))
        current=y(cur)
        m.update(src,Y=current.mean(),difference=None if before is None else np.abs(current-before).mean(),
                 bias=None if before is None else (current-before).mean(),rgb_sha256=hashlib.sha256(cur.tobytes()).hexdigest())
        before=current
    for i in (0,15):sheet(qa/f'edge_{1+i//15}.png','6から7　左上より再生順　境界クリップの復号',entries[i:i+15],3,(500,281))
    dump(qa/'edge.json',dict(input=recipe,command=list(map(str,cmd)),file=target.name,sha256=sha(target),frames=30,sar=str(sar),
              raw_yuv_exact_after_scale=True,source=sha(Path(movie.FF)),rows=rows))
    print('EDGE',sha(target),rows[15]['difference'])
    timed(target,qa,'edge')
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    encode(folder,sys.argv[2])
    edge(folder)
