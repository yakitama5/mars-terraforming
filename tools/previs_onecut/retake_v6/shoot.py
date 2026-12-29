"""ローカル撮影の入口。GPUロック、撮影時計と各原板の選択を一か所で扱う。"""
import os
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OUT=BASE/'assets/v6_retake_assets'
sys.path.insert(0,str(BASE/'retake_v4/scene04'))
import launch04

SOURCES = {
    4: 'v4_retake_assets/scene03/motion01/land.blend',
    5: 'v4_retake_assets/scene03/motion01/land.blend',
    6: 'v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend',
    7: 'v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend',
}

def run(scene,take,script,*args):
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    assert take.isidentifier() and script.isidentifier()
    folder=f'scene{scene:02}'
    launch04.LOCAL=HERE/folder
    assert (launch04.LOCAL/f'{script}.py').is_file()
    if scene==4 and script=='studio' and args[0]=='7':
        from scene04.ready07 import await_input
        await_input()
    launch04.work(script, BASE/'assets'/SOURCES[scene], OUT/folder/take, list(args))

if __name__=='__main__':
    run(int(sys.argv[1]),*sys.argv[2:])
