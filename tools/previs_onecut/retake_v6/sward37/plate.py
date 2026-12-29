"""補正済みの腕とカメラで遠景の草を撮る。"""
from pathlib import Path
import runpy,sys
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
arm=runpy.run_path(str(here.parent/'forearm35/plate.py'))
inside=arm['inside']
c=inside['c']
sys.path.insert(0,str(here))
import loam,meadow

def prepare(folder):
    arm['prepare'](folder)
    for name in ('run.py','plate.py','loam.py'):
        path=here/name
        target=folder/('valley_'+name)
        if target.exists():assert c.digest(path)==c.digest(target)
        else:c.shutil.copyfile(path,target)
    dressed=meadow.apply
    def improve(sc):
        answer=dressed(sc)
        report=loam.install(sc,2)
        c.write(folder/'valley.json',report)
        print('READY sward',report,flush=True)
        return answer
    meadow.apply=improve

if __name__=='__main__':
    path,selection,mode,stages=sys.argv[sys.argv.index('--')+1:][:4]
    folder=Path(path)
    prepare(folder)
    inside['host']['plate'].main(folder,selection,mode,stages)
