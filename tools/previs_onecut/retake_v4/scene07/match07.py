"""承認したサブフレーム運動と、実撮影直前の頭部、金面、殻、機体の中心と向き。"""
from ledger07 import *
def attitude(v):
    a,b,c,d=np.asarray(v)/np.linalg.norm(v)
    return np.array([[1-2*(c*c+d*d),2*(b*c-a*d),2*(b*d+a*c)],[2*(b*c+a*d),1-2*(b*b+d*d),2*(c*d-a*b)],[2*(b*d-a*c),2*(c*d+a*b),1-2*(b*b+c*c)]])
def verify_scene(folder):
    qa=folder/'qa'
    motion=read(MOTION/'optical.json')
    clock={r['frame']:r for r in motion['rows']}
    shaft=read(CACHE/'contact02/flame.json')
    tracks=[];counts={}
    for f in range(561):
        shot=read(folder/f'frames/{f:04}.json')
        objects=shot['state']['view']['actual']
        a=clock[f]
        head=objects['p2_07_hero_helmet_shell']
        m=np.array(head['matrix']);R=m[:3,:3]
        direction=abs(R/np.linalg.norm(R,axis=0)-attitude(a['attitude'])).max()
        move=np.linalg.norm(m[:3,3]-a['head'])
        shell=max(abs(m-np.array(objects[k]['matrix'])).max()for k in ['tripo_node_01a28cbe','Gold visor'])
        assert direction<1e-5 and move<.00001 and shell<.0001,(f,direction,move,shell)
        ship=None
        if f>=70:
            ship=np.linalg.norm(np.array(objects['AURORA_ROOT']['matrix'])[:3,3]-a['ship'])
            assert ship<.00001
            assert objects['Mars']['geometry']and objects['Mars_atmosphere']['geometry']
        if f<=69:assert set(['tripo_node_01a28cb2','tripo_node_01a28cb8'])<=set(objects)
        u,s,window,follow=a['clock']
        assert shot['phase']==u==40+f
        exp=[]
        for t in [f-.25,f-.125,f,f+.125,f+.25]:
            b=clock[t]
            exp.append(dict(f=t,clock=b['clock'],head=b['head'],axis=b['axis'],ship=b['ship'],lens=b['lens'],focus=b['focus']))
        for k,v in objects.items():counts[k]=counts.get(k,0)+1
        tracks.append(dict(f=f,clock=a['clock'],camera_shift=s-u,window=s-window,look=s-follow,progress=a['progress'],
            samples=exp,errors=dict(matrix=direction,head_m=move,shell=shell,ship_m=ship),head_deg_s=a['head_deg_s'],neck_mm=a['actuator_mm'],
            focus_offset_mm=a.get('focus_offset_mm'),lens=a['lens'],screen=a.get('visor_xy'),ship=a['ship'],nose=a.get('nose'),center=a.get('ship_xy')))
    ext={}
    for key in ['matrix','head_m','shell','ship_m']:ext[key]=max([p['errors'][key],p['f']]for p in tracks if p['errors'][key]is not None)
    for key in ['camera_shift','window','look','progress','head_deg_s']:
        ext[key]=[min([p[key],p['f']]for p in tracks),max([p[key],p['f']]for p in tracks)]
    source=signature(MOTION/'trace.json',MOTION/'optical.json',MOTION/'limits.json',CACHE/'contact02/qa/fabric.json',CACHE/'rim01/rim.json',
        CACHE/'contact02/seated.json',CACHE/'contact02/standing.json',CACHE/'rim01/loaded.json',CACHE/'contact02/flame.json',folder/'guard/channels.json',folder/'entry.json',folder/'breathing.json')
    dump(qa/'cast.json',dict(tracks=tracks,extremes=ext,seen=counts,source=source))
    plot(qa/'clocks.png','船、実カメラ、窓への注視と火星への視線の遅れ',np.arange(561),[
        ('camera offset f',dict(shift=[p['camera_shift']for p in tracks])),
        ('look lag f',{key:[p[key]for p in tracks]for key in ['window','look']}),
        ('m',dict(progress=[p['progress']for p in tracks])),('deg/s',dict(head=[p['head_deg_s']for p in tracks])),
        ('focal mm',dict(lens=[p['lens']for p in tracks]))],[16,45,69,97,116,160,185,227,270,315,346,363,410,432,533])
    print('VERIFIED scene',ext,counts)
if __name__=='__main__':verify_scene(CACHE/sys.argv[1])
