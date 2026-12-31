"""天文学者の手。接写、検品、窓際の同じ皮膚。"""
import stage as s


def weather(skin):
    # 近景は斑点のコントラストを抑える。肌の小じわと血色は残す。
    m = skin.data.materials[0]
    bs = next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    rgb=bs.inputs['Base Color'].links[0].from_socket
    tint=s.vec(m,'MULTIPLY',rgb,(.57,.62,.66))
    s.feed(m,bs,'Base Color',s.vec(m,'ADD',tint,(.132,.062,.039)))
    s.feed(m,bs,'Specular IOR Level',.356)
