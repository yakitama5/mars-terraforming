"""診断用に先頭IDRありの65枚を同一候補で評価する。ファイルに動画は出さない。"""
from close07 import *
def inspect(folder,choice):
    qa=folder/'qa'
    g=read(qa/'gop.json')['variants'][choice]
    roles=read(qa/'resets.json')
    film={(p['scene'],p['f']):p for p in read(qa/'film.json')}
    for start in [0,1]:
        r=roles[str(start)]
        cmd=r['encode'];cmd[cmd.index('-x264-params')+1]=options(66-start,choice)
        origin=b''.join((folder/f'main/{f:04}.png').read_bytes()for f in range(start,66))
        assert hashlib.sha256(origin).hexdigest()==r['input_sha']
        coded=subprocess.run(cmd,input=origin,capture_output=True,check=True).stdout
        index=hashlib.sha256(coded).hexdigest()
        if start:assert index==g['sha']
        pixels=subprocess.run(r['decode'],input=coded,capture_output=True,check=True).stdout
        size=1280*720*3;assert len(pixels)==size*(66-start)
        rows=[];photos=[]
        for f in range(start,66):
            field=film[7,f];a=get(folder,f)
            initial=stock06.AREAS
            stock06.AREAS=field['roi']
            try:judge,_=signal(a,360+f)
            finally:stock06.AREAS=initial
            data=pixels[size*(f-start):size*(f-start+1)]
            pic=Image.frombytes('RGB',(1280,720),data)
            test=judge(pic);score(field['source'],test)
            check=hashlib.sha256(data).hexdigest()
            if start: assert check==g['samples'][f-1]['sha']
            rows.append(dict(f=f,result=test,source=field['source'],sha=check))
            if f in [0,1,2,3,4,5,8,16,27,35,45,47,54,59,60,61,65]:
                other=Image.open(qa/f'reset{start}/{f:04}.png').convert('RGB')
                for kind,img in [('raw',a),('base',other),(choice,pic)]:
                    photos.append((f'G{2675+f}  f{f}   {kind}',img.crop((477,181,828,402))))
        for j in range(0,len(photos),15):
            sheet(qa/f'{choice}_{start}_{j//15+1}.png','GOP先頭の比較｜金面の縁・傷、灰色の明暗を含む固定窓',photos[j:j+15],3,(580,365))
        previous=film[6,360]['decoded']
        delta=dict(ratio=rows[0]['result']['all']['retention']-previous['all']['retention'],hf=rows[0]['result']['hf']-previous['hf'])
        fr=[q['result']['all']['retention']for q in rows]
        print(start,delta,abs(np.diff(fr)).max())
        dump(qa/f'{choice}_{start}.json',dict(reconstruction=cmd,variant=choice,input=r['input_sha'],stream=index,previous=previous,delta=delta,rows=rows))
    end(folder,choice)
def detail(folder):
    qa=folder/'qa';source=read(qa/'source_comparison.json')['groups']
    keys=[('legacy',121),('legacy',160),('legacy',198),('high',16),('low',17),('low',159),('high',160),('jet',249),('low',250),('jump',116)]
    shots=[]
    for k,f in keys:
        r=source[k][str(f)]
        x,z=r['tile20_xy'];x,z=min(max(0,20*x-110),1040),min(max(0,20*z-65),570)
        pair=[get(folder,f,n).crop((x,z,x+240,z+150))for n in ('main',k)]
        d=abs(np.asarray(pair[0],float)-np.asarray(pair[1],float))
        shots.extend([(f'f{f} main  {x},{z}',pair[0]),(k,pair[1]),(f"8x   max20 {r['tile20']['maximum']:.4f}",Image.fromarray(np.clip(d*8,0,255).astype('uint8')))])
    for j in [0,15]:sheet(qa/f'change_{j//15+1}.png','省略・標本・順序の対照｜20px窓の差が最大の箇所',shots[j:j+15],3,(448,280))
    stars=[]
    for f in range(457,462):
        stars.append((f'f{f}',get(folder,f).crop((234,120,344,190)).resize((440,280),Image.Resampling.NEAREST)))
    sheet(qa/'star_track.png','星の最大値差と光量｜f459の(283.5,155.5)の周辺 4倍',stars,3,(440,280))
    controls={}
    for k in sorted((folder/'ordinary').glob('*.json')):
        f=int(k.stem)
        state=[read(folder/g/k.name)['state']['sensor']['film']for g in ['main','ordinary','grainfree']]
        assert (state[0]['hash']==state[1]['hash'])==(f>=60)
        controls[f]=dict(sensor=state,mae=source['ordinary'][str(f)]['luma']['mae'])
    dump(qa/'field.json',controls)
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    inspect(folder,'steady')
    detail(folder)
