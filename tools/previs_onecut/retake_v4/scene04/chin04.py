import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pose04 import *
class Test(Poses):
    mode=0
    def left(self,n,u,t):
        super().left(n,u,t)
        if self.mode==0:return
        a=[((-23,0,-4),-34,-15),((-28,0,-2),-41,-21),((-34,0,1),-47,-26),((-40,0,4),-52,-29),((4,0,-8),(-10,0,1),-8)]
        self.digits('L',a)
        if self.mode==2:
            row=self.side['L']
            q=rot(0,0,0)@self.under
            x=row['wrist']
            self.solve('L',x,q,row['pole'],u,t)
if __name__=='__main__':
    sc=bpy.context.scene
    rig=Test(sc)
    skin=Areas(sc)
    for k in (0,1):
        rig.mode=k
        rig.point(115);rig.log(115)
        print('head',v(rig.pos['Head']),'hand',v(rig.world['L_Hand'].to_matrix()))
        skin.info(rig)
