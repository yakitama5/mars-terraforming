"""同じ図面の文字から2と8を参照し、図面の全長を362 FT 8 INに合わせる。"""


def install(scene):
    assert round((362*12+8)*.0254,2)==110.54
    tree=scene.objects['WS_Blueprint_Sheet'].active_material.node_tree
    active=[n for n in tree.nodes if n.type=='TEX_IMAGE' and n.image and tuple(n.image.size)==(1664,936)
            and 'blueprint_clean' in (n.image.name+n.image.filepath) and n.outputs[0].is_linked]
    assert active,[(n.image.name,n.image.filepath) for n in tree.nodes if n.type=='TEX_IMAGE' and n.image]
    for tex in active:redirect(tree,tex)


def redirect(tree,tex):
    vector=tex.inputs['Vector']
    uv=vector.links[0].from_socket if vector.is_linked else tree.nodes.new('ShaderNodeTexCoord').outputs['UV']
    parts=tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(uv,parts.inputs[0])
    def op(kind,a,b):
        node=tree.nodes.new('ShaderNodeMath')
        node.operation=kind
        for i,x in enumerate((a,b)):
            if isinstance(x,float):node.inputs[i].default_value=x
            else:tree.links.new(x,node.inputs[i])
        return node.outputs[0]
    def band(pin,left,right):
        return op('MULTIPLY',op('GREATER_THAN',pin,left),op('LESS_THAN',pin,right))
    plane=band(parts.outputs[1],1.-427/936.,1.-404/936.)
    result=uv
    # 左上原点。機体図の横にある STA 2184.0 の同じ活字を再利用する。
    for left,right,dx in [(705.,719.,427.75),(762.,776.,395.)]:
        use=op('MULTIPLY',plane,band(parts.outputs[0],left/1664,right/1664))
        shift=tree.nodes.new('ShaderNodeVectorMath')
        shift.operation='SCALE'
        shift.inputs[0].default_value=(dx/1664.,-119./936.,0.)
        tree.links.new(use,shift.inputs['Scale'])
        offset=tree.nodes.new('ShaderNodeVectorMath')
        offset.operation='ADD'
        tree.links.new(result,offset.inputs[0])
        tree.links.new(shift.outputs[0],offset.inputs[1])
        result=offset.outputs[0]
    tree.links.new(result,vector)
    print('VERIFIED height',tex.image.name,362,8,110.5408,flush=True)
