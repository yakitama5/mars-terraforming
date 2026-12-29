"""v5の原板、露光、踏圧、横風を共用し、I1〜4を個別に適用する。"""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
V5=HERE.parents[1]/'retake_v5/scene02'
REF=HERE.parents[1]/'assets/v5_retake_assets/scene02'
sys.path[:0]=[str(HERE),str(V5)]
import capture as c
import trajectory, crosswind
sys.path.insert(0,str(HERE))


def main(folder,selection,mode,stages):
    assert set(stages)<=set('01234') and stages
    assert c.digest(Path(c.bpy.data.filepath))==c.read(REF/'gate04/settings.json')['source']
    sc=c.bpy.context.scene
    seed=c.lens.seed
    info=dict(stages=stages,mode=mode)
    # I03/I04 の初稿は I02b の条件のまま対照を残す。
    settled='1' in stages and folder.name not in ('oat05','oat06','oat07','grip01','cast01','sun02','sun04','grip02','cast02','sun06','sun06cast','grip03','cast03','grip04','cast04')
    supported=settled and folder.name not in ("oat08","sun03")
    aligned=bool(set(stages)&{'3','4'}) and folder.name not in ('grip01','cast01')
    revised_coat='2' in stages and folder.name not in ('sun01','sun02','sun03','grip01','cast01')
    new_coat=revised_coat and folder.name not in ('sun04','sun05','grip02','cast02','grip03','cast03','grip04','cast04')
    panicle=supported and folder.name not in ('oat09','sun05')
    grains=panicle and folder.name not in ('oat10','lens01')
    jointed=grains and folder.name not in ('oat11','sun07','sun08','sun09','lens02','cast04')
    flexing=jointed and folder.name not in ('oat12','grip05','cast05')
    unbent=flexing and folder.name not in ('oat13','grip06')
    leaves=unbent and folder.name not in ('oat14','grip07','cast06')
    field=leaves and folder.name!='oat15'
    smoother=new_coat and folder.name not in ('sun08','grip05','cast05')
    revised_throw=aligned and '4' in stages and folder.name not in ('cast02','sun06cast','grip03','grip04')
    apply_arc=revised_throw and folder.name not in ('cast03','lens01')
    coiled=apply_arc and folder.name not in ('cast04','cast05','grip05','grip06','lens02')
    extended=coiled and folder.name not in ('grip07','cast06')
    detailed=extended and folder.name!='oat15'
    reach=detailed and folder.name not in ('cast07','oat16')
    new_hand=aligned and '3' in stages and folder.name not in ('grip02','cast02','sun06cast')
    pressed=new_hand and folder.name not in ('grip03','cast03','lens01')
    if '1' in stages:
        import tremor
        c.lens.Lens=tremor.Tripod

    if '1' in stages:
        fitted=folder.parent/'oat05/rail.json'
        if folder.name=='oat05' and not fitted.exists():
            import lens_clearance
            print('READY geometry',flush=True)
            fit=lens_clearance.compare(sc)
            c.write(fitted,fit)
            print('READY optics',fit['chosen'],flush=True)
        if fitted.exists():
            tremor.calibrate(c.read(fitted)['chosen'])
            info['pose']=tremor.OPTICS
            info['rail_sha']=c.digest(fitted)
            if folder.name.startswith('oat') and folder!=fitted.parent:c.shutil.copyfile(fitted,folder/'rail.json')

    if settled:
        import afterstep
        afterstep.prepare(c)

    if '4' in stages:
        import casting
        casting.camera(c.lens,c.shot_path,aligned)

    def dress(sc):
        hero=seed(sc)
        if '1' in stages:
            tremor.bake(sc.camera)
            info['oats']=tremor.oats(sc,hero)
            import reed
            info['contact']=afterstep.install(sc,hero,c,folder,"panicle" if panicle else supported) if settled else reed.install(sc,hero,c,folder)
            if grains:
                if unbent:
                    import bow_rig as grain_rig
                elif flexing:
                    import gust_rig as grain_rig
                elif jointed:
                    import stem_rig as grain_rig
                else:
                    import grain_rig
                info['grains']=grain_rig.apply(sc,hero,c,folder)
        if '2' in stages:
            import daylight
            if new_coat:
                import underfur
                original=underfur.prepare(sc)
            info['surface']=daylight.install(sc)
            if revised_coat:
                import pelage
                info['surface']['locks']=pelage.install(sc)
            if new_coat:
                info['surface']['winter']=underfur.install(sc,original)
                if detailed:
                    import mane
                    info['surface']['mane']=mane.install(sc)
        if '3' in stages or '4' in stages:
            import casting
            if aligned and '3' in stages:
                if pressed:
                    import press as manus
                elif new_hand:
                    import carpus as manus
                else:
                    import manus
                info['digits']=manus.polish(sc)
                if detailed and pressed:
                    import pinch
                    info['pinch']=pinch.install(sc)
            c.write(folder/'ik.json',casting.solve(sc,'3' in stages,'4' in stages,aligned))
            if revised_throw:
                import follow
                c.write(folder/'follow.json',follow.install(sc))
                if apply_arc:
                    import transfer
                    c.write(folder/'transfer.json',transfer.install(sc))
                    if coiled:
                        import coil
                        c.write(folder/'coil.json',coil.install(sc))
                        import whip
                        c.write(folder/'whip.json',whip.install(sc))
                        if extended:
                            if reach:
                                import extension_push as extension
                            else:
                                import extension
                            c.write(folder/'extension.json',extension.install(sc))
                            if detailed:
                                import brace
                                c.write(folder/'brace.json',brace.install(sc))
        if smoother:
            import biceps,grip
            arm,_,body,_=list(grip.actors(sc))[1]
            if pressed:
                import crease
                info['surface']['seam']=crease.settle(body)
            info['surface']['joint']=biceps.attach(body,arm,sc)
            if extended:
                import crook_sleeve,crook
                info['surface']['lining']=crook_sleeve.settle(body)
                info['surface']['elbow']=crook.attach(body,sc)
                if reach:
                    import extension_cuff_fix
                    info['surface']['cuff']=extension_cuff_fix.settle(body)
        if field:
            import meadow
            info['blade']=meadow.apply(sc)
        elif leaves:
            import blade
            info['blade']=blade.apply(sc)
        crosswind.plant(sc,folder,c)
        if folder.name.startswith('oat'):
            import prairie_survey
            import traceback
            mute=[(o,o.hide_viewport) for o in sc.objects]
            try:
                import lens_clearance
                c.write(folder/'nearplane.json',lens_clearance.inspect(sc))
                prairie_survey.audit(sc,c,folder)
            except Exception:
                (folder/'survey-error.txt').write_text(traceback.format_exc())
            finally:
                for o,v in mute:
                    if o.hide_viewport!=v:o.hide_viewport=v
        c.write(folder/'changes.json',info)
    c.lens.seed=dress

    def inspect(sc,handoff,terminal):
        if '1' in stages:c.write(folder/'stalk.json',tremor.verify(sc,c.read(folder/'foot.json')))
        ref=c.read(REF/('preview01' if mode=='preview' else 'final01')/'terminal.json')
        assert terminal==ref['camera']
        controls=c.camera_c1.controls(sc.camera)
        expected=handoff['handles']['post']
        measured=c.camera_c1.measured({k:controls[k] for k in expected['channels']},756,.125,30,terminal)
        assert not any(measured['delta'].values())
        assert measured['rates']==c.read(REF/'preview01/preview_fix.json')['raw']['rates'] if mode=='preview' else measured['rates']==expected['rates']
        prior=c.read(c.V4/'qa/handles.json')
        for key,values in prior['output'].items():
            assert [float(controls[key].evaluate(t)) for t in prior['frames']]==values
        rows=[]
        for i in range(370*8,725*8+1):
            n=i/8
            f=c.source(n)
            def get(k,m):
                return [controls[f'{k}[{j}]'].evaluate(f) for j in range(m)]
            rows.append(dict(frame=n,source=f,position=get('location',3),quaternion=get('rotation_quaternion',4),
                             lens=get('lens',1)[0],focus=get('dof.focus_distance',1)[0]))
        if '1' in stages:
            fixed=[r for r in rows if 390.75<=r['frame']<=545.25]
            assert len({(*r['position'][:2],*r['quaternion'],r['lens']) for r in fixed})==1
            errors=[r['position'][2]-fixed[0]['position'][2]-tremor.shock(r['frame']) for r in fixed]
            assert max(map(abs,errors))<2e-6
            c.write(folder/'steps.json',dict(frames=tremor.STEPS,amplitude_mm=tremor.AMPLITUDE_MM,
                    fixed_range=[390.75,545.25],samples=len(fixed),vertical_error_mm=max(map(abs,errors))*1000))
        return dict(terminal=measured,rows=rows)
    trajectory.inspect=inspect
    cfg=folder/'take.json'
    scripts=[Path(__file__),V5/'crosswind.py']
    if '1' in stages:scripts.extend([HERE/'tremor.py',HERE/'lens_clearance.py',HERE/'reed.py',HERE/'head.py',HERE/'flex.py',HERE/'branch_lab.py',HERE/'branch_fit.py'])
    if aligned:scripts.extend([HERE/'alignment.py',HERE/'manus.py',HERE/'opposition.py'])
    if '4' in stages:scripts.extend([HERE/'block.py',HERE/'lash.py'])
    if revised_coat:scripts.append(HERE/'pelage.py')
    if new_coat or new_hand:scripts.append(HERE/'underfur.py')
    if new_coat:scripts.extend([HERE/'sew.py',HERE/'olecranon.py',HERE/'blend_pair.py'])
    if pressed:scripts.extend([HERE/'press.py',HERE/'nip.py'])
    if pressed and smoother:scripts.extend([HERE/'wrist_line.py',HERE/'crease.py'])
    if smoother:scripts.append(HERE/'biceps.py')
    if flexing:scripts.extend([HERE/'gust_rig.py',HERE/'gust_model.py'])
    if unbent:scripts.extend([HERE/'bow_rig.py',HERE/'bow_model.py'])
    if leaves:scripts.extend([HERE/'blade.py',HERE/'meadow.py'if field else HERE.parents[1]/'assets/v6_retake_assets/scene02/blade01/clumps.json'])
    if new_hand:scripts.extend([HERE/'carpus.py',HERE/'lateral.py'])
    if supported:scripts.extend([HERE/'bedding.py',HERE/'rest_lab.py'])
    if settled:scripts.extend([HERE/'afterstep.py',HERE/'settle.py'])
    if '2' in stages:scripts.extend([HERE/'daylight.py',HERE/'coat.py'])
    if '3' in stages or '4' in stages:scripts.append(HERE/'casting.py')
    if folder.name.startswith('oat'):scripts.append(HERE/'prairie_survey.py')
    if panicle:scripts.extend([HERE/'lodgings.py',HERE.parent/'design/support_plane.py'])
    if grains:scripts.extend([HERE/'grain_rig.py',HERE/'grains.py',HERE/'grain_clear.py'])
    if apply_arc:scripts.append(HERE/'transfer.py')
    if coiled:scripts.extend([HERE/'coil.py',HERE/'whip.py'])
    if extended:scripts.extend([HERE/'extension.py',HERE/'crook_sleeve.py',HERE/'crook.py',HERE/'crook_form.py'])
    if detailed and new_coat:scripts.extend([HERE/'mane.py',HERE/'mane_patch.py',HERE.parents[1]/'assets/v6_retake_assets/scene02/mane01/roots.json'])
    if detailed and pressed:scripts.extend([HERE/'pinch.py',HERE/'pinch_shape.py'])
    if detailed:scripts.append(HERE/'brace.py')
    if reach:scripts.extend([HERE/'extension_push.py',HERE/'extension_cuff_fix.py'])
    if jointed:scripts.extend([HERE/'stem_rig.py',HERE/'stem_model.py'])
    if revised_throw:scripts.extend([HERE/'follow.py',HERE/'transition.py'])
    if folder.name in ('grip03','grip04') or '@' in selection.partition('+')[0]:scripts.extend([HERE/'contact_check.py',HERE/'pad_check.py'])
    take=dict(stages=stages,mode=mode,scripts={p.name:c.digest(p) for p in scripts})
    if cfg.exists():assert take==c.read(cfg),'撮影条件変更。テイク名を変更'
    c.write(cfg,take)
    for p in scripts:c.shutil.copyfile(p,folder/p.name)
    selection,_,paired=selection.partition('+')
    frames,sep,angles=selection.partition('@')
    # I01 不合格を受けた再検査では足の進入から見上げまで一枚も間引かない。
    if folder.name=='oat05' and ',' in frames:
        frames=','.join(dict.fromkeys([*frames.split(','),*map(str,range(521,557))]))
    if paired:
        assert stages=='1' and not sep
        import second_unit
        hold=second_unit.store(c)
    # 原板のF738（出力F706）で毛皮と革を直ちに入れ替えない。
    # F721まで同じ3Dシーンを連続評価し、F722以後で完全に旧原画へ渡す。
    c.reuse=lambda f: f<=370 or f>=722
    c.capture(sc,folder,frames,mode)
    if folder.name in ('oat09','oat10','oat11','oat12','oat13','oat14','oat15','oat16') or folder.name.startswith('oat') and all((folder/f'frames/{n:04}.json').exists() for n in range(521,557)):
        import lens_clearance
        lens_clearance.side(sc,folder,c)
    if paired:
        second_unit.daylight_set(sc,folder,c,paired,hold)
    if sep:
        import contact_check
        marks=contact_check.times()
        c.write(folder/'grip.json',contact_check.measure(sc,marks))
        if pressed:
            import nip
            c.write(folder/'pads.json',nip.inspect(sc))
            if angles:nip.views(sc,c,folder)
        if apply_arc and folder.name.startswith('cast'):
            import transfer
            transfer.profile(sc,c,folder)
        if folder.name=='cast03':
            import lateral
            lateral.stride(sc,c,folder,[685,687,688,689,690,691])
        if angles:
            contact_check.views(sc,c,folder,list(map(int,angles.split(','))))
            if new_hand and not pressed and 685 in map(int,angles.split(',')):
                import lateral
                lateral.views(sc,c,folder,[685])


if __name__=='__main__':
    path,sel,mode,stages=sys.argv[sys.argv.index('--')+1:][:4]
    main(Path(path),sel,mode,stages)
