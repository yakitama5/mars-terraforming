"""静止画、旧版、追走から放出までの無補間の拡大。"""
from lab import *
import sys
OLD=OUT.parents[1]/'v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3'
S1=OUT.parent/'scene01/final01'
KEYS=[1,38,68,99,120,139,175,204,226,246,278,310,341,380,421,458,507,
      537,541,544,549,554,558,565,574,578,584,590,616,642,672,694,702,712,718,720,723,727,732,741,756]


def montage(path,title,items,w,h,cols):
    sheet=Image.new('RGB',(cols*(w+9)+9,54+((len(items)+cols-1)//cols)*(h+36)),BG)
    d=ImageDraw.Draw(sheet)
    d.text((12,11),title,font=JP,fill=WHITE)
    for i,(label,im) in enumerate(items):
        x,y=i%cols*(w+9)+9,i//cols*(h+36)+48
        sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y+24))
        d.text((x+2,y+2),label,font=FONT,fill=WHITE)
    sheet.save(path)


def cut(im,xy,w,h):
    x,y=np.rint(xy[:2]).astype(int)
    x=np.clip(x-w//2,0,im.width-w)
    y=np.clip(y-h//2,0,im.height-h)
    return im.crop((x,y,x+w,y+h))


def image(root,f):
    return Image.open(root/f'{f:04}.png').convert('RGB')


def main(take):
    path=OUT/take
    seq=path/'keys'
    decoded=path/'decoded'
    prev=S1/'frames'
    qa=path/'qa'
    qa.mkdir(exist_ok=True)
    if not seq.exists():seq=path/'frames'
    rows={a['frame']:a for a in read(path/'camera.json')['rows']}
    for i in range(0,len(KEYS),8):
        group=KEYS[i:i+8]
        montage(qa/f'cut_{1+i//8}.png','Scene 2 ／ 画角と原画番号',
           [(f"F{f:03}   {(f+359)/30:.3f}s     {rows[f]['lens_mm']:.1f}mm",image(seq,f))for f in group],704,396,2)
    for i,pairs in enumerate([[(1,1),(120,120),(246,246),(341,341)],[(421,421),(564,541),(590,554),(676,672)],[(694,694),(718,720),(718,727),(718,756)]]):
        group=[]
        for a,b in pairs:group.extend([(f'v3   F{a}',image(OLD,a)),(f'v4   F{b}',image(seq,b))])
        montage(qa/f'previous_{i+1}.png','v3 対照 ／ 同じ時刻または演出上の対応点。旧終端の先はF718を表示。',group,704,396,2)
    montage(qa/'impact.png','固定、等速の着地、腹の通過と後脚',[(f'F{f}',image(seq,f))for f in (537,541,544,549,554,558,565,574)],768,432,2)
    if take=='still06':
        for start in (549,558,567):
            ids=range(start,start+9)
            montage(qa/f'belly_{start}.png','前脚を追う視線、腹毛の反射、後脚の間に開く空と追走への向き直り。',[
                (f"F{f}   {rows[f]['lens_mm']:.1f}mm",image(seq,f))for f in ids],665,374,3)
        ids=[f for center in (490,620,660,665)for f in (center-1,center,center+1)]
        montage(qa/'visibility.png','毛束と草株の表示範囲の切り替え。中央が切替時刻または最終表示。',[
            (f"F{f}    cell {read(seq/f'{f:04}.json')['field_block']}",image(seq,f))for f in ids],600,338,3)
        ids=(732,734,735,737,741,744,745,753,755,756)
        panels=[]
        for f in ids:
            peg=rows[f]['B']['px']['tip']
            head=rows[f]['animal']['tripo::Head_1']['px']
            center=(np.asarray(peg[:2])+head[:2])*.5
            panels.append((f"F{f}   tip - head    {peg[0]-head[0]:+.1f}px",cut(image(seq,f),center,714,335)))
        montage(qa/'overtake.png','横俯瞰の先行 ／ 頭の基準点から穂先まで、投影の横距離。',panels,823,386,2)
        panels=[]
        for f in range(719,725):
            a,b=rows[f]['A'],rows[f]['B']
            center=(np.asarray(a['px']['R_Upperarm'][:2])+b['px']['R_Hand'][:2])*.5
            gap=np.linalg.norm(np.subtract(a['points']['R_Upperarm'],b['points']['R_Hand']))
            panels.append((f"F{f}  depth {b['px']['R_Hand'][2]:.2f} / {a['px']['R_Upperarm'][2]:.2f} m   gap {gap:.2f} m",cut(image(seq,f),center,328,216)))
        montage(qa/'hand_overlap.png','Bの右手とAの右上腕 ／ カメラ奥行、世界座標での基準点間隔。原画の2倍。',panels,656,432,2)
    for group,root in [('source',seq),('decoded',decoded)]:
        if not root.exists():continue
        offset=int(group=='decoded')
        before=S1/'decoded'if offset else prev
        frames=[(f'S1 F{f}',image(before,f-offset))for f in range(346,361)]
        frames.extend((f'S2 F{f}',image(root,f-offset))for f in range(1,16))
        montage(qa/f'seam_{group}.png','引き渡し前後15コマ ／ '+group,frames,384,216,5)
        for start in range(705,736,8):
            detail=[]
            full=[]
            for f in range(start,min(start+8,736)):
                im=image(root,f-offset)
                pose=rows[f]['B']['px']
                hand=pose['R_Hand']
                grip=pose['grip']
                w,h=im.size
                center=np.array(hand[:2])*[w/1280,h/720]
                detail.append((f'F{f}   wrist {hand[0]:.0f}, {hand[1]:.0f}',cut(im,center,234,156)))
                full.append((f'F{f}    shaft {grip[0]:.0f}, {grip[1]:.0f}',im))
            montage(qa/f'hand_{group}_{start}.png','手首・袖・柄 ／ 撮影カメラの原画を3倍に拡大。露光時間1/60秒。',detail,702,468,2)
            montage(qa/f'flight_{group}_{start}.png','振り上げ、放出、飛翔と引き ／ '+group,full,832,468,2)
        for start,end in [(720,725),(726,731),(732,735)]:
            shots=list(range(start,end+1))
            if end==735:shots.extend([741,756])
            focus=[]
            for f in shots:
                im=image(root,f-offset)
                pose=rows[f]['B']['px']
                center=(np.array(pose['tip'][:2])+pose['butt'][:2])*.5
                center*=np.array(im.size)/[1280,720]
                focus.append((f'F{f:03}',cut(im,center,580,200)))
            montage(qa/f'shaft_{group}_{start}.png','柄の中央を追った切り出し ／ 1.5倍。飛翔中の穂先と石突、マンモスへの投影の重なり。',focus,870,300,2)
    print('SHEETS',len(list(qa.glob('*.png'))))


if __name__=='__main__':main(sys.argv[1])
