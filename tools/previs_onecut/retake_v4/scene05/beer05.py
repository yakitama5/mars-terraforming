"""奥の吸収境界に対してのみ分光透過を解析積分する。散乱する手前のVDBと非カメラ光はそのまま。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
def run():
    import bpy,numpy as np
    import flux05,layer05,plate05
    from materials import Shader
    from mathutils import Vector
    capture=plate05.capture
    def convert(sc,folder,group,index,state):
        # camera ray だけで Beer-Lambert を解析化。直接散乱・反射・シャドウは元の吸収体で解く。
        far=sc.objects['Far extinction']
        far.visible_camera=False
        world=sc.world
        s=Shader(world.node_tree)
        if not world.get('computed'):
            normal=list(far.matrix_world.to_quaternion()@Vector((0.,0.,1.)))
            incoming=s.node('NewGeometry').outputs['Incoming']
            angle=s.calc('MAXIMUM',.001,s.calc('ABSOLUTE',s.vec('DOT_PRODUCT',incoming,normal)))
            depth=s.value('Ray optical depth',0.)
            length=s.calc('DIVIDE',s.mul(depth,-2.04),angle)
            color=s.node('CombineXYZ',*[s.calc('EXPONENT',s.mul(length,1.-k))for k in (.095,.073,.067)])
            bg=next(n for n in s.tree.nodes if n.type=='BACKGROUND')
            s.out(bg,'Color',color.outputs[0])
            world['computed']=True
        x=state['front']['actual_depth']
        next(n.outputs[0]for n in s.tree.nodes if n.label=='Ray optical depth').default_value=x
        sc.view_layers[0].update()
        state=dict(state,source={**state['source'],str(Path(__file__).resolve().relative_to(BASE)):sha(Path(__file__))},
          analytic=dict(z=[-9.76,-7.72],color=[.095,.073,.067],depth=x,transform=[list(a)for a in far.matrix_world],
                     world=True,camera_visible=far.visible_camera))
        return capture(sc,folder,group.replace('_direct','_beer'),index,state)
    plate05.capture=convert
    flux05.run()
if __name__=='__main__':
    if '--'in sys.argv:run()
    else:
        import fcntl,launch04
        assert sha(LAND)==read(HERE/'input.json')['land']
        with (HERE/'render.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            launch04.LOCAL=SRC
            job,sequence=sys.argv[1:]
            assert job in ('primary','survey')
            launch04.work('beer05',LAND,HERE/'layer01',['flux:'+job,sequence])

