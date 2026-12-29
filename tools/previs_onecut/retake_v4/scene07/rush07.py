"""体積・反射・指先・題字までを全枚復号から抜く。比較窓は撮像面の比で統一。"""
from screen07 import *
import gallery07
def distance(folder,label,title,indices,groups=('decoded',),w=608,h=342,cols=2,rows=4,crop=None):
    entries=[];number=1
    for f in indices:
        for g in groups:
            if g=='native':
                if not(STILL/f'main/{f:04}.png').exists():continue
                src=get(STILL,f)
            elif g=='proxy':
                src=get(CACHE/'preview01',f,'decoded')
            elif g=='balance':src=get(BALANCE,f,'pick')
            else:src=get(folder,f,g)
            original=src.size
            if crop:src=src.crop(scaled(crop(f)if callable(crop)else crop,original))
            index=f+40 if g=='v3'else f
            entries.append((f'{g}   {index:04}     {original[1]}p',src))
        if len(entries)>=cols*rows or f==indices[-1]:
            sheet(folder/f'qa/{label}_{number:02}.png',title,entries,cols,(w,h))
            number+=1;entries=[]
def plates(folder):
    qa=folder/'qa'
    gallery07.album=distance
    gallery07.pages(folder,'decoded')
    previous=('native','frames','decoded')if dims(folder)[1]==480 else('proxy','frames','decoded')
    ids=[*range(1,3),*range(15,19),35,45,58,59,60,61,69,70,83,93,97,108,114,115,116,121,135,136,139,140,144,148,152,153,154,158,159,160,161,165,168,183,188,190,194,
        198,203,206,208,210,212,225,233,249,250,260,270,277,286,295,301,308,314,321,329,340,351,362,371,380,389,408,420,431,432,433,450,458,459,460,480,494,503,520,533,534,535,545,555,558,559,560]
    assert all((STILL/f'main/{f:04}.png').exists()for f in ids)
    distance(folder,'xcheck','同じ時刻｜前段階・原画・実際の復号の順',ids,previous,538,303,3,4)
    for label,title,start,end,rect in [
        ('glint','金の傷と暖点、青い表示面',88,126,(405,176,979,594)),
        ('ring','着席の固定環と左窓、手袋',135,166,(259,60,1013,615)),
        ('pilot','両手の支持と表示面の見切れ',146,174,(461,310,1177,712)),
        ('hull','銘板と乗員の縮小',182,198,(0,119,825,616)),
        ('lamp','航法灯の発光入力を変えず機体が通過',201,214,(209,10,733,300)),
        ('cross','強い反射の通過と翼',244,258,(0,82,970,628)),
        ('drive','噴流の入りとノズル内側',286,309,(0,305,485,707)),
        ('jets','後部からの噴流と3軸の分離',310,329,(0,270,487,673)),
        ('bell','開口縁の明度差',376,392,(14,441,350,696)),
        ('planet','火星の地平と星',427,437,(586,0,1187,191)),
        ('drift','星を横切る火星の縁と題字の立上がり',456,464,(119,64,517,422)),
        ('black_type','減光末尾、黒レベル無補正',550,560,(327,223,953,497))]:
        x0,y0,x1,y1=rect
        size=540
        distance(folder,label,title+'｜原画と復号',list(range(start,end+1)),('frames','decoded'),size,round(size*(y1-y0)/(x1-x0)),4,4,rect)
    for j,k in enumerate(read(qa/'keys.json')['key']):
        distance(folder,f'idr{j+1}','キーフレーム付近の符号化前後',list(range(max(1,k-3),min(560,k+3)+1)),('frames','decoded'),548,308,4,4)
    for label,rect in [('cold',(0,285,505,720)),('blank',(332,238,944,455))]:
        keys=sorted(int(p.stem)for p in (folder/label).glob('*.png'))
        distance(folder,'remove_'+label,'原画・復号・効果を除く対照',keys,('frames','decoded',label),517,round(517*(rect[3]-rect[1])/(rect[2]-rect[0])),3,4,rect)
    distance(folder,'ordinary','試写の粒子対照｜粒子なし、通常、本線、復号',[16,35,54,59,60,61,65,97,140],('grainfree','ordinary','frames','decoded'),468,312,4,4,(375,157,965,550))
    print('SHEETS',len(list(qa.glob('*.png'))))
if __name__=='__main__':plates(CACHE/sys.argv[1])
