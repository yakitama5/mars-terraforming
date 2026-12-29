"""目線を下げるときの上まぶたの覆いに角膜の反射範囲も揃える。"""
from motion12Act import performance as stage
from candidate import BODY,curves
def lid(tree):
    value,=[n.outputs[0] for n in tree.nodes if n.label=='S04_Lid']
    track,=[c for c in curves(tree.animation_data.action) if c.data_path==value.path_from_id('default_value')]
    return value,track

def performance(shot):
    stage(shot)
    sc=shot.sc
    _,src=lid(sc.objects[BODY].active_material.node_tree)
    films={m for ob in sc.objects if ob.type=='MESH' for m in ob.data.materials
           if m and m.name.startswith('Mat_S04_CorneaFilm') and m.node_tree}
    assert len(films)==1,[m.name for m in films]
    m,=films
    tree=m.node_tree
    shot.tear,track=lid(tree)
    for p in track.keyframe_points:
        if 131<=p.co.x<=168:
            p.co.y=src.evaluate(p.co.x)
    track.update()
    tree.animation_data.action.update_tag()
    deviation=max(abs(track.evaluate(t/8.)-src.evaluate(t/8.))for t in range(131*8,168*8))
    assert deviation<.00001,deviation
    shot.office.update()
    print('VERIFIED cornea',m.name,deviation,flush=True)
