"""再試写以後の静止画、カット、音、比較室を各審査時点のハッシュで保管。"""
from show import *
from journal import all_tests
from supplement import rolls

WEB=OUT/'master_tests/webkit'

def folders(root,pat):
    return sorted(p for p in root.glob(pat)if p.is_file())

def amended(items):
    evidence=[COMMIT,HOME/'times.json',FIRST/'order.json',FIRST/'print.json',FIRST/'devices.json',
              SRC/'master/supplement.json',SRC/'master/supplement.py',SRC/'master/journal.py',
              SRC/'reviews/README.md',SRC/'director/print_sheet.py']
    for k in ('A','B'):
        evidence.extend([book(k,1)/'screening.json',SRC/'reviews'/f'{k}01.md'])
    for k in ('sward37','heritage38','bench29','arrow34','forearm35','elbow33',
              'inside23','ignition26','depth26','contact26','opacity36','plume27','drawing25','aurora30',
              'breeze22','life31','cladding32','moon24d','spray28','torrent39','knuckle40','portrait41','opal43',
              'gasket45','settle46','mist47','veiled47','hummocks48','waterline49','steam50',
              'refinery51','spindrift52','folds53','union54','grass55','palm56','cornea57','glass58','surf59','glare59','bolts62','blanket60','depth63',
              'thought64','pressure65','portrait66','still67','tucks69','aerosol68','flight68',
              'radiometry70','streak71','foil72','aperture73','fog74','thenar75','fingers76',
              'opposition77','eyebrow78','still79','rest81','relief80','brow82','still83','still86'):
        for glob in ('**/*.py','**/*.cpp','**/*.hpp'):
            evidence.extend(folders(SRC/k,glob))
    for asset in ('settle46/scree_check','spindrift52/result','spindrift52/projection','opal43/verified',
                  'aerosol68/result','aerosol68/audit','glass58/projected','still67/focus','surf59/audit','surf59/projection','surf59/result','waterline49/check','grass55/check','refinery51/verified','tripo26/import','tripo26/mounted'):
        evidence.append(OUT/(asset+'.json'))
    evidence.extend(folders(OUT/'scene04','*/touch.json'))
    evidence.extend(folders(OUT/'scene04','*/anatomy.json'))
    evidence.append(OUT/'still67/probes.json')
    evidence.append(OUT/'opposition77/probes.json')
    evidence.extend([OUT/'rest81/contact84.json',OUT/'rest81/bone84map-report.json'])
    evidence.extend([OUT/'rest81/coverage.png',OUT/'rest81/extent.json',OUT/'brow82/verified.json'])
    if not items:raise ValueError('改修記録がない')
    for r in items:
        if 'version'not in r:continue
        for run,caption in rolls(r):
            root=OUT/run['directory']/run['version']
            vote=SRC/'reviews'/(run.get('vote',run['version'])+'.md')
            evidence.extend([root/'light.json',root/'compare.json',vote])
            evidence.extend(folders(root,'*.mp4'))
            for f in ('joins.json','anchors.json','recipe.json','flight.json','flight.csv','sound.json','twilight.json','heat.json'):
                if (root/f).is_file():evidence.append(root/f)
    return evidence

def edition(root,letter,index):
    stage=root/'show'
    paths=[root/'encoded.json',BASE/read(root/'encoded.json')['file']]
    for name in ('frames.json','order.json','print.json','boundary_test.json','continuity.json','serial.json',
                 'realtime.json','readout.json','observed/engines.png','observed/measures.json','observed/queries.json'):
        paths.append(stage/name)
    paths.extend(folders(stage/'splices','**/*'))
    paths.extend(folders(stage/'alerts','*.png'))
    paths+=[stage/'photometry/result.json',SRC/'director/afterglow.py',SRC/'director/hot_patch.py',HERE/'pulse_stats.py']
    paths.extend(folders(stage/'photometry','*.png'))
    paths.extend([stage/'materials/result.json',SRC/'director/texture_watch.py',SRC/'director/edge_fidelity.py'])
    paths.extend(folders(stage/'materials','*.png'))
    if letter=='B':
        paths.extend([BASE/read(stage/'dub/av.json')['file'],*folders(stage/'dub','*.json')])
    else:paths.extend(folders(root/'camera','*.json'))
    return paths

def check(stage,idx,mode='list'):
    root=book(stage,idx)
    n=root.name
    pieces=[Path(__file__),HOME/'times.json',COMMIT,HERE/'gates.py',SRC/'director/cut.py',SRC/'director/show.py',
            SRC/'director/burn_readout.py',SRC/'director/row_structure.py',SRC/'director/spot_contrast.py']
    if stage=='A':
        records=list(all_tests())
        groups={r['id'][:3] for r in records}
        chosen={r['id'][:3] for r in records if r['latest']and r['status']=='PASS'}
        if mode=='submit':assert chosen==groups,groups-chosen
        pieces+=amended(records)+folders(root/'comparison','*.png')+[root/'comparison/index.json']
        for p in ('prepare','capture','capture_order','launch','valley','window','launch_window','flight','curtain','twilight',
                  'rebounds','preview'):
            pieces.append(SRC/'director'/(p+'.py'))
        pieces.extend([SRC/'director/continue_flight.py',HOME/'launch26WYZB.json'])
    elif stage in 'BC':
        pieces+=edition(root,stage,n)+[SRC/'director'/(k+'.py')for k in ('boundaries','observed','edit_check','row_shift','flicker','common_motion')]
    elif stage=='D':
        pieces+=[SILENT,SOUND,SRC/'director/dub.py',SRC/'rescore/mix.py',SRC/'rescore/audio_cues_v6.json',
                HERE/'verify_mux.py',OUT/'rescore/master.wav',OUT/'rescore/preview.m4a']
        pieces+=folders(OUT/'rescore','*.json')+folders(OUT/'rescore','*.wav')+folders(root/'qc','**/*')
        pieces+=[root/f for f in ('packet_check.json','mux.json','av.json','audit.json')]
    elif stage=='E':
        tag='screen'+n
        ui=root/'ui'/tag
        pieces+=[SILENT,SOUND,OLD_SFX,root/'candidate.html',root/'films.json',WEB/(tag+'.json'),ui/'checks.json']
        pieces+=folders(ui,'*.png')
        for name in ('room.py','room.html','room.js','room.css','room_test.cjs','room_web.js','frame_nav.js',
                     'twin_crop.js','signal.js','room_native.swift','instruments.py','delivery.py','decoded_match.py'):
            pieces.append(HERE/name)
    else:raise ValueError(stage)
    if stage in 'BCD':
        web=WEB/(stage+n)
        pieces.extend([web/'tested.json',web/'input.json',web/'index.html',HERE/'fullview.js',HERE/'fullview.py'])
    pieces=sorted(set(pieces))
    missing=[p.relative_to(BASE).as_posix()for p in pieces if not p.is_file()]
    print(stage,n,'照合',len(pieces),'未生成',missing,flush=True)
    if mode=='submit':print(gates.present(stage,idx,pieces))
    else:assert mode=='list'
if __name__=='__main__':check(*sys.argv[1:])
