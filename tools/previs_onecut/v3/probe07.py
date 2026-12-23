"""火星の投影、遮光、受光と機体の反射寄与の分離テスト。単独診断専用。"""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import shoot07
import stage
import bpy
from orbital_ship import sunlight
from last_light import DAY
from orbital_path import ORBIT


original=shoot07.Shot.update


def reflection(self,n):
    result=original(self,n)
    label=self.folder.name.split('_')[2]
    ship=self.ship
    bounds={}
    for ob,box in zip(ship.solids,ship.bounds,strict=True):
        if ob.hide_render:
            bounds[ob.name]=[list(v) for v in (box.min(axis=0),box.max(axis=0))]
            if label=='stern':
                ob.hide_render=ob.hide_viewport=False
            if label=='wing' and (box[:,0].max()-box[:,0].min())*ship.root.scale.x>8.:
                ob.hide_render=ob.hide_viewport=False
        elif label=='primary':
            ob.visible_camera=True
    if label=='primary':
        for ob in self.mars.bodies:
            ob.visible_camera=True
    elif label=='pools':
        ship.engines.update(n,True)
        ship.engines.volume.hide_render=ship.engines.volume.hide_viewport=True
    elif label=='volume':
        ship.engines.update(n,True)
        for o in ship.engines.lights:
            o.hide_render=o.hide_viewport=True
    elif label=='lining':
        self.liner.hide_render=self.liner.hide_viewport=True
    elif label not in ('stern','wing'):
        raise ValueError(label)
    bpy.context.view_layer.update()
    pane=ship.items['AUR_console_screen'].data
    result.update(diagnostic=label,hidden_bounds=bounds,
                  panes=[list(v.co) for v in pane.vertices],surfaces=[p.vertices[:] for p in pane.polygons])
    return result


def solar(self,n):
    result=original(self,n)
    test={289:'vacuum',290:'sun',291:'planet',292:'both',293:'no_shadow',294:'no_shadow_planet',
          295:'surface',296:'limb',297:'vacuum',298:'both'}[n]
    if not hasattr(self,'diagnostic'):
        rec=bpy.data.collections.new('Diagnostic | Martian day')
        for o in self.mars.bodies:
            rec.objects.link(o)
        self.diagnostic=sunlight(self.ship.group,self.moon.root,'Perihelion',ORBIT@DAY,5.36,(1.,.892,.789),rec)
    self.diagnostic.hide_render=test not in ('sun','both','no_shadow')
    for j,b in enumerate(self.mars.bodies):
        b.hide_render=test in ('vacuum','sun') or test==('limb','surface')[j]
        b.visible_shadow=j==0 and not test.startswith('no_shadow')
    bpy.context.view_layer.update()
    result.update(diagnostic=test)
    return result


if __name__=='__main__':
    mode,folder=sys.argv[sys.argv.index('--')+1:][:2]
    if mode!='inspect' or not Path(folder).name.startswith('s07_solar'):
        raise RuntimeError('照明診断のみ')
    shoot07.Shot.update=reflection if Path(folder).name.startswith('s07_solar_') else solar
    shoot07.Shot.scripts=[*shoot07.Shot.scripts,'probe07.py']
    stage.main()
