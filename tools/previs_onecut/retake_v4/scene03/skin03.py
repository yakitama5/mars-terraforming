"""簡略検査から隠れた毛と足裏を、実表示メッシュ・実FCurveで独立照合。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail03 import *
import load_check,contact
from v4.s02_terrain import STAGE_ROTATION,ORIGIN

def audit(sc,take):
    metal(sc)
    clock(sc,0)
    a=sc.objects['Armature']
    body=sc.objects[FUR].parent
    fur=sc.objects[FUR]
    data=fur.data.shape_keys
    slots=list(RECEIVE['fur'])
    paths={v.data_path:v for v in curves(data.animation_data.action)}
    fc=[paths[data.key_blocks[n].path_from_id('value')]for n in slots]
    # column.align_stance で編集済みの荷重中心。読込直後の定数MEASUREDを使うと左前脚の1506点を落とす。
    for i,n in enumerate(LEGS):
        foot=a.data.bones[n+'3'].head_local
        column.SHAPES[i]=(foot.x,foot.y,*column.MEASURED[i][2:])
    pads=load_check.pads(type('Actor',(),{'body':body})())
    assert [len(ids)for ids,p in pads]==[2020,2573,1981,2233], [len(ids)for ids,p in pads]
    ref={q['frame']:q for q in read(BANK/'footprints.json')}
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE','CURVES') and o not in (body,fur):o.hide_viewport=True
    graph=bpy.context.evaluated_depsgraph_get()
    r=[]
    for k in range(-128,121*8+1):
        f=k/8
        t=f+OFFSET
        hair=[c.evaluate(t)for c in fc]
        if k%16==0 or f in (0.,3.,55.,78.,108.125,109.):fur.hide_viewport=False
        else:fur.hide_viewport=True
        clock(sc,f)
        state=None
        if not fur.hide_viewport:
            state=[data.key_blocks[n].value for n in slots]
            assert np.allclose(hair,state,atol=.0001),(state,hair)
        skin=body.evaluated_get(graph)
        xyz=contact.absolute(skin)
        limbs=[]
        for i,(ids,p)in enumerate(pads):
            pts=xyz[ids].astype(float)
            x,y,z=np.moveaxis((pts-np.array(ORIGIN))@np.array(STAGE_ROTATION),-1,0)
            if np.max(np.hypot(x,y*.78))<43:
                heights=load_check.surface(pts)
            else:heights=np.array([ground(p) for p in pts])
            base=ref[t]['limbs'][i]
            joint=a.matrix_world@a.pose.bones[LEGS[i]+'3'].head
            limbs.append(dict(n=len(ids),world=list(joint),prior=base['foot'],joint_delta_m=(joint-Vector(base['foot'])).length,
                   min_height_m=float(heights.min()),sole_xyz=pts.mean(axis=0).tolist(),stance=base['stance'],rebuilt=base['clearance_m']))
        r.append(dict(f=f,phase=phase(t),hair=hair,state=state,limbs=limbs))
        if not k%160:print('PROGRESS skin',f,state,[round(v['min_height_m'],6)for v in limbs],flush=True)
    save(take/'pads.json',dict(rows=r,fur=slots,fur_span=np.ptp([v['hair']for v in r],axis=0).tolist()))
    print('VERIFIED skin',len(r),max(p['joint_delta_m']for v in r for p in v['limbs']),flush=True)
if __name__=='__main__':audit(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
