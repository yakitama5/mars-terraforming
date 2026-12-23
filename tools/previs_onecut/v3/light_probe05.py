"""疑わしい照明の時刻で、物体・カメラを固定して光源の抽選だけを変える。"""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import stage
import shoot05

_original=shoot05.Shot.update


def test(self,n):
    row=_original(self,n)
    if 'keep' in self.folder.name:
        for obj in [*self.burn.fires,self.burn.trench,*self.burn.kickers]:
            obj.data.energy=max(.0001,obj.data.energy)
    self.sc.cycles.use_light_tree='tree' in self.folder.name
    if 'clamp' in self.folder.name:
        self.sc.cycles.sample_clamp_direct=0.
    row['control']=self.folder.name
    return row


if __name__=='__main__':
    mode,path,frames=sys.argv[sys.argv.index('--')+1:][:3]
    if mode!='inspect' or not Path(path).name.startswith('s05_lights'):
        raise ValueError('測定専用')
    shoot05.Shot.update=test
    shoot05.Shot.scripts=[*shoot05.Shot.scripts,'light_probe05.py']
    stage.main()
