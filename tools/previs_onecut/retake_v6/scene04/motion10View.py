"""I07g用の固定検査角。studioの本編カメラと分離し、旧演技にも使用可。"""
VIEWS={
    'anchor':((.30,.580,.913),(.331,.337,.824),49.),
    'lift':((-.0858,.2663,.8374),(.1102,.4773,.8135),49.),
    'finish':((.026,.351,.959),(.067,.4365,.783),62.),
    'profile':((.034,-.029,1.179),(.388,.521,1.18),51.),
    'regard':((-.245,.443,1.187),(.369,.526,1.178),51.),
}
def lens(shot,f,group):
    import bpy
    from mathutils import Vector
    from frame04 import ROTATION,LOCATION
    sc=shot.sc
    if not hasattr(shot,'head_view'):
        data=bpy.data.cameras.new('Head and hand')
        data.clip_start=.005
        data.clip_end=400000.
        data.sensor_fit='HORIZONTAL'
        data.sensor_width=36.
        data.dof.use_dof=False
        shot.head_view=bpy.data.objects.new('Gaze inspection',data)
        sc.collection.objects.link(shot.head_view)
    c=sc.camera=shot.head_view
    pos,target,lens=VIEWS[group]
    if group=='anchor' and f==270:
        # 紙を押さえる手を手前の右腕越しに見ない。俯瞰と本画角は変更しない。
        pos,target,lens=(.164,.435,.993),(.333,.339,.797),42.
    c.data.lens=lens
    c.location=LOCATION+ROTATION@Vector(pos)
    c.rotation_mode='QUATERNION'
    c.rotation_quaternion=ROTATION@(Vector(target)-Vector(pos)).to_track_quat('-Z','Y')
    shot.office.update()
    return dict(local=list(pos),target=list(target),lens=c.data.lens,focus='all')
