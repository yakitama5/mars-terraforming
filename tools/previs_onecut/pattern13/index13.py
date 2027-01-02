"""改訂2の上映位置から、映像、再撮影用ファイル、音の位置をたどる。"""
import argparse
import json
from pathlib import Path
import sys

from schedule import (name, folder, inside, ROOT, OUT, FIRST, NEXT, START, TABLE, BASELINE,
                      scope, baseline, scene_number)
from clock9 import check, sha, load, sample, N, SPF, SFX, CHAPTERS, timecode
from concert import MASTER, MUTE, LIGHT
from produce import record
sys.path.insert(0,str(ROOT/'current'))
import timeline as original
from current_link import html, short
import proposal
import sky_sources
from people.origin import STEPS
import sound_map


def rel(path):
    return path.relative_to(ROOT).as_posix()


def positions(sound,verify=False):
    """同じ計算を引き継ぐ既存199音＋管制6語、今回の配置と重ね、個別ゲイン。"""
    old=sound_map.current(load(TABLE))
    new=folder('Sound',sound)
    source=load(new/'cues.json')
    before=load(old/'cues.json')
    check(source['revision']==2 and source['base_revision']==before['pcm'] and
          all(source[key]==before[key] for key in ('prior','splice')),'既存の配置')
    if verify:
        check(sha(new/'master.wav')==source['pcm'],'差し替えた音声')
    preserve=sound_map.locate(old,verify)
    result=[]
    for row in preserve:
        if ' → insert[' in row['entry']:
            continue
        row['entry']=row['entry'].replace(rel(old/'cues.json'),rel(new/'cues.json'))
        result.append(row)
    cache=SFX/'sfx_cache'
    table=load(cache/'sfx_manifest.json')
    def files(key):
        if key not in table:
            return []
        paths=[]
        for k in (key,*table[key].get('source_cues',[])):
            file=inside(cache,table[k]['cache_key']+'.wav')
            if verify:
                check(sha(file)==table[k]['sha256'],k)
            paths.append(rel(file))
        return paths
    for n,track in enumerate(source['insert']):
        key=track['source']
        pos=track['start']
        last=pos+SPF*track['frames']
        check(pos==sample(track['G']) and 0<=pos<last<=N*SPF,key)
        audio=files(key)
        item='pattern13/sound13.py'
        if not audio:
            item='retake_v9/foley.py' if key in ('wood','cord','stand') else 'pattern13/acoustics.py'
        extra=[dict(index=i,**{key:level[key] for key in ('label','start','full','until','stop','db')})
               for i,level in enumerate(source['duck']) if track['label'] in level['prior']]
        result.append(dict(id=key,label=track['label'],first=track['G'],last=(last-1)//SPF+1,
            start=pos,stop=last,part='挿入・録音' if audio else '挿入・接触と摩擦',
            code=item,entry=f"{rel(new)}/cues.json → insert[{n}]",files=audio,gain_db=track['db'],
            pan=track['pan'],mark=track.get('peak_G'),duck=extra))
    return sorted(result,key=lambda row:(row['start'],row['stop'],row['label']))


def scene_files(units,g):
    models=[]
    inputs=[]
    design=[]
    for unit in units:
        if unit.key=='sea':
            models+=['voyage_carrack_hull_8k.fbx']
            inputs+=['flax.json','flax.png','lroc_color_2k.jpg']
        if unit.key in ('bench','window'):
            models+=['voyage_occhiale_sleeve_8k.fbx']
        if unit.key=='window':
            inputs+=['lroc_color_2k.jpg']
        if unit.key in ('sea','bench','window'):
            person='navigator' if unit.key=='sea' else 'astronomer'
            models+=[f'voyage_p13_{person}_8k{suffix}.fbx' for suffix in ('','_rigged')]
            design+=['pattern13/people/source.py','pattern13/people/binding.py','pattern13/people/origin.py']
            design+=[rel(OUT/'Tripo'/'inputs.json')]
            design+=[rel(OUT/'Tripo'/person/(step+'.json')) for step in STEPS]
        if unit.key=='moon':
            inputs+=['lunar.png','moon.json','selenography.npy','ldem_64_uint.tif',
                     'lroc_color_16bit_srgb_16k.tif']
    paths=['assets/v9_retake_assets/sourceR1/'+key for key in inputs]+design
    if sky_sources.needs_air([g]):
        paths+=['current/sky_sources.py',*sky_sources.AIR_CODE]
        paths+=['assets/'+p for p in sky_sources.AIR_FILES]
    return ['assets/tripo_blender/'+m for m in models],paths


