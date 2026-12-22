"""地上で連続するアクションを完成時のリグに対して1/8コマ単位で判定する。"""
from pathlib import Path
import json
import sys
import bpy
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import column,pad_audit,surface_check
from running_bank import directory,OFFSET,fingerprint


def main():
    root=directory()
    bank=root/'chase.blend'
    if fingerprint(bank)!=json.loads((root/'ready.json').read_text())['bank']:
        raise ValueError('動物と走者の計測対象に変更あり')
    bpy.ops.wm.open_mainfile(filepath=str(bank))
    sc=bpy.context.scene
    column.END=sc.frame_end+3
    column.SHAPES[:]=json.loads(sc['measurements'])
    sc.frame_set(OFFSET)
    folder=root/'eighth'
    interval=(714,sc.frame_end)
    pad_audit.diagnose(sc,folder,continuation=interval)
    sc.frame_set(OFFSET)
    surface_check.inspect(sc,folder,continuation=interval)
    paths=[folder/x for x in ('pads.json','skin_check.json','wrist_surface.json')]
    paths.extend(HERE/x for x in ('pad_audit.py','extension_check.py','surface_check.py','wrist_skin.py'))
    result=dict(verdict='PASS',bank=fingerprint(bank),range=interval,
                inputs={p.name:fingerprint(p) for p in paths})
    (folder/'verified.json').write_text(json.dumps(result,indent=2))
    print('EXTENSION_PASS',interval)


if __name__=='__main__':
    main()
