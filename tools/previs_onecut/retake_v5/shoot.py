"""serial.py内の撮影入口。旧原板の読み出しとM5 Pro/OIDNのログ検証を共用する。"""
from pathlib import Path
import os
import sys

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'retake_v5'
VAULT=ROOT/'assets/v5_retake_assets'
sys.path.insert(0,str(ROOT/'retake_v4/scene04'))
import launch04


def run(scene, take, quality, frames, route='base'):
    assert os.environ['MARS_SERIAL_LOCK']==str(VAULT/'cycles.lock')
    if scene in ('space','entry'):
        assert take.isidentifier() and quality in ('native','handles')
        launch04.LOCAL=SRC/'scene01'
        blend='v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend' if scene=='space' else 'v4_retake_assets/scene02/motion01/stage.blend'
        assert route=='base' or (route=='stars' and scene=='entry')
        launch04.work('bridge' if route=='base' else route,ROOT/'assets'/blend,VAULT/'scene01'/take,[quality,frames,scene])
        return
    assert scene in ('scene04','scene06') and take.isidentifier()
    survey=quality in ('geometry','sight')
    assert (survey and scene=='scene06') or quality in ('native','proxy')
    launch04.LOCAL=SRC/scene
    blend={'scene06':'v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend',
           'scene04':'v4_retake_assets/scene03/motion01/land.blend'}[scene]
    assert route=='base' or (route in ('orbit','blocks','circle','passage','skyline','parallax','distance','crescendo') and scene=='scene06')
    script='alternate' if route=='orbit' else 'measure' if survey else 'expose'
    if route in ('blocks','circle','passage','skyline','parallax','distance','crescendo'):script=route
    launch04.work(script, ROOT/'assets'/blend, VAULT/scene/take, [quality,frames])


if __name__=='__main__':
    run(*sys.argv[1:])
