"""監督再試写。固定済みmonitor03は読取専用。起動プロセス内で出力先を別版へ切り替える。"""
from pathlib import Path
import sys, json, subprocess, shutil
import numpy as np

HERE=Path(__file__).resolve().parent
V=HERE.parents[1]/'assets/v6_retake_assets'
OUT=V/'rescore'
CACHE=OUT/'sfx_cache'
FIRST=V/'sound/trials/monitor03'
TIMES=V/'director/times.json'
sys.path.insert(0,str(HERE.parent/'audio'))
import studio
studio.HERE,studio.OUT,studio.CACHE=HERE,OUT,CACHE
from studio import cli,ff,write,R,U
import check
from bands import band_audit
from coverage_check import coverage
from approach import compare

def read(p):
    return json.loads(p.read_text())

class Director(studio.Studio):
    def __init__(self):
        t=self.times=read(TIMES)
        assert t['origin']==cli.digest(HERE.parent/'director/cut.py')
        assert t['track']==cli.digest(HERE.parent/'ignition26/trackclock.py')
        super().__init__(t['lengths'][4])
        assert self.lengths==t['lengths'] and self.n==t['N']*U==5529600
        assert self.starts==[g+1 for g in t['head']] and t['rate']==30
        assert [t[k] for k in ('deluge','ignition','full','range_zero','release','umbilical','fade')]==[
            51,[75,81,81,87,87],144,192,201,211,[559,603]]
        self.frozen=read(FIRST/'sfx_manifest.json')

    def copy(self,key):
        if key in self.rows:return
        row=self.frozen[key]
        for src in row.get('source_cues',[]):self.copy(src)
        src=V/'sound/sfx_cache'
        assert not cli.problem(src,row) and cli.cc0(row['license'])
        dst=cli.wav_path(CACHE,row)
        if not dst.exists():shutil.copyfile(cli.wav_path(src,row),dst)
        assert not cli.problem(CACHE,row)
        self.rows[key]=row

    def compose(self):
        t=self.times
        head=t['head'][4]
        shift=t['original'][5]-t['head'][5]
        for c in read(FIRST/'audio_cues_v6.json')['cues']:
            g=c['frame']
            if c['label'].startswith('発射準備信号'):
                count=int(c['label'][-1])
                g=head+t['ignition'][0]-30*count
                scene=5 if g>head else 4
                c.update(frame=g,basis=f"S{scene} F{g-t['head'][scene-1]}　中央点火の{count}秒前")
            elif g>=t['original'][4]+288:
                c['frame']-=shift
                if g<=t['original'][5]:
                    c['basis']=f"S5 F{c['frame']-head}　旧F{g-head}から{shift}コマ短縮"
            elif g>head or c['label']=='外板と塔腕の作動':
                continue
            self.copy(c['cue_id'])
            self.cues.append(c)
        # 散水から急接近へ。外周は対角線の両側を異なる録音と帯域で同期。
        def add(f,label,*args,**kwargs):
            self.layer(5,f,label,*args,**kwargs)
            self.cues[-1]['basis']=f'S5 F{f}　director/times.json　{label}'
        add(51,'放水の噴射','hose',.48,.9,2.2,95,5600,-16,.29,.84,-.16,trigger=False)
        add(51,'水の打ち付け','cascade',2,.65,1.44,70,2350,-19,.44,.55,.17,trigger=False)
        add(75,'中央点火の衝撃','thud',18.96,.55,.64,27,1400,-13,fo=.24)
        add(75,'中央の燃焼','crackle',4.14,.83,3.38,270,4600,-15,.21,1.08,trigger=False)
        # 長い底鳴りは旧版の同一運動に同じ録音波形を合わせる。
        add(75,'点火からの地響き','launch',18+44*1.6/30,1.6,(604-75)/30,
            24,420,-8,2.23,0,fade=True,trigger=False)
        add(81,'第1対角・左の排気','launch',25,1.6,4.43,28,490,-13,.12,1.41,-.31,trigger=False)
        add(81,'第1対角・右の噴射','crackle',4.19,.67,3.82,125,6300,-14,.085,1.56,.31,trigger=False)
        add(87,'第2対角・右の排気','launch',31,1.26,4.25,32,670,-14,.095,1.31,.26,trigger=False)
        add(87,'第2対角・左の噴射','crackle',4.29,.78,4.7,300,9600,-13,.088,1.88,-.26,trigger=False)
        add(87,'散水の巻き上がり','hose',4,.62,4.1,100,5700,-18,.61,1.24,-.22,trigger=False)
        add(87,'加圧された蒸気','steam',22,.79,4.35,460,8100,-17,1.69,.94,.23,trigger=False)
        self.cues.sort(key=lambda c:c['frame'])

def audit():
    issues=json.loads(subprocess.check_output([sys.executable,'-B',cli.__file__,'audit','--cache-dir',CACHE]))
    write(OUT/'audit.json',issues)
    assert not issues

