"""原形から掌内側と親指、4指を分離して、握り/対向/開放を作る。単位mm。"""
from stunt06 import *
def ease(u):
    u=np.clip(u,0,1);return u*u*(3-2*u)
pole=np.array([119.,-44.])
def cage(points,edges,margin=16.22):
    # 辺を含めた円柱の外側に押し戻す。面は後段で別検査。
    q=points[:,:2]-pole
    r=np.linalg.norm(q,axis=1)
    q*=np.maximum(1.,margin/np.maximum(.0001,r))[:,None]
    for _ in range(36):
        a,b=q[edges].transpose(1,0,2)
        d=b-a
        u=np.clip(-np.sum(d*a,axis=1)/np.maximum(1.e-7,np.sum(d*d,axis=1)),0.,1.)
        v=a+d*u[:,None]
        l=np.linalg.norm(v,axis=1)
        ok=l<margin-.001
        if not ok.any():break
        delta=np.maximum(0.,(margin/np.maximum(l[ok],.001)-1))[:,None]*v[ok]
        ids=edges[ok].ravel()
        ds=np.zeros_like(q)
        np.add.at(ds,ids,np.repeat(delta,2,axis=0))
        q+=ds/np.bincount(ids,minlength=len(q)).clip(1)[:,None]
    points[:,:2]=q+pole
    return points
def digit(s,p,thumb,edges,u):
    x,y,z=p.T
    a=x-pole[0];b=y-pole[1]
    closed=p.copy()
    if s==R:
        h=ease((x-72)/47)
        bend=(1-.81*u)
        lateral=np.interp(x,[65.,95.,115.,142.,173.,194.,224.],[17.,8.,6.,2.,-8.,-23.,-39.])
        lateral-=ease((-z-23)/25)*ease((x-90)/68)*26
        baseline=(y-lateral)*.77
        theta=(x-119)/36*bend
        radius=36/bend+baseline
        closed[:,0]=119+radius*np.sin(theta)
        closed[:,1]=-9+36/bend*(np.cos(theta)-1)+baseline*np.cos(theta)
    else:
        h=ease((x-74)/45)
        angle=np.arctan2(a,b)
        radius=np.hypot(a,b)
        angle=np.where((a<0)&(b<0),np.pi,angle)
        small=angle*(1-.82*u)
        proj=34/(1-.82*u)
        rec=proj+(radius-38)*.83
        closed[:,0]=119+rec*np.sin(small)
        closed[:,1]=-10+proj*(np.cos(small)-1)+(radius-38)*.83*np.cos(small)
    closed=p+(closed-p)*h[:,None]
    # 薄い内面と厚い外装を同じ側へ送り、親指は逆側へ対向。
    closed[:,1]+=10*u*ease((x-62)/55)
    th=p.copy();strength=ease((x-17)/85)
    th[:,0]-=(2+52*u+(12 if s==R else 0)*(1-u))*strength
    th[:,1]-=(5+18*u)*strength
    th[:,2]-=(18-9*u-(9 if s==R else 0)*(1-u))*strength
    out=closed+(th-closed)*thumb[:,None]
    if s==L:out[:,1]-=4.2*(1-u)*ease((x-65)/33)*ease((126-x)/14)*(1-thumb)

    return cage(out,edges,16.24+.48*u)
