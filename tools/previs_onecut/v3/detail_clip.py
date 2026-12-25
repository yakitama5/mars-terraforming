"""30fpsの追加試写。再撮影した範囲を補間せず符号化し、復号した全コマを元フレームに対応付ける。"""
import json
import subprocess
import sys

import numpy as np
from encode import command, decode, digest, logs, OUT
from sequence import scan


def get(p):
    return json.loads(p.read_text())


def clip(name,first,last,label,contact):
    folder=OUT/name
    if folder.parent!=OUT or not label.isidentifier() or not 0<first<=last:
        raise ValueError((name,label,first,last))
    config=get(folder/'settings.json')
    w,h=config['size']
    indices=range(first,last+1)
    if len(contact)!=16 or sorted(set(contact))!=contact or any(f not in indices for f in contact):
        raise ValueError(contact)
    files=[folder/f'{f:04d}.png' for f in indices]
    source=[]
    for f,p in zip(indices,files,strict=True):
        row=get(p.with_suffix('.json'))
        if row['frame']!=f or row['sha256']!=digest(p):
            raise ValueError(p)
        source.append(row)
    logs(folder,files)
    target=OUT/(name+'_'+label)
    target.mkdir(exist_ok=True)
    out=OUT/(target.name+'.mp4')
    subprocess.run(command('-framerate','30','-start_number',str(first),'-i',folder/'%04d.png',
            '-frames:v',str(len(files)),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-c:v','libx264','-crf','14','-preset','medium','-movflags','+faststart',out),check=True)
    unique,rows=decode(out,w,h,30,len(files),target)
    if unique!=len(files):
        raise RuntimeError('復号後の重複あり')
    for row in rows:
        row['source']+=first-1
    report=dict(mp4=out.name,sha256=digest(out),frames=len(files),unique=unique,size=[w,h],fps=30,
                duration_s=len(files)/30,pts_contiguous=True,max_white=max(r['white'] for r in rows),
                contact_source=contact,source_take=name)
    print(report)
    report.update(luma=rows,source=source)
    (target/'motion_metrics.json').write_text(json.dumps(report))
    select='+'.join(f'eq(n,{f-first})' for f in contact)
    subprocess.run(command('-i',out,'-vf',f"select='{select}',scale=480:270,tile=4x4",'-frames:v','1',
                            OUT/(target.name+'.png')),check=True)
    scan(target.name,30)
    if label=='chase30':
        from shaft_contrast import analyze
        track=get(folder/'camera.json')['rows']
        stream=subprocess.check_output(command('-i',out,'-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'))
        measures=[analyze(im,track[f-1],i)
                  for f,im in zip(indices,np.frombuffer(stream,np.uint8).reshape(-1,h,w),strict=True)
                  for i in range(3)]
        summary=[]
        for actor in 'ABC':
            for lo,hi in ((first,664),(665,last)):
                values=[(r['best_median'],r['frame']) for r in measures if r['actor']==actor and lo<=r['frame']<=hi]
                if values:
                    item=dict(actor=actor,interval=[lo,hi],count=len(values),
                              median=float(np.median([p[0] for p in values])),lowest=sorted(values)[:4])
                    summary.append(item)
                    print(actor,lo,round(item['median'],1),[(round(v,1),f) for v,f in item['lowest']])
        (target/'shaft_contrast.json').write_text(json.dumps(dict(source=out.name,summary=summary,
            samples=measures),indent=2,allow_nan=False))


if __name__=='__main__':
    clip(sys.argv[1],657,718,'chase30',[657,658,663,665,673,678,680,683,686,692,700,703,704,707,717,718])
