"""時刻0を含む非採用対照と、暗部・微粉・金面の固定領域。"""
from stock06 import *
def diagnostic(take):
    qa=take/'qa';folder=qa/'codec'
    src=read(qa/'encode.json')['command']
    src[src.index('-start_number')+1]='0'
    target=folder/'t0_test_only.mp4'
    src[-1:]=['-frames:v','30',str(target)]
    subprocess.run(src,check=True)
    r=inspect_stream(target,folder,'test_only',[1280,720],30)
    data=subprocess.run([*FFMPEG,'-i',target,'-frames:v','1','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],check=True,capture_output=True).stdout
    assert len(data)==1280*720*3
    pic=Image.frombytes('RGB',(1280,720),data)
    pic.save(folder/'t0.png')
    master=frame(take,0)
    judge,meta=signal(master,0)
    beam=decoded(LAST5,263);raw=frame(LAST5,263)
    z=dict(command=src,samples=r,sha=sha(target),clock=meta,reference_only=True,
        old=judge(raw),previous=judge(beam),original=judge(master),coded=judge(pic),after=pair(decoded(take,1),beam))
    dump(folder/'test_only.json',z)
    items=[('t0    S5 f263',raw),('S5 decoded',beam),('8x loss',diff(raw,beam,8)),('t0    S6 reference',master),('test only',pic),('8x loss',diff(master,pic,8)),
        ('t1    S6 actual',frame(take,1)),('S6 decoded',decoded(take,1)),('8x loss',diff(frame(take,1),decoded(take,1),8))]
    sheet(qa/'emulsion.png','左から原画、復号、差の8倍　中段は時刻0の診断用別符号化',items,3,(558,314))
    out=[]
    for t in [-1,0,1,10,14,16,20,21,29,82,98,136,212,261,276,304,324,345,351,352,353,358,359,360]:
        movie0=LAST5 if t<=0 else take
        i=263+t if t<=0 else t
        x0,y0=next(u for q,u in [(29,(820,270)),(93,(227,368)),(110,(448,427)),(166,(614,535)),(360,(533,214))]if t<=q)
        rect=(x0,y0,x0+266,y0+177)
        a=frame(movie0,i).crop(rect)
        b=decoded(movie0,i).crop(rect)
        def light(q):return Image.fromarray(np.clip(128+18*hp(q),0,255).astype('uint8'))
        out.extend([(f't{t}  source',a),('decoded',b),('HF source',light(a)),('HF decoded',light(b))])
    pages(qa,'stock_detail','同一位置の実画素　右2列は高域のみを18倍表示',out,4,4,(356,237))
    print('VERIFIED independent zero',z['coded']['hf'],z['previous']['hf'])
if __name__=='__main__':diagnostic(HOME/sys.argv[1])
