"""原音だけを一時ディレクトリに複製し、加工候補を含む全WAVと本番PCMを再現。"""
import tempfile
from pathlib import Path
from shutil import copyfile

import studio as s


def verify():
    original=s.CACHE
    with tempfile.TemporaryDirectory(dir=s.V/'audio') as tmp:
        s.CACHE=Path(tmp)
        sources=0
        for key,row in s.m.items():
            if 'edit' not in row:
                copyfile(s.cli.wav_path(original,row),s.cli.wav_path(s.CACHE,row))
                sources+=1
        for key,row in list(s.m.items()):
            if 'edit' not in row:
                continue
            e=row['edit']
            result=s.derive(e['source'],e['offset_sec'],e['rate'],e['samples']/48000,
                            e['hp'],e['lp'],e['trigger'],archive=e)
            assert result==key and not s.cli.problem(s.CACHE,row),key
        s.compose(s.g,s.SimpleNamespace(**s.A),s.play)
        s.cues.sort(key=lambda c:c['frame'])
        peak=s.render()
        adj=min(-.147,float(round(-1.7-peak,4)))
        for c in s.cues:
            c['volume_db']=round(c['volume_db']+adj,4)
        assert s.cues==s.load(s.CFG)['cues']
        s.render()
        assert s.mix.astype('<f4').tobytes()==s.ff('-i',s.D/'master.wav','-f','f32le','-')
        s.write(s.D/'restored.json',dict(sources=sources,edits=len(s.m)-sources,
            sha256_equal=True,events=len(s.cues),pcm_max_error=0))


if __name__=='__main__':
    verify()
