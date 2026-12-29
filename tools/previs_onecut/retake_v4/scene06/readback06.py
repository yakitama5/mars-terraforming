"""引渡しファイルの消費経路を別起動し全ガードで照合。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge06 import *
import bpy
folder,args=start()
take=HOME/args[0]
h=verify_master(take,False)
stage,lens=restore_guard(bpy.context.scene,folder,h,take)
snap=read(take/'relocated/phase.json')['poses'][128]
graph=stage.sc.view_layers[0].depsgraph
arm=stage.arm.evaluated_get(graph)
bones={b.name:mat(arm.matrix_world@b.matrix)for b in arm.pose.bones}
assert len(bones)==65 and bones==snap['bones']
assert lens.update(N,'main')==h['lunar']['optics']
assert mat(stage.glass.evaluated_get(graph).matrix_world)==snap['objects'][stage.glass.name]['world']
seal(folder/'report.json',dict(handoff=sha(take/'handoff.json'),per_time=257,curves=sha(folder/'channels.json'),skeleton=len(bones),G=G0+N))
print('VERIFIED consumer',G0+N,len(bones),flush=True)

