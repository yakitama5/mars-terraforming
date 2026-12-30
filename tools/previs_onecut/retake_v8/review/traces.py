"""通し再生した2本を、章ごとの波形・輝度・動きと上映コマに対応させる。"""
import subprocess
import sys

import numpy as np
from boards import OUT,clk,tl,PRIOR_CUTS,OLD_FILM,FILM,EXPECTED,INK,GRAY,GOLD,font,picture

CYAN = '#7ddbd9'
HAZE = '#394653'
RULER = '#23303d'
MARKS = {
    1:[(106,'hull'),(232,'Mars')],
    2:[(610,'clouds'),(775,'grass'),(901,'foot'),(1048,'spear')],
    3:[(1146,'hill'),(1260,'moon'),(1384,'sea')],
    4:[(1471,'face'),(1545,'hand'),(1654,'pencil'),(1695,'ruler'),(1818,'lift'),(1857,'five'),(1917,'three')],
    5:[(1947,'two'),(1977,'one'),(2007,'start'),(2076,'thrust'),(2133,'release'),
       (2198,'ground'),(2245,'0.50'),(2262,'fog')],
    6:[(2265,'air'),(2358,'pole'),(2389,'push'),(2476,'radio'),(2562,'Earth')],
    7:[(2700,'visor'),(2740,'switch'),(2792,'panel'),(2870,'wing'),(2920,'jet'),(3034,'Mars')]}


def samples(path,n):
    raw = subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:a:0',
                                   '-acodec','pcm_f32le','-f','f32le','-'])
    a = np.frombuffer(raw,'<f4').reshape(-1,2)
    assert a.shape==(n*clk.SAMPLES,2)
    return a


def trace(path,n,records,motion):
    rgb = tl.read(records)
    flow = tl.read(motion)
    assert len(rgb)==n and len(flow['frames'])==n-2 and flow['film']==tl.sha(path)
    energy = samples(path,n)
    luma = np.array([r['y_mean'] for r in rgb])
    speeds = np.full(n,np.nan)
    for f in flow['frames']:
        if f['n']>=12:
            speeds[f['G']-1] = f['speed'][1]
    return energy,luma,speeds


