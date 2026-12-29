"""粒子の入口と出口。短い静止診断で末尾の黒を別に検査する。"""
from codec07 import *
def compare(folder):
    qa=folder/'qa'; panels={}
    for data in read(qa/'film.json'):
        i=data['scene']; f=data['f']
        old=i!=7
        if i==7 and f not in (0,1,2,3,4,8,16,27,35,45,54,58,59,60,61,62,65):continue
        if old and ((i==5 and f!=263 or i==6 and f not in (1,13,324,359,360)) and 'bare'not in data):continue
        origin={5:S5,6:PRIOR,7:folder}[i]
        name=f'{f:04}.png'
        decoded=origin/f'decoded/{f-1:04}.png'if old else qa/('reset1'if f else 'reset0')/name
        targets=dict(bare=VAULT/'scene05/still01/clean'/name if i==5 else origin/('bare'if old else 'grainfree')/name,
            ordinary=origin/'ordinary'/name,source=origin/('frames'if old else 'main')/name,decoded=decoded)
        labels=['all']
        if 'helmet'in data['roi']:labels+=['helmet']
        for label in labels:
            crop=(490,302,800,483)if label=='all'else (481,191,791,372)
            key='on' if data['G']<2600 else ('boundary'if i==6 or f<5 else 'off')
            batch=panels.setdefault(key+'_'+label,[])
            for variant,path in targets.items():
                note=f'{i} / {f}   {variant}'
                if path.exists():
                    meta=data['reset'if i==7 and f==0 and variant=='decoded'else variant]
                    assert sha(path)==(meta['sha']if variant!='source'else data['sha'])
                    pic=Image.open(path).convert('RGB').crop(crop)
                    v=meta['all']
                    note+=f"   {v.get('component',0.):.3f}   {meta['hf']:.3f}"
                else:pic=Image.new('RGB',(310,181),(47,47,47));note+='    N/A'
                batch.append((note,pic))
    for key,batch in panels.items():
        for j in range(0,len(batch),20):
            sheet(qa/f'stock_{key}_{j//20+1}.png','同時刻の無粒子・通常・本線・復号｜全画面の回帰と高域、未撮影は N/A',batch[j:j+20],4,(437,255))
def end(folder,choice):
    qa=folder/'qa'
    preset=read(qa/'resets.json')['1'];cmd=preset['encode'].copy()
    n=29
    cmd[cmd.index('-frames:v')+1]=str(n)
    cmd[cmd.index('-x264-params')+1]=options(560,choice).split('zones=')[0]+'zones=0,28,b='+str(variants()[choice][2])
    raw=b''.join((folder/f'main/{i:04}.png').read_bytes()for i in range(532,561))
    stream=subprocess.run(cmd,input=raw,capture_output=True,check=True).stdout
    rgb=preset['decode'];yuv=rgb.copy();yuv[yuv.index('rgb24')]='yuv420p'
    size=1280*720
    def slices(cmd,k):
        blob=subprocess.run(cmd,input=stream,capture_output=True,check=True).stdout
        assert len(blob)==k*n
        return [blob[i*k:(i+1)*k] for i in range(n)]
    a=slices(rgb,size*3);b=slices(yuv,size*3//2)
    report=[];pics=[]
    for i,(r,s)in enumerate(zip(a,b)):
        f=532+i
        src=get(folder,f);pic=Image.frombytes('RGB',(1280,720),r)
        z=np.frombuffer(s[:size],np.uint8)
        report.append(dict(f=f,original_peak=int(np.asarray(src).max()),original_mean=y(src).mean(),mean=y(pic).mean(),
            max_y=y(pic).max(),max_rgb=int(np.asarray(pic).max()),tv_y=[int(z.min()),int(z.max())],
            RGB=hashlib.sha256(r).hexdigest(),YUV=hashlib.sha256(s).hexdigest()))
        if f>=557:pics.extend([(f'raw {f}',src),(f'decoded {f}',pic)])
    sheet(qa/f'black_{choice}.png','終端だけの診断｜左原画、右復号、増感なし',pics,2,(572,322))
    audit=dict(encode=cmd,rgb=rgb,yuv=yuv,png_input=hashlib.sha256(raw).hexdigest(),stream=hashlib.sha256(stream).hexdigest(),
        unique=[len(set(p[k]for p in report))for k in ['RGB','YUV']],strict=[bool((np.diff([r[k]for r in report[1:]])<0).all())for k in ['original_mean','mean']],values=report)
    dump(qa/f'black_{choice}.json',audit)
    print('Tail',choice,audit['unique'],audit['strict'],report[-1])
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    compare(folder)
    for choice in sys.argv[2:]or ['base']:end(folder,choice)
