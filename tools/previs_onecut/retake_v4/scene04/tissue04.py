import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from basis04 import *
from designer_bank import *
from drafting import Pose,Vector,Quaternion
from desk_check import *
from collections import Counter
def v(x):return np.round(np.array(x),4)
def angle(q):return [round(math.degrees(x),1)for x in q.to_euler('XYZ')]
def sample(sc,skin):
    m=skin.o.evaluated_get(skin.dg).data
    names=[g.name for g in skin.o.vertex_groups]
    labels=np.array([names[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in m.vertices])
    triangles=faces(m)
    hand={s:Region(triangles,np.isin(labels,[k for k in names if k.startswith(s+'_') and k[2:].startswith(('Hand','Thumb','Index','Mid','Pinky','Ring','Forearm','Upperarm'))]))for s in 'LR'}
    for f in (0,115,156,167,172,182,195,270,307,380,405,438):
        sc.frame_set(f)
        points=skin.vertices()
        for side,r in hand.items():
            b=r.tree(points)
            hits=[(i,j)for i,j in b.overlap(b)if i<j and set(r.faces[i]).isdisjoint(r.faces[j])]
            if hits:
                grp=Counter(tuple(sorted((labels[r.vertices[r.faces[i][0]]],labels[r.vertices[r.faces[j][0]]])))for i,j in hits)
                print(f,side,'self',len(hits),grp.most_common(12))
    arm=sc.objects[RIG];sc.frame_set(270)
    print('scales',v(arm.matrix_world));print('dq',skin.o.modifiers['Armature'].use_deform_preserve_volume)
    for side in 'LR':
        for prefix in ['Forearm','Hand','Index1','Thumb1','Mid1','Pinky1']:
            b=arm.pose.bones[side+'_'+prefix]
            basis=b.parent.bone.matrix_local.inverted()@b.bone.matrix_local
            print(b.name,'rest',v(basis.translation*arm.matrix_world.to_scale().x),angle(basis.to_quaternion()),'world',v((arm.matrix_world@b.matrix).to_quaternion()))
    print('REST',v((arm.matrix_world@arm.pose.bones['R_Hand'].matrix).to_quaternion().to_matrix()))
    print('python',sys.version)
if __name__=='__main__':
    sc=bpy.context.scene
    sample(sc,Skin(sc))
