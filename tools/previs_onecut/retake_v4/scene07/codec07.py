"""短区間のGOPだけで、後続B/Pの粒状保持率とSPS/PPSの互換を調べる。"""
from grain07 import *
def variants():
    return {'base':(1.,1.5874,1.5874),'b':(.836,1.5874,1.5874),'zone1':(1,1.5874,2.),
       'zone2':(1,1.5874,2.51984),'both':(.84,1.5874,2.),'both2':(.84,1.5874,2.51984),
       'mild':(.89,1.5874,2.24492),'high':(1,1.5874,3.1748),
       'steady':(.94387,1.68179,2.),'mid':(.927,1.68179,2.),'gentle':(.958,1.68179,2.),'rise':(.94387,1.7818,2.11893),
       'detail':(.94387,1.7818,2.24492),'fine':(.923,1.7818,2.24492),'sand':(.958,1.7818,2.24492),'focus':(.915,1.7818,2.11893)}
def options(n,choice):
    pb,initial,after=variants()[choice]
    z=f'0,{n-1},b={initial}'if initial==after else f'0,0,b={initial}/1,{n-1},b={after}'
    return f'keyint=450:scenecut=0:mbtree=0:ipratio=1.0:pbratio={pb}:zones={z}'
def measure(folder):
    qa=folder/'qa';rd=read(qa/'resets.json')['1']
    cmd=rd['encode'];decode=rd['decode']
    master=read(PRIOR/'qa/codec/annex.json')['prior']
    source=b''.join((folder/f'main/{f:04}.png').read_bytes()for f in range(1,66))
    assert hashlib.sha256(source).hexdigest()==rd['input_sha']
    film0=read(qa/'film.json')
    old=next(p for p in film0 if p['scene']==6 and p['f']==360)['decoded']
    conditions={}
    for k in variants():
        test=cmd.copy();test[test.index('-x264-params')+1]=options(65,k)
        coded=subprocess.run(test,input=source,capture_output=True,check=True).stdout
        packets=[z for z in re.split(b'\x00\x00\x00?\x01',coded)if len(z)]
        param={str(p[0]&31):p.hex()for p in packets if (p[0]&31) in (7,8)}
        same=param['7']==master['sps']and param['8']==master['pps']
        if k=='base':assert hashlib.sha256(coded).hexdigest()==rd['stream']
        proc=decode.copy()
        proc[proc.index('error')]='info';proc[proc.index('-fps_mode'):proc.index('-fps_mode')]=['-vf','showinfo']
        p=subprocess.run(proc,input=coded,capture_output=True,check=True)
        pixels=p.stdout;size=1280*720*3
        kinds=re.findall(r'type:([IPB])\s',p.stderr.decode())
        assert len(kinds)==65 and len(pixels)==65*size,(len(kinds),len(pixels))
        results=[]
        for j,kind in enumerate(kinds):
            a=get(folder,j+1)
            judge,_=signal(a,361+j)
            pic=pixels[j*size:(j+1)*size]
            b=Image.frombytes('RGB',(1280,720),pic)
            x=judge(a);z=judge(b)
            value=z['all']['component']/x['all']['component']
            results.append(dict(f=j+1,kind=kind,retention=value,high_loss=z['hf']-x['hf'],mae=z['abs_error'],sha=hashlib.sha256(pic).hexdigest()))
        track=np.array([p['retention']for p in results]);loss=np.array([p['high_loss']for p in results])
        r=dict(bytes=len(coded),first=track[0]-old['all']['retention'],prior=old['all']['retention'],
            min=track.min(),mean=track.mean(),last=track[-1],max=track.max(),adjacent=abs(np.diff(track)).max(),
            peak_f=int(np.argmax(abs(np.diff(track)))+2),p95=np.percentile(abs(np.diff(track)),95),high_loss_delta=abs(np.diff(loss)).max(),
            by_type={c:np.mean([p['retention']for p in results if p['kind']==c])for c in set(kinds)})
        conditions[k]=dict(args=test,decoder=proc,parameter=param,compatible=same,sha=hashlib.sha256(coded).hexdigest(),samples=results,stats=r)
        print('FIELD',k,same,[round(float(r[key]),5)for key in ('first','mean','adjacent','p95','high_loss_delta')],flush=True)
        dump(qa/'gop.json',dict(source=rd['input_sha'],variants=conditions))
    panels=[]
    for start in range(0,len(conditions),4):
        seq=list(conditions)[start:start+4]
        panels.append(('regression',{k:[q['retention']for q in conditions[k]['samples']]for k in seq}))
        panels.append(('HF loss',{k:[q['high_loss']for q in conditions[k]['samples']]for k in seq}))
    plot(qa/'gop.png','f1〜65｜CRF8のままB/Pの粒状保持と高域を比較',np.arange(1,66),panels,[1,5,9,16,45,60])
if __name__=='__main__':measure(CACHE/sys.argv[1])

