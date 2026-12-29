"""保存済みの発射場のみ読み込み、版間で共用する設備が正しい縮尺か確認。描画なし。"""
from pathlib import Path
from types import SimpleNamespace
import sys

import bpy

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(BASE/'retake_v4/scene04'),str(BASE/'v3'),str(BASE),
              str(BASE/'retake_v4')]
import coastal
from marine import Gulf

scene=bpy.context.scene
cape=coastal.Cape(scene)
shot=SimpleNamespace(sc=scene,cape=cape,dawn=bpy.context.view_layer)
folder=Path(sys.argv[sys.argv.index('--')+1])
folder.mkdir(parents=True,exist_ok=True)
gulf=Gulf(shot,folder)
for k,s in ((624,.003849568),(637,.0038912),(687,1.)):
    cape.root.scale=(s,)*3
    cape.channel.update(k)
    rec=gulf.update(k)
    assert abs(rec['scale']-s)<1.e-6
    print('VERIFIED',rec)