def build():
    s=Director()
    s.compose()
    write(CACHE/'sfx_manifest.json',s.rows)
    audit()
    check.ledger(s)
    md=HERE/'cues.md'
    md.write_text(md.read_text().replace('v6　','v6 監督再試写　').replace('/sound/','/rescore/'))
    write(HERE/'audio_cues_v6.json',dict(fps=30,cues=s.cues))
    write(OUT/'clock.json',dict(scene_frames=s.lengths,starts_G=s.starts[:-1],sample_count=s.n,
        times_sha=cli.digest(TIMES),step_F=studio.STEPS,
        **{k:s.times[k] for k in ('deluge','ignition','full','range_zero','release','umbilical','fade')}))
    mix=s.render()
    print('PCM peak',check.db(abs(mix).max()),flush=True)
    assert np.isfinite(mix).all() and abs(mix).max()<1
    ff('-y','-f','f32le','-ar',R,'-ac',2,'-i','-','-c:a','pcm_f32le',OUT/'master.wav',raw=mix.tobytes())
    ff('-y','-i',OUT/'master.wav','-c:a','aac','-b:a','320k','-movie_timescale',R,OUT/'preview.m4a')
    check.verify(s,None,OUT/'preview.m4a',mix)
    validate(s,mix)


def decode(path):
    return np.frombuffer(ff('-i',path,'-vn','-f','f32le','-'),'<f4').reshape(-1,2)

def validate(s,mix):
    a=read(OUT/'audio.json')
    placements=read(OUT/'placements.json')
    plan=read(HERE/'audio_cues_v6.json')['cues']
    uses=[(p['event'],p['source'],p['start_sample']) for p in placements]
    rights=read(OUT/'rights.json')
    result=coverage(plan,uses,rights,3456,30,R)
    assert result['events']==a['events'] and a['clipped']==0 and a['samples']==s.n
    manifest=read(CACHE/'sfx_manifest.json')
    assert set(manifest)==set(rights)|{c['cue_id'] for c in plan}
    assert not read(OUT/'audit.json')
    assert all(cli.cc0(row['license']) for row in manifest.values())
    assert read(OUT/'clock.json')['times_sha']==cli.digest(TIMES)
    assert a['pcm_sha256']==cli.digest(OUT/'master.wav') and a['sha256']==cli.digest(OUT/'preview.m4a')
    for c,k,sample in uses:
        row=manifest[c['cue_id']]
        assert row['source_cues']==[k] and row['edit']['source_sha']==rights[k]['sha256']
        assert row['source_url']==rights[k]['metadata']['url']
    old=decode(FIRST/'master.wav')
    assert np.array_equal(mix[:1857*U],old[:1857*U])
    assert np.array_equal(mix[2536*U:],old[2680*U:])
    result.update(assets=len(manifest),media_sha=a['sha256'],pcm_sha=a['pcm_sha256'],
                  identical_pcm_ranges=[[1,1857],[2537,3456]])
    write(OUT/'coverage.json',result)
    dec=decode(OUT/'preview.m4a')[:s.n]
    start=(1933+558)*U
    def bands(x):
        bins=band_audit(x[start:start+2*R])
        assert bins[0]['full']-bins[11]['full']>30
        assert bins[0]['2500-10000']-bins[8]['2500-10000']>30
        assert bins[0]['20-100']-bins[8]['20-100']>10
        return bins
    write(OUT/'smoke_fade.json',dict(beginFrame=2492,beginSample=start,pcm=bands(mix),decoded=bands(dec)))
    marks=[]
    for f in [51,75,81,87,144,192,201,211,508,559,604]:
        g=1933+f
        i=(g-1)*U
        labels=[c['label'] for c in plan if c['frame']==g]
        assert labels or f==559
        marks.append(dict(F=f if f<604 else 1,scene=5 if f<604 else 6,G=g,sample=i,labels=labels,
                          before=check.levels(dec[i-5*U:i]),after=check.levels(dec[i:i+5*U])))
    write(OUT/'motion.json',marks)
    a['launch']=[dict(G=g,**check.levels(dec[(g-1)*U:(g+9)*U])) for g in range(2008,2492,10)]
    write(OUT/'audio.json',a)
    write(OUT/'monitor.json',compare(OUT/'preview.m4a'))
    for name,lo,hi in [('approach',24,32),('ignition',61,75),('ascent',71,87),('vacuum',81,93)]:
        ff('-y','-f','f32le','-ar',R,'-ac',2,'-i','-','-c:a','pcm_s16le',OUT/(name+'.wav'),
           raw=dec[lo*R:hi*R].tobytes())

if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        s=Director()
        s.cues=read(HERE/'audio_cues_v6.json')['cues']
        s.rows=read(CACHE/'sfx_manifest.json')
        audit()
        mix=decode(OUT/'master.wav')
        check.verify(s,None,OUT/'preview.m4a',mix)
        validate(s,mix)
    else:
        build()
