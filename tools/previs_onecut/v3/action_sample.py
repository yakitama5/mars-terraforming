"""変形後の鼻と牙、耳、コブ、尾を骨の指示値とは別に採取する。"""
from math import atan2,degrees
import numpy as np
from mathutils import Vector
from huntqa import overlap


class Probe:
    def __init__(self,skin,forward,side):
        self.axes=np.array([forward,side,Vector((0,0,1))])
        self.vertices=np.empty((len(skin.data.vertices),3),'f')
        skin.data.shape_keys.key_blocks['Shared ankle surface'].data.foreach_get('co',self.vertices.ravel())
        x,y,z=(self.vertices@self.axes.T).T
        def select(mask,score):
            ids=np.flatnonzero(mask)
            if len(ids)<24:
                raise RuntimeError('体表検査用の頂点が見つからない')
            return ids[np.argpartition(score[ids],-24)[-24:]]
        # 同一頂点を追跡する。牙を鼻の一部として測らない。
        self.groups={
            'trunk':select((x>.23)&(x<.34)&(z<.115)&(y>.01)&(y<.08),-x),
            'tip_L':select((x>.44)&(y>.1),x),
            'tip_R':select((x>.44)&(y<0),x),
            'sacrum':select((x<-.208)&(x>-.28),z),
            'withers':select((x>.034)&(x<.137),z),
            'tail':select((x<-.445)&(z<.334),-z),
            'forehead':select((x>.22)&(z>.55),z)}
        skin.data.calc_loop_triangles()
        tri=np.empty((len(skin.data.loop_triangles),3),'i')
        skin.data.loop_triangles.foreach_get('vertices',tri.ravel())
        trunk=(x>.227)&(z<.317)&(abs(y-.034)<.051)
        hard=(x>.11)&(z>.25)&((abs(y-.034)>.059)|(z>.446)|(x<.301)|(x>.432))
        self.trunk=tri[trunk[tri].all(axis=1)]
        self.face=tri[hard[tri].all(axis=1)]
        if min(len(self.trunk),len(self.face))<500:
            raise RuntimeError('鼻と牙の形状が不明')
        self.patches=[]
        for part in (self.trunk,self.face):
            ids,lookup=np.unique(part,return_inverse=True)
            self.patches.append((ids,lookup.reshape(-1,3)))

    def sample(self,f,rig,skin,camera):
        # 上を向いた鼻は90°を越えるため、asinを避ける。回転の折り返しは集計時に展開。
        rotations={}
        for name in (['tripo::Spine_'+str(j) for j in range(5)]+
                     ['tripo::Head_'+str(j) for j in range(6)]+['bone_18','bone_42','bone_43']):
            b=rig.pose.bones[name]
            q=b.matrix.to_quaternion()@b.bone.matrix_local.to_quaternion().inverted()
            parent=b.parent
            p=parent.matrix.to_quaternion()@parent.bone.matrix_local.to_quaternion().inverted()
            rel=self.axes@np.array((p.inverted()@q).to_matrix())@self.axes.T
            matrix=self.axes@np.array(q.to_matrix())@self.axes.T
            rotations[name.removeprefix('tripo::')]=dict(
                yaw=degrees(atan2(matrix[1,0],matrix[0,0])),
                pitch=degrees(atan2(matrix[2,0],np.linalg.norm(matrix[:2,0]))),
                roll=degrees(atan2(matrix[2,1],matrix[2,2])),
                local_pitch=degrees(atan2(rel[2,0],rel[2,2])))
        skin.data.vertices.foreach_get('co',self.vertices.ravel())
        pos=np.array(skin.matrix_world,float)
        eye=np.linalg.inv(np.array(camera.matrix_world,float))
        scale=1280*camera.data.lens/camera.data.sensor_width
        probes={}
        for name,indices in self.groups.items():
            point=pos[:3,:3]@self.vertices[indices].mean(axis=0)+pos[:3,3]
            x,y,z=eye[:3,:3]@point+eye[:3,3]
            probes[name]=dict(xyz=point.tolist(),uv720=[640-x*scale/z,360+y*scale/z])
        a,b=[(self.vertices[ids],part) for ids,part in self.patches]
        return dict(rotations=rotations,skin=probes,intersections=overlap(a,b))
