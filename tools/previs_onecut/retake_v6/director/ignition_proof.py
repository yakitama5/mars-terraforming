"""旋回中の点火と最初の離床を先行試写。抜粋の頭と末尾だけモニター用に絞る。"""
from prepare import *
import cut,encode,subprocess
from director.launch import reference

def test(name,n,tag):
    assert name.isidentifier() and tag.isidentifier() and 230<=n<=482
    src=HOME/name
    out=OUT/'master_tests'/tag
    dest=out/'plates'
    dest.mkdir(exist_ok=True,parents=True)
    frames=[]
    for f in range(1,n+1):
        g=cut.frame(5,f)
        if f<=50:
            source,row=reference(f)
        else:
            raw=f+cut.SHIFT
            row=read(src/f'exposures/{raw:04}.json')[1][0]
            assert row['screen_G']==g and row['screen_frame']==f
            source=src/f'after/{g+cut.SHIFT:04}.png'
        assert row['source']==sha(source)
        plate=dest/f'{f:04}.png'
        write(plate,cv2.resize(get(source),(854,480),interpolation=cv2.INTER_AREA))
        frames.append(dict(G=g,file=source,source=row['source'],plate=sha(plate)))
    assert len({r['plate']for r in frames})==n
    movie=out/'check.mp4'
    v=encode.render(dest,1,n,True,movie)
    pcm=OUT/'rescore/master.wav'
    assert sha(pcm)==read(OUT/'rescore/audio.json')['pcm_sha256']
    sound=out/'Ignition_480p30_v6_workprint_sfx.mp4'
    start=cut.BOUNDARIES[4]*1600
    end=start+n*1600
    filt=(f'atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS,'
          f'afade=t=in:ss=0:ns=4800,afade=t=out:ss={n*1600-12000}:ns=12000')
    subprocess.run([*encode.VIDEO,'-y','-i',movie,'-i',pcm,'-map','0:v:0','-map','1:a:0',
                    '-c:v','copy','-af',filt,'-ar','48000','-c:a','aac','-b:a','320k',
                    '-movflags','+faststart',*encode.TIMESCALE,sound],check=True)
    av=encode.inspect(sound,n,True,True)
    assert av['video_payload']==v['video_payload']
    dump(out/'source.json',dict(frames=frames,file=sound,sha=sha(sound),pcm=sha(pcm),asset=av['video_payload'],
                  audition=filt,offset=start,count=n*1600))
    print(sound,sound.stat().st_size,n)
if __name__=='__main__':test(sys.argv[1],int(sys.argv[2]),sys.argv[3])
