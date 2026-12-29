"""v6 効果音。v5 Gate D02 の原音と加工キャッシュを読取専用で利用。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import wave

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/'.agents/skills/sfx-pipeline/scripts'))
import sfx_cli as cli

OLD = HERE.parents[1]/'retake_v5/audio'
OUT = HERE.parents[1]/'assets/v6_retake_assets/sound'
CACHE = OUT/'sfx_cache'
R, U = 48000, 1600
STEPS = [397,437,470,498,522,541]
V5 = json.loads((OLD/'sfx_cache/sfx_manifest.json').read_text())


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')


def ff(*args, raw=None):
    return subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error',*map(str,args)],input=raw)


def exhaust(x,n,seed):
    """単発ロケットの音程降下を分断し、実録中の瞬間的な破裂のみを重ねる。"""
    rng = np.random.default_rng(seed)
    y = np.zeros((n,2),dtype=np.float64)
    i = 0
    while i<n:
        length = int(rng.integers(380,1400))
        j = int(rng.integers(0,len(x)-length))
        grain = x[j:j+length]
        amp = rng.uniform(.6,1.5)/max(.02,np.std(grain))
        win = np.hanning(length)[:,None]**.6
        y[i:i+length] += (grain*win*amp)[:n-i]
        i += int(rng.integers(115,430))
    return y


def vacuum(x):
    """最終45コマを連続可変ローパス2段で包む。前処理1コマで状態を温める。"""
    y = x.copy()
    n = 45*U
    t = np.clip(np.arange(-U,n)/(n-1),0,1)
    hz = 20500*(55/20500)**(t*(2-t))
    alpha = 1-np.exp(-2*np.pi*hz/R)
    tail = y[-len(t):]
    for ch in range(2):
        a = b = float(tail[0,ch])
        for i,(k,s) in enumerate(zip(alpha.tolist(),tail[:,ch].tolist())):
            a += k*(s-a)
            b += k*(a-b)
            tail[i,ch] = b
    w = np.linspace(0,1,U)[:,None]
    tail[:U] = tail[:U]*w+x[-len(t):-n]*(1-w)
    tail *= (np.cos(np.pi*t/2)**3)[:,None]
    return y


class Studio:
    def __init__(self, frames):
        self.lengths = [360,724,300,549,frames,360,560]
        self.starts = np.cumsum([1]+self.lengths).tolist()
        self.n = sum(self.lengths)*U
        self.cues = []
        self.rows = {}
        CACHE.mkdir(exist_ok=True,parents=True)

    def copy(self, key):
        if key in self.rows:
            return
        row = V5[key]
        for parent in row.get('source_cues',[]):
            self.copy(parent)
        src = OLD/'sfx_cache'
        assert cli.cc0(row['license']) and not cli.problem(src,row)
        dest = cli.wav_path(CACHE,row)
        if not dest.exists():
            shutil.copyfile(cli.wav_path(src,row),dest)
        assert not cli.problem(CACHE,row)
        self.rows[key] = row

    def layer(self, scene, f, label, src, off, rate, seconds, hp, lp, gain,
              fi=.001, fo=.14, pan=0, fade=False, trigger=True):
        self.copy(src)
        base = self.rows[src]
        n = round(seconds*R)
        at = self.starts[scene-1]+f-1
        if fade:
            assert (at-1)*U+n==(self.starts[5]-1)*U
        spec = dict(version=6,source=src,source_sha=base['sha256'],offset_sec=off,
                    rate=rate,samples=n,hp=hp,lp=lp,trigger=trigger,vacuum_frames=45 if fade else 0)
        if src=='crackle':
            spec.update(grain_seed=613855+f,source_span_sec=1.46,grain_samples=[380,1400],hop_samples=[115,430])
        key = hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
        cue = 'v6_'+src+'_'+key[:10]
        data = ff('-ss',off,'-t',spec.get('source_span_sec',rate*(seconds+.27)),'-i',cli.wav_path(CACHE,base),
                  '-af',f'asetrate={round(R*rate)},aresample={R},highpass=f={hp},lowpass=f={lp}',
                  '-f','f32le','-')
        x = np.frombuffer(data,'<f4').reshape(-1,2)
        level = np.max(abs(x[:min(n,R//4)]),axis=1)
        start = int(np.argmax(level>=level.max()*.065)) if trigger else 0
        y = exhaust(x,n,spec["grain_seed"]) if src=='crackle' else x[start:start+n]
        assert len(y)==n and np.max(abs(y))>1e-6
        if fade:
            y = vacuum(y)
        p = CACHE/(key+'.wav')
        with wave.open(str(p),'wb') as w:
            w.setparams((2,2,R,0,'NONE',''))
            w.writeframes(np.rint(y*(.89*32767/np.max(abs(y)))).astype('<i2').tobytes())
        self.rows[cue] = dict(cue_id=cue,cache_key=key,sha256=cli.digest(p),duration_sec=n/R,
            provider='cc0_edit',source_cues=[src],source_url=base['source_url'],license=base['license'],
            commercial_ok=True,commercial_review_required=False,attribution_required=False,
            edit=spec,trim_samples=start,query_or_prompt='原音の変速・帯域調整・頭出し・振幅調整')
        why = '接近と右前脚の接地' if scene==2 else '点火・離床・塔通過・煙幕の演出時計'
        self.cues.append(dict(frame=at,cue_id=cue,label=label,basis=f'S{scene} F{f}　{why}',
                             duration_sec=n/R,volume_db=gain,pan=pan,fade_in=fi,fade_out=fo))

    def compose(self):
        for c in json.loads((OLD/'audio_cues_v5.json').read_text())['cues']:
            if c['label'] in {'穂を踏み潰す','前脚の衝撃','ロケットの重低音','離床の轟音','煙幕に包まれる噴流'}:
                continue
            if c['label'] in {'遠い射場の機械音','立ち上がる機体'}:
                # 音像を固定点・散水開始の後まで残して次の層と重ねる。
                spec = V5[c['cue_id']]['edit']
                self.layer(4,c['frame']-1384,c['label'],spec['source'],spec['offset_sec'],spec['rate'],
                           c['duration_sec']+(.39 if c['label']=='立ち上がる機体' else .64),
                           spec['hp'],spec['lp'],c['volume_db'],c['fade_in'],c['fade_out']+.18,trigger=False)
                self.cues[-1]['basis']=c['basis']
                continue
            if c['frame']>=2197:
                c['frame'] += self.lengths[4]-263
            if c['label']=='草原を渡る風':
                c['volume_db'] -= 2
            if c['label']=='点火衝撃':
                c['volume_db'] -= 3.6
            if c['label']=='点火と燃焼':
                c['volume_db'] -= 3
            if c['label']=='迫る地響き':
                c['volume_db'] -= 5
            self.copy(c['cue_id'])
            self.cues.append(c)
        # 厚い土の共鳴、乾いた中域、砕ける草。距離が縮むほど高域が開く。
        for i,f in enumerate(STEPS):
            gain = [-19,-17,-14.6,-12,-9,-4.8][i]
            offset = [4.2,10.59,18.96][i%3]
            self.layer(2,f,'地面を伝う衝撃', 'thud',offset,[.68,.66,.71,.64,.67,.62][i],
                       .52,23,113,gain,fo=.28)
            if i < 3:
                # 遠い三歩は低域を残し、土の中域と短い草の破砕で拍を伝える。
                self.layer(2,f,'土の踏圧','thud',[10.59,4.2,18.96][i],[1.08,1.12,1.04][i],
                           .32,165,[450,565,700][i],[-20.3,-16,-18.2][i],fo=.18,pan=.24-i*.04)
                if f==470:
                    # 次の一歩と異なる接触。短い破砕の後は地響きを残す。
                    self.layer(2,f,'潰れる草','crush',5.72,.58,.19,190,740,-21.7,fo=.11,pan=.2)
                else:
                    self.layer(2,f,'潰れる草','crush',[.988,2.475][i],[.51,.54][i],
                               .42,225,[710,950][i],[-25.3,-21][i],pan=.28-i*.04)
                continue
            self.layer(2,f,'土の踏圧','thud',4.2,.98+.023*i,.32,105,220+i*143,
                       gain-8+i*.75,fo=.18,pan=.24-i*.04)
            self.layer(2,f,'潰れる草','crush',[.988,2.475,4.23][i%3],.51+.03*i,
                       .42,225,[390,610,1300,2100,3600,7500][i],gain-15+i*2,pan=.28-i*.04)
        self.layer(2,541,'押し出される土砂','gravel',2.34,.45,.46,155,3700,-12,fo=.27,pan=-.21)
        end = self.lengths[4]+1
        def bed(f,label,src,off,rate,hp,lp,gain,fi,pan=0):
            self.layer(5,f,label,src,off,rate,(end-f)/30,hp,lp,gain,fi,0,pan,True,False)
        # 初点火から約6.7秒。点火は時間差で膨らみ、離床までは散水と蒸気も残す。
        self.layer(5,144,'点火直後の排気圧','launch',25,1.6,7.9,24,420,-12,.19,2,trigger=False)
        self.layer(5,148,'散水の巻き上がり','hose',4,.62,7.1,100,5700,-18,.47,1.5,-.32,trigger=False)
        self.layer(5,156,'外周エンジンの燃焼','jet',49,.54,7.7,85,3900,-15,2.9,1.4,.35,trigger=False)
        self.layer(5,166,'加圧された蒸気','steam',22,.79,6.65,460,8100,-17,3.4,.94,-.21,trigger=False)
        bed(175,'点火からの地響き','launch',18,1.6,24,420,-8,3.77)
        self.layer(5,288,'推力確立','cascade',6,.69,3.8,90,4000,-14,.37,1.8,trigger=False)
        self.layer(5,336,'レンジゼロの排気圧','launch',8,1.3,2.91,38,145,-12,.31,1.9,trigger=False)
        self.layer(5,345,'ホールド解除','thud',10.59,.81,.64,40,880,-11)
        self.layer(5,355,'アンビリカル離脱','steam',24,1.12,1.24,560,8100,-14,.032,.8,-.29,trigger=False)
        self.layer(5,end-10,'ヘルメットの吸気へ','mask',.12,1,.61,185,2100,-40,.31,.3,trigger=False)
        bed(345,'離床の轟音','cascade',12,.57,65,3950,-8.4,2.45)
        bed(355,'噴流の低域','launch',12,.91,31,118,-11,3.3)
        bed(end-96,'煙幕に包まれる噴流','cascade',4,.47,90,5600,-3.5,1.53)
        # 近接噴射の短い破裂を分散。ピッチ、帯域と定位を変えて推力確立から重ねる。
        self.layer(5,178,'燃焼の断続音','crackle',4.14,.84,7.41,440,9000,-14,1.1,2.2,-.24,trigger=False)
        bed(288,'排気の連続破裂','crackle',4.19,.65,210,7900,-10,1.92,.25)
        bed(355,'排気の反射','crackle',4.27,.86,820,12700,-12,2.72,-.3)
        self.cues.sort(key=lambda c:c['frame'])

    def render(self):
        args, graph, placements = [], [], []
        for i,c in enumerate(self.cues):
            row = self.rows[c['cue_id']]
            chain = cli.filters(c,30,row)
            sample = (c['frame']-1)*U
            assert chain.endswith(f'adelay={sample}S:all=1')
            assert sample+round(c['duration_sec']*R)<=self.n
            args.extend(['-i',cli.wav_path(CACHE,row)])
            graph.append(f'[{i}:a]aformat=sample_fmts=fltp,{chain}[s{i}]')
            placements.append(dict(event=c,start_sample=sample,filter=chain,source=row['source_cues'][0]))
        graph.append(''.join(f'[s{i}]' for i in range(len(self.cues)))+
                     f'amix=inputs={len(self.cues)}:normalize=0,atrim=end_sample={self.n}[mix]')
        raw = ff(*args,'-filter_complex_threads',2,'-filter_complex',';'.join(graph),
                 '-map','[mix]','-f','f32le','-')
        mix = np.frombuffer(raw,'<f4').reshape(self.n,2)
        write(OUT/'placements.json',placements)
        return mix

    def build(self, src, dst):
        self.compose()
        manifest = CACHE/'sfx_manifest.json'
        write(manifest,self.rows)
        issues = json.loads(subprocess.check_output([sys.executable,'-B',cli.__file__,'audit','--cache-dir',CACHE]))
        write(OUT/'audit.json',issues)
        assert not issues
        mix = self.render()
        print('PCM peak',20*np.log10(np.max(abs(mix))),flush=True)
        assert np.isfinite(mix).all() and abs(mix).max()<1
        cfg = dict(fps=30,cues=self.cues)
        if src:
            cfg.update(video_path=os.path.relpath(src,HERE),output_path=os.path.relpath(dst,HERE))
        write(HERE/'audio_cues_v6.json',cfg)
        write(OUT/'clock.json',dict(scene_frames=self.lengths,starts_G=self.starts[:-1],sample_count=self.n,
              step_F=STEPS,ignition_F=144,thrust_F=288,range_zero_F=336,liftoff_F=345,umbilical_F=355,lpf_start_F=self.lengths[4]-44,
              frames_lpf=45,video=src.name if src else None))
        pcm = OUT/'master.wav'
        ff('-y','-f','f32le','-ar',R,'-ac',2,'-i','-','-c:a','pcm_f32le',pcm,raw=mix.tobytes())
        if src:
            ff('-n','-i',src,'-i',pcm,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',
               '-b:a','320k','-movie_timescale',R,'-video_track_timescale',15360,dst)
        else:
            dst = OUT/'preview.m4a'
            ff('-y','-i',pcm,'-c:a','aac','-b:a','320k','-movie_timescale',R,dst)
        from check import ledger, verify
        ledger(self)
        verify(self,src,dst,mix)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--scene5',type=int,default=747)
    parser.add_argument('--video',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if bool(args.video)!=bool(args.output):
        parser.error('--video と --output は同時指定')
    Studio(args.scene5).build(args.video,args.output)
