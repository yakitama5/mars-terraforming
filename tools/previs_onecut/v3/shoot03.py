"""走行の露光から月夜の海へ。時刻はScene 2の続きで扱う。"""
from pathlib import Path
import json
import math
import bpy
import numpy as np
from mathutils import Vector,Matrix
from camera_path import align,film,enable,previous_set,mix
from flight import axis,curve,coast
from moonlight import HOME,Night,drop_daylight,angles
from ocean import Water,AZ
import fields,hunt,rail,running_bank,overlap03

COUNT=420
OFFSET=running_bank.OFFSET
LAST_GROUND=132
SIGHTING=255


def open_scene(source,mode,selection):
    bank=running_bank.directory()
    state=json.loads((bank/'ready.json').read_text())
    path=bank/'chase.blend'
    if state['source']!=running_bank.spec() or state['bank']!=running_bank.fingerprint(path):
        raise ValueError('走行の版違い')
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc=bpy.context.scene
    if sc.frame_end<OFFSET+LAST_GROUND+1:
        raise ValueError('退場に必要なアクションの長さが不足')
    return sc


def journey(base,n):
    start=Vector(base['position_m'])
    direction=Vector(base['velocity_world_m_s'])/30.
    meadow=start+direction*coast(n,76.,66.)
    meadow+=Vector((-1.48,.36,-1.63))*curve(n,4,62)
    # 視界が全天の間に次のセットへ移る。降下しながら海岸に向かって引く。
    coastward=axis(AZ,0.)*((COUNT-n)*(.64/30.)+32.*(1.-curve(n,232,163)))
    shore=HOME+coastward+Vector((0.,0.,16.8*(1.-curve(n,228,156))))
    eye=meadow.lerp(shore,curve(n,131,133))
    az=92.594-2.36*curve(n,3,53)+15.766*curve(n,55,91)
    az+=.00178*(n-COUNT)*curve(n,245,162)
    el=-7.636+9.7*curve(n,4,47)+1.46*curve(n,38,39)
    el=mix(el,angles(n)[1]+.36*(1.-curve(n,129,86)),curve(n,65,61))
    el-=5.4*curve(n,235,165)
    el-=.0028*(n-COUNT)*curve(n,270,135)
    q=axis(az,el).to_track_quat('-Z','Y')
    lens=26.6-2.98*curve(n,5,62)
    # 焦点距離を対数で補間し、画面上での月縁の加減速を保つ。
    lens*=math.exp(math.log(145./23.62)*curve(n,63,143))
    lens*=math.exp(math.log(43.5/145.)*curve(n,211,167))
    lens-=.0095*(n-COUNT)*curve(n,311,88)
    focus=1./mix(1./(13.+.006*n+2.41*curve(n,8,79)),1./480.,curve(n,66,66))
    fstop=20.+108.*curve(n,88,87)
    return align(base,n,23,(eye,q,lens,focus,fstop,base['exposure_ev']))


def sky_anchor(base,n):
    # 月を追う間の移動はカメラと同じ基準点。海が見える前に海岸の基準系に固定する。
    return journey(base,n)[0].lerp(HOME,curve(n,168,103))


