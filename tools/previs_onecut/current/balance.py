"""索引の prior[i]、insert[i]、events[i] の音量だけを変えて別の全編PCMを試聴する。"""
import argparse
from pathlib import Path
import re
import sys

import sound_map
from sound_map import BASE, clk


def changes(specs, events):
    known = {event["entry"].split(" → ")[1]:event["label"] for event in events}
    result = {}
    for spec in specs:
        key, _, value = spec.partition("=")
        clk.check(key in known and re.fullmatch(r"[-+]?\d+(?:\.\d+)?",value), f"索引と増減dBを指定 {spec}")
        clk.check(key not in result, f"二重の指定 {spec}")
        db = float(value)
        clk.check(-120 <= db <= 24, "増減は -120 〜 +24 dB")
        result[key] = dict(label=known[key], delta=db)
    return result


def prior(remix, dest, delta):
    """199配置を当時の順序で合成する。蒸気による減衰と無線に合わせた音量変化も再計算。"""
    import numpy as np
    cache = clk.SFX/"sfx_cache"
    remix.studio.OUT, remix.studio.CACHE = dest, cache
    mixer = remix.studio.Studio(remix.show.FRAMES[4])
    mixer.rows = clk.load(cache/"sfx_manifest.json")
    mixer.cues = clk.load(clk.SFX/"cues.json")["cues"]
    clk.check(len(mixer.cues) == 199, "既存音の配置")
    for n, cue in enumerate(mixer.cues):
        cue["volume_db"] += delta(f"prior[{n}]",cue["label"])
    bed = mixer.render().copy()
    # 先に聞こえ始めるヘルメット内の吸気は煙で減衰させない。remix.soundtrack と同じ10コマ。
    inhale, = [c for c in mixer.cues if c["label"] == "ヘルメットの吸気へ"]
    row = mixer.rows[inhale["cue_id"]]
    a, b = clk.sample(inhale["frame"]), clk.sample(remix.EVENTS["moon"])
    chain, delay = remix.cli.filters(inhale,clk.FPS,row).rsplit(",",1)
    clk.check(delay == f"adelay={a}S:all=1" and b-a == 10*clk.SPF, "ヘルメットの先行吸気")
    raw = remix.ff("-i",remix.cli.wav_path(cache,row),"-af","aformat=sample_fmts=fltp,"+chain,"-f","f32le","-")
    bridge = np.frombuffer(raw,"<f4").reshape(-1,2)[:b-a]
    bed[a:b] -= bridge
    remix.hush(bed,clk.OLD/"steam/Break06/summary.json")
    bed[a:b] += bridge

    voice = remix.decode(clk.SFX/"filtered.wav",1).ravel()
    tx = remix.arrange(voice, remix.CALLS)
    clk.check(tx["events"] == clk.load(clk.SFX/"radio.json")["events"], "管制の時刻とゲイン")
    result = remix.duck(bed,tx["events"])
    start = tx["gate_start"]
    dispatch = tx["dispatch"]
    for n, cue in enumerate(tx["events"]):
        lo, hi = cue["start_sample"]-start, cue["end_sample"]-start
        # 無線のノイズとスイッチの音量は変えない。
        db = delta(f"events[{n}]",cue["word"])
        dispatch[lo:hi] += tx["voice"][lo:hi]*(10.**(db/20.)-1.)
    result[start:start+len(dispatch)] += dispatch[:,None]
    return result


def combine(remix, foley, dest, gains):
    import numpy as np
    seen = set()

    def delta(key, label):
        seen.add(key)
        if key not in gains:
            return 0.
        clk.check(label == gains[key]["label"], f"音の並びが変わりました {key}")
        return gains[key]["delta"]

    class Insert(foley.Mix):
        def lay(self,label,key,g,frames,at,speed,band,level,pan,attack,release):
            volume = level+delta(f"insert[{len(self.log)}]",label)
            super().lay(label,key,g,frames,at,speed,band,volume,pan,attack,release)

    mix = Insert()
    mix.old = prior(remix,dest,delta)
    mix.cue()
    clk.check(set(gains) <= seen and len(seen) == 234, "音量調整の対象を確認")
    return np.concatenate([mix.old[:foley.SPLICE],mix.audio.astype("<f4"),mix.old[foley.SPLICE:]])


def build(dest, specs):
    import numpy as np
    import foley
    sys.path[:0] = [str(BASE/"retake_v8/sound"), str(clk.ASSETS/"current/support")]
    import remix
    clk.check(__debug__ and dest.resolve() == dest.absolute() and not dest.exists(), "新規の出力先を指定")
    mix = sound_map.current()
    events = sound_map.locate(mix,verify=True)
    gains = changes(specs, events)
    dest.mkdir(parents=True)
    reference = foley.raw(mix/"master.wav")
    original = combine(remix,foley,dest,{})
    clk.check(np.array_equal(reference,original), "調整前の全編PCMを再現できませんでした")
    adjusted = combine(remix,foley,dest,gains) if gains else original
    clk.check(adjusted.shape == (clk.N*clk.SPF,2) and np.isfinite(adjusted).all()
              and foley.peak(adjusted) < 1., "音量と長さを確認")
    output = dest/"master.wav"
    foley.pcm(output,adjusted)
    clk.check(np.array_equal(foley.raw(output),adjusted), "調整後の保存を確認")
    changed = np.flatnonzero((adjusted != original).any(axis=1))
    report = dict(reference=clk.sha(mix/"master.wav"), changes=gains, peak_db=foley.db(foley.peak(adjusted)),
                  rate=clk.RATE, samples=len(adjusted), pcm=clk.sha(output), changed=len(changed),
                  first=int(changed[0])//clk.SPF+1 if len(changed) else None,
                  last=int(changed[-1])//clk.SPF+1 if len(changed) else None)
    clk.save(dest/"balance.json",report)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--gain", action="append", default=[], help="例 'prior[166]=-1.5'。複数指定可")
    args = parser.parse_args()
    build(args.dest, args.gain)
