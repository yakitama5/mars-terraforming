"""撮影の前に直前の承認版と全参照を照合して現場で使用する原板を特定。"""
from basis04 import *
P=PREVIOUS
def verified():
    audit=read(LOCAL.parent/'scene03/review.json')['finals'][-1]
    note=read(P/'handoff.json')
    valid=read(P/'qa/validation.json')
    assert audit['take']==P.name and audit['cuts']==['PASS']*3 and audit['verdict']=='PASS'
    assert audit['handoff_sha256']==sha(P/'handoff.json')==valid['handoff_sha256']=='c6fa9552f345f4d49d938c8bccecdf405db5dec0c796966a145d3578e543adec'
    assert sha(P/note['mp4'])==note['mp4_sha256']=='a8a3c528d9106c1185b6228bd0ce0eccd4be44ff5b02a23dc95094d80bc6043b'
    assert sha(P/'frames/0300.png')==note['end_png_sha256']
    assert sha(P/'decoded/0299.png')==note['decoded_end_sha256']
    assert sha(P/'settings.json')==note['settings_sha256']
    assert sha(P/'qa/track.json')==audit['track_sha256']
    assert sha(P/'qa/handles.json')==audit['handles_sha256']
    assert read(P/'qa/handles.json')['sha256']==audit['handle_sha256']
    hashes={**valid['files'],**note['trajectory'],**note['inputs']}
    for name,expected in hashes.items():assert sha(BASE/name)==expected,name
    for name,expected in note['trajectory'].items():assert sha(P/'sources'/name)==expected,name
    return dict(approved=audit['take'],handoff=audit['handoff_sha256'],mp4=note['mp4_sha256'],
         files=len(valid['files']),inputs=len(note['inputs']),frozen=len(note['trajectory']),
         combined=len(hashes),global_start=note['global_last_frame'])
if __name__=='__main__':print(verified())
