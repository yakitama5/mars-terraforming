"""撮影順。検査カメラは別サブフォルダ。本線の時間と色を固定する。"""
from base06 import *
PRIMARY=sorted(set([*range(31),109,111,201,228,276,45,60,72,82,*range(85,108),*range(108,122,2),113,*range(121,155),*range(155,192),
  194,196,198,200,202,*range(203,225),226,229,232,236,240,248,256,266,278,288,300,312,324,336,345,352,358,359,360]))
TEST=[98,103,109,130,136,140,146,153]
FILM=[0,14,28,82,98,136,212,324,345,360]
RADIO=[196,201,204,206,207,208,211,215,219,220,221,224,228]
VIEWS=[136,181,212,276,345,360]
DECK={
 'main':dict(main=PRIMARY),
 'contact':dict(tips=[94,121,136,143,152,155,158,162,166,170,173,177,181,185],rear=[121,136,143,153,158,162,170,175,181,188],console=RADIO,boots=[121,143,175,212,276]),
 'mirror':dict(left=[45,82,93],right=[45,82,93],noarms=[82,93],nopost=[82,93],plain=VIEWS,sky=[212,276,360],nolander=VIEWS,ground=[136,181,212,345,360],suit=[136,212,345,360]),
 'compare':dict(nodust=TEST,fine=TEST,flat=TEST,bare=FILM,ordinary=FILM,raw=[0,9,10,14,18,19,20,21,28,29],oldT=[9,10,11,12,13,14,15,16,17,18,19,20,21],lunar=[0,10,12,14,16,19,28,29]),
 'repeat':dict(reverse=[360,276,212,181,143,136,103,98,94,82,29,14,10,0],repeat=[82,14,136,212,0,360,98,143],main=[0,82,94,136,212,360])
}
def spec(group):
    return ';'.join(k+':'+','.join(map(str,v))for k,v in DECK[group].items())
if __name__=='__main__':
    if len(sys.argv)==1:
        for group in DECK:print(group,sum(map(len,DECK[group].values())),spec(group))
    else:
        import subprocess
        target=sys.argv[1]
        for group in sys.argv[2:]:
            subprocess.run([sys.executable,'-B',SRC6/'base06.py','shoot06',target,'native',spec(group)],check=True)
