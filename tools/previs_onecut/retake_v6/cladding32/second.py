"""第1章の共通部材・折り目の反射試験。"""
import sys,re,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from shoot import OUT, BASE, launch04
from cladding32.run import frames
if __name__=='__main__':
    title,selection,quality=sys.argv[1:]
    assert os.environ['MARS_SERIAL_LOCK']==str(OUT/'cycles.lock')
    assert re.fullmatch('cladding32B[0-9]*',title)and quality=='final'
    launch04.LOCAL=HERE
    blend=BASE/'assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend'
    launch04.work('folded',blend,OUT/'cladding32'/title,[','.join(map(str,frames(selection)))])
