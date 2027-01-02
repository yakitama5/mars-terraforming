"""クロスレビュー用。起動時に一つだけ指定した試写から上映Gで画と音量を読む。"""
import argparse
import base64
from hashlib import sha256
import json
import re
from pathlib import Path
import subprocess
import sys

from film import OUT
from clock9 import check, sha, SPF, FPS
from codec import FF, probe



class Reel:
    def __init__(self,movie,first,*,motion_preview=False):
        self.movie=movie.resolve(strict=True)
        check(movie.is_file() and self.movie.is_relative_to(OUT) and self.movie.suffix=='.mp4','試写の範囲')
        info=probe(self.movie,'-show_streams')['streams']
        video,=[s for s in info if s['codec_type']=='video']
        audio,=[s for s in info if s['codec_type']=='audio']
        check(first>=1 and video['avg_frame_rate']==video['r_frame_rate']=='30/1','上映時計')
        check(audio['channels']==2 and audio['sample_rate']=='48000','左右の音')
        self.first=first
        self.last=first+int(video['nb_frames'])-1
        self.width=video['width']
        # 動きの解析と縮小連続画の照合は、撮影時の32画素刻みの予行にも対応する。
        sizes=range(640,1281,32) if motion_preview else (640,1280)
        check(video['height']*16==self.width*9 and self.width in sizes,'画寸')
        self.signature=sha(self.movie)
        self.pcm=None

    def tool(self):
        def number(a,b):
            return dict(type='integer',minimum=a,maximum=b)
        prop=dict(g=number(self.first,self.last),count=number(1,24),step=number(1,90))
        return dict(name='screen',description=(
            f'本人用の試写 {self.movie.name} のみを読む。上映G{self.first}〜{self.last}、30 fps。'
            'gからstepコマおきにcount枚を左上から時系列順に出す。1枚の指定は原寸。'
            '下段は各コマから次の抽出コマの直前までの音声波形。上が左耳、下が右耳。'
            '音は再生しない。映像と波形の検査用。'),
            inputSchema=dict(type='object',properties=prop,required=list(prop),additionalProperties=False),
            annotations=dict(readOnlyHint=True,destructiveHint=False,openWorldHint=False))

    def strip(self,g,step,width):
        import numpy as np
        if self.pcm is None:
            data=subprocess.check_output([*FF,'-i',str(self.movie),'-map','0:a:0','-f','f32le','-'])
            self.pcm=np.frombuffer(data,'<f4').reshape(-1,2)
            n=(self.last-self.first+1)*SPF
            check(n<=len(self.pcm)<n+1024 and np.isfinite(self.pcm).all(),'音の末尾')
            self.pcm=self.pcm[:n]
        i=(g-self.first)*SPF
        x=self.pcm[i:min(len(self.pcm),i+step*SPF)]
        n=len(x)
        check(n>=SPF,'音源の長さ')
        peaks=np.maximum.reduceat(np.abs(x),np.arange(width)*n//width,axis=0)
        height=np.clip((np.log10(np.maximum(peaks,.0001))*20.+65.)*(13./65.),0,13)
        y=np.arange(13)[::-1,None]
        left=(y<height[:,0]).astype('f')[:,:,None]
        right=(y<height[:,1]).astype('f')[:,:,None]
        field=np.vstack((left*[222,184,69],np.zeros((1,width,3)),right*[68,172,250]))
        return field.astype('uint8')

    def frames(self,g,count,step):
        import numpy as np
        check(all(type(k) is int for k in (g,count,step)) and 1<=count<=24 and 1<=step<=90,'指定の単位')
        last=g+(count-1)*step
        check(self.first<=g<=last<=self.last,'上映Gの範囲外')
        width,cols=(self.width,1) if count==1 else ((544,2) if count<=8 else (400,3) if count<=15 else (352,4))
        w,h=width,width*9//16
        # 先頭PTSを上映番号に直し、指定した等間隔のコマだけを復号映像から抜く。
        seek=f'{(g-self.first)/FPS:.8f}'
        vf=(f"select=not(mod(n\\,{step})),scale={w}:{h}:"
            "in_color_matrix=bt709:in_range=tv:out_range=pc:flags=lanczos,format=bgr24")
        cmd=[*FF,'-threads','3','-ss',seek,'-i',str(self.movie),'-map','0:v:0','-fps_mode','passthrough',
             '-frames:v',str(count),'-filter_threads','2','-vf',vf,'-f','rawvideo','-']
        data=subprocess.check_output(cmd)
        check(len(data)==count*w*h*3,'復号の不足')
        return np.frombuffer(data,'uint8').reshape(count,h,w,3),cols

    def page(self,g,count,step):
        import numpy as np
        import cv2 as cv
        cv.setNumThreads(1)
        rows,cols=self.frames(g,count,step)
        _,h,w,_=rows.shape
        cell=h+53
        board=np.zeros((cell*((count+cols-1)//cols),w*cols,3),'uint8')
        for index,img in enumerate(rows):
            x,y=(index%cols)*w,(index//cols)*cell
            j=g+index*step
            tile=board[y:y+cell,x:x+w]
            tile[:h]=img
            tile[h+25:h+52]=self.strip(j,step,w)
            cv.putText(tile,f'G{j:04}  {(j-1)/FPS:.3f} s',(7,h+18),cv.FONT_HERSHEY_SIMPLEX,.49,
                       (229,232,236),1,cv.LINE_AA)
        ok,raw=cv.imencode('.jpg',board,[cv.IMWRITE_JPEG_QUALITY,95])
        check(ok,'照合画像')
        mark=sha256(raw).hexdigest()[:12]
        note=f'G{g}–{g+(count-1)*step}, step={step}, frames={count}, film={self.signature[:12]}, page={mark}'
        return [dict(type='text',text=note),dict(type='image',mimeType='image/jpeg',
                                                data=base64.b64encode(raw).decode('ascii'))]


def reply(reel,request):
    method=request.get('method')
    par=request.get('params',{})
    if method=='initialize':
        return dict(protocolVersion=par['protocolVersion'],capabilities={'tools':{}},
                    serverInfo=dict(name='dear-mars-screen',version='1.0.0'))
    if method=='tools/list':
        return {'tools':[reel.tool()]}
    if method=='tools/call':
        try:
            check(par.get('name')=='screen','不明な操作')
            return dict(content=reel.page(**par['arguments']))
        except (KeyError,TypeError,ValueError,subprocess.SubprocessError) as err:
            return dict(isError=True,content=[dict(type='text',text=str(err)[:220])])
    if method=='ping':
        return {}
    return None


def receipts(label):
    # 出力先と作品は起動者だけが指定する。ツール呼び出し側からは指定できない。
    check(bool(re.fullmatch('[A-Za-z0-9_-]{1,96}',label)), '検査名')
    root=(OUT/'Reviews'/label).resolve(strict=True)
    check(root==OUT/'Reviews'/label,'検査先')
    return root/'pages.jsonl'


def proof(reel,arguments,content):
    binary=base64.b64decode(content[1]['data'],validate=True)
    return dict(movie=reel.signature,first=reel.first,**arguments,jpeg=sha256(binary).hexdigest())


def repeat(reel,label):
    marks=[]
    for line in receipts(label).read_text().splitlines():
        row=json.loads(line)
        check((row['movie'],row['first'])==(reel.signature,reel.first),'映像または上映時計の不一致')
        args={k:row[k] for k in ('g','count','step')}
        check(row==proof(reel,args,reel.page(**args)),f"資料不一致 G{args['g']}")
        marks.append(row)
    check(marks,'読取記録なし')
    return marks


def serve(reel,journal=None):
    # Claude Code からの標準入出力だけを受け、任意のファイル名やコマンドを受け付けない。
    for line in sys.stdin:
        req=json.loads(line)
        if 'id' not in req:
            continue
        result=reply(reel,req)
        msg=dict(jsonrpc='2.0',id=req['id'])
        if result is None:
            msg['error']=dict(code=-32601,message='Unknown method')
        else:
            msg['result']=result
        print(json.dumps(msg,ensure_ascii=False),flush=True)
        if journal and req.get('method')=='tools/call' and result and not result.get('isError'):
            row=proof(reel,req['params']['arguments'],result['content'])
            print(json.dumps(row),file=journal,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('movie',type=Path)
    cli.add_argument('first',type=int)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--record',metavar='NAME')
    mode.add_argument('--repeat',metavar='NAME')
    mode.add_argument('--verify',nargs=3,type=int,metavar=('G','COUNT','STEP'))
    args=cli.parse_args()
    reel=Reel(args.movie,args.first)
    if args.verify:
        print(reel.page(*args.verify)[0]['text'])
    elif args.record:
        with receipts(args.record).open('x') as journal:
            serve(reel,journal)
    elif args.repeat:
        print('照合したページ数',len(repeat(reel,args.repeat)))
    else:
        serve(reel)
