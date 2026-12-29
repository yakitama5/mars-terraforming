"""撮影前に灯具の対象、視線、左の4本の指先から検査レンズまでの障害物を確認。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
root=here.parent
original=root/'bench29/validate.py'
sys.path[:0]=[str(here),str(root),str(root/'opal43')]
script=original.read_text().replace("OUT=check.OUT/'bench29'","OUT=check.OUT/'still67'\nOUT.mkdir(exist_ok=True)")
script=script.replace('stats=finish29.install(sh)',"""stats=finish29.install(sh)
    import bpy,emerald,ruleview,reading
    from glass58 import links
    emerald.install(sh)
    links.install(sh)
    reading.isolate(sh)
    sh.cuff_cam=bpy.data.objects.new('Rule probe',bpy.data.cameras.new('Rule probe'))
    sc.collection.objects.link(sh.cuff_cam)
    views={}
    for f in (267,290,307,325):
        snapshot(f)
        views[f]=[ruleview.inspect(sh,g)for g in ('rail67','press67')]
    dump(OUT/'focus.json',views)
    raise Done()
""")
exec(compile(script,str(original),'exec'),dict(__file__=str(original),__name__='__main__',here=here))
