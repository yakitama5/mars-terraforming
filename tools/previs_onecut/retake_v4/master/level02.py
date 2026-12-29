"""直結01を読み取り専用に保ち、構造で特定した19バイトだけを変えた閲覧02を検査する。"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import time
import numpy as np
from assemble import A, FINAL, VIDEO, PROBE, FF, run, read, sha, digest, save, inspect, take
from screening import MASTER, FILM

OUT = A/'master/02'
QA = A/'master/screening02'
MOVIE = OUT/FINAL.name
SIZE = 613222526


def boxes(data,first,last):
    def number(pos,n=4):
        return int.from_bytes(data[pos:pos+n],'big')
    while first<last:
        length = number(first)
        tag = bytes(data[first+4:first+8]).decode('ascii')
        skip = 8
        if length==1:
            length,skip = number(first+8,8),16
        elif length==0:
            length = last-first
        assert length>=skip and first+length<=last
        yield tag,first+skip,first+length
        first += length
    assert first==last


def parse(data,level):
    def child(parent,tag,skip=0):
        match, = [(a,b)for key,a,b in boxes(data,parent[0]+skip,parent[1])if key==tag]
        return match
    def num(p,n=4):
        return int.from_bytes(data[p:p+n],'big')
    root = (0,len(data))
    table = root
    for key in ('moov','trak','mdia','minf','stbl'):
        table = child(table,key)
    description = child(table,'stsd')
    assert num(description[0]+4)==1
    sample = child(description,'avc1',8)
    a,b = child(sample,'avcC',78)
    assert data[a]==1 and data[a+1]==100 and data[a+3]==level and data[a+5]&31==1
    word = (data[a+4]&3)+1
    assert word==4
    start = a+8
    end = start+num(a+6,2)
    sps = bytes(data[start:end])
    assert sps[0]&31==7 and sps[1:4]==data[a+1:a+4]
    assert data[end]==1
    pps = bytes(data[end+3:end+3+num(end+1,2)])
    assert pps[0]&31==8 and end+3+len(pps)<=b
    offsets = [a+3,start+3]
    assert offsets==[554,562]
    sizebox,stop = child(table,'stsz')
    assert num(sizebox+4)==0 and num(sizebox+8)==3235 and stop==sizebox+12+3235*4
    sizes = [num(p)for p in range(sizebox+12,stop,4)]
    chunk,cend = child(table,'stco')
    count = num(chunk+4)
    assert count==655 and chunk+8+count*4==cend
    sc,scend = child(table,'stsc')
    rows = [(num(p),num(p+4),num(p+8))for p in range(sc+8,scend,12)]
    assert len(rows)==num(sc+4) and rows[0][0]==1 and all(r[2]==1 for r in rows)
    cursor=0
    sample_index=0
    loc = num(chunk+8)
    for ch in range(1,count+1):
        if cursor+1<len(rows) and ch==rows[cursor+1][0]:
            cursor+=1
        assert num(chunk+8+(ch-1)*4)==loc
        end_index=sample_index+rows[cursor][1]
        loc+=sum(sizes[sample_index:end_index])
        sample_index=end_index
    assert sample_index==3235 and loc==len(data)
    pos,finish = child(root,'mdat')
    assert pos==num(chunk+8) and sum(sizes)==finish-pos==613181090
    nal = Counter()
    units,sei,records = [],[],[]
    joint = sha256()
    for index,size in enumerate(sizes):
        limit = pos+size
        kinds = []
        while pos<limit:
            n = num(pos,word)
            pos += word
            assert n>0 and pos+n<=limit
            payload = memoryview(data)[pos:pos+n]
            kind = payload[0]&31
            assert not payload[0]&128
            nal[kind] += 1
            kinds.append(kind)
            if kind==7:
                assert payload==sps
                offsets.append(pos+3)
            elif kind==8:
                assert payload==pps
            elif kind==6:
                sei.append([index,digest(payload)])
            else:
                assert kind in (1,5)
                joint.update(payload)
                units.append([kind,n,digest(payload)])
            pos += n
        assert pos==limit
        assert [x for x in kinds if x!=6]in ([1],[7,8,5])
        records.append(dict(n=index,start=limit-size,size=size,types=kinds))
    assert pos==finish and len(offsets)==19 and nal=={1:3218,5:17,6:7,7:17,8:17}
    return dict(avcC=bytes(data[a:b]).hex(),avcC_sha=digest(data[a:b]),sps=sps.hex(),pps=pps.hex(),
                offsets=offsets,sha256=digest(data),nal_counts=dict(nal),slices=units,sei=sei,
                vcl=joint.hexdigest(),records=records)


def create():
    assert FINAL.stat().st_size==SIZE and sha(FINAL)==sha(MASTER/'assembly.mp4')==FILM
    proof = read(MASTER/'verification.json')
    assert proof['master']==FILM and sha(MASTER/'assembly.json')==proof['results']['assembly.json']
    old = read(MASTER/'assembly.json')
    original = FINAL.read_bytes()
    before = parse(original,31)
    assert before['slices']==old['slices'] and before['vcl']==old['joint']
    assert before['avcC_sha']==old['stream']['extradata_hash'].split(':')[1]
    if not MOVIE.exists():
        patched = bytearray(original)
        for p in before['offsets']:
            assert patched[p]==31
            patched[p]=50
        with MOVIE.open('xb')as out:
            out.write(patched)
        del patched
    assert not MOVIE.is_symlink() and not MOVIE.samefile(FINAL) and not MOVIE.samefile(MASTER/'assembly.mp4')
    result = bytearray(MOVIE.read_bytes())
    assert len(result)==SIZE
    after = parse(result,50)
    for k in ('slices','records','vcl','offsets','pps','sei','nal_counts'):
        assert before[k]==after[k]
    changes = np.flatnonzero(np.frombuffer(original,'u1')!=np.frombuffer(result,'u1')).tolist()
    assert changes==after['offsets']
    diff = []
    for k,p in enumerate(changes):
        assert original[p]==31 and result[p]==50
        diff.append(dict(offset=p,old='1f',new='32',field='AVCLevelIndication'if k==0 else 'level_idc'))
        result[p]=31
    assert result==original and digest(result)==FILM==sha(FINAL)
    after['file']=str(MOVIE)
    before['file']=str(FINAL)
    for info in (before,after):
        info['inode']=Path(info['file']).stat().st_ino
    save(QA/'level.json',dict(source=before,target=after,changes=diff,restored=digest(result),size=SIZE))
    print('19バイトの差、復元一致',after['sha256'],flush=True)


def decode():
    proof = read(MASTER/'verification.json')
    old = read(MASTER/'assembly.json')
    after = read(QA/'level.json')['target']
    assert sha(MOVIE)==after['sha256'] and sha(MASTER/'frames.json')==proof['results']['frames.json']
    frames = read(MASTER/'frames.json')
    for r in frames:
        assert r.get('yuv_sha256') and r.get('rgb_sha256')
    report = inspect(MOVIE,frames,sha256())
    for key in ('frames','packets','slices','sha256_vcl'):
        assert old[key]==report[key],key
    stream = report['stream']
    assert stream['level']==50 and stream['mime_codec_string']=='avc1.640032'
    assert stream['extradata_hash'].split(':')[1]==after['avcC_sha']
    assert report['headers']=={'7':after['sps'],'8':after['pps']}
    assert {k for k,v in old['stream'].items() if stream[k]!=v}=={'level','mime_codec_string','extradata_hash'}
    assert all(p['dts']==(i-2)*512 and p['duration']==512 for i,p in enumerate(report['packets']))
    assert all(p['pts']==i*512 for i,p in enumerate(report['frames']))
    tests=[]
    for i in range(1,8):
        d=take(i)
        m=read(d/'movie.json')
        assert sha(d/m['mp4'])==m['sha256']==read(MASTER/f's{i}.json')['sha256']
        assert sha(d/'qa/decoded.json')==m['decode_sha256']
        for x,y in zip(read(d/'qa/decoded.json'),[r for r in frames if r['scene']==i],strict=True):
            assert x['md5']==y['md5'] and x['rgb_sha256']==y['rgb_sha256']
        tests.append(dict(scene=i,movie=m['sha256'],decoded=m['decode_sha256']))
    seek = []
    for r in frames:
        if not r['key']:
            continue
        cmd=[*VIDEO,'-ss',f"{r['k']/30:.9f}",'-i',MOVIE,'-frames:v','1','-pix_fmt','yuv420p','-f','rawvideo','-']
        assert digest(run(cmd))==r['yuv_sha256']
        seek.append(dict(G=r['G'],command=cmd,pts=r['global_pts'],yuv=r['yuv_sha256']))
    assert len(seek)==17
    edges=[]
    for i in range(1,7):
        sub=MASTER/f'{i}{i+1}'
        clip=read(sub/'clip.json')
        assert sha(sub/'boundary.mp4')==clip['sha256'] and clip['master']==FILM
        assert len(clip['frames'])==30
        for item in clip['frames']:
            assert all(item[k]==frames[item['G']-1][k] for k in ('rgb_sha256','yuv_sha256'))
        edges.append(dict(first=clip['start'],last=clip['end'],video=clip['sha256'],proof=sha(sub/'clip.json')))
    focus=[]
    for a,b in [(890,1116),(1503,1734),(2295,2735)]:
        trace = {}
        for key in ('rgb_sha256','yuv_sha256'):
            trace[key]=digest(b''.join(bytes.fromhex(f[key])for f in frames[a-1:b]))
        focus.append(dict(first=a,last=b,**trace))
    save(QA/'movie.json',dict(path=MOVIE,source=FILM,proof=proof['results']['frames.json'],
        frames=frames,summary=report,scenes=tests,seek=seek,edges=edges,focus=focus))
    print('全復号とシーク',len(seek),flush=True)


def timed():
    source=read(QA/'movie.json')
    assert source['summary']['sha256']==sha(MOVIE)
    cmd = [*VIDEO,'-readrate','1','-readrate_initial_burst','0','-i',MOVIE,
        '-map','0:v','-map','0:v','-c:v','rawvideo','-pix_fmt:v:0','yuv420p','-pix_fmt:v:1',
        'rgb24','-fps_mode','passthrough','-f','framehash','-hash','sha256','-']
    start = time.monotonic()
    raw = run(cmd)
    elapsed = time.monotonic()-start
    assert abs(elapsed-3235/30)<2
    (QA/'timed.sha256').write_bytes(raw)
    assert all(f'#tb {s}: 1/30' in raw.decode() for s in (0,1))
    counts=[0,0]
    for line in raw.decode().splitlines():
        if line.startswith('#'):
            continue
        ch,dts,pts,dur,size,h=map(str.strip,line.split(','))
        i=int(ch)
        assert int(pts)==int(dts)==counts[i] and int(dur)==1 and int(size)==1382400*(1+i)
        assert h==source['frames'][counts[i]][('yuv_sha256','rgb_sha256')[i]]
        counts[i]+=1
    assert counts==[3235,3235]
    save(QA/'timed.json',dict(command=cmd,elapsed_s=elapsed,counts=counts,sha=digest(raw),movie=sha(MOVIE),
         ffmpeg=run([FF,'-version']).decode().splitlines()[0],ffprobe=run([PROBE,'-version']).decode().splitlines()[0]))
    print('等速',counts,elapsed)


if __name__=='__main__':
    QA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    os.environ['TMPDIR']=str(QA)
    create()
    decode()
    timed()
