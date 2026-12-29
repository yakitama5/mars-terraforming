"""前腕の320頂点から袖を生成する索引を、失敗版も対照にして検査する。"""
from timeline import *
from index_binding import inspect_binding, _self_test
import numpy as np

def check(name,shot=None):
    _self_test()
    scene=OUT/'scene04'
    file=scene/'turnbackF.npz'
    binding=np.load(file)
    a=scene/'nail_bed05/fields.npz'
    rest=np.load(a)['NB rest']
    faces=binding['faces'].astype(int)
    edges=np.stack((faces,np.roll(faces,-1,axis=1)),axis=-1).reshape(-1,2)
    edges=np.unique(np.sort(edges,axis=1),axis=0)
    results={}
    for take in ('nail_bed08',name):
        b=scene/take/'fields.npz'
        xyz=np.load(b)['NB rest']
        record=inspect_binding(rest,xyz,binding['ix'],binding['weights'],edges)
        record.update(fields=sha(b),count=len(xyz),same_order=np.array_equal(rest,xyz))
        assert record['vertices']['unique']==320 and record['points']['count']==2080
        if take=='nail_bed08':
            assert not record['same_order'] and record['vertices']['moved']==320 and record['points']['moved']==2080
        else:
            assert record['same_order'] and not record['vertices']['moved'] and not record['points']['moved']
        results[take]=record
        print(take,record['vertices']['moved'],record['points']['median'],record['longest_edge'])
    report=read(scene/name/'compare.json')
    assert not report['invalid'] and report['sha']==sha(scene/name/'nail_bed.py')
    if shot:assert report['sha']==sha(scene/shot/'code/nail_bed.py')
    for f in (120,150,270,290,307,325):
        item=report[str(f)]
        assert item['lights_equal'] and not item['max_geo_error'] and item['cuff_indices']==320 and not item['cuff_error']
    dump(scene/name/'bindings.json',dict(mesh=sha(a),binding=sha(file),edges=len(edges),unit='mm',results=results,recipe=report['sha'],shot=shot))

if __name__=='__main__':check(*sys.argv[1:])
