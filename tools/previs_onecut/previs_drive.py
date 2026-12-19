"""gdrive で RenderWork 直下のシーン専用入力とキャッシュを配置・再照合する。"""
from pathlib import Path
import json
import re
import sys
import tempfile
from scene1_drive import drive,lookup,folder,PROJECT
from scene1_colab import ARCHIVE,ARCHIVE_SHA,digest

WORK="14x4DLFJvzh6OJN2VN8MIDeMsvuxT_i9F"
RUNS=Path(__file__).resolve().parent/"assets/v2_gallery_models/_pipeline_runs"


def verify(parent,name,fid,expected,root):
    info=drive("info",fid,"--size-in-bytes").splitlines()
    if f"Parents: {parent}" not in info or f"Name: {name}" not in info or "shortcut" in str(info):
        raise ValueError(name)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        drive("download","--destination",tmp,fid)
        actual=digest(Path(tmp)/name)
    if actual!=expected:
        raise ValueError("Drive SHA不一致。上書き中止 "+name)
    print("verified",name,fid,actual,flush=True)


def main(scene_id):
    if not re.fullmatch(r"scene[0-9]{2}",scene_id):
        raise ValueError(scene_id)
    root=RUNS/scene_id
    bundle=root/"colab_bundle"
    audit=json.loads((root/"pack_audit.json").read_text())
    assert digest(bundle/(scene_id+".blend"))==audit["sha256"]
    here=Path(__file__).resolve().parent
    script=bundle/"previs_colab.py"
    script.write_text((here/"previs_colab.py").read_text().replace("__SCENE__",scene_id)
                      .replace("__BLEND_SHA__",audit["sha256"]).replace("COUNT = 0",f"COUNT = {audit['frames']}"))
    (bundle/"run_cell.py").write_text((here/"previs_cell.py").read_text().replace("__SCENE__",scene_id)
                                      .replace("__SCRIPT_SHA__",digest(script)))
    info=drive("info",WORK).splitlines()
    if f"Parents: {PROJECT}" not in info or "Name: RenderWork" not in info:
        raise ValueError("RenderWorkを確認できません")
    scene=folder(WORK,scene_id)
    frames=folder(scene,"frames")
    cache=folder(WORK,"_cache")
    archive=lookup(cache,ARCHIVE)
    if not archive:
        source=lookup(WORK,ARCHIVE)
        if source!="1CqBjN1IRTZ-zYU-rtwPg24Et2Nffy64Z":
            raise ValueError("検証済みアーカイブがありません")
        drive("copy",source,cache)
        archive=lookup(cache,ARCHIVE)
        if not archive:
            raise RuntimeError("コピー後の名前を確認してください")
    verify(cache,ARCHIVE,archive,ARCHIVE_SHA,root)
    data=dict(work=WORK,scene=scene,frames=frames,cache=cache,archive=archive,
              archive_sha256=ARCHIVE_SHA,sha256=audit["sha256"],inputs={})
    for name in [scene_id+".blend","previs_colab.py","run_cell.py"]:
        path=bundle/name
        sha=digest(path)
        fid=lookup(scene,name) or drive("upload","--parent",scene,"--print-only-id",path)
        verify(scene,name,fid,sha,root)
        data["inputs"][name]=dict(id=fid,sha256=sha,bytes=path.stat().st_size)
        if name.endswith(".blend"):
            data["blend"]=fid
        (root/"drive.json").write_text(json.dumps(data,indent=2))


if __name__=="__main__":
    main(sys.argv[1])
