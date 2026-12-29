"""笠の中央の丸い反射は目の補助光と棚用の丸い面光源を分けて調べる。"""

def isolate(sh):
    sc=sh.sc
    block=sc.objects['Glancing pages'].light_linking.receiver_collection
    assert len(block.objects)==1 and block.collection_objects[0].light_linking.link_state=='EXCLUDE'
    nook=sc.objects['Reading nook']
    assert nook.light_linking.receiver_collection is None and nook.data.shape=='DISK'
    nook.light_linking.receiver_collection=block
    sh.office.update()
    assert len(block.objects)==1 and nook.light_linking.receiver_collection==block
    print('EXCLUDED DISK',block.objects[0].name,nook.name,flush=True)
