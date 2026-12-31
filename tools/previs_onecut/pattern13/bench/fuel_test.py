"""気化層サンプルの原寸比較。"""
import stage as s
from bench.combustion import Flame


def build(sc, draft, picks):
    sc.render.film_transparent = False
    sc.cycles.volume_step_rate = .35
    sc.cycles.volume_bounces = 2
    gas = Flame(None, (0., 0., 0.), oil=True, power=1.2, width=.044, height=.091)
    s.place(sc.camera,(0.,-.256,.042), (0.,0.,.042))
    sc.camera.data.lens = 56.
    return gas.pose, lambda sc, g: {}
