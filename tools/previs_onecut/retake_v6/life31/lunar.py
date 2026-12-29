"""S6 は元の地形、接触、衣装、撮影時計を組んでから背嚢を装着。"""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.append(str(here))
import seam31
original=here.parent/'scene06/lunar.py'
scope=seam31.setup(original,'shoot06')
shot=scope['shoot06']
folder=scope['folder']


class Stage(scope['Stage']):
    def __init__(self,sc,z):
        super().__init__(sc,z)
        seam31.attach(self,360,folder)


shot.surface06.Mare=Stage
signature=shot.signature
def include(*paths):
    return signature(*paths,original,here/'run.py',here/'lunar.py')
shot.signature=include
shot.run(folder,*scope['args'])
