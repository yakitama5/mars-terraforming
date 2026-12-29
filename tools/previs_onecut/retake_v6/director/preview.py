"""再撮影の前後1秒を含め、音声原盤から上映と同じ標本範囲を抜き出して比較する。"""
from prepare import *
import cut,encode,subprocess
from fractions import Fraction

def dub(movie,target,start,n):
    pcm=OUT/'rescore/master.wav'
    assert sha(pcm)==read(OUT/'rescore/audio.json')['pcm_sha256']
    assert 0<=start and start+n<=cut.N
    offset=start*1600
    temp=target.with_suffix('.work.mp4')
    filt=f'atrim=start_sample={offset}:end_sample={offset+n*1600},asetpts=PTS-STARTPTS'
    subprocess.run([*encode.VIDEO,'-y','-i',movie,'-i',pcm,'-map','0:v:0','-map','1:a:0',
                    '-c:v','copy','-af',filt,'-ar','48000','-c:a','aac','-b:a','320k',
                    '-movflags','+faststart',*encode.TIMESCALE,temp],check=True)
    v,a=encode.probe(temp,'-show_streams')['streams']
    assert int(v['nb_frames'])==n and v['start_pts']==a['start_pts']==0
    assert all(s['duration_ts']*Fraction(s['time_base'])==Fraction(n,30)for s in (v,a))
    get_hashes=lambda p: [r['data_hash']for r in encode.probe(p,'-select_streams','v:0','-show_entries','packet=data_hash','-show_data_hash','sha256')['packets']]
    assert get_hashes(temp)==get_hashes(movie)
    if target.exists():assert sha(target)==sha(temp)
    temp.replace(target)
    return dict(source=movie,file=target,frames=n,sample=offset,samples=n*1600,sha=sha(target),audio=sha(pcm),command=filt)

def window(version):
    root=HOME/version
    joins=read(root/'joins.json')
    items=[]
    for r in joins['clips']:
        if r['name']=='before':continue
        src=BASE/r['file']
        assert sha(src)==r['sha256']
        first,last=map(cut.project,(r['first'],r['last']))
        assert last-first==r['last']-r['first']
        items.append(dub(src,src.with_name(r['name']+'_480p30_sfx.mp4'),first-1,last-first+1))
    dump(root/'sound.json',items)
    print('試写',version,[(r['frames'],r['sample'])for r in items])

if __name__=='__main__':window(sys.argv[1])
