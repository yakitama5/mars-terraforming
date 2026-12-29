"""MP4をAnnex Bとして読み、全IDRに付くSPS/PPSをバイト単位で照合。"""
from stock06 import *
import re
def units(path):
    cmd=[*FFMPEG,'-i',path,'-map','0:v','-c:v','copy','-bsf:v','h264_mp4toannexb,filter_units=pass_types=7|8','-f','h264','-']
    x=subprocess.run(cmd,capture_output=True,check=True)
    parts=[a for a in re.split(b'\x00\x00\x00?\x01',x.stdout)if a]
    tags=[n[0]&31 for n in parts]
    assert tags and tags==[7,8]*(len(tags)//2),tags
    assert all(n==parts[i%2]for i,n in enumerate(parts))
    return dict(command=list(map(str,cmd)),source=sha(path),pairs=len(parts)//2,
          sps=parts[0].hex(),pps=parts[1].hex(),sha256=hashlib.sha256(x.stdout).hexdigest())
def test(take):
    folder=take/'qa/codec'
    shots={'prior':LAST5/read(LAST5/'movie.json')['mp4']}
    for p in sorted(folder.glob('c[0-9]*.mp4')):shots[p.stem]=p
    if (take/'movie.json').exists():
        shots['master']=take/read(take/'movie.json')['mp4']
        shots['copy']=folder/'compatibility.mp4'
    result={k:units(p)for k,p in shots.items()}
    for k,v in result.items():
        v['match']=all(v[key]==result['prior'][key]for key in ['sps','pps'])
        print(k,v['pairs'],v['match'],v['pps'])
    if 'master'in shots:
        assert result['master']['match']and result['copy']['match']
        assert result['copy']['pairs']==result['prior']['pairs']+result['master']['pairs']
    dump(folder/'annex.json',result)
if __name__=='__main__':test(HOME/sys.argv[1])
