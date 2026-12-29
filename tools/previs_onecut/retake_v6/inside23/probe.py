"""撮影入口フックのみを保存済みリグで試験し、撮影 API を呼ばない。"""
import sys, runpy
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).parent
state=runpy.run_path(str(here/'plate.py'),run_name='trial')
from settle import BASE
import grip,extension_cuff_fix
folder=BASE/'inside23qa'/'probe'
folder.mkdir(exist_ok=True)
state['prepare'](folder)
sc=state['c'].bpy.context.scene
arm,s,b,w=list(grip.actors(sc))[1]
print(extension_cuff_fix.settle(b))
