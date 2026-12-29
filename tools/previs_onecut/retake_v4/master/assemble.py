"""承認済み7本の無再圧縮連結と全コマ検証。原本には書き込まない。"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'retake_v4'
A = ROOT / 'assets/v4_retake_assets'
FINAL = A / 'Dear_Mars_720p30_mb_v4.mp4'
FF = (ROOT/'assets/v2_gallery_models/_pipeline_runs/scene01/ffmpeg.path').read_text().strip()
PROBE = shutil.which('ffprobe')
VIDEO = [FF, '-nostdin', '-xerror', '-v', 'error']
COUNTS = (360, 756, 300, 636, 263, 360, 560)
ENDS = (4, 10, 13, 18, 22, 25, 31)
COLOR = dict(color_range='tv',color_space='bt709',color_primaries='bt709',color_transfer='iec61966-2-1')
SIZE = 1280*720
if not __debug__:
    raise SystemExit('検査には最適化なしの Python が必要')


def trial():
    key = sys.argv[1]
    assert re.fullmatch('[0-9]{2}', key) and 1 <= int(key) <= 50
    out = A/'master'/key
    out.mkdir(parents=True, exist_ok=True)
    os.environ['TMPDIR'] = str(out)
    return out


def take(i):
    return A/f'scene{i:02}'/('final02' if i == 2 else 'final01')


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read(p):
    return json.loads(p.read_text())


def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False, default=str)+'\n')


def png(i, f):
    return take(i)/f'frames/{f:04}.png'


def approved(i):
    d = take(i)
    rp = SRC/d.parent.name/'review.json'
    review = read(rp)
    verdict = review['final'] if i == 1 else review['finals'][-1]
    order = [f'{j:02}' for j in range((ENDS[i-2] if i>1 else 0)+1, ENDS[i-1]+1)]
    assert verdict['take'] == d.name and verdict['verdict']=='PASS'
    assert order == list(verdict['reasons']) and verdict['cuts']==['PASS']*len(order)
    if i>1:
        edge = verdict['boundaries'][f'{i-1}_to_{i}' if i<5 else 'in']
        assert edge.startswith('PASS') or (i==5 and '全YUV' in edge and '一致' in edge)
    m, h = read(d/'movie.json'), read(d/'handoff.json')
    clip = d/m['mp4']
    n = COUNTS[i-1]
    checks = dict(movie_json=d/'movie.json', capture=d/'qa/capture.json',
                  decode=d/'qa/decoded.json', handoff=d/'handoff.json')
    for name, p in checks.items():
        k = name+'_sha256'
        value = sha(p)
        if i>1 or name=='handoff':
            assert verdict[k]==value, p
        if name in ('capture','decode'):
            assert m[k]==h[k]==value
    assert sha(clip)==m['sha256']==h['mp4_sha256']==verdict['mp4_sha256' if i>1 else 'sha256']
    assert n==m['count']==m['unique']==h['count']
    assert h['global_last_index']==sum(COUNTS[:i])-1
    assert h['fps']==m['fps']==30 and h['shutter_frames']==.5 and h['shutter_position']=='CENTER'
    assert sha(png(i,n))==h['end_png_sha256']==m['end_sha256']
    assert sha(d/f'decoded/{n-1:04}.png')==h['decoded_end_sha256']
    decoded = read(checks['decode'])
    assert len(decoded)==n and decoded[-1]['rgb_sha256']==h['decoded_end_rgb_sha256']
    capture = read(checks['capture'])
    rows = capture.get('records',capture.get('frames'))
    rows = rows.values() if isinstance(rows,dict) else rows
    active = [x for x in rows if x.get('group','frames')=='frames' and x.get('frame',x.get('f'))>0]
    active.sort(key=lambda x:x.get("frame",x.get("f")))
    for f,(r,z) in enumerate(zip(active,decoded,strict=True),1):
        assert r.get('frame',r.get('f'))==z['frame']==f==z['decoded']+1
        assert sha(png(i,f))==r['sha256'], (i,f)
        z['source'] = r['sha256']
    return clip, decoded, dict(review=sha(rp),record=verdict,files={str(p.relative_to(ROOT.parent.parent)):sha(p)
                           for p in [*checks.values(),clip]})


def run(cmd):
    return subprocess.check_output(cmd)


def probe(path, n):
    def get(*args):
        return json.loads(run([PROBE,'-v','error','-of','json',*args,path]))
    stream, = get('-show_streams','-show_data_hash','sha256')['streams']
    attrs = dict(codec_name='h264',codec_tag_string='avc1',width=1280,height=720,
                 sample_aspect_ratio='1:1',pix_fmt='yuv420p',r_frame_rate='30/1',
                 avg_frame_rate='30/1',nb_frames=str(n),start_pts=0,**COLOR)
    assert attrs.items() <= stream.items(), stream
    tb = Fraction(stream['time_base'])
    assert stream['duration_ts']*tb==Fraction(n,30)
    packets = get('-show_entries','packet=dts,duration,pts,flags')['packets']
    assert len(packets)==n and 'K' in packets[0]['flags']
    for k,p in enumerate(packets):
        assert p['duration']*tb==Fraction(1,30)
        assert (p['dts']-packets[0]['dts'])*tb==Fraction(k,30)
    frames = get('-show_entries','frame=key_frame,pict_type,pts,width,height,pix_fmt,'+','.join(COLOR))['frames']
    assert len(frames)==n
    for k,r in enumerate(frames):
        assert r['pts']*tb==Fraction(k,30) and COLOR.items() <= r.items()
        assert (r['width'],r['height'],r['pix_fmt'])==(1280,720,'yuv420p')
    assert frames[0]['key_frame']==1 and frames[0]['pict_type']=='I'
    return dict(stream=stream,packets=packets,frames=frames)


def annex(path, joint):
    data = run([*VIDEO,'-i',path,'-map','0:v','-c:v','copy','-bsf:v','h264_mp4toannexb','-f','h264','-'])
    headers = {}
    slices = []
    local = hashlib.sha256()
    pending = []
    for unit in re.split(b'\x00\x00\x00?\x01',data)[1:]:
        kind = unit[0]&31
        if kind in (7,8):
            assert headers.setdefault(str(kind),unit.hex())==unit.hex()
            pending.append(kind)
        elif kind in range(1,6):
            assert kind in (1,5) and pending==([7,8] if kind==5 else [])
            pending.clear()
            local.update(unit)
            joint.update(unit)
            slices.append([kind,len(unit),digest(unit)])
    assert not pending and headers and slices[0][0]==5
    return dict(headers=headers,slices=slices,sha256_vcl=local.hexdigest())


def blocks(path, fmt, n):
    size = SIZE*3//(2 if fmt=='yuv420p' else 1)
    cmd = [*VIDEO,'-i',path,'-map','0:v','-fps_mode','passthrough','-pix_fmt',fmt,'-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as job:
        try:
            for _ in range(n):
                data = job.stdout.read(size)
                assert len(data)==size
                yield data
            assert not job.stdout.read(1) and job.wait()==0
        finally:
            if job.poll() is None:
                job.kill()


def inspect(path, records, joint):
    n = len(records)
    meta = probe(path,n)
    codec = annex(path,joint)
    assert len(codec['slices'])==n
    for z,x,sl in zip(records,meta['frames'],codec['slices'],strict=True):
        for key,val in [('key',bool(x['key_frame'])),('kind',x['pict_type'])]:
            assert z.setdefault(key,val)==val
        assert (sl[0]==5)==z['key']
    for z,yuv in zip(records,blocks(path,'yuv420p',n),strict=True):
        assert hashlib.md5(yuv).hexdigest()==z['md5']
        assert z.setdefault('yuv_sha256',digest(yuv))==digest(yuv)
    for z,rgb in zip(records,blocks(path,'rgb24',n),strict=True):
        assert digest(rgb)==z['rgb_sha256']
    print(path.name, n, 'YUV RGB OK',flush=True)
    return dict(path=path.name,sha256=sha(path),**meta,**codec)


def timed(path,n):
    cmd = [*VIDEO,'-readrate','1','-readrate_initial_burst','0','-i',path,'-map','0:v',
           '-fps_mode','passthrough','-progress','pipe:1','-f','null','-']
    start = time.monotonic()
    progress = run(cmd).decode()
    elapsed = time.monotonic()-start
    assert int(re.findall(r'^frame= *(\d+)',progress,re.M)[-1])==n
    assert progress.strip().endswith('progress=end') and abs(elapsed-n/30)<2
    assert all(int(v)==0 for v in re.findall(r'(?:drop|dup)_frames=(\d+)',progress))
    return dict(command=cmd,elapsed=elapsed,progress=progress)


def main(out):
    clips, refs, records = [], [], []
    for i in range(1,8):
        path, rows, info = approved(i)
        print('approved',i,flush=True)
        clips.append(path)
        refs.append(info)
        for z in rows:
            k = len(records)
            z.update(scene=i,G=k+1,k=k,global_pts=f'{k}/30')
            records.append(z)
    save(out/'approvals.json',refs)
    listing = out/'sources.txt'
    listing.write_text(''.join(f"file '{p}'\nduration {n/30:.9f}\n" for p,n in zip(clips,COUNTS)))
    pending = out/'assembly.mp4'
    cmd = [*VIDEO,'-n','-f','concat','-safe','0','-i',listing,'-map','0:v','-c:v','copy','-an',
           '-movflags','+faststart',pending]
    if not pending.exists():
        run(cmd)
    joint = hashlib.sha256()
    inputs = []
    offset = 0
    for path,n in zip(clips,COUNTS):
        inputs.append(inspect(path,records[offset:offset+n],joint))
        offset += n
        save(out/f's{len(inputs)}.json',inputs[-1])
    merged = inspect(pending,records,hashlib.sha256())
    assert merged['sha256'] and joint.hexdigest()==merged['sha256_vcl']
    assert [s for x in inputs for s in x['slices']]==merged['slices']
    for x in inputs:
        assert x['headers']==merged['headers']
        assert x['stream']['extradata_hash']==merged['stream']['extradata_hash']
    for key in ('rgb_sha256','yuv_sha256','source'):
        assert len({r[key]for r in records})==len(records)==3235
    save(out/'frames.json',records)
    save(out/'assembly.json',dict(**merged,command=cmd,joint=joint.hexdigest(),
         ffmpeg=sha(Path(FF)),ffprobe=sha(Path(PROBE)),script=sha(Path(__file__))))
    if not FINAL.exists():
        os.link(pending,FINAL)
    assert sha(FINAL)==sha(pending)
    print('MASTER',sha(FINAL),flush=True)
    for i,path in enumerate([*clips,FINAL],1):
        result = timed(path,COUNTS[i-1] if i<8 else 3235)
        save(out/f'timed{i}.json',result)
        print('timed',i,result['elapsed'],flush=True)


if __name__=='__main__':
    main(trial())
