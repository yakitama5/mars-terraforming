"""対照のテイク別機器記録、同時刻表示、線形パスの寄与、静止原画と飛翔の色見本。"""
from illumination import *
from contribution import integrate
from repeat import sample


def archive():
    shots={}
    for name in sorted(BASE.glob('*/cycles.log')):
        folder=name.parent
        if folder.name.startswith('chosen_'):continue
        logs=capture(folder)
        for r in logs['frames']:
            path=folder/r['group']/f"{r['frame']:04}.png"
            for ext in ('.exr','.before.json','.after.json','.json'):
                src=path.with_suffix(ext)
                if src.exists():r[ext]=digest(src)
        logs['config']=digest(folder/'settings.json')
        shots[folder.name]=logs
    save(BASE/'audit.json',shots)
    print('CONTROLS',sum(len(v['frames']) for v in shots.values()))
    for name in ('base','stbase','all','old','flat','stable'):
        if (BASE/f'{name}_a').exists():table(name)


def visuals(take):
    qa=take/'qa'
    palette=[]
    for f in (341,694):
        pts=[]
        def img(p):return Image.open(p).convert('RGB')
        def screen(src):
            return img(sorted((BASE/src).glob(f'take*/{f:04}.png'))[0])
        for label,src in [('base','base_a'),('all','all_a'),('linked','old_a'),('reverse','old_c'),
                          ('tree off','flat_a'),('tree off / cache off','stable_a')]:
            if (BASE/src).exists():pts.append((label,screen(src)))
        pts.extend([('v3'if f==341 else '04',image(OLD if f==341 else OUT/'still04/keys',f)),
           ('05',image(OUT/'still05/keys',f)),('06',image(take/'keys',f))])
        montage(qa/f'lights_{f}.png',f'F{f} ／ 共通光と全灯、受光指定の順序差、設定対照、元原画と06',pts,622,350,3)
        base=image(take/'keys',f)
        masks0=masks(f)
        panels=[]
        for k,m in masks0.items():
            adjusted=np.array(base,dtype=np.float32)*.27
            adjusted[m]=np.array(base)[m]
            panels.append((k+f'    {int(m.sum())} px',Image.fromarray(adjusted.astype('uint8'))))
        montage(qa/f'regions_{f}.png',f'F{f} ／ 矩形と物体マスク。物体IDは同時刻の共通光、毛と柄は侵食なし。',panels,445,250,3)
    for f in (1,120,175,214,246,249,278,341,421,541,554,590,648,694,720,722,732,741,756):
        target=OLD if f<=341 else OUT/'still04/keys'
        if f==648:target=OLD
        if not (target/f'{f:04}.png').exists():continue
        baseline=sample(target,f)
        new=sample(take/'keys',f)
        a=load(baseline)
        b=load(new)
        d=luma(b)-luma(a)
        palette.append(dict(f=f,reference=str(baseline.relative_to(HOME)),reference_sha=digest(baseline),selected_sha=digest(new),
             display=stats(d),whole_a=float(luma(a).mean()),whole_b=float(luma(b).mean()),
             subjects={k:[float(luma(a)[m].mean()),float(luma(b)[m].mean())]for k,m in masks(f).items()}))
    save(qa/'colors.json',palette)
    for i in range(0,len(palette),5):
        panels=[]
        for row in palette[i:i+5]:
            f=row['f']
            label='v3' if 'pipeline_runs' in row['reference'] else '04'
            panels.extend([(f"{label}    F{f}",img(HOME/row['reference'])),(f"06    F{f}",image(take/'keys',f))])
        montage(qa/f'colors_{i//5+1}.png','背景と演者の色見本。F648は旧版との画角差あり。',panels,728,410,2)
    group=BASE/'proof_a'
    values=read(group/'contributions.json')
    for row in values:
        assert digest(OUT/row['path'])==row['sha256']
        assert row['residual_mean']<.000001
        assert row['residual_max']<.00001
        f=row['frame']
        if f not in (341,694,541):continue
        groups=row['groups']
        names=list(groups.keys())
        regions=list(groups[names[0]])
        w,h=190+len(names)*119,137+len(regions)*70
        pic=Image.new('RGB',(w,h),BG)
        draw=ImageDraw.Draw(pic)
        draw.text((20,11),f'F{f} ／ 各灯群からの平均線形輝度。下段は各群の95百分位。',font=JP,fill=WHITE)
        draw.text((20,48),f"sum vs noisy RGB   MAE {row['residual_mean']:.3g}     MAX {row['residual_max']:.3g}",font=FONT,fill=WHITE)
        for x,k in enumerate(names):
            horizontal=173+x*119
            draw.text((horizontal,85),k.replace('Combined_',''),font=FONT,fill=WHITE)
            for y,n in enumerate(regions):
                v=groups[k][n]
                value=v['delta_linear_y']
                u=117+70*y
                if x==0:draw.text((16,u+18),n,font=FONT,fill=WHITE)
                strength=np.clip(value/max(groups['Noisy Image'][n]['delta_linear_y'],1e-7),0,1)
                shade=tuple(int(v)for v in (22+strength*99,43+strength*62,60+strength*8))
                draw.rectangle((horizontal,u,horizontal+112,u+62),fill=shade)
                draw.text((horizontal+6,u+9),f'{value:.5f}',fill=WHITE,font=FONT)
                draw.text((horizontal+6,u+35),f'{v["p95"]:.5f}',fill='#b7d0ec',font=FONT)
        pic.save(qa/f'groups_{f}.png')
    save(qa/'lighting.json',dict(method='Noisy linear RGB minus ten Light Groups. No pixel grading.',
        source=str(group.relative_to(HOME)),contribution_sha256=digest(group/'contributions.json'),linear=values))


if __name__=='__main__':
    if sys.argv[1]=='archive':archive()
    else:visuals(OUT/sys.argv[1])
