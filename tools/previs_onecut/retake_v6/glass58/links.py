"""本棚の返り光の半径がランプの笠を横切る。同じ光源の受光から笠だけ外す。"""
import bpy

def install(sh):
    sc=sh.sc
    ob=next(o for o in sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH'
            and any(m and m.name.startswith('Rolled emerald') for m in o.data.materials))
    spot=sc.objects['Glancing pages']
    assert spot.light_linking.receiver_collection is None and spot.data.type=='SPOT'
    assert abs(spot.data.shadow_soft_size-.127)<1e-5
    block=bpy.data.collections.new('Bookshelf bounce • glass exclusion')
    block.objects.link(ob)
    link,=block.collection_objects
    link.light_linking.link_state='EXCLUDE'
    spot.light_linking.receiver_collection=block
    sh.office.update()
    assert link.light_linking.link_state=='EXCLUDE'
    print('VERIFIED glass58',ob.name,spot.name,flush=True)
