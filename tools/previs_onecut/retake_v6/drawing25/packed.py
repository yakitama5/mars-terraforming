"""支給原板に同梱された製図と測定用PNGを照合。"""
from pathlib import Path
import bpy,hashlib,sys
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'retake_v4/scene04'))
from basis04 import CACHE
source=P/'assets/textures_v4/tex_saturn_v_blueprint_clean.png'
with bpy.data.libraries.load(str(CACHE/'stage01/room.blend'),link=False)as (src,dst):
    dst.images=[n for n in src.images if 'blueprint_clean' in n]
assert dst.images
for image in dst.images:
    print(image.name,list(image.size),flush=True)
    if image.packed_file:
        print('PACKED',hashlib.sha256(image.packed_file.data).hexdigest(),flush=True)
        assert image.packed_file.data==source.read_bytes()
    else:
        print('EXTERNAL',image.filepath,flush=True)
