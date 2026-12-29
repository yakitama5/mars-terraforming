"""同じ終盤を新しいGOPから符号化したときの段差。Scene 6内の実画だけを使う。"""
from annex06 import *
def restart(take):
    root=take/'qa/codec'
    core=read(root/'c83.json')
    original=core['rows'];ref=read(root/'annex.json')['prior']
    out=[]
    for start in [261,324,345,360]:
        cmd=core['command'].copy()
        target=root/f'reset_{start}.mp4'
        cmd[cmd.index('-start_number')+1]=str(start)
        cmd[cmd.index('-x264-params')+1]=f'keyint=450:scenecut=0:mbtree=0:ipratio=1.0:pbratio=1.0:zones=0,{360-start},b=1.5874'
        cmd[-1]=str(target)
        subprocess.run(cmd,check=True)
        meta=units(target)
        for k in ['sps','pps']:assert meta[k]==ref[k]
        args=[*FFMPEG,'-i',target,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
        rows=[]
        with subprocess.Popen(args,stdout=subprocess.PIPE)as stream:
            for i in range(start,361):
                pic=Image.frombytes('RGB',(1280,720),stream.stdout.read(1280*720*3))
                a=frame(take,i);measure,clock=signal(a,i)
                after=measure(pic);prev=original[i-1]
                ratio=lambda x:x['all']['component']/prev['source']['all']['component']
                rows.append(dict(t=i,clock=clock,old=ratio(prev['result']),new=ratio(after),
                    loss=ratio(after)-ratio(prev['result']),hf=after['hf']-prev['result']['hf'],delta=pair(pic,decoded(take,i))))
            assert not stream.stdout.read(1)
        assert stream.returncode==0
        out.append(dict(start=start,encode=cmd,metadata=meta,records=rows))
        print(start,rows[0]['old'],rows[0]['new'],rows[0]['hf'],max(abs(r['loss'])for r in rows))
    dump(root/'reset.json',out)
if __name__=='__main__':restart(HOME/sys.argv[1])
