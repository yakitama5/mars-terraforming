"""入口原画の稜線の差を線形EXRで照合。完成版の判定には標準原画と動画も使う。"""
from pathlib import Path
import sys
import json
import numpy as np
import OpenEXR
from compare_entry import frame,luma,OUT,digest


def read(path):
    values={}
    for part in OpenEXR.File(str(path)).parts:
        for name,v in part.channels.items():
            key=name.partition('.')[2]
            if key in {'Combined','Diffuse Direct','Diffuse Color','Glossy Direct','Glossy Color','Emission'}:
                values[key]=v.pixels[:,:,:3]
    return np.stack([luma(values['Combined']),luma(values['Diffuse Direct']*values['Diffuse Color']),
                     luma(values['Glossy Direct']*values['Glossy Color']),luma(values['Emission'])])


def metrics(low,high,baseline,*cases):
    if len(cases)<2:
        raise ValueError('別々のプロセスで測定する')
    a,b=[luma(frame(OUT/name/'0000.png')) for name in (low,high)]
    mask=(b-a>55)&(np.arange(720)[:,None]<230)
    if mask.sum()<100:
        raise ValueError('差の大きい箇所を抽出できない')
    ref=read(OUT/baseline/'light.exr')[:,mask]
    report=dict(probes=[low,high],count=int(mask.sum()),baseline=baseline,
                passes=['combined','direct_diffuse','direct_specular','emission'],readings={})
    for name in (baseline,*cases):
        path=OUT/name/'light.exr'
        log=(OUT/(name+'.log')).read_text()
        for key in ('Path tracing on:','Denoising on:'):
            lines=[line for line in log.splitlines() if key in line]
            if len(lines)!=1 or not ('Apple M5 Pro' in lines[0] and '(Metal)' in lines[0]):
                raise ValueError(name+' のMetalログ')
        v=read(path)[:,mask]
        report['readings'][name]=dict(sha256=digest(path),medians=np.median(v,axis=1).tolist(),
                                    deviation=np.mean(np.abs(v-ref),axis=1).tolist())
    print([(k,round(x['medians'][0],5)) for k,x in report['readings'].items()])
    (OUT/cases[-1]/'ridge_compare.json').write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    metrics(*sys.argv[1:])
