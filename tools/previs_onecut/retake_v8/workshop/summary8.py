"""第4章の検査記録から再確認する位置を抽出する。合否や主観を代行しない。"""
import sys
from statistics import median
sys.dont_write_bytecode = True
from library8 import OUT, ENTRY, EXIT, FIRST, LAST, TESTS, PULL, RETURN, load, write, sha
from lift8 import START, STOP, PILOT, BOUNCE
from closing8 import STAY, BEGIN, END, PROOF
from graphite8 import MARK, START_PEN, END_PEN
from fibre8 import FIBRE
from lining8 import LINING
from reveal8 import RISE, FIRST_RIB, LAST_RIB


def limits(items):
    pairs = list(items)
    values = [v for t,v in pairs]
    a,b = min(pairs,key=lambda p:p[1]),max(pairs,key=lambda p:p[1])
    return dict(n=len(pairs),min=a[1],min_F=a[0],median=median(values),max=b[1],max_F=b[0])


def hand():
    source = load(OUT/'contacts.json')
    assert not source['exceptions']
    rows = source['series']
    writing = [r for r in rows if 'tip' in r]
    assert len(writing)==149
    assert all(a['tip']['millimetres']<b['tip']['millimetres'] for a,b in zip(writing,writing[1:]))
    result = {key:limits((r['time'],r['contacts'][key]['after']) for r in rows if a<=r['time']<=b)
              for key,a,b in (('chin',67,125),('rule',270,307),('pen',270,307),('band',ENTRY,EXIT))}
    result['tip_error_mm'] = limits((r['time'],r['tip']['tip_error_mm']) for r in writing)
    result['length_mm'] = {str(writing[-1]['time']):writing[-1]['tip']['millimetres'],
             **{str(r['time']):r['end_length_mm'] for r in rows if 'end_length_mm' in r}}
    result['seam_intersections'] = limits((r['time'],r['contacts']['hem']['hits_after']) for r in rows)
    assert all(r['contacts']['hem']['hits_before']==r['contacts']['hem']['hits_after'] for r in rows)
    assert all(not r['flips'] and not r['linen']['intersections'] and not r['linen']['self_hits']
               for r in rows)
    result['left_cuff'] = {k:limits((r['time'],r['linen'][k]) for r in rows
                          if ENTRY<=r['time']<=EXIT and r['linen'][k] is not None)
                          for k in ('gap_mm','desk_mm')}
    result['samples'] = source['total']
    result['seconds'] = source['seconds']
    return result


def revisions(takes):
    """比較に残した候補と実際に採った修正の範囲を区別する。"""
    result = {}
    if LINING in takes:
        path = OUT/f'trial/{RETURN}-{LINING}/full.json'
        rows = load(path)
        display = [r for r in rows if r['visible']]
        assert len(rows)==166 and len(display)==154
        result[LINING] = dict(measured=len(rows),visible=len(display),
            reduction=limits((r['F'],r['reduction']) for r in display),
            off_mean=limits((r['F'],r['off_mean']) for r in rows),
            pilots=load(path.with_name('pilot.json')))
    if RISE in takes:
        rows = load(OUT/f'trial/{BOUNCE}-{RISE}/transition.json')
        assert [r['F'] for r in rows]==list(range(FIRST_RIB,LAST_RIB+1))
        result[RISE] = dict(measured=len(rows),edges=[rows[0],rows[-1]],
            picks=[r for r in rows if r['F'] in (445,459,463,468)],
            rim={name:limits((r['F'],r['images'][name]['rim']) for r in rows if 445<=r['F']<=468)
                 for name in ('V7',BOUNCE,RISE)})
    if MARK in takes or FIBRE in takes:
        chosen = MARK if MARK in takes else FIBRE
        path = OUT/f'trial/{RETURN}-{chosen}/full.json'
        rows = load(path)
        assert [r['F'] for r in rows]==list(range(START_PEN,END_PEN+1))
        clear = [r for r in rows if 318<=r['F']<=344]
        assert all(r['control']==RETURN and r['detail']['count']>150 for r in clear)
        result[chosen] = dict(measured=len(rows),pilots=load(path.with_name('pilot.json')),
            edges=[rows[0],rows[-1]],off_mean=limits((r['F'],r['off_mean']) for r in rows),
            projected_tip_error=limits((r['F'],r['projected_tip_error']) for r in rows if r['F']<=307),
            taper={name:limits((r['F'],min(r['detail'][name]['taper'])) for r in clear)
                   for name in ('V7','control',chosen)},
            contrast={name:limits((r['F'],r['detail'][name]['contrast']) for r in clear)
                      for name in ('V7','control',chosen)})
    if STAY in takes:
        path = OUT/f'trial/{BOUNCE}-{STAY}/full.json'
        data = load(path)
        rows = data['rows']
        assert [r['F'] for r in rows]==list(range(BEGIN,END+1))
        index = load(OUT/'order.json')
        assert all(r['adopted']==index[r['F']-1]['take'] for r in rows)
        assert all(r['tower']==r['armor']==r['white']==r['black']==0 for r in rows)
        assert all(r['max_distance']<3.25 for r in rows)
        assert sum(r['adopted']==STAY for r in rows)==takes[STAY]
        result[STAY] = dict(measured=len(rows),record=sha(path),seconds=data['seconds'],
            picks=[r for r in rows if r['F'] in PROOF],
            gap={kind:{stage:limits((r['F'],r[stage][kind]) for r in rows
                              if r[stage][kind] is not None) for stage in ('before','direct','after')}
                 for kind in ('rings','rods')},
            hidden=[r['G'] for r in rows if r['after']['rods'] is None],
            motion=limits((r['F'],r['step'][1]-r['step'][0]) for r in rows[1:]),
            tracked={side:dict(samples=limits((r['F'],r['tracked'][side]['n']) for r in rows[1:]),
                peak=[limits((r['F'],abs(r['tracked'][side]['signed'][i])) for r in rows[1:])
                      for i in (0,1)]) for side in ('near','far')},
            changes=limits((r['F'],r['exposed']) for r in rows),
            radius=limits((r['F'],r['max_distance']) for r in rows),
            shell_count=sum(r['armor_pixels'] for r in rows),
            shell=sum(r['armor'] for r in rows),tower=sum(r['tower'] for r in rows))
    return result


