"""研究用の三者側面図に、実際のカメラから同位相に見える復号画像を並べる。研究用ディレクトリ専用。"""
from replay import *


def panels(take):
    study=STUDY/'comparison'
    records=read(study/'phase.json')
    assert len(records)==21
    meta=[]
    still=take.name.startswith('still')
    pixels=None if still else read(take/'qa/decoded.json')
    cycles=7 if still else 3
    for panel in range(3):
        original=Image.open(study/f'phase_{panel+1}.png').convert('RGB')
        board=Image.new('RGB',(2190,original.height),BG)
        board.paste(original)
        d=ImageDraw.Draw(board)
        d.text((1490,11),f'最寄りの{"原画" if still else "復号画像"}。右列は走行{cycles}周期後の同位相。',font=JP,fill=WHITE)
        d.text((1490,49),'S2   1/8f → 30fps',font=FONT,fill=WHITE)
        d.text((1835,49),f'S2   +{cycles} cycles',font=FONT,fill=WHITE)
        for i,a in enumerate(records[panel*7:panel*7+7]):
            row=[]
            for j,cycle in enumerate((0,cycles)):
                target=a['target_f']+cycle*PERIOD
                f=int(np.floor(target+.5))
                im=image(take/'keys',f) if still else captured(take,f)
                sha=hashlib.sha256(im.tobytes()).hexdigest()
                if still:
                    path=take/'keys'/f'{f:04}.png'
                    assert digest(path)==read(path.with_suffix('.json'))['sha256']
                else:assert sha==pixels[f-1]['rgb_sha256']
                x,y=1488+347*j,81+192*i
                board.paste(im.resize((336,189),Image.Resampling.LANCZOS),(x,y))
                d.text((x+6,y+4),f'F{f}  {f-target:+.3f}f',font=FONT,fill=WHITE,stroke_width=2,stroke_fill=BG)
                row.append(dict(target_f=target,displayed=f,delta_f=f-target,sha=sha))
            meta.append(dict(phase=a['phase'],reference=['M1',a['k']],donor_k=a['donor_k'],views=row))
        board.save(study/f'{take.name}_phase_{panel+1}.png')
    save(study/f'{take.name}_phase.json',meta)
    # 研究素材の画像データや画素は試写・本編・比較MP4へ出力しない。
    index={str(p.relative_to(HOME)):digest(p)for p in sorted(study.glob(f'{take.name}_phase*'))}
    index.update({str(p.relative_to(HOME)):digest(p)for p in [STUDY/'observations.json',study/'phase.json',study/'comparison.json']})
    save(take/'qa/phase_files.json',index)


if __name__=='__main__':panels(OUT/sys.argv[1])
