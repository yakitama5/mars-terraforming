from pathlib import Path
import json,sys
from collections import Counter
root=Path(__file__).resolve().parents[3]/'assets/v6_retake_assets/scene04'
for name in sys.argv[1:]:
    a=json.loads((root/name/'report.json').read_text())
    print(name,len(a),Counter(k for r in a for k in r['issues']))
    series=[]
    for r in a:
        f=r['f']
        if f<268 or f>308:continue
        v,k=min((v,k)for k,v in r['floor'].items()if k.endswith(('/band','/RElbow','/RArm')))
        if 269<=f<=307.5:series.append((v[0],f,k))
        if f==int(f):print('%d %.2f'%(f,v[0]),end=' ')
    print()
    print(min(series),max(series))
