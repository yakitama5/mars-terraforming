"""合格した本番原板だけを音響へ渡し、二本の全映像サンプルを照合。"""
from concurrent.futures import ThreadPoolExecutor
import os
from readout import *


def approved(gate):
    review=pass_record(gate)
    folder=book(gate,review.stem[1:])
    md=review.read_text()
    submitted=folder/'submission.json'
    assert sha(submitted) in md,review
    contents=read(submitted)
    assert contents['previous']==before(gate) and contents['original']==sha(ORIGINAL)==ORIGINAL_SHA
    return folder,contents


def promote(path,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():os.link(path,dst)
    assert sha(dst)==sha(path)
    return sha(dst)


def silent():
    refs=before('D')
    wd,contents=approved('C')
    stream=read(wd/'stream.json')
    for sub in ('stream.json','frames.json',stream['movie']):
        assert sha(wd/sub)==contents['files'][sub]
    assert stream['movie']==SILENT.name and stream['approvals']==before('C')
    video=promote(wd/SILENT.name,SILENT)
    assert video==stream['sha256']
    frames=promote(wd/'frames.json',MASTER/'frames.json')
    sheet=read(MASTER/'frames.json')
    assert len(sheet)==sum(LENGTHS)
    for a,b in zip(records(),sheet,strict=True):
        assert a.items()<=b.items()
    save(MASTER/'transfer.json',dict(reviews=refs,stage=wd.name,silent=video,frames=frames,
           count=len(sheet),total_samples=1600*len(sheet),timebase='1/30',offsets=OFFSETS))
    print('音響への引き渡し',len(sheet),video)


def validate_video(name,rows,sound):
    inspection=inspect_video(name,len(rows),with_audio=sound)
    samples=slices(name,inspection['packets'])
    current=inspection['streams'][0]
    decoded=hashlib.sha256()
    compressed=hashlib.sha256()
    for r,block in zip(rows,blocks(name,'yuv420p',1280,720,len(rows)),strict=True):
        assert r['yuv_sha256']==digest(block)
        decoded.update(block)
    for p in inspection['packets']:
        compressed.update(json.dumps([p[k] for k in ('dts','pts','flags','size','duration')]).encode())
    return dict(file=name.name,sha256=sha(name),video=samples['video'],vcl=samples['vcl'],
                yuv_sha256=decoded.hexdigest(),packets=compressed.hexdigest(),frames=len(rows),
                sps_pps=current['extradata_hash'],stream=inspection['streams'])


def pair(gate,index):
    refs=before(gate)
    assert gate in ('D','E')
    wd=book(gate,index)
    delivery=read(MASTER/'transfer.json')
    rows=read(MASTER/'frames.json')
    assert sha(MASTER/'frames.json')==delivery['frames'] and sha(SILENT)==delivery['silent']
    assert len(rows)==delivery['count']==sum(LENGTHS)
    with ThreadPoolExecutor(max_workers=2)as executor:
        r=[executor.submit(validate_video,file,rows,sound)for file,sound in [(SILENT,False),(SOUND,True)]]
        one,two=[x.result()for x in r]
    for key in ('sps_pps','video','vcl','packets','yuv_sha256','frames'):
        assert one[key]==two[key],key
    a=two['stream'][1]
    assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
    assert a['start_pts']==0 and Fraction(a['time_base'])*a['duration_ts']==Fraction(len(rows),FPS)
    cue=SRC/'audio/audio_cues_v5.json'
    data=read(cue)
    manifest=SRC/'audio/sfx_cache/sfx_manifest.json'
    sources=read(manifest)
    assert data['fps']==30 and data['cues']
    filenames={}
    for key in {item['cue_id']for item in data['cues']}:
        m=sources[key]
        target=manifest.parent/(m['cache_key']+'.wav')
        assert sha(target)==m['sha256']
        filenames[key]=m['sha256']
        if m['provider']=='freesound':
            assert m['commercial_ok'] and not m['commercial_review_required']
            assert m['license'].rstrip('/').endswith('creativecommons.org/publicdomain/zero/1.0')
    stats=dict(approvals=refs,silent=one,sfx=two,number_of_cues=len(data['cues']),manifest=sha(manifest),
        sources=filenames,cues=sha(cue),v4=sha(ORIGINAL),script=sha(Path(__file__)))
    save(wd/'masters.json',stats)
    print('映像ペイロード',one['video'],'映像復号',one['yuv_sha256'],'音声',a['duration_ts'],flush=True)


def projection(index):
    before('E')
    wd=book('E',index)
    stats=read(wd/'masters.json')
    for key,film in [('silent',SILENT),('sfx',SOUND)]:
        assert stats[key]['sha256']==sha(film)
        data=timed(film,sum(LENGTHS))
        save(wd/f'play-{key}.json',data)
        print(film.name,data['frames'],data['seconds'],flush=True)


if __name__=='__main__':
    request=sys.argv[1]
    assert request in ('silent','pair','projection')
    globals()[request](*sys.argv[2:])
