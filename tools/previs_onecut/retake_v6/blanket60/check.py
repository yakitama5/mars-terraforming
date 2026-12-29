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
    output = []
    for g, x, y, width, height in [(106,658,452,64,54),(115,704,404,49,42),(140,610,407,30,27)]:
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
        assert hit.all() and 0 < record["center_tilted"] < record["center"]
        print('FACETS', record)
        output.append(record)
    silver.seal(folder/'projection.json', dict(silver=info, rectangles=output))
