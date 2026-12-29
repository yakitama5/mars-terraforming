"""再撮影の両端を前後1秒ずつ旧原板に挟み、カットの中の差し替えも検査する。"""
from prepare import *
import subprocess
from spray21.splice import splice

def run(version,*others):
    assert version.isidentifier()
    root=HOME/version
    activity=read(root/'light.json')
    scene=activity['scene']
    shots=activity['captures']
    first=shots[0]['G']
    last=shots[-1]['G']
    assert [s['G']for s in shots]==list(range(first,last+1))
    start=max(1,first-30)
    end=min(N,last+30)
    positions={}
    checks={}
    for item in (version,*others):
        assert item.isidentifier()
        folder=HOME/item
        checks[item]=sha(folder/'light.json')
        for frame in read(folder/'light.json')['captures']:
            g=frame['G']
            if not start<=g<=end:continue
            assert g not in positions,(item,g)
            path=folder/f'after/{g:04}.png'
            assert frame['source']==sha(path)
            positions[g]=path
            if item==version:assert frame['original']==sha(folder/f'before/{g:04}.png')
    def screen(g,side):
        p=FIRST/f'plates/{g:04}.png'
        if side=='before'and first<=g<=last:p=root/side/f'{g:04}.png'
        if side=='after':p=positions.get(g,p)
        return get(p)
    return deliver(version,scene,screen,start,end,(first,last),adjacent=checks)

def deliver(version,scene,screen,start,end,anchors,**notes):
    root=HOME/version
    checks=[]
    assert end-start>=6
    for g in anchors:
        center=min(end-3,max(start+3,g))
        a,b=[[screen(i,side) for i in range(center-3,center+4)]for side in ('before','after')]
        checks.append(dict(center=center,seam=g,**splice(a,b)))
    files=[]
    for side in ['before','after','both']:
        width=2560 if side=='both' else 1280
        output=root/f'{side}_480p30.mp4'
        temp=output.with_suffix('.work.mp4')
        filt='scale='+str(854 if width==1280 else 1708)+':480:flags=lanczos:out_color_matrix=bt709,setsar=1280/1281:max=10000'
        cmd=['ffmpeg','-nostdin','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{width}x720','-r','30',
             '-i','-','-an','-filter:v',filt,'-c:v','libx264','-preset','fast','-crf','12','-pix_fmt','yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-threads','4','-movflags','+faststart',str(temp)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE)as proc:
            for g in range(start,end+1):
                row=screen(g,side) if width==1280 else cv2.hconcat([screen(g,x)for x in ('before','after')])
                proc.stdin.write(row.tobytes())
            proc.stdin.close()
            assert proc.wait()==0
        reader=cv2.VideoCapture(str(temp))
        assert reader.get(cv2.CAP_PROP_FPS)==30.
        unique=set()
        for i in range(start,end+1):
            ok,bgr=reader.read()
            assert ok and bgr.shape==(480,854*(width//1280),3)
            unique.add(hashlib.sha256(bgr).digest())
        assert not reader.read()[0]
        reader.release()
        assert len(unique)==end-start+1
        temp.replace(output)
        files.append(dict(name=side,file=output,sha256=sha(output),unique=len(unique),first=start,last=end))
        print(version,side,len(unique),flush=True)
    dump(root/'joins.json',dict(sources=sha(root/'light.json'),scene=scene,seams=checks,clips=files,**notes))

if __name__=='__main__':run(*sys.argv[1:])