def overlap(rows):
    """起立時に奥の縦材を手前の線越しに測ってしまう範囲を示す。"""
    import numpy as np
    from measure8 import wire_points
    result = []
    for r in rows:
        f = r['F']
        if not 473<=f<=504:
            continue
        raw = load(OUT/r['take']/f'frames/{f:04}.json')
        points,_ = wire_points(f,raw)
        gap = points['far'][:,None,:]-points['near'][None,:,:]
        distance = np.linalg.norm(gap,axis=2).min(axis=1)
        result.append(dict(G=r['G'],far=len(distance),within_3_px=int((distance<3.).sum()),
                           median_distance_px=float(np.median(distance)),
                           separation=r['ribs']['after']['separation']))
    return result


def summarize():
    data = load(OUT/'checks.json')
    rows = data['probes']
    assert [q['G'] for q in rows]==list(range(FIRST,LAST+1))
    timings = {key:sum(r['seconds'] for r in rows if r['take']==key and 'seconds' in r)
               for key in data['takes']}
    areas = {}
    for name in ('face','hair','left','right','sleeve','ruler','pencil','paper','lamp','models','scale'):
        seq = [(r['F'],r['regions'][name]) for r in rows
               if name in r.get('regions',{}) and r['regions'][name]['count']>350]
        areas[name] = dict(shift=limits((t,a['after']['Y']-a['before']['Y']) for t,a in seq),
                 delta=limits((t,a['change']) for t,a in seq if 'change' in a),
                 motion=limits((t,a['pixels_per_frame']) for t,a in seq if 'pixels_per_frame' in a))
    gaps = {str(g):rows[g-FIRST] for g in (1857,1887,1917)}
    comparison = load(OUT/f'trial/{PULL}-{RETURN}/trial.json')
    assert [q['F'] for q in comparison]==list(TESTS)
    levels = []
    for q in comparison:
        r = rows[q['F']-1]
        lens,book = (q['readings'][take] for take in (PULL,RETURN))
        old,new = r['Y']
        assert r['G']==q['G'] and old==lens['old_Y']==book['old_Y']
        levels.append(dict(G=q['G'],take=r['take'],V7=old,lens=lens['Y'],book=book['Y'],V8=new,
                      delta=new-old,from_lens=new-lens['Y'],from_book=new-book['Y']))
    borders = [51,52,ENTRY-1,ENTRY,ENTRY+1,367,368,369,EXIT,EXIT+1,START-1,START,START+1,
               469,470,487,488,489,STOP-1,STOP,STOP+1]
    end = STOP
    if STAY in data['takes']:
        assert data['control_close']==sha(OUT/'control_close.json')
        end = END
        borders.extend([BEGIN,504,505,506,516,533,*range(STOP+2,END+1)])
    changes = []
    index = load(OUT/'order.json')
    for i,(r,plate) in enumerate(zip(rows,index,strict=True)):
        assert (r['G'],r['take'])==(plate['G'],plate['take'])
        if i>0 and rows[i-1]['take']!=r['take']:
            prev = rows[i-1]
            changes.append(dict(F=r['F'],G=r['G'],prior=prev['take'],take=r['take'],
                                delta_Y=[x-y for x,y in zip(r['Y'],prev['Y'])],
                                motion=r['step'],added=r['step'][1]-r['step'][0]))
    results = dict(takes=data['takes'],capture_seconds=timings,transitions=changes,
          revisions=revisions(data['takes']),
          hand=hand(),regions=areas,audio_frames=gaps,light=levels,
          clipping={key:dict(before=sum(r[key]['before'] for r in rows),
                             after=sum(r[key]['after'] for r in rows),
                             added_total=sum(r[key]['new'] for r in rows),
                             beyond_five_total=sum(r[key]['beyond_five'] for r in rows),
                             beyond_five=limits((r['F'],r[key]['beyond_five']) for r in rows),
                             max_delta=limits((r['F'],r[key]['max_delta']) for r in rows),
                             added=limits((r['F'],r[key]['new']) for r in rows))
                    for key in ('white','black')},
          step_change=limits((r['F'],r['step'][1]-r['step'][0]) for r in rows[1:]),
          edges=[dict(G=r['G'],Y=r['Y'],step=r['step']) for r in rows if r['F'] in borders],
          panels={str(f):rows[f-1].get('regions',rows[f-1].get('ribs')) for f in (*TESTS,*PILOT)},
          front_overlap=overlap(rows),
          front_separation=limits((r['F'],r['ribs']['after']['separation'])
                                for r in rows if 473<=r['F']<=504),
          rim={stage:limits((r['F'],r['ribs'][stage]['rim_contrast'])
                                for r in rows if 445<=r['F']<=468) for stage in ('before','after')},
          comparison=limits((r['F'],r['ribs']['before']['separation'])
                             for r in rows if 473<=r['F']<=504),
          counts=dict(desk=EXIT-ENTRY+1,lift=end-START+1),order=sha(OUT/'order.json'))
    write(OUT/'summary.json',results)


if __name__=='__main__':
    if sys.argv[1:]==['hand']:
        print(hand())
    else:
        summarize()
