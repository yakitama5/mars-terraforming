"""serial.py 下で起動。例 drawing25A 'frames:290,325,350' final"""
import os,sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'assets/v6_retake_assets'
def main(take,spec,quality):
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    assert quality in ('preview','final') and take.isidentifier()
    assert take.startswith('preview')==(quality=='preview'), '480pはpreview始まりのテイク名'
    dest=OUT/'scene04'/take
    assert not dest.exists() or (dest/'leader25.log').exists(), '旧テイクへの書き込み禁止'
    master=OUT/'scene04/masterV6_01/recipe.json'
    for path,sha in json.loads(master.read_text())['sources'].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==sha,path
    sys.path.insert(0,str(ROOT/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL=HERE
    launch04.work('leader25',ROOT/'assets/v4_retake_assets/scene03/motion01/land.blend',dest,['7',spec])
if __name__=='__main__':main(*sys.argv[1:])
