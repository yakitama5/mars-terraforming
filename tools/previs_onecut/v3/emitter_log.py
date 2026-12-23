"""Cyclesの機体表面の光源抽選が順撮りと単発で変化しないことを確認。"""
import re


def light_counts(lines):
    """永続データが古い外板の発光面を抽選し続けた場合は、復号前に停止する。"""
    result={}
    sent=sampled=method=None
    for line in lines:
        if m:=re.search(r'Number of lights sent to the device: (\d+)',line):
            sent=int(m[1])
            sampled=method=None
        if m:=re.search(r'Use light (tree|distribution) with (\d+) emitters?',line):
            method,sampled=m[1],int(m[2])
        if not line.startswith('FRAME_DONE'):
            continue
        m=re.search(r"'frame': (\d+), 'sha256': '([0-9a-f]{64})'",line)
        if not m or sent is None or sent<=0 or sampled!=sent:
            raise ValueError(('発光面と照明数の不一致',sent,sampled,line[:46]))
        n=int(m[1])
        if method!='tree' or n>=358 and sent!=3:
            raise ValueError(('抽選方法または終端の光源数',n,method,sent))
        result[n]=(sent,m[2])
        sent=sampled=method=None
    return result
