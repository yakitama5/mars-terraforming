"""飛砂の撮影試験。Retreatと同じカメラと飛翔を使う。"""
import runpy
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'retake_v6/life31')]
import seam31
import pulse

build=seam31.setup
folder=Path(sys.argv[sys.argv.index('--')+1])


def configure(original,entry):
    scope=build(original,entry)
    import gate06
    from base06 import seal
    sensor=gate06.Sensor.update
    def expose(self,t,mode):
        meta=sensor(self,t,mode)
        curve=pulse.apply(self.sc.render,t)
        path=folder/'response'
        path.mkdir(exist_ok=True)
        seal(path/f'{t:04}.json',dict(frame=t,shutter=.5,profile=[list(a) for a in curve]))
        return meta
    gate06.Sensor.update=expose
    unit=scope[entry]
    signature=unit.signature
    def include(*paths):
        return signature(*paths,HERE/'pulse_stage.py',HERE/'pulse_run.py',HERE/'pulse.py')
    unit.signature=include
    return scope


seam31.setup=configure
runpy.run_path(str(HERE/'retreat_stage.py'))
