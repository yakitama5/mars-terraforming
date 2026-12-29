from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base06 import *
import bpy,rig06,lunar_stage
from render import metal
folder,args=start()
sc=lunar_stage.prepare(bpy.context.scene)
metal(sc)
rig06.proof(sc,folder)
