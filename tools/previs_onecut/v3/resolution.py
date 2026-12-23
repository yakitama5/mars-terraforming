"""720p 承認済み原画と1440pの独立撮影を同一画角で照合する。Blender同梱Python用。"""
import json
import subprocess
import sys

import numpy as np

from compare_entry import frame, luma, summarize
from edition import plan, verify_frames, PROBE
from encode import command
from release import read, digest
from run import OUT


def reduce_image(path):
    pixels=subprocess.check_output(command('-i',path,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'))
    rgb=np.frombuffer(pixels,'u1').reshape(720,2,1280,2,3)
    return rgb.mean(axis=(1,3),dtype='f')


def compare(a,b):
    if not a.shape==b.shape==(720,1280,3):
        raise ValueError('比較の寸法が違う')
    result=summarize(a,b)
    delta=luma(b)-luma(a)
    field=delta.reshape(9,80,16,80).mean((1,3))
    result['max80']=float(np.abs(field).max())
    result['channel_drift']=np.mean(b.astype('f')-a,axis=(0,1),dtype='d').tolist()
    result['inspect']=(result['mad']>=6. or result['max80']>=8. or
                       abs(result['mean'])>=1.5 or max(map(abs,result['channel_drift']))>=2.)
    return result


def match(index):
    scene,name,count,config,_=plan(index)
    base=OUT/name.replace('_1440p30_','_720p30_')
    trial=OUT/name
    frames=PROBE[index]
    rows=verify_frames(name,config,frames)
    certificate=read(trial/'resolution_probe.json')
    if (certificate['scene']!=scene or certificate['frames']!=rows or
            certificate['settings_sha256']!=digest(trial/'settings.json')):
        raise ValueError('検査原画が採取時から変化')
    logs=['camera','end_state']
    if index==2:
        from compare_skin import check
        check(trial,OUT/read(base/'skin_motion.json')['probe'])
        logs+=['acting','acting_samples','skin_motion','column_check','limbs','soil_contacts','subframes']
    for key in logs:
        file=key+'.json'
        if read(base/file)!=read(trial/file):
            raise ValueError(('時刻、演技または終端の変化',scene,key))
    for rec in rows:
        number=rec['frame']
        a,b=(d/f'{number:04}.png' for d in [base,trial])
        orig=read(a.with_suffix('.json'))
        if orig['frame']!=number or orig['sha256']!=digest(a):
            raise ValueError(('参照原画が変化',scene,number))
        rec.update(original_sha256=orig['sha256'],original_seconds=orig['seconds'],
                   difference=compare(frame(a),reduce_image(b)))
    return dict(scene=scene,identical_records=logs,frames=rows,master_count=count)


def sheet(data,path):
    font='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    # 一度に保持するのは4原画まで。左右2組ごとに表示寸法を揃える。
    rows=[]
    for s in data:
        scene=s['scene']
        args=[]
        filters=[]
        for r in s['frames']:
            f=r['frame']
            for height in (720,1440):
                n=len(filters)
                args+=['-i',OUT/f'{scene}_{height}p30_mb_v3/{f:04}.png']
                width=(484,500,484,480)[n]
                color='0xc8d9e8' if height==720 else '0xffca95'
                filters.append(f'[{n}:v]scale=480:270:flags=area,format=rgb24,pad={width}:310:0:36:color=0x10151a,'
                               f"drawtext=fontfile='{font}':text='S{scene[-2:]}      F{f:04}      {height}p':"
                               f'x=8:y=10:fontsize=17:fontcolor={color}[v{n}]')
        filters.append('[v0][v1][v2][v3]hstack=inputs=4')
        rows.append(subprocess.check_output(command(*args,'-filter_complex',';'.join(filters),
                    '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-')))
    if any(len(x)!=1948*310*3 for x in rows):
        raise ValueError('比較用の行の寸法')
    subprocess.run(command('-f','rawvideo','-pix_fmt','rgb24','-s',f'1948x{310*len(rows)}',
                   '-i','pipe:0','-frames:v','1',path),input=b''.join(rows),check=True)


def main(indices):
    data=[match(i) for i in indices]
    flagged=[]
    for s in data:
        for item in s['frames']:
            d=item['difference']
            if d['inspect']:
                flagged.append([s['scene'],item['frame']])
            print(s['scene'],item['frame'],item['original_seconds'],item['seconds'],
                  *(round(d[k],4) for k in ('mean','mad','max80')),d['inspect'],flush=True)
    if indices==list(PROBE):
        dest=OUT/'Dear_Mars_resolution_v3.png'
        sheet(data,dest)
        result=dict(scenes=data,inspect=flagged,sheet_sha256=digest(dest),
                    note='各2枚。両方の原画を照合し、1440pの2×2画素平均と720pとの差を算出。先頭の撮影には初期同期を含む。')
        (OUT/'master/resolution.json').write_text(json.dumps(result,allow_nan=False,ensure_ascii=False,indent=2)+'\n')
    if flagged:
        raise ValueError(('拡大時の見え方を再検査',flagged))


if __name__=='__main__':
    main([int(s) for s in sys.argv[1:]] or list(PROBE))
