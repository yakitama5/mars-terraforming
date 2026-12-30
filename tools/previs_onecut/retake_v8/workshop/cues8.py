"""起立時の3語を、上映原画、実際の継手の角度と外板数、無線の波形で記録する。"""
from pathlib import Path
from subprocess import check_output
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
from library8 import OUT, FIRST, LAST, NEGATIVE, ref, load, sha, write
from reel8 import check, clock8, PICKUP, STAY
from lift8 import BOUNCE, RIBS
from sound.transmission import arrange


def read_audio(folder):
    mix = load(folder/'mix.json')
    assert mix['rate']==clock8.RATE and mix['samples']==clock8.sample(clock8.N+1)
    def pcm(name, signature, channels):
        path = folder/name
        assert sha(path)==signature
        raw = check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','f32le','-'])
        return np.frombuffer(raw,dtype='<f4').reshape(-1,channels)
    radio = load(folder/'radio.json')
    rebuilt = arrange(pcm('filtered.wav',radio['processed'],1).ravel(),clock8.CALLS)
    signal = pcm('dispatch.wav',mix['tx_sha'],1)
    assert np.array_equal(rebuilt['dispatch'],signal[:,0])
    bed = pcm('background.wav',mix['effect_sha'],2)
    master = pcm('master.wav',mix['master_sha'],2)
    a,b = mix['voice_sample'],mix['end_sample']
    assert np.array_equal(bed[a:b]+signal,master[a:b])
    assert a==rebuilt['gate_start']
    voice = np.zeros(len(master),'f')
    voice[a:b] = rebuilt['voice']
    return mix,voice


def sheet(take, preview=False):
    rehearsal = take=='plan'
    assert not (rehearsal and preview)
    if not rehearsal:
        assert take in (BOUNCE,RIBS,STAY)
        if not preview:
            index = check(OUT)
    mix,wave = read_audio(OUT.parent/'sound')
    phases = {r['F']:r for r in load(OUT/'wire_clearance.json')}
    words = mix['word_clock'][:3]
    width,side = 480,24
    size = width*3+side*4
    board = Image.new('RGB',(size,1040),'#10151c')
    draw = ImageDraw.Draw(board)
    font = Path('/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc')
    title = ImageFont.truetype(str(font),25)
    small = ImageFont.truetype(str(font),16)
    pale,dim,orange = '#ecf0f4','#a2b1bf','#ffb25f'
    label = '予定　V7 原画と V8 音声' if rehearsal else 'V8　'+take
    if take==STAY:
        label = f'V8　{BOUNCE} / {STAY}'
    draw.text((24,16),'製図から発射台へ　'+label,pale,font=title)
    draw.text((size-24,24),'中央 480 × 720 px　等倍　　声のみ 48 kHz　振幅は対数圧縮　橙が語頭、目盛りは 1 コマ',
              dim,font=small,anchor='ra')
    rows = []
    for i,event in enumerate(words):
        g = event['G']
        f = g-FIRST+1
        k = f+87
        start = event['start_sample']
        assert g==clock8.CALLS[i] and start==clock8.sample(g) and event['word']==clock8.WORDS[i]
        assert start<event['accent']<event['end_sample']<=clock8.sample(LAST+1)
        prior = load(ref(f)/f'frames/{f:04}.json')
        if rehearsal:
            path = NEGATIVE/f'{g:04}.png'
            shot = prior
        else:
            from review8 import candidate
            assigned = BOUNCE if take==STAY and f<PICKUP else take
            _,shot = candidate(assigned,g)
            print_file = OUT/assigned/f'prints/{g:04}.png'
            path = print_file if preview else OUT/f'plates/{g:04}.png'
            if not preview:
                assert index[f-1]['take']==assigned and index[f-1]['source']==sha(print_file)
            assert shot['lift8']['take']==assigned
        assert shot['launch']==prior['launch'] and shot['assembly_clock']==k
        angle = shot['launch']['degrees']
        parts = shot['launch']['meshes']
        aperture = shot['camera']['fstop']
        assert angle==[63.79091,90.,90.][i] and parts==(0,4,10)[i]
        early,late = phases[f-.25], phases[f+.25]
        p,q = early['axis'],late['axis']
        speed = float(np.degrees(np.arctan2(np.linalg.norm(np.cross(p,q)),np.dot(p,q)))*60.)
        travel = float(np.linalg.norm(np.subtract(late['tip'],early['tip']))*60.)
        assert (speed>0.)==(travel>0.)==(i==0)
        x = side+i*(width+side)
        draw.text((x,68),event['word'],orange,font=title)
        draw.text((x+width,75),f'G{g}     F{f}     K{k}     {(g-1)/30:.3f} 秒',pale,font=small,anchor='ra')
        draw.text((x,112),f'起立 {angle:.2f}°　角速度 {speed:.1f}°/秒　取付開始 {parts} 個　f/{aperture:.2f}',
                  dim,font=small)
        with Image.open(path) as image:
            board.paste(image.crop((400,0,880,720)),(x,147))
        a,b = start-6400,start+41600
        data = wave[a:b].reshape(width,-1)
        assert data.shape==(480,100) and not data[:64].any()
        assert np.max(abs(data[64:80]))>.0001
        data = np.sign(data)*np.log1p(255.*abs(data))/np.log(256.)
        for j in range(width):
            u = x+j
            if j%16==0:
                draw.line((u,884,u,983),'#2e3d4e')
            top,base = np.rint(932.-np.array([data[j].max(),data[j].min()])*48.).astype(int)
            draw.line((u,int(top),u,int(base)),'#85cbea')
        draw.line((x+63,879,x+63,982),orange,width=2)
        draw.text((x,993),f'語頭 {start}　　強勢 {event["accent"]}　　単位はサンプル',dim,font=small)
        rows.append(dict(G=g,F=f,K=k,event=event,source=sha(path),launch=shot['launch'],
                         deg_per_second=speed,tip_m_per_s=travel,gap_mm=min(phases[f]['clearance_mm']),
                         aperture=aperture,focus_m=shot['camera']['focus_m'],wave_span=[a,b]))
        if take==STAY:
            rows[-1]['take'] = assigned
    path = OUT/('cues_plan.png' if rehearsal else 'cues_print.png' if preview else 'cues.png')
    board.save(path)
    write(path.with_suffix('.json'),dict(take=take,rows=rows,sheet=sha(path),
          master_sha=mix['master_sha'],tx_sha=mix['tx_sha']))
    print('VERIFIED',take,[r['G'] for r in rows],flush=True)


if __name__=='__main__':
    assert sys.argv[2:] in ([],['preview'])
    sheet(sys.argv[1],preview=bool(sys.argv[2:]))
