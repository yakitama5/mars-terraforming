"""旧審査の矩形から銀箔へ逆投影して、構図別に傾いた面と平らな面の分布を確認。"""
import numpy as np


def probe(scene, ship, silver, folder, info, data):
    ob = scene.objects[silver.NAME]
    relative = np.array(ship.matrix_world.inverted() @ ob.matrix_world)
    rows = {r['frame']: r for r in silver.read(folder/'camera.json')['rows']}
    h, w, _ = data.shape
    assert scene.cycles.device == 'CPU'
    stored = np.empty_like(data)
    silver.bpy.data.images['MLI relief'].pixels.foreach_get(stored.ravel())
    assert np.array_equal(stored, data)
    import hashlib
    from blanket60.relief import atlas as previous
    old = previous()
    assert hashlib.sha256(old.tobytes()).hexdigest() == "3713afa835f827d9327c6d1944d3923e3857368787815ffa054f9a69cc098073"
    v, u = np.where(np.any(old != data,axis=2))
    arc = ((u+.5)/w)*4*np.pi
    axial = (v+.5)*5/h
    assert 7.4 < arc.min() < arc.max() < 8.7 and 1.7 < axial.min() < axial.max() < 3.
    print('LIMITS',arc.min(),arc.max(),axial.min(),axial.max(),len(u)/(w*h))
    angle = arc/2-np.pi
    points = np.stack([2*np.cos(angle),2*np.sin(angle),axial-2.5,np.ones_like(angle)],axis=1)
    sweep = []
    for g in range(80,161):
        row = rows[g]
        camera = np.linalg.solve(np.array(row['ship_world']) @ relative, row['camera_world'])
        view = points @ np.linalg.inv(camera).T
        f = 1280*row['lens_mm']/row['sensor_mm']
        screen = [640,360]+view[:,:2]/view[:,2:3]*[-f,f]
        facing = points[:,:2] @ camera[:2,3] > 4
        keep = facing & (view[:,2]<0) & ((screen>0)&(screen<[1280,720])).all(axis=1)
        box = []
        if keep.any():
            patch = screen[keep]
            box = np.round(np.r_[patch.min(0),patch.max(0)],2).tolist()
        sweep.append(dict(G=g,box=box))
    print('SWEEP',sweep[::10])
    output = []
    for g, x, y, width, height in [(90,407,682,42,38),(99,605,531,32,24),(106,658,452,64,54),(115,704,404,49,42),(140,610,407,30,27)]:
        row = rows[g]
        camera = np.linalg.solve(np.array(row['ship_world']) @ relative, row['camera_world'])
        focal = 1280*row['lens_mm']/row['sensor_mm']
        j,i = np.mgrid[y:y+height,x:x+width]
        rays = np.stack(((i+.5-640)/focal,(360-j-.5)/focal,-np.ones_like(i)),axis=-1)
        rays = rays @ camera[:3,:3].T
        origin = camera[:3,3]
        a = (rays[:,:,:2]**2).sum(axis=-1)
        b = rays[:,:,:2] @ origin[:2]
        c = origin[:2] @ origin[:2]-4
        disc = b*b-a*c
        t = (-b-np.sqrt(np.maximum(0.,disc)))/a
        p = origin + t[:,:,None]*rays
        hit = (disc>=0)&(t>0)&(np.abs(p[:,:,2])<2.5)
        u = np.floor((.5+np.arctan2(p[:,:,1],p[:,:,0])/(2*np.pi))*w).astype(int)%w
        v = np.rint((.5+p[:,:,2]/5)*(h-1)).astype(int).clip(0,h-1)
        du, dz = (data[v,u,k]*2-1 for k in (0,1))
        slope = np.hypot(du,dz)
        face = (slope>.16)&hit
        core = (np.abs(i-x-width/2)<width/5)&(np.abs(j-y-height/2)<height/5)
        record = dict(G=g, axial=int(((np.abs(dz)>.10)&core&hit).sum()), hits=int(hit.sum()), tilted=int(face.sum()),
                      center=int((hit&core).sum()), center_tilted=int((face&core).sum()))
        assert hit.all() and 0 < record['center_tilted'] < record['center']
        record['changed'] = int(np.any(data[v,u] != old[v,u],axis=2).sum())
        print('FACETS', record)
        output.append(record)
    silver.seal(folder/'sweep.json', dict(silver=info, rectangles=output,sweep=sweep))
