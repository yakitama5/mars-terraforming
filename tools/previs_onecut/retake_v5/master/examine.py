"""静止画候補を同じ現像で並べる。採用する撮影フォルダの内容は変えない。"""
from framing import *


def samples(takes,frames,output,region=None):
    model_cache=model()
    if max(frames)>model_cache[2]['end']:
        with np.load(MOON/'space03/actors.npz')as a:
            for name,arr in model_cache[1].items():model_cache[1][name]=np.vstack([arr,a[name]])
    cells=[]
    for f in frames:
        for take in takes:
            folder=MOON/take
            info=read(folder/f'frames/{f:04}.json')
            img=picture(folder/f'frames/{f:04}.png')
            d,_=position(model_cache,f,info['camera'])
            cells.append((f'{take}   F{f}   {min(d["left"],d["right"]):.1f}px',crop(film.develop(img,f),region)))
    grid(output,'地球、飛行士と着陸船',cells,len(takes)if len(takes)>1 else 3,660,
         '手袋と着陸船の投影凸包の間隔。現像とレンズ処理を含む。')


if __name__=='__main__':
    takes,frames,name=sys.argv[1:]
    samples(takes.split(','),list(map(int,frames.split(','))),VAULT/'baseline'/(name+'.png'))
