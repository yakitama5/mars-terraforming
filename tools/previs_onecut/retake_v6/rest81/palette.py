"""手を閉じる候補の角度と実際の膚の輪郭を、描画せずに選ぶ。"""
from pathlib import Path

script=Path(__file__).resolve().parents[1]/'opposition77/hunt.py'
text=script.read_text()
def insert(old,new):
    global text
    assert text.count(old)==1
    text=text.replace(old,new)

insert('check.OUT/"opposition77"','check.OUT/"rest81"')
if __import__('sys').argv[-1].startswith('bone'):
    insert("    gesture.install(sh)","""    from thenar75 import tissue
    from relief80 import ridge
    tissue.install(sh)
    ridge.install(sh,web=__import__('sys').argv[-1].startswith('bone84'))
    gesture.install(sh)""")
insert("    def trial(angles):", """    import desk_check
    tri=desk_check.faces(body.evaluated_get(sh.office.depsgraph).data)
    selected=np.logical_or.reduce([*groups.values(),tag=='L_Forearm'])
    small=tri[selected[tri].any(axis=1)]
    keep_ids,ids=np.unique(small.ravel(),return_inverse=True)
    labels=tag[keep_ids]
    mesh=body.evaluated_get(sh.office.depsgraph).data
    fields={s:fingers.read(mesh,s)[keep_ids]for s in ('T75 local','T75 force','R80 form','R80 area','K40 digit') if s in mesh.attributes}
    frames=[]
    print('RANGES',[(k.name,[(axis,*(round(math.degrees(getattr(c,x+'_'+axis)),1)for x in ('min','max')))for c in k.constraints for axis in 'xyz'])for k in keys],flush=True)
    def trial(angles):""")
insert("        p=proj(x)","""        p=proj(x)
        frames.append((x[keep_ids]@view[:3,:3].T+1000.*view[:3,3]).astype('f'))
""")
insert("    dump(OUT/(arg+'-report.json'),rows)","""    dump(OUT/(arg+'-report.json'),rows)
    np.savez_compressed(OUT/(arg+'.npz'),frames=np.array(frames),face=ids.reshape(-1,3).astype('i'),focal=640.*camera['projection'][0][0],labels=labels,**fields)
""")
exec(compile(text,str(script),'exec'),dict(__file__=str(script),__name__='__main__'))