class Shot:
    count=COUNT
    offset=OFFSET
    profile='After sunset'
    scripts=['camera_path.py','moonlight.py','materials.py','ocean.py','weather_grid.py','cirrus_audit.py',
             'surface_check.py','pad_audit.py','extension_check.py','wrist_skin.py','water_check.py',
             'swell.py','overlap03.py','run_exit.py','running_bank.py','fields.py','hunt.py',
             'rail.py','retime.py','flight.py','spacing.py','sea_link.py']

    def __init__(self,sc,mode,folder,state,base):
        self.sc=sc
        self.preview=mode=='preview'
        self.field=fields.Fields(sc)
        sc.frame_set(OFFSET)
        rail.envelope(sc,folder)
        bank=running_bank.directory()
        self.report=overlap03.verify(bank,state,folder)
        self.saved=[(o,o.hide_render) for o in sc.objects if o.name.startswith(
            ('Footstep ','Earth clast ','Acacia ','Cloud ','Basin cloud ','Contact plume','Crushed grass'))]
        drop_daylight(sc,OFFSET)
        self.set=previous_set(sc,[sc.camera])
        enable(self.set,False)
        self.cam=film(sc,OFFSET,COUNT,base,lambda n:journey(base,n))
        self.sky=Night(sc,True,0,COUNT,OFFSET,lambda n:sky_anchor(base,n))
        self.water=Water(sc)
        self.inputs=[*self.sky.inputs,bank/'chase.blend',bank/'ready.json',bank/'camera.json',
                     bank/'subframes.json',bank/'limbs.json',bank/'column_check.json',bank/'soil_contacts.json']
        self.bank=bank
        self.output=folder
        audit=bank/'eighth'
        evidence=json.loads((audit/'verified.json').read_text())
        expected=json.loads((bank/'ready.json').read_text())
        if evidence['verdict']!='PASS' or evidence['bank']!=expected['bank'] or evidence['range'][1]<OFFSET+LAST_GROUND:
            raise ValueError('延長したアクションの1/8コマ検査が未完了')
        for name,sha in evidence['inputs'].items():
            src=(audit if name.endswith('.json') else Path(__file__).parent)/name
            if running_bank.fingerprint(src)!=sha:
                raise ValueError('検査記録または検査の実装が変化 '+name)
            if src.suffix=='.json':
                self.inputs.append(src)
        self.inputs.extend([audit/'verified.json',bank.parent/'water_check.json'])
        status=json.loads(self.inputs[-1].read_text())
        if status['verdict']!='PASS' or status['open_or_nonmanifold_edges']:
            raise ValueError('海の変形と水密性を確認できない')
        for file,sha in status['scripts'].items():
            if running_bank.fingerprint(Path(__file__).parent/file)!=sha:
                raise ValueError('水の形状と材質の再検査が必要')
        self.report['pad_summary']=json.loads((audit/'pads.json').read_text())
        self.report['surface_summary']=json.loads((audit/'skin_check.json').read_text())['summary']
        print('SHOOT_OVERLAP',self.report,flush=True)

    def update(self,n):
        f=n+OFFSET
        sc=self.sc
        ground=n<=LAST_GROUND
        enable(self.set,ground)
        cy=sc.cycles
        if ground:
            for o,flag in self.saved:
                o.hide_render=flag
        weather=self.sky.update(n)
        wave=self.water.update(n,f,n>=SIGHTING)
        sc.frame_set(f)
        if ground:
            self.field.update(sc,f)
            hunt.cull(sc,f)
        cy.volume_step_rate=mix(6.5,1.75,curve(n,2,89))
        cy.volume_max_steps=round(mix(64.,208.,curve(n,2,95)))
        cy.max_bounces=3 if n<SIGHTING else 5
        cy.glossy_bounces=1 if n<SIGHTING else 3
        cy.transmission_bounces=4
        cy.transparent_max_bounces=5 if ground else 8
        cy.samples=(10 if self.preview else 24) if ground else (12 if self.preview else 32)
        cy.adaptive_threshold=(.075 if self.preview else .042) if ground else (.063 if self.preview else .033)
        point=self.cam.matrix_world.inverted() @ self.sky.orb.matrix_world.translation
        if n in (54,55,84,85,180,181,200,201,220,221,230,231,244,245,269,270,395,396,419,420):
            import cirrus_audit,moonlight
            weather['transmission']=cirrus_audit.measure(self.cam,self.sky,moonlight.BANKS)
        k=-self.cam.data.lens/point.z
        orb=[.5+point.x*k/36.,.5-point.y*k/20.25,2.*self.sky.orb.scale.x*k/20.25]
        return dict(grass=self.field.active if ground else 0,landscape=not ground,sky=weather,sea=wave,orb=orb)

    def end_state(self):
        from spacing import measure
        gap=measure(self.output,self.bank)
        if gap['closest']['gap_px']<3 or gap['minimum_world']['gap_m']<.12:
            raise ValueError('槍先と尾の画面上の重なり')
        self.report['tail_clearance']={k:v for k,v in gap.items() if k!='samples'}
        from sea_link import summary
        return dict(**summary(self.water,self.sky,COUNT),overlap=self.report)
