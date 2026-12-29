"""左手首の折り返しに、肘の平滑化で失われる表皮の厚みを戻す。"""
import numpy as np
from footing import get_xyz
from underfur import scalar


def settle(body):
    mesh=body.data
    p=get_xyz(mesh.vertices)*1000.
    weight=scalar(mesh,'After flexion')
    # 左手と前腕をつなぐ細長い面の前腕側。頂点順が変わっても元の位置で選ぶ。
    near=np.linalg.norm(p-[29.663,230.713,575.989],axis=1)<.04
    assert near.any() and np.all(weight[near]>0.)
    # ごく小さい正値を保つことで、平滑化に使う隣接点の集合を変えない。
    weight[near]*=.01
    scalar(mesh,'After flexion',weight)
    mesh.update()
    return dict(count=int(near.sum()),indices=np.flatnonzero(near).tolist())
