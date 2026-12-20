"""画面内全域の一過性色、同時刻の別原画、符号化後の色の比較。"""
from pathlib import Path
import json,sys,subprocess
import numpy as np
D=Path(__file__).resolve().parent/'assets/v2_gallery_models/_pipeline_runs/scene07'
ff=(D.parent/'scene01/ffmpeg.path').read_text().strip()
it=sys.argv[-1]
def stream(src,video=False):
    args=['-i',str(src)] if video else ['-framerate','12','-start_number','1','-i',str(src/'frame_%04d.png')]
    with subprocess.Popen([ff,'-loglevel','error',*args,'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE) as proc:
        for n in range(132):
            yield np.frombuffer(proc.stdout.read(854*480*3),np.uint8).reshape(480,854,3).astype(np.int16)
        assert not proc.stdout.read(1)
        assert proc.wait()==0
def read(path):
    return np.frombuffer(subprocess.check_output([ff,'-loglevel','error','-i',str(path),'-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).reshape(480,854,3).astype(np.int16)
def masks(rgb):
    r,g,b=rgb.transpose(2,0,1)
    return dict(yellow=(g>125)&(g-b>58)&(r-g<55),green=(g-r>35)&(g-b>28),
                pink=(r-g>45)&(b-g>35),cyan=(g-r>48)&(b-r>53),blue=(b-r>55)&(b-g>44),
                red=(r-g>50)&(r-b>50),white=(np.minimum(r,np.minimum(g,b))>184))
def inspect(x,previous,following):
    result={}
    for key,m in x.items():
        isolated=m&~previous[key]&~following[key]
        coords=np.where(isolated)
        row=dict(total=int(m.sum()),single=len(coords[0]),high=int(m[:325,:].sum()))
        if row['single']:
            row['bounds']=[int(k.min()) for k in coords[::-1]]+[int(k.max()) for k in coords[::-1]]
        result[key]=row
    return result
def main():
    out={}
    for name,src in [('png',D/f'preview_{it}'),('decoded',D/f'scene07_480p12_iter_{it}.mp4')]:
        frames=stream(src,name=='decoded')
        rows={}
        cur=masks(next(frames))
        prev=cur
        for k in range(132):
            f=k*2+1
            nxt=masks(next(frames)) if k<131 else cur
            rows[f]=inspect(cur,prev,nxt)
            prev,cur=cur,nxt
        out[name]=rows
        for c in cur:
            a=[(f,v[c]['total'],v[c]['single'],v[c]['bounds']) for f,v in rows.items() if v[c]['single']>10]
            print(name,c,len(a),sorted(a,key=lambda r:r[2],reverse=True)[:5])
    differences={}
    video=iter(list(stream(D/f'scene07_480p12_iter_{it}.mp4',True)))
    originals=iter([a.astype('uint8') for a in stream(D/f'preview_{it}')])
    reversed_shots=iter([a.astype('uint8') for a in stream(D/f'reverse_{it}')])
    for f in [*range(1,265,2),264]:
        key=f'frame_{(f+1)//2:04}.png' if f%2 else 'end.png'
        a=next(originals).astype(np.int16) if f%2 else read(D/f'preview_{it}'/key)
        b=next(reversed_shots).astype(np.int16) if f%2 else read(D/f'reverse_{it}'/key)
        delta=np.abs(a-b).max(axis=2)
        y,x=np.where(delta>28)
        box=[int(x.min()),int(y.min()),int(x.max()),int(y.max())] if len(y) else None
        differences[f]=dict(mean=round(float(delta.mean()),4),max=int(delta.max()),high=len(y),bounds=box)
        if f%2:
            vid=next(video)
            diff=np.abs(vid-a).max(axis=2)
            differences[f].update(video_mae=round(float(diff.mean()),4),video_over80=int((diff>80).sum()))
        differences[f]['rgb']=[int(a.min()),round(float(a.mean()),3),int(a.max())]
        if f%2:differences[f]['video_rgb']=[int(vid.min()),round(float(vid.mean()),3),int(vid.max())]
        if f==1:
            seam={}
            for name,last in [('previous192',read(D.parent/'scene06/preview_2/end.png')),('previous191',read(D.parent/'scene06/preview_2/frame_0096.png')),('start',a),('encoded',vid)]:
                seam[name]=dict(min=int(last.min()),mean=float(last.mean()),delta_max=int(np.abs(last-a).max()),delta_mean=float(np.abs(last-a).mean()))
            print('SEAM',seam)
    del video
    print('END',[(f,differences[f]['rgb']) for f in (245,253,259,261,263,264)])
    around={}
    for f in range(41,87):
        src=D/f'preview_{it}'/f'frame_{(f+1)//2:04d}.png' if f%2 else D/f'originals_{it}'/f'original_{f:04d}.png'
        a=read(src)
        around[f]=dict(mean=float(a.mean()),minimum=int(a.min()),maximum=int(a.max()),delta=float(abs(a-previous).mean()) if f>41 else 0)
        previous=a
    print('PIVOT',[(f,round(x['mean'],2),round(x['delta'],2)) for f,x in around.items()])
    out['pivot']=around
    print('REVERSE',sorted([(v['high'],f,v['max'],v['bounds']) for f,v in differences.items()],reverse=True)[:15])
    print('MP4',sorted([(v['video_over80'],f) for f,v in differences.items() if f%2],reverse=True)[:10])
    (D/f'spectrum_{it}.json').write_text(json.dumps(dict(**out,reverse=differences,seam=seam),indent=2))
if __name__=='__main__':main()
