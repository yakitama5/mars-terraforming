"""展開した試写室を、JSを実行せずに照合する。標準ライブラリのみ。"""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'retake_v7/review'),str(ROOT/'retake_v8'),str(ROOT/'retake_v8/room')]
from verify_room import require,scan,local,check_ledger,LEDGER,PageParser,EXTERNAL
import clock8 as clk
import catalog

START = 'window.screeningData = '
REFERENCE = '9f2c09a763f7132d074c2a00bef6b9e977377c8d20f0bfaaa80afb14f3aec58d'


def data(root,sizes):
    for name in ('index.html','show.js','player.js','style.css'):
        path = root/local(name,sizes,'試写室')
        require(not EXTERNAL.search(path.read_text(encoding='utf-8')),name+' の外部参照')
    page = PageParser()
    page.feed((root/'index.html').read_text(encoding='utf-8'))
    page.close()
    for tag,value in page.refs:
        if not value.startswith('#'):
            local(value,sizes,tag)
    raw = (root/'show.js').read_text(encoding='utf-8').strip()
    require(raw.startswith(START) and raw.endswith(';'),'上映時計')
    return json.loads(raw[len(START):-1])


def pairings(cfg):
    require(cfg['length']==3184 and cfg['priorLength']==3200,'新旧の尺')
    require(cfg['heads']==list(clk.HEAD[:-1]) and cfg['priorHeads']==list(catalog.OLD_HEADS),'各章の開始')
    require(cfg['cover7']==2278 and cfg['cover8']==2262,'煙の開始')
    ref = cfg['peer']
    require(len(ref)==3184,'対の数')
    for g,code in enumerate(ref,1):
        if g<=1933:
            expected = g
        elif g<=1982:
            expected = 1933+round(clk.approach(g-1933))
        elif g<=2231:
            expected = g+46
        elif g<=2261:
            expected = None
        else:
            expected = g+16
        require(code==expected,'同じ動作の上映番号 G'+str(g))
    return ref


def inspect(root,ledger=None):
    sizes = scan(root)
    count,actual = check_ledger(root,sizes)
    if ledger:
        require(ledger==actual,'試写室の照合表が相違')
    cfg = data(root,sizes)
    ref = pairings(cfg)
    listed = (root/LEDGER).read_text().splitlines()
    require(REFERENCE+'  '+catalog.OLD in listed,'比較元の相違')
    files = {name for _,name,_ in cfg['files']}
    require(len(files)==len(cfg['files'])==12,'ダウンロード数')
    for _,name,stamp in cfg['files']:
        local(name,sizes,'保存')
        require(stamp==Path(name).suffix[1:].upper()+f'   {sizes[name]/1.e6:.1f} MB',name)
    require(set(cfg['versions'])=={'main','prior','pair','light'},'4版の名前')
    for key,_,movie,_,_ in catalog.MODES:
        require(cfg['versions'][key]['file']==movie and movie in files,key)
    require(len(cfg['chapters'])==7,'章数')
    for i,(c,(title,g)) in enumerate(zip(cfg['chapters'],catalog.CHAPTERS)):
        require(c['name']==title and c['frame']==g and clk.HEAD[i]<g<=clk.HEAD[i+1],title)
        local(c['thumb'],sizes,title)
    require(cfg['cues']==[list(r) for r in catalog.CUES],'見どころの時刻')
    require(cfg['priorCues']==[list(r) for r in catalog.PRIOR_CUES],'V7 見どころの時刻')
    require(cfg['sound']==[list(r) for r in catalog.SOUND],'試聴位置')
    pictures = cfg['pictures']
    require(len(pictures)==len(catalog.STILLS),'比較写真の場面数')
    images = set()
    for group,(title,_,items) in zip(pictures,catalog.STILLS):
        require(group['name']==title and len(group['takes'])==len(items),title)
        for frame,(label,g) in zip(group['takes'],items):
            require(frame==dict(now=g,label=label,prior=ref[g-1]) and ref[g-1],label)
            for v,n in [(7,frame['prior']),(8,g)]:
                images.add(local(f'stills/V{v}_{n}.png',sizes,title))
    require(len(images)==2*sum(len(angles) for _,_,angles in catalog.STILLS),'原寸画像の数')
    return dict(ledger=actual,files=count,frames=len(ref),chapters=7,stills=len(images),
                groups=len(pictures),downloads=len(files))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('ledger',nargs='?')
    print(json.dumps(inspect(**vars(parser.parse_args())),indent=2))
