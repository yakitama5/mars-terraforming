"""現行の上映番号で撮影から合成、編集までを順番に行う。表示だけが既定値。"""
import argparse
import hashlib
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

import call_sheet
import capture
from kit import require, sha
import progress

BASE = progress.BASE
clk = call_sheet.clk


def products(folder):
    """再開時には現像票に加え、画と深度、映像の中身も確かめる。"""
    record = {}
    for path in sorted(folder.rglob("*")):
        if path.name in ("finished.json",".DS_Store") or not path.is_file():
            continue
        require(path.resolve()==path,path)
        record[path.relative_to(folder).as_posix()] = sha(path)
    require(record,folder)
    return record


def exposed(name, spec):
    """撮影器で全数照合した封印をまとめる。再露光後に古い現像を混ぜない。"""
    source = clk.ASSETS/"current"/name
    digest = hashlib.sha256()
    for g in clk.frames(spec,1,clk.N):
        row = source/f"G{g:04}"/"sealed.txt"
        require(row.resolve() == row, row)
        digest.update(sha(row).encode())
    return digest.hexdigest()


def edit_inputs(args, reuse):
    import edit
    source = BASE/args[args.index("--index")+1]
    plates, wav, order, _ = edit.open_cut()
    if reuse:
        # 画寸変更時は再撮影分だけ、部分修正時は据え置いた旧原画も照合する。
        edit.select(order, plates, edit.registered(source))
    return dict(edition=sha(edit.SETTINGS), pcm=sha(wav), index=sha(source))


def stage(args, position, recipe):
    """現像は章単位で確定する。途中で止まった出力は同じディレクトリに混ぜない。"""
    target = BASE/args[position]
    require(target.resolve()==target and target.parent == clk.ASSETS/"current",target)
    if Path(args[2]).stem == "edit":
        recipe = dict(recipe, edit=edit_inputs(args,target.exists()))
    if target.exists():
        mark = target/"finished.json"
        require(mark.is_file() and not mark.is_symlink(),f"別の作業を保持 {target}")
        saved = clk.load(mark)
        require(saved["recipe"]==recipe and saved["products"]==products(target),
                f"確定した出力か設定に変更があります {target}")
        print(f"{target.name}　完了分の一致を確認",flush=True)
        return
    with progress.pending(target) as work:
        command = args.copy()
        command[position] = str(work)
        subprocess.run(command, cwd=BASE, check=True)
        clk.save(work/"finished.json",dict(recipe=recipe,products=products(work)))


def assemble(args, home):
    """章をまたぐ上映表は再開時も作り直して比較する。"""
    position = args.index("--out")+1
    dest = BASE/args[position]
    require(dest.resolve()==dest and dest.parent==home.parent,dest)
    with tempfile.TemporaryDirectory(dir=home) as scratch:
        order = Path(scratch)/"order.json"
        args[position] = str(order)
        subprocess.run(args,cwd=BASE,check=True)
        if dest.exists():
            require(sha(order)==sha(dest),f"前回の上映表との不一致 {dest}")
        else:
            order.rename(dest)


def run(name, picks, width, samples):
    # 保存済みの外部コマンド列は受け取らない。毎回、引数から同じ撮影表を導く。
    report = call_sheet.plan(name,picks,width,samples)
    home = clk.ASSETS/"current"/(name+"_Process")
    uses_blender = any(Path(shlex.split(x["command"])[2]).stem in ("capture","voyage","terrain")
                       for x in report["jobs"])
    settings = dict(code=progress.scripts(),schedule=report, tools=progress.development(),
                    edition=progress.edition(),
                    software=progress.blender() if uses_blender else None)
    capture.locks()
    capture.local_tools()
    with progress.session(home,settings,True):
        inputs = {}
        for number, job in enumerate(report["jobs"],1):
            print(f"\n{number}/{len(report['jobs'])}　{job['task']}　{job['count']}枚", flush=True)
            args = shlex.split(job["command"])
            require(args[:2] in (["python3","-B"],["bash","retake_v6/py.sh"]),args[:2])
            unit = Path(args[2]).stem
            require(progress.edition()==settings["edition"],"撮影中に現行の編集表が変わりました")
            require(progress.scripts()==settings["code"],"制作コードが変更されたため新規のテイク名が必要")
            require(progress.development()==settings["tools"],"撮影中に現像・編集の環境が変わりました")
            if unit in ("capture","voyage"):
                # 各原撮はカメラ票と照合し、未完了の分から続ける。
                require("--resume" in args,unit)
                require(progress.blender() == settings["software"], "Blender の版が変わりました")
                subprocess.run(args,cwd=BASE,check=True)
                inputs[args[3]] = (exposed(args[3],args[args.index("--spec")+1]) if unit == "capture"
                                   else sha(clk.OUT/args[3]/"report.json"))
            elif unit=="conform":
                assemble(args,home)
            elif unit in ("terrain","fieldprint","skies","spaceprint","roomprint","padprint","mist","edit"):
                position = args.index("--into")+1 if unit=="edit" else 3
                stage(args,position,dict(code=settings["code"],edition=settings["edition"],
                                         command=job["command"],inputs=inputs.copy()))
                inputs[args[position]] = sha(BASE/args[position]/"finished.json")
            else:
                raise ValueError(unit)
            require(progress.edition()==settings["edition"],"工程の途中で現行の編集表が変わりました")
    print(f"上映表　assets/current/{name}_order.json")
    if width==1280 or len(picks)==clk.N:
        print(f"再編集した映像　assets/current/{name}_Show")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name",help="新しい半角英数字のテイク名。中断を再開する場合は同じ名前と引数を指定")
    p.add_argument("frames",help="全編なら all、抜粋なら 1230..1232,2138 のように指定")
    p.add_argument("--width",type=int,required=True)
    p.add_argument("--samples",type=int,required=True)
    p.add_argument("--run",action="store_true",help="撮影表の内容を実際に順番に実行する")
    args = p.parse_args()
    require(__debug__ and re.fullmatch(r"all|[0-9]+(?:\.\.[0-9]+)?(?:,[0-9]+(?:\.\.[0-9]+)?)*",args.frames),
            "上映番号を指定し、Pythonの最適化を切る")
    picks = clk.frames(args.frames,1,clk.N)
    if args.run:
        run(args.name,picks,args.width,args.samples)
    else:
        call_sheet.describe(call_sheet.plan(args.name,picks,args.width,args.samples))


if __name__ == "__main__":
    main()
