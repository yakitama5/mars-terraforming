"""motion08に未保存の4時刻だけ、旧演技の実評価位置を別ディレクトリへ。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect08 import qa,HAND,ROOT,bpy,np
from acting import apply
from guide04 import seat
from guide_blade import bevel
from repose08 import amend
assert Path(bpy.data.filepath)==HAND/'animated.blend'
folder=ROOT/'scene04'/'motion09control'
folder.mkdir(exist_ok=True)
sc=bpy.context.scene
apply(sc)
seat(sc)
bevel(sc)
amend(sc)
audit=qa.Inspect(sc)
for f in [270,280,285,286,287,290,307]:
    row=audit.inspect(f)
    assert not row['issues']
    path=f'{f*32:07}.npz'
    if f in (270,290,307):
        p=np.load(folder.parent/'motion08'/path)['xyz']
        diff=np.max(np.linalg.norm(p-audit.xyz.astype('f'),axis=1))*1000.
        print('CHECK motion08',f,diff)
        assert diff<=.01
    else:np.savez(folder/path,xyz=audit.xyz.astype('f'))
