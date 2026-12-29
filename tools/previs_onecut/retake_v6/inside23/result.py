from pathlib import Path
import json,hashlib
base=Path(__file__).resolve().parent
d=base.parents[1]/'assets/v6_retake_assets/scene02/inside23qa'
def read(path):return json.loads((d/path).read_text())
summary={}
for path in ('eaudit','final'):
    rec=read(path+'/check.json')
    entry=dict(samples=len(rec),shaft=sum(v['hits'] for v in rec),self_hits=[(v['f'],v['self_hits'])for v in rec if v['self_hits']],areas=next(v['areas']for v in rec if v['f']==688))
    first=[next(v['f'] for v in rec if v['f']>=688 and v['areas'][i]==0)for i in range(3)]
    entry['loss']=first
    entry['returns']=[[v['f']for v in rec if v['f']>t and v['areas'][i]>0]for i,t in enumerate(first)]
    summary[path]=entry
for path in ('old','final'):
    summary[path+'_projection']=read(path+'/view.json')
summary['scripts']={str(v.relative_to(base)):hashlib.sha256(v.read_bytes()).hexdigest()for v in base.glob('**/*.py')}
(d/'summary.json').write_text(json.dumps(summary,indent=2))
print(summary['eaudit'],summary['final'])