def drawchart(output,s,sources,smoke,pad):
    # 二つの上映尺は変更しない。横軸を章頭で揃え、短い方の末尾を空白にする。
    h = 548
    W = 1576
    board,d = picture(W,2*h+134,f'CUT {s:02}      NATIVE TIME    /    30 fps     48 kHz      1 column per frame or finer')
    left,right = 116,W-36
    cuts = {7:PRIOR_CUTS,8:clk.HEAD}
    duration = max(c[s]-c[s-1] for c in cuts.values())
    scale = (right-left)/duration
    # 特徴点の移動（映像）と遠景の角速度（撮影票）を区別し、最大速度も収める。
    pan = {7:[],8:[]}
    if s==5:
        pan = {7:pad['prior_approach'][1:],8:pad['approach'][1:]}
    maximum = max(np.nanmax(sources[v][2][c[s-1]:c[s]]) for v,c in cuts.items())
    for v,c in cuts.items():
        for row in smoke[f'V{v}']:
            if c[s-1]<row['G']<=c[s]:
                maximum = max(maximum,row['pixels'])
        for row in pan[v]:
            maximum = max(maximum,row['sky_px'])
    limit = max(8,int(np.ceil(maximum/8))*8)
    amplitude = 110
    for v,y in [(7,72),(8,72+h)]:
        start,last = cuts[v][s-1],cuts[v][s]
        def axis(g):
            return left+round((g-start-1)*scale)
        end = axis(last+1)
        base = GRAY if v==7 else GOLD
        voice,light,flow = sources[v]
        a = voice[start*1600:last*1600]
        i = np.linspace(0,len(a),end-left+1,dtype=int)[:-1]
        d.text((18,y),f'V{v}',font=font(25),fill=base)
        d.text((left,y),f'G{start+1} - G{last}     {(last-start)/30:.3f} s',font=font(18),fill=base)
        for k in range(0,last-start+1,30):
            x = axis(start+1+k)
            d.line((x,y+72,x,y+508),RULER,1)
            d.text((x,y+483),str(k//30)+'s',fill=GRAY,anchor='mt',font=font(15))
        for j in (0,1):
            z = y+136+91*j
            d.text((22,z),'L' if not j else 'R',anchor='lm',fill=CYAN,font=font(18))
            d.line((left,z,end,z),HAZE)
            # 小音量を含めた全編の包絡を表示する。音声そのものは保存しない。
            lo = np.minimum.reduceat(a[:,j],i)
            hi = np.maximum.reduceat(a[:,j],i)
            def position(sample):
                return z-43*np.sign(sample)*abs(sample)**.46
            for x,(bottom,top) in enumerate(zip(position(lo),position(hi)),left):
                d.line((x,top,x,bottom),CYAN)
        for name,series,cap,height,z in [('Y / 255',light,255.,57,y+335),('px / f',flow,limit,amplitude,y+465)]:
            d.text((16,z-height/2),name,anchor='lm',fill=GRAY,font=font(16))
            d.line((left,z,end,z),HAZE)
            if series is flow:
                for fraction in (1.,.5):
                    yy = z-round(height*fraction)
                    d.line((left,yy,end,yy),HAZE)
                    d.text((left-8,yy),str(int(cap*fraction)),font=font(15),anchor='rm',fill=GRAY)
            # 追跡点が少ないときは線を切る。速度ゼロと区別する。
            points = []
            for g in range(start,last):
                if np.isfinite(series[g]):
                    points.append((axis(g+1),z-round(series[g]*height/cap)))
                else:
                    if len(points)>1:
                        d.line(points,base,2)
                    points = []
            if len(points)>1:
                d.line(points,base,2)
        def displacement(row,key):
            return axis(row['G']),y+465-round(row[key]*amplitude/limit)
        if pan[v]:
            d.line([displacement(r,'sky_px') for r in pan[v]],'#c5adff',2)
        for row in smoke[f'V{v}']:
            if start<row['G']<=last:
                x,z = displacement(row,'pixels')
                d.ellipse((x-2,z-2,x+2,z+2),fill=CYAN)
        if v==8:
            for g,name in MARKS[s]:
                x = axis(g)
                d.line((x,y+79,x,y+476),'#a87351')
                d.text((max(left+12,min(x,right-32)),y+72),f'{name}\n{g}',font=font(14),
                       align='center',anchor='md',fill=INK)
    d.text((20,2*h+62),f'L/R  peak envelope |amplitude|^0.46    Y  frame mean    tracked points P90 (0..{limit} px/f, gaps where <12 points)',
           font=font(17),fill=GRAY)
    if s in (5,6):
        d.text((20,2*h+92),'Cyan dots   smoke patches, median travel in pixels/frame',
               font=font(17),fill=CYAN)
    if s==5:
        d.text((690,2*h+92),'Violet   pan and horizon shift at image centre, pixels/frame',
               font=font(17),fill='#c5adff')
    board.save(output/f'trace{s}.png',compress_level=4)


def charts(take):
    folder = OUT/'prints'/take
    data = OUT/'review'/take
    assert tl.sha(OLD_FILM)==EXPECTED
    source = {7:trace(OLD_FILM,3200,clk.OLD/'frames.json',OUT/'review/V7/motion.json'),
              8:trace(folder/FILM,clk.N,folder/'frames.json',data/'motion.json')}
    smoke = tl.read(data/'flight.json')['steam_motion']
    pad = tl.read(OUT/'pad/proof.json')
    for chapter in range(1,8):
        drawchart(data/'evidence',chapter,source,smoke,pad)


if __name__=='__main__':
    name, = sys.argv[1:]
    assert name.isidentifier()
    charts(name)
