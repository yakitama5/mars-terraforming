"""視線・まばたきは元のUV材質で評価。F125〜170を1/8刻みで読出す。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from basis04 import *
import bpy
from retime import curves
from designer_source import BODY

if __name__=='__main__':
    tree=bpy.context.scene.objects[BODY].active_material.node_tree
    paths={n.outputs[0].path_from_id('default_value'):n.label for n in tree.nodes if n.label in ('S04_GazeX','S04_GazeY','S04_Lid')}
    tracks={paths[c.data_path]:c for c in curves(tree.animation_data.action) if c.data_path in paths}
    assert len(tracks)==3
    rows=[dict(f=i/8,**{k:c.evaluate(i/8) for k,c in tracks.items()}) for i in range(8*87,8*216+1)]
    segment=[r for r in rows if 120<=r['f']<=170]
    for key in ('S04_GazeX','S04_GazeY'):
        values=[r[key]for r in segment]
        assert abs(values[0]-values[-1])>.25
        assert all((b-a)*(values[-1]-values[0])>=-1.e-6 for a,b in zip(values,values[1:]))
        print('GAZE',key,values[0],values[-1],next(r['f']for r in segment if r[key]!=values[0]),next(r['f']for r in segment if r[key]==values[-1]))
    dump(HAND/'gaze.json',dict(data=rows,source=sha(Path(bpy.data.filepath)),sha256=sha(Path(__file__))))
