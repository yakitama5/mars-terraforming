"""S7 は旧版を照合・転写し、延長動作に入る前の F0 で S6 と同じ補修を行う。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.append(str(here))
import seam31
original=here.parent/'scene07/approach.py'
scope=seam31.setup(original,'shot')
shot=scope['shot']
folder=scope['folder']


def restore(*args,**kwargs):
    stage,lens=scope['restore'](*args,**kwargs)
    seam31.attach(stage,0,folder)
    return stage,lens


scope['bridge06'].restore_guard=restore
previous=shot.code
def code():
    return {**previous(),**shot.signature(original,here/'run.py',here/'approach.py')}
shot.code=code
shot.run(folder,*scope['args'])
