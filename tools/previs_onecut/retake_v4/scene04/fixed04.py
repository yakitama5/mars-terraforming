"""同じ光量でも光源登録順で変わるサンプルを安定させる。v3のファイルは書き換えない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from aperture04 import *
INTERIOR=['Reading nook','Green shade return','Brass lip','Eye','Glancing pages','Lit vellum',
          'Leather return','Draft bounce','Temple','Ivory bounce','Print','Crown','Reflected moon']
SUN=['Pad_Sun_WarmBounce','Pad_Sun_SunriseKey','Pad_Sun_CobaltSkyFill']
ORDER=INTERIOR+SUN
original_group=room.group
def group(sc,title,members):
    def rank(o):
        return (ORDER.index(o.name)if o.name in ORDER else len(ORDER),o.name)
    return original_group(sc,title,sorted(members,key=rank))
class Fixed(Window):
    def __init__(self,sc,folder):
        room.group=coastal.group=erection.group=group
        super().__init__(sc,folder)
        fixed={c.name:[o.name for o in c.objects]for c in (self.night,*self.study.collections,*self.build.collections)}
        lamps=lambda c:[o.name for o in c.objects if o.type=='LIGHT']
        assert lamps(self.study.set)==INTERIOR
        assert lamps(self.cape.coast)==SUN
        data=dict(entrance=self.signature,night=INTERIOR,day=SUN,
            code={str(p.relative_to(BASE)):sha(p)for p in (Path(__file__),LOCAL/'fixed_launch04.py')},order=fixed)
        path=folder/'registration.json'
        if path.exists():assert read(path)==data
        else:dump(path,data)
        self.order=sha(path)
    def put(self,n,group='frames'):
        row=super().put(n,group)
        row['registration']=self.order
        return row
if __name__=='__main__':
    i=sys.argv.index('--')
    still04.Shot=Fixed
    still04.take(bpy.context.scene,Path(sys.argv[i+1]),sys.argv[i+2])
