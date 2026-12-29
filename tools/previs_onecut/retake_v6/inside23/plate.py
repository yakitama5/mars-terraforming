"""1234 をそのまま使用し、投擲設定の最後に右手の把持方向のみ更新。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'scene02'),str(here)]
import importlib.util
spec=importlib.util.spec_from_file_location('plate',here.parent/'scene02/plate.py')
plate=importlib.util.module_from_spec(spec)
sys.modules['plate']=plate
spec.loader.exec_module(plate)
import extension_cuff_fix,grip
import reverse_hold
c=plate.c

def prepare(folder):
    original=extension_cuff_fix.settle
    def finish(body):
        info=original(body)
        sc=c.bpy.context.scene
        arm,staff,right,wood=list(grip.actors(sc))[1]
        assert right==body
        info['inside']=reverse_hold.fit(arm,staff,body,wood)
        c.write(folder/'inside.json',info['inside'])
        return info
    extension_cuff_fix.settle=finish
    for file in ('reverse_hold.py','run.py','plate.py'):
        path=here/file
        target=folder/('inside_'+file)
        if target.exists(): assert c.digest(path)==c.digest(target)
        else:c.shutil.copyfile(path,target)

if __name__=='__main__':
    path,selection,mode,stages=sys.argv[sys.argv.index('--')+1:][:4]
    prepare(Path(path))
    plate.main(Path(path),selection,mode,stages)