def frame(row,board,sets,verified):
    g=row['G']
    image=inside(ROOT,row['image'])
    dest=image.parent.parent
    n,local=scene_number(g)
    ref=board['cuts'][n-1]
    units=scope(g)
    check((row['pattern'],row['cut'],row['F'])==(13,n,local) and
          dest==folder('Print',dest.name) and ref['first']<=g<=ref['last'],g)
    path=dest/'camera'/f'{g}.json'
    ticket=load(path)
    check((ticket['G'],ticket['sha256'])==(g,row['sha256']),g)
    if verified:
        check(row['sha256']==record(dest,g,1280,sets,True)['sha256'],g)
    worksets,inputs,layers,exposures=[],[],[],[]
    original_file=original_key=''
    for unit in units:
        info=ticket['sources'][unit.key]
        take=inside(OUT,info['take'])
        check(take==folder(unit.folder,take.name),take)
        raw=take/'raw'/f'{g}.png'
        card=take/'camera'/f'{g}.json'
        setup=take/'set.blend'
        worksets.append(rel(setup))
        inputs+=[rel(card),rel(take/'take.json'),rel(take/'set.json')]
        if not original_file:
            original_file,original_key=rel(raw),info['raw']
        else:
            layers.append(rel(raw))
            exposures.append(dict(label='鏡筒の向こうの月面',files=[rel(raw),rel(card),rel(setup)]))
    models,extra=scene_files(units,g)
    primary=units[0].scene.replace('.','/')
    post=['pattern13/develop13.py','retake_v9/develop.py']
    if primary.startswith('window/'):
        post+=['pattern13/window/firmament.py']
    if primary.startswith(('sea/','window/')):
        post+=['pattern13/sea/sky.py','pattern13/sea/latitude.py','pattern13/optics/path.py',
               'retake_v9/register.py','retake_v9/weather.py','retake_v9/cloudbanks.cpp',
               'retake_v7/skies/troposphere.cpp']
    return dict(G=g,time=timecode(g),scene=3,chapter_F=g-CHAPTERS[2]+1,
                take='パターン13　'+ref['n']+'　'+ref['title'],take_F=g,source_F=local,
                raw=original_file,raw_sha256=original_key,set=worksets[0],worksets=worksets,
                image=row['image'],camera=rel(path),models=models,extra=extra,
                inputs=inputs,layers=layers,exposures=exposures,
                adapter=['pattern13/'+u.scene.replace('.','/')+'.py' for u in units],
                start='pattern13/film.py',recipe='pattern13/schedule.py',post=post,
                reshoot='pattern13/produce.py',also=['pattern13/sound13.py','pattern13/concert.py'],
                sample=sample(g),sha256=row['sha256'])


def storyboard(bundles=None,include_images=True):
    """改訂2の説明と監督原稿、21画像の同じ組を索引に使う。"""
    board=None
    if bundles is not None:
        check(all(b['key']!='pattern_13' for b in bundles),'改訂1の比較用資料が混在')
        found=[b for b in bundles if b['key']=='r2_pattern_13']
        check(len(found)==1,'改訂2の絵コンテ書庫が一つ必要')
        # 改訂1の対照表を読む検査器の引数名だけを合わせる。検査する原稿、SHAと点数は維持。
        board=[dict(found[0],key='pattern_13')]
    return proposal.read(ROOT.parents[1],BASELINE,board,include_images=include_images)


def edition(show,only=None,verify=False,inventory=None,movies=False):
    home=folder('Show',show)
    info=load(inside(home,'edit.json'))
    check(info['edition']==baseline() and info['reference']==BASELINE and
          info['revision']==2 and info['movie']==info['movies'][MASTER],'改訂2の上映表')
    book=load(inventory) if inventory else None
    if book:
        check(book['film']==info['movie'],'書庫の版')
    board=storyboard(book['bundles'] if book else None,include_images=only is None)
    check(tuple(q['first'] for q in board['cuts'])==START,'原稿と撮影範囲')
    records=original.edition(load(TABLE),only,verify)['frames'] if only is None or not FIRST<=only<NEXT else [{}]
    sets={}
    for i,item in enumerate(records):
        g=only or i+1
        row=info['order'][g-1]
        if FIRST<=g<NEXT:
            records[i]=frame(row,board,sets,verify)
        else:
            check(row['image']==item['image'] and row['sha256']==item['sha256'],g)
    audio=folder('Sound',info['sound'])
    check(sha(audio/'cues.json')==info['cues'] and load(audio/'cues.json')['pcm']==info['pcm'],'音の版')
    notes=positions(info['sound'],verify)
    if only:
        notes=sound_map.active(notes,only)
    data=dict(frames=records,audio=notes,chapters=list(zip(CHAPTERS,original.CHAPTERS)),
              show=show,video=info['movie'],pcm=info['pcm'],board=board,
              references=len(original.check_files(records,notes)))
    if book:
        data.update(original.shelves(data,book['bundles']))
        for group in book['bundles']:
            if group['key']=='r2_figures':
                for entry in group['entries']:
                    path=entry['file'].removeprefix('tools/previs_onecut/')
                    if path.endswith('.fbx'):
                        data['archive'][path]=[4,group['key']]
                        data['library'].append(path)
        data['library'].sort()
    if movies:
        data['movies']=[original.movie_key(home/f) for f in (MASTER,MUTE,LIGHT)]
        check(info['movies']=={r['name']:r['sha256'] for r in data['movies']},'全編の版')
    return data


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('show',type=name)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--at',type=original.at)
    group.add_argument('--html',type=Path)
    parser.add_argument('--inventory',type=Path)
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    data=edition(args.show,args.at,args.verify,args.inventory,bool(args.html))
    if args.at:
        print(json.dumps(short(data),ensure_ascii=False,indent=2))
    else:
        html(data,args.html)
        print(len(data['frames']),'コマ',len(data['audio']),'音区間',data['references'],'参照先')


if __name__=='__main__':
    main()
