"""Tripoで色を生成した工程とFBXの書き出しを分け、同じ人物の仕事か確かめる。"""
from clock9 import check, load, sha

# 形状から2つに分岐。骨と重みを得る無彩色の経路には絵を使わない。
STEPS={
    '01_geometry':('multiview_to_model',None),
    '02_texture':('texture','01_geometry'),
    '03_pbr':('pbr','02_texture'),
    '04_export':('export_model','03_pbr'),
    '06_remesh':('remesh_model','01_geometry'),
    '07_rig':('rig_model','06_remesh'),
    '08_rig_export':('export_model','07_rig'),
}


def verify(records):
    models={}
    seen=set()
    for step,(task_type,parent) in STEPS.items():
        task=records[step]['task']
        config=records[step]['config']
        check(task['status']=='success' and task['task_type']==task_type and
              task['model_family']=='hd',step+' の生成工程')
        check(task['task_id'] and task['task_id'] not in seen,step+' の識別')
        seen.add(task['task_id'])
        if parent is not None:
            check(config['source_model_id']==models[parent],parent+' から '+step+' への入力')
        if task_type=='export_model':
            check(config['format']=='fbx' and config['texture_packaging']=='embedded',step+' の形式')
        else:
            ids=task['model_ids']
            check(len(ids)==1 and ids[0] and ids[0] not in models.values(),step+' のモデル')
            models[step]=ids[0]
    check(records['01_geometry']['config']['texture'] is False,'Tripoの形状原本')
    check(records['02_texture']['config']['texture_quality']=='extreme','Tripoの8K色生成')
    check(records['04_export']['config']['texture_size']==8192,'8K FBXの書き出し')


def receipts(parent):
    records={step:load(parent/(step+'.json')) for step in STEPS}
    verify(records)
    return records


def audit(parent,body,rig):
    """検品票には外部サービスの識別子を含めない。手元の工程票と原本の指紋で結ぶ。"""
    records=receipts(parent)
    for step,source in [('04_export',body),('08_rig_export',rig)]:
        ref=records[step]['file']
        check(source.name==ref['path'].split('/')[-1] and sha(source)==ref['sha256'] and
              source.stat().st_size==ref['bytes'],step+' のFBX照合')
    return dict(texture_quality=records['02_texture']['config']['texture_quality'],
                texture_size=records['04_export']['config']['texture_size'],
                rig=records['08_rig_export']['file']['sha256'],
                receipts={step:sha(parent/(step+'.json')) for step in STEPS})