def gloves(sc,fitting=False):
    import bpy,bmesh,eva
    body=sc.objects[eva.BODY];me=body.data
    def weights():
        w=np.zeros((len(me.vertices),len(body.vertex_groups)),'f')
        for v in me.vertices:
            for g in v.groups:w[v.index,g.group]=g.weight
        return w
    def mask(w,s,part='Hand'):
        return w[:,[s+part in g.name for g in body.vertex_groups]].sum(1)
    w=weights()
    selected=mask(w,'')>.4
    bm=bmesh.new();bm.from_mesh(me)
    # 右手の中指と環指の股で交差する面を含む微小なループを分割前に閉じる。
    bm.verts.ensure_lookup_table()
    from mathutils import Vector
    knot=[bm.verts[i]for i in [17521,17641,17594,17607]]
    loc=sum((v.co for v in knot),Vector())*.25
    bmesh.ops.pointmerge(bm,verts=knot,merge_co=loc)
    seam=min(bm.verts,key=lambda v:(v.co-loc).length)
    assert seam.is_manifold and all(e.is_contiguous for e in seam.link_edges)
    edges=[e for e in bm.edges if all(selected[v.index]for v in e.verts)]
    bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],quad_method="BEAUTY",ngon_method="BEAUTY")
    bm.to_mesh(me);bm.free();me.update();sc.view_layers[0].update()
    w=weights()
    P=eva.located(me,body.matrix_world)
    original=eva.raw(me)
    T=np.array(body.matrix_world.inverted().to_3x3()).T
    edges=np.empty((len(me.edges),2),'i')
    me.edges.foreach_get('vertices',edges.ravel())
    # 靴底の布に脛のウェイトが残ると接地後に裏が回るため、足の甲から上だけ緩く戻す。
    nearest=np.argmin(np.stack([np.linalg.norm(P[:,:2]-B[s+'Foot'][:2],axis=1)for s in SIDES]),axis=0)
    for j,s in enumerate(SIDES):
        below=np.flatnonzero((nearest==j)&(P[:,2]<.225))
        leg=next(g for g in body.vertex_groups if g.name.endswith(s+'Leg'))
        shoe=next(g for g in body.vertex_groups if g.name.endswith(s+'Foot'))
        for v in below:
            alpha=ease((.225-P[v,2])/.121)
            before=w[v,leg.index]
            leg.add([int(v)],float((1-alpha)*before),'REPLACE')
            shoe.add([int(v)],float(w[v,shoe.index]+alpha*before),'REPLACE')
    info={};opened={}
    for s in SIDES:
        groups=mask(w,s)
        ids=np.flatnonzero(groups>.49)
        Q=glove[s]*[1.,sign[s],1.]
        p=(P[ids]-B[s+'Hand'])@Q*1000
        thumb=ease(mask(w,s,'HandThumb')[ids]/.76)
        rev=np.full(len(P),-1,int);rev[ids]=np.arange(len(ids))
        local=rev[edges];local=local[(local>=0).all(1)]
        fixed=ids[p[:,0]>48]
        for g in body.vertex_groups:
            if s+'Hand'not in g.name:g.remove(fixed.tolist())
        # 処理後の姿勢の法線は補間されたUVから再構築。
        hand=digit(s,p,thumb,local,0.)
        original[ids]+=(hand-p)@Q.T@T*.001
        opened[s]=[(ids,(digit(s,p,thumb,local,i/8)-hand)@Q.T@T*.001)for i in range(1,9)]
        info[s]=dict(ids=ids,groups=w[ids].argmax(1),closed=hand,thumb=thumb,edges=local)
    me.vertices.foreach_set('co',original.ravel())
    body.shape_key_add(name='Bearing')
    for s in SIDES:
        for i,(ids,d)in enumerate(opened[s],1):
            k=body.shape_key_add(name=s+str(i),from_mix=False)
            x=original.copy();x[ids]+=d
            k.data.foreach_set('co',x.ravel())
    for s in SIDES:
        ids=info[s]['ids']
        Q=glove[s]*[1.,sign[s],1.]
        q=(P[ids]-B[s+'Hand'])@Q*1000
        k=body.shape_key_add(name=s+'Comfort',from_mix=False)
        temp=original.copy()
        temp[ids]+=soften(s,q,info[s]['thumb'],opened[s][-1][1]@np.linalg.inv(T)@Q*1000+info[s]['closed'])@Q.T@T*.001
        k.data.foreach_set('co',temp.ravel())
        if s==R:
            # 示指先端の実際の当たりに1.38mmの厚み変形。掌の他の指は一緒に動かさない。
            pad=body.shape_key_add(name='Index cushion',from_mix=False)
            d=(temp[ids]-original[ids])@np.linalg.inv(T)@Q*1000+opened[s][-1][1]@np.linalg.inv(T)@Q*1000+info[s]['closed']
            taper=ease((32.-np.linalg.norm(d-[190.,-57.,52.],axis=1))/17.)
            z=original.copy()
            z[ids]+=np.outer(taper*.00138,np.array([0.,1.,0.])@Q.T@T)
            pad.data.foreach_set('co',z.ravel())
    if not fitting:
        from base06 import HOME
        delta=np.load(HOME/'fit06/shape.npz')
        for s in SIDES:
            Q=glove[s]*[1.,sign[s],1.]
            ids=info[s]['ids']
            d=delta[s]@Q.T@T*.001
            assert d.shape==(10,len(ids),3)
            for k in me.shape_keys.key_blocks:
                val=d[0]
                if k.name.startswith(s):
                    suffix=k.name[len(s):]
                    if suffix.isdigit():val=d[int(suffix)]
                    elif suffix=='Comfort':val=d[0]+d[9]-d[8]
                a=np.empty(len(me.vertices)*3,'f')
                k.data.foreach_get('co',a)
                a.reshape(-1,3)[ids]+=val
                k.data.foreach_set('co',a)
            original[ids]+=d[0]
            info[s]['closed']+=delta[s][0]
        me.vertices.foreach_set('co',original.ravel())
    # 手首環の前後は推定骨の境界をまたいで同じ弧で重みを変える。
    for s in SIDES:
        elbow=body.vertex_groups[safe_group(body,s+'ForeArm')]
        palm=body.vertex_groups[safe_group(body,s+'Hand')]
        upper=body.vertex_groups[safe_group(body,s+'Arm')]
        axis=unit(B[s+'Hand']-B[s+'Arm'])
        along=(P-B[s+'ForeArm'])@axis*1000
        weight=w[:,elbow.index]+w[:,upper.index]
        for v in np.flatnonzero((abs(along)<167)&(weight>.5)):
            val=ease((along[v]+167)/334)*weight[v]
            elbow.add([int(v)],float(val),'REPLACE')
            upper.add([int(v)],float(weight[v]-val),'REPLACE')
        length=(P-B[s+'Hand'])@unit(B[s+'Hand']-B[s+'ForeArm'])*1000
        weight=mask(w,s)+w[:,elbow.index]
        alpha=ease((length+56)/101)
        for v in np.flatnonzero((length>-109)&(length<65)&(weight>.5)):
            val=alpha[v]
            for g in [g.group for g in me.vertices[v].groups]:
                if g!=elbow.index:body.vertex_groups[g].remove([int(v)])
            elbow.add([int(v)],float(1-val),'REPLACE')
            palm.add([int(v)],float(val),'REPLACE')
    me.update()
    return info
def safe_group(body,s):
    return next(k.name for k in body.vertex_groups if k.name.endswith(s))
def soften(s,q,thumb,d):
    x,y,z=q.T
    delta=np.zeros_like(q)
    palm=1-thumb
    delta[:,0]=(37*thumb*ease((x-5)/92)-4*palm*ease((x-115)/80))
    delta[:,1]=thumb*ease((x+5)/92)*(36 if s==R else 26)
    delta[:,1]-=palm*ease((x-120)/73)*(6 if s==L else 10+16*ease((z-12)/25))
    delta[:,2]=thumb*ease((x-13)/74)*14
    return delta
