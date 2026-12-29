"""I01l 測定窓で最前面となる群落の株。時刻に依存せず株単位で固定する。"""
import json,pathlib
from collections import Counter
out=pathlib.Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/blade01'
views=('view451','view541','view544','side541')
def run():
    result={}
    for layer,steps,count in [(0,6,12),(1,5,10)]:
        name=f'Steppe {layer}'
        roots=set()
        for v in views:
            rays=json.loads((out/(v+'.json')).read_text())
            touched=[k//(steps*2*count) for i,j,o,k,d in rays if o==name]
            roots.update(touched)
            print(v,name,len(touched),len(set(touched)))
        result[name]=sorted(roots)
        print('clumps',len(roots))
    (out/'clumps.json').write_text(json.dumps(result))
if __name__=='__main__':run()
