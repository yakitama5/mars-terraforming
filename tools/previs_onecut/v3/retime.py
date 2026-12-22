"""アクションをオブジェクト間で共有していても一度だけ秒基準を変換する。"""
import bpy


def curves(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves


def convert(sc, fps=30):
    ratio = fps*sc.render.fps_base/sc.render.fps
    if sc.frame_start!=1:
        raise ValueError(sc.frame_start)
    if ratio==1:
        return
    for action in bpy.data.actions:
        for fc in curves(action):
            if fc.sampled_points:
                raise RuntimeError(f'サンプル曲線はベイクが必要 {action.name}')
            for key in fc.keyframe_points:
                left,co,right = key.handle_left.x,key.co.x,key.handle_right.x
                key.co.x = (co-1)*ratio+1
                key.handle_left.x = (left-1)*ratio+1
                key.handle_right.x = (right-1)*ratio+1
            fc.update()
    sc.frame_end = round(sc.frame_end*ratio)
    sc.render.fps,sc.render.fps_base = fps,1
    sc.frame_set(1)
