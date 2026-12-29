"""評価済みの三角形から指間・掌・顎の接触と本画角の輪郭を測る。"""
import json
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from desk_check import faces
from itertools import combinations
digits=['Thumb','Index','Mid','Ring','Pinky']
def prepare(body,m,fingers):
    names=[g.name for g in body.vertex_groups]
    tag=np.array([names[max(v.groups,key=lambda w:w.weight).group] if v.groups else '' for v in m.vertices])
    groups={k:np.char.startswith(tag,'L_'+k) for k in digits}
    groups['Head']=fingers.read(m,'K40 head')>.45
    groups['Hand']=tag=='L_Hand'
    tri=faces(m)
    parts={}
    for k,g in groups.items():
        t=tri[g[tri].sum(1)>=2]
        idx,mapping=np.unique(t.ravel(),return_inverse=True)
        parts[k]=(idx,mapping.reshape(-1,3).tolist())
    return tag,groups,parts
def sample(body,sh,fingers,groups,parts,cam):
    ob=body.evaluated_get(sh.office.depsgraph)
    a=np.array(cam@ob.matrix_world)
    x=(fingers.read(ob.data,'position').astype(float)@a[:3,:3].T+a[:3,3])*1000
    trees={k:BVHTree.FromPolygons(x[i].tolist(),t,all_triangles=True)for k,(i,t) in parts.items()}
    hits={a+b:len(v) for a,b in combinations(trees,2) if (v:=trees[a].overlap(trees[b]))}
    gaps={k:min((trees['Head'].find_nearest(x[i])[3],int(i))for i in np.flatnonzero(groups[k])) for k in digits}
    return x,hits,gaps,trees
def gaps_check(x,parts,trees):
    def count(a,b):
        ia,ta=parts[a]
        ib,tb=parts[b]
        return sum(1 for i,j in trees[a].overlap(trees[b]) if not set(ia[ta[i]]).intersection(ib[tb[j]]))
    return {a+b:n for a,b in combinations(trees,2) if (n:=count(a,b))}


def screen(x, tag, parts, trees, metadata):
    camera = json.loads(metadata.read_text())['camera']
    view = np.linalg.inv(np.array(camera['camera_world']))
    p = x @ view[:3, :3].T + 1000 * view[:3, 3]
    p = p[:, :2] / -p[:, 2, None] * [1, -1] * 640 * camera['projection'][0][0] + [640, 360]
    eye = np.array(camera['position_m']) * 1000
    def hidden(point):
        delta = point - eye
        return trees['Head'].ray_cast(eye, delta, np.linalg.norm(delta))[0] is not None
    def contour(k, lower):
        idx, triangles = parts[k]
        edge = p[idx][triangles]
        if k == 'Index':
            edge = edge[(tag[idx][triangles]=='L_Index3').any(axis=1)]
        a = edge.reshape(-1, 2)
        b = np.roll(edge, 1, axis=1).reshape(-1, 2)
        out = {}
        for i in range(int(a[:, 0].min()*10), int(a[:, 0].max()*10)+1):
            u = i/10.
            use = (a[:,0] <= u) & (b[:,0] > u)
            if np.any(use):
                start = a[use]
                step = b[use] - start
                out[i] = float((max if lower else min)(start[:,1] + (u-start[:,0])*step[:,1]/step[:,0]))
        return out
    top = contour('Index',True)
    bottom = contour('Thumb',False)
    return dict(gap_px=min(bottom[i]-top[i] for i in top.keys() & bottom.keys()),
                hidden=sum(hidden(pt) for pt in x[tag=='L_Thumb3']),
                tips_px={k:p[tag=='L_'+k+'3'].mean(0).tolist() for k in digits})


def motion(rig, curves, pose):
    channels = list(curves(rig.animation_data.action))
    result = {}
    for name in pose:
        for i in range(1, 4):
            key = 'L_' + name + str(i)
            path = rig.pose.bones[key].path_from_id('rotation_quaternion')
            tracks = sorted((c for c in channels if c.data_path == path), key=lambda c:c.array_index)
            values = np.array([[c.evaluate(j/8) for c in tracks] for j in range(80*8,160*8+1)])
            values /= np.linalg.norm(values, axis=1)[:,None]
            dots=(values[1:] * values[:-1]).sum(1)
            assert dots.min() > 0., key
            angle=np.degrees(2*np.arccos(np.clip(dots,-1,1)))*8
            result[key] = float(np.max(angle))
    return result
