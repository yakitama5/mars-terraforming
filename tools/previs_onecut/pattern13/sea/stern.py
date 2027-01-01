"""新03の終わりから新04の鉄枠の内側まで。眼と灯を同じ船の座標に置く。"""
import math

from mathutils import Quaternion, Vector
from clock9 import smooth
from sea.deck import LAMP
from bench.lantern import lantern_camera


def lamp_view(g):
    at,aim,mm,stop = lantern_camera(g)
    stop *= 1.+5.73*smooth(1620.,1663.,g)*smooth(1709.,1691.,g)
    q = Quaternion((0.,0.,1.),math.pi*.5)
    eye = LAMP + q @ Vector(at)
    target = LAMP + q @ Vector(aim)
    # 赤熱する芯を下辺に残してから、炎の熱い中央へ抜ける。
    fall=.00587*smooth(1651.,1679.,g)*smooth(1701.,1681.,g)
    # 炎の肩が画面に入るまで、下端に油壺の金属の縁を残す。
    fall+=.00528*smooth(1635.,1662.,g)*smooth(1691.,1669.,g)
    eye.z-=fall
    target.z-=fall
    return eye,target,mm,(eye-target).length,stop,.5


def key_camera(cam,root,params,bank=1.):
    # 画面のロールは甲板へ着く間に船に同期。灯の前では取付面に対して平行。
    rotation = root.rotation_euler.to_quaternion()
    eye,target,lens,focus,stop,shutter = params
    position = root.location + rotation @ eye
    toward = (target-eye).normalized()
    level = (rotation@toward).to_track_quat('-Z','Y')
    rolled = rotation @ toward.to_track_quat('-Z','Y')
    cam.location = position
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = level.slerp(rolled,bank)
    cam.data.lens = lens
    cam.data.dof.focus_distance = focus
    cam.data.dof.aperture_fstop = stop
    return shutter


def flame(sc,lamp,close):
    if close:
        from bench.combustion import halation, set_flame
        glow = halation(sc)
        from sea.cinder import sheet
        volume=sheet(lamp)
    sc.cycles.volume_step_rate = .35
    sc.cycles.volume_bounces = 2
    sc.cycles.max_bounces = 9
    sc.cycles.transmission_bounces = 8
    sc.cycles.sample_clamp_indirect = 32.
    def setup(g):
        if close:
            set_flame(g,lamp,glow)
            glow.default_value*=1.-.714*smooth(1615.,1644.,g)*smooth(1693.,1674.,g)
            volume(g)
        else:
            lamp.pose(g)
        lamp.shine.location = lamp.light.location
        lamp.shine.data.energy = 2.73*lamp.light.data.energy
    return setup
