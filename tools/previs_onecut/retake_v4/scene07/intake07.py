"""本番の配置先をgroupに使い、原画由来のgroupはsource_groupとログで保持する。"""
from native07 import *

def intake(folder):
    audit_sources(folder)
    qa=folder/'qa'
    data=read(qa/'capture.json')
    dump(qa/'capture_origins.json',data)
    data['origins']=sha(qa/'capture_origins.json')
    for k,r in data['frames'].items():
        if 'origin' in r:
            assert r['group']=='main'and k.startswith('frames/')and r['origin']==version(STILL/f"main/{r['frame']:04}.png")
            r.update(source_group=r['group'],group='frames')
        assert r['group']==k.split('/')[0]
    dump(qa/'capture.json',data)
    audit(folder)
if __name__=='__main__':intake(CACHE/sys.argv[1])
