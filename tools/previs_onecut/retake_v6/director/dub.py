"""MP4の映像とAACを再圧縮せずに結合し、PTSと全パケット、復号後の音声を照合。"""
from pathlib import Path
import sys, subprocess, hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'master'))
from timeline import *
import cut,gates,encode
from fractions import Fraction

RESCORE=OUT/'rescore'
AAC=RESCORE/'preview.m4a'

def pcm(path):
    z=subprocess.check_output([*encode.VIDEO,'-i',str(path),'-map','0:a:0','-c:a','pcm_f32le','-f','f32le','-'])
    assert len(z)==8*1600*cut.N
    return hashlib.sha256(z).hexdigest()

def merge(negative,target,work,proxy):
    work.mkdir(exist_ok=True,parents=True)
    cfg=read(RESCORE/'audio.json')
    assert cfg['sha256']==sha(AAC) and cfg['pcm_sha256']==sha(RESCORE/'master.wav')
    assert cfg['samples']==1600*cut.N and cfg['clipped']==0 and cfg['peak4_db']<0
    assert read(HOME/'times.json')['head']==list(cut.BOUNDARIES)
    video=encode.inspect(negative,n=cut.N,proxy=proxy)
    dst=target.with_suffix('.building.mp4')
    cmd=[*encode.VIDEO,'-y','-i',str(negative),'-i',str(AAC),'-map','0:v:0','-map','1:a:0',
         '-c','copy','-map_metadata','-1','-movflags','+faststart',*encode.TIMESCALE,str(dst)]
    subprocess.run(cmd,check=True)
    check=json.loads(subprocess.check_output([sys.executable,HERE/'verify_mux.py',negative,AAC,dst]))
    assert check['ok']
    sound=encode.inspect(dst,cut.N,proxy=proxy,audio=True)
    assert video['video_payload']==sound['video_payload'] and video['decoded']==sound['decoded']
    pcm_hash=pcm(dst)
    assert pcm_hash==pcm(AAC)
    if target.exists():assert sha(target)==sha(dst)
    dst.replace(target)
    dump(work/'packet_check.json',check)
    dump(work/'av.json',dict(file=target,audio=sha(AAC),video=video['sha256'],**sound))
    report=dict(file=target,video=video['sha256'],sha256=sound['sha256'],stream=video['video_payload'],
        samples=cfg['samples'],frames=cut.N,decoded_pcm=pcm_hash,clock=sha(HOME/'times.json'),
        packets=sha(work/'packet_check.json'),av=sha(work/'av.json'),aac=sha(AAC),source=sha(Path(__file__)))
    dump(work/'mux.json',report)
    print('MUX',target,report['frames'],report['samples'],report['sha256'])

HOME=OUT/'director'
if __name__=='__main__':
    group,index=sys.argv[1:]
    if group=='B':
        root=gates.book('B',index)
        merge(root/SHORT,root/SHORT.replace('.mp4','_sfx.mp4'),root/'show/dub',True)
    elif group=='D':
        gates.approvals('D')
        root=gates.book('D',index)
        merge(SILENT,SOUND,root,False)
        dump(RESCORE/'mux.json',read(root/'mux.json'))
    else:raise ValueError(group)
