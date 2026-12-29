"""静止画審査後に発見した試写での改善点。確定済みの原画台帳は保持する。"""
from timeline import *

def rolls(item):
    yield {k:item[k]for k in ('version','directory','takes','status')},item.get('label','')
    for check in item.get('checks',[]):
        yield check,check['label']


def supplements(link):
    path=HERE/'supplement.json'
    if not path.exists():return []
    entries=[]
    for item in read(path):
        notes=[]
        pairs=[]
        for run,label in rolls(item):
            version=run['version']
            key=run.get('vote',version)
            vote=(SRC/'reviews'/f'{key}.md').read_text()
            assert f"CUT {key}: {run['status']} |" in vote
            notes.append((label+'\n\n'if label else '')+vote)
            folder=OUT/run['directory']/version
            record=read(folder/'compare.json')
            assert sha(folder/'light.json')==record['proof']
            detail=read(folder/'light.json') if version.startswith(('signal','marker')) else {}
            for row in record['observations']:
                file=BASE/row['pair']
                assert sha(file)==row['sha']
                f=row['frame']
                title=f"{label} F{f}".strip()
                # 同じ宇宙服が再登場する次の章も、そのカットの上映位置に移動する。
                pair=dict(url=link(file),text=title,k=number(run.get('scene',item['scene']),f)-1,takes=run['takes'],group=label)
                if version.startswith('signal'):
                    point=detail['old'][str(f)]
                    pair['box']=[500+point['x'],90+point['y'],152,86]
                if version.startswith('marker'):
                    center=detail['details'][str(f)]['center']
                    extent=[104,60] if run['directory'].startswith('C/')else [76,44]
                    pair['box']=[*center,*extent]
                if version.startswith('spray') and 119<=f<=184:
                    # 中央手前と画面右端の両方が見える範囲で固定する。
                    pair['box']=[902,466,756,344]
                if version in ('spray04','spray05') and 184<=f<=207:
                    # 6番の着水と、床の継ぎ目をまたいで散る反跳の大きさ。
                    pair['box']=[955,563,464,264]
                if version.startswith('spray') and version>='spray06' and 136<=f<=207:
                    # 7番はカメラ左端から根元の放水口まで。
                    pair['box']=[202,411,404,290]
                if version.startswith('spray') and version>='spray07' and 145<=f<=207:
                    # 4番の右の飛沫と背景にある支柱。
                    pair['box']=[1093,389,374,290]
                if version.startswith('inside') and version!='inside01':
                    if f==655: pair['box']=[372,168,396,300]
                    if f==685: pair['box']=[393,383,460,297]
                if version.startswith('drawing'):
                    if f==330: pair['box']=[731,500,536,350]
                if item.get('focus') and f==item['point']:
                    pair['box']=item['focus']
                pairs.append(pair)
        entries.append(dict(**item,jump=number(item['scene'],item['point'])-1,review='\n\n'.join(notes),pairs=pairs))
    return entries
