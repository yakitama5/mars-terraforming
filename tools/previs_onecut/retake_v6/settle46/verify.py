"""組み立て時と原画の装具、月面、カメラを照合する。"""
from pathlib import Path
import hashlib,sys
here=Path(__file__).resolve().parent
root=here.parent
parent=root/'life31'
sys.path[:0]=[str(parent),str(root)]
file=parent/'verify.py'
code=file.read_text()
def change(a,b):
    global code
    assert code.count(a)==1
    code=code.replace(a,b)
change("OUT/f'life31/scene0{s}'/PACK[:10]/'plss.json'","OUT/f'gasket45/scene0{s}'/collar/'plss.json'")
change("if take.startswith('foot31'):","if take.startswith('suit46'):")
change("OUT/'life31/scree_check.json'","OUT/'settle46/scree_check.json'")
scope=dict(__name__='settle46_test',__file__=str(file),
           collar=hashlib.sha256((root/'gasket45/collar.py').read_bytes()).hexdigest()[:10])
exec(compile(code,str(file),'exec'),scope)
if __name__=='__main__':
    scope['receipts'](*sys.argv[1:])
    folder=scope['OUT']
    for name in ('scree','plss'):
        a,b=[folder/key/sys.argv[1]/(name+'.json')for key in ('scene06','scene07')]
        assert a.read_bytes()==b.read_bytes(),name
    print('VERIFIED',sys.argv[1],scope['collar'])
