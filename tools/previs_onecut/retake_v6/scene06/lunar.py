"""月面の共通原板。衣装、地表、旗、光源の出所をまとめて記録する。"""
import sys
import os
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import deposit
assert os.environ['MARS_SERIAL_LOCK']==str(deposit.OUT.parent/'cycles.lock')
deposit.choose(10)
os.environ['MARS_SERIAL_LOCK']=os.environ['MARS_LEGACY_LOCK']
import reframe,orbit,atrium
reframe.install()
old=orbit.TRACK
new=atrium.design(old)
for t in np.arange(-130,3011)/8:
    if t<=101 or t>=344:assert np.array_equal(old(t),new(t))
orbit.TRACK=new
import expose, surface06, shoot06, powder, canvas
from base06 import start,seal,sha
folder,args=start()

class Stage(expose.Mare):
    def __init__(self,sc,z):
        super().__init__(sc,z)
        self.fade,cloth=canvas.suit(self.body)
        lm=canvas.module(self)
        seal(folder/'surface.json',dict(cloth=cloth,lm=lm,craft=canvas.PIN,material=sha(deposit.ground.DIR/'geometry.json')))
        print('VERIFIED fabrics',cloth,'module',lm,flush=True)

surface06.Mare=Stage
surface06.powder=powder.powder
surface06.scatter=powder.scatter
shoot06.G0=2680
shoot06.run(folder,*args)
