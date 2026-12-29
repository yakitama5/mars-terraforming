"""MetalとOIDNの実ログ、ライト抽選、原画と撮影毎の入力指紋を照合する。"""
from base05 import *
from gallery04 import sheet,plot,BG,WHITE,FONT,JP,SMALL
from PIL import Image,ImageDraw
import re,numpy as np
def collect(folder,partial=False):
    records={}
    for log in sorted(folder.glob('*.log')):
        for part in log.read_text().split('BEGIN_FRAME ')[1:]:
            case,f=part.splitlines()[0].split()
            tag=f'SHOT {case} {f} '
            if tag not in part:continue
            block,rest=part.split(tag,1)
            pic=folder/case/f'{int(f):04}.png'
            name=str(pic.relative_to(folder))
            side=pic.with_suffix('.json')
            r=read(side)
            assert r['sha256']==sha(pic) and r['frame']==int(f) and r['group']==case
            assert abs(float(rest.split()[0])-r['seconds'])<.00051
            matches={}
            for text in ('Path tracing on:', 'Denoising on:'):
                lines=[s.split('|')[-1].strip()for s in block.splitlines() if text in s]
                assert len(lines)==1 and '(Metal)'in lines[0]and'Apple M5 Pro'in lines[0],(name,text,lines)
                matches[text]=lines[0]
            assert block.count('Type: OpenImageDenoise')==1
            assert name not in records
            sent=re.findall(r'Number of lights sent to the device: (\d+)',block)
            tree=re.findall(r'Use light (tree|distribution) with (\d+) emitters?',block)
            counts=re.findall(r'Rendered (\d+) samples in [\d.]+ seconds\s*$',block,re.M)
            if 'mode'in r:
                cfg=folder/(r['mode']+'_source.json')
                assert r['source']==sha(cfg)
                source=read(cfg)
                assert r['registration']==source['order']
                for p,v in source['scripts'].items():assert sha(BASE/p)==v,p
                assert r['settings']==sha(folder/'settings.json')==source['settings']
                assert r['inputs']==sha(HERE/'input.json')==source['inputs']
                assert r['device']=='GPU' and r['gpu_oidn'] and not r['persistent']
                if r['mode']=='launch':
                    assert tree==[('tree',sent[0])],(name,sent,tree)
                    assert r['tree'] and r['volume'][0]>=8 and r['volume'][1]<=.35
                else:assert not r['tree']
                assert len(counts)==1 and int(counts[0])==r['samples'],(name,counts)
            else:
                assert r['linear']['npz']==sha(pic.with_suffix('.npz'))
            records[name]=dict(group=case,frame=int(f),seconds=r['seconds'],sha256=r['sha256'],json=sha(side),
               source=r.get('source'),log=log.name,block=hashlib.sha256(block.encode()).hexdigest(),gpu=matches,oidn=True,
               lights=sent,sampling=tree,samples=counts)
    if not partial:
        actual={str(p.relative_to(folder))for p in folder.glob('*/*.png') if p.parent.name not in ('qa','decoded')}
        assert set(records)==actual,(actual-set(records),set(records)-actual)
    return records
def image(folder,f,group='frames'):
    if group=='v3':path=OLD/f'{f+97:04}.png'
    elif group=='previous':path=LAST/f'frames/{636+f:04}.png'
    else:path=folder/group/f'{f:04}.png'
    return Image.open(path).convert('RGB')
def y(a):return np.asarray(a,np.float32)@np.asarray([.2126,.7152,.0722],'f')
def dist(x):
    a=np.abs(x)
    return dict(mae=a.mean(),bias=x.mean(),p95=np.percentile(a,95),maximum=a.max())
def pair(a,b):
    diff=y(a)-y(b)
    yy,xx=diff.shape
    # 同じ画素区間で局所の平均と符号付き輝度差を検査。480pは端数を等分。
    blocks=[row.mean()for strip in np.array_split(diff,18)for row in np.array_split(strip,32,axis=1)]
    return dict(luma=dist(diff),rgb=dist(np.asarray(a,float)-np.asarray(b,float)),tile=dist(np.array(blocks)))
def compare(folder,frames,a,b,label,title):
    entries=[];values={}
    for f in frames:
        left=image(folder,f,a);right=image(folder,f,b)
        values[str(f)]=pair(left,right)
        err=Image.fromarray(np.minimum(255,np.abs(np.asarray(left,int)-np.asarray(right,int))*8).astype('uint8'))
        entries.extend([(f'f{f}  {a}',left),(f'f{f}  {b}',right),(f"8x   Y MAE {values[str(f)]['luma']['mae']:.3f}",err)])
    for j in range(0,len(entries),15):
        sheet(folder/'qa'/f'{label}_{j//15+1}.png',title,entries[j:j+15],3,(510,287))
    dump(folder/'qa'/(label+'.json'),values)
    return values
if __name__=='__main__':
    take=HERE/sys.argv[1]
    (take/'qa').mkdir(exist_ok=True)
    records=collect(take,'partial'in sys.argv)
    print(len(records),list(records)[-1:])
    if 'partial'not in sys.argv:
        dump(take/'qa/capture.json',dict(files=records,logs={p.name:sha(p)for p in take.glob('*.log')}))
