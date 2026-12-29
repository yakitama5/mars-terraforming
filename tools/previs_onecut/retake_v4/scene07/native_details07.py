"""720p専用の比較シート。実機の窓奥と天空の微小輝点は固定視野と実カメラ追跡を明記。"""
from screen07 import *
from native07 import PRE
def display(folder):
    qa=folder/'qa';windows=[];box=[];curves=[]
    for f in range(153,162):
        crops=[];sample={'f':f}
        for name in ('frames','decoded'):
            im=get(folder,f,name)
            light=y(im)
            sample[name]=dict(stars=light[125:160,650:744].mean(),wall=light[155:295,345:390].mean())
            windows.append((f'f{f}   {name}',im.crop((285,58,871,452))))
        curves.append(sample)
    sheet(qa/'window_native.png','窓上部の星、後壁と金面｜本番原画、復号',windows,4,(500,336))
    detail=read(qa/'proxy_vs_native.json')
    for f in (116,121,144,159,160,206,265):
        pt=detail[f-1]['decoded']['patch'];x,j=scaled_center([pt['x'],pt['row']],dims(PRE))
        area=(x,j,x+320,j+184)
        a=get(PRE,f,'decoded').crop(area);b=zoom(get(folder,f,'decoded'),dims(PRE)).crop(area)
        d=Image.fromarray(np.minimum(255,abs(np.asarray(a,'f')-np.asarray(b,'f'))*8).astype('uint8'))
        box.extend([(f'f{f} preview {x},{j}',a),('720 native Lanczos',b),('8x',d)])
    sheet(qa/'proxy_patches.png','同じ時刻・試写画素数｜試写復号、本番復号、絶対差8倍',box,3,(430,247))
    frames=read(qa/'aperture.json');shots=[]
    for p in frames[-2:]:
        f=p['f']
        for source,g,k in [(STILL,'main','native'),(folder,'frames','raw'),(folder,'decoded','decoded')]:
            met=p['methods'][k];cur=get(source,f,g).crop(met['window'])
            shots.append((f'f{f}    {k}   Y {met["mean"]:.4f}',cur))
    sheet(qa/'aperture.png','金面開口の重心を追う｜承認静止、本番原画、本番復号',shots,3,(444,367))
    proof=read(qa/'proof_lights.json');shots=[]
    for mode in ('panel','lining'):
        for p in sorted((folder/mode).glob('*.png')):
            f=int(p.stem);rect=proof[f'{mode}{f}']['box']
            for label in ('frames','decoded',mode):
                shots.append((f'f{f}    {label}',get(folder,f,label).crop(rect)))
    sheet(qa/'proof_lights.png','実測域｜本番原画、復号、消灯または内布なし',shots,3,(404,280))
    star=read(qa/'results.json')['decoded']['stars']['peak']
    tr={p['frame']:p for p in read(MOTION/'trace.json')['samples']}
    t=star['a'];camera=tr[t];x,j=star['max_pixel']['xy']
    ray=np.array([(x-640)*36/1280,(360-j)*36/1280,-camera['lens_mm']])@np.asarray(camera['camera_world'])[:3,:3].T
    samples=[];pics=[]
    for f in range(t-4,t+6):
        pos=ray@np.asarray(tr[f]['camera_world'])[:3,:3]
        u,v=pos[:2]/(-pos[2])*tr[f]['lens_mm']*1280/36*[1,-1]+[640,360]
        a,b=int(u),int(v)
        sample=dict(f=f,xy=[u,v])
        for k in ('frames','decoded'):
            im=get(folder,f,k)
            cut=im.crop((a-14,b-10,a+15,b+11))
            pics.append((f'f{f} {k}',cut.resize((290,210),Image.Resampling.NEAREST)))
            spot=y(cut)[6:15,10:19]
            base=np.median(np.hstack([spot[0],spot[-1],spot[1:-1,0],spot[1:-1,-1]]))
            core=spot[1:-1,1:-1]
            sample[k]=dict(peak=core.max(),base=base,flux=np.maximum(0,core-base-1.).sum())
        samples.append(sample)
    sheet(qa/'star_native.png','追跡した同一光線を10倍に拡大｜本番原画、復号',pics,4,(290,210))
    dump(qa/'tracking.json',dict(window=curves,boxes=dict(stars=[650,125,744,160],wall=[345,155,390,295]),sky=samples))
    for r in [curves[6],curves[7],samples[4],samples[5]]:print(r)
if __name__=='__main__':display(CACHE/sys.argv[1])
