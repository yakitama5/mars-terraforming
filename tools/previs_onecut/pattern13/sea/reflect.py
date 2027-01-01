"""ほやの映り込みの出所を単独で照合する。試験番号は上映用のGではない。"""
import bpy
from clock9 import check
from sea import orbit

FRAME = 1648
TESTS = {
    1641: ("baseline", ()),
    1642: ("no area transmission", ("transmission",)),
    1643: ("no area gloss", ("glossy",)),
    1644: ("no area reflection or transmission", ("glossy","transmission")),
    1645: ("no portrait lighting in glass", ("glossy","transmission")),
    1646: ("no ocean light in glass", ("glossy","transmission")),
    1647: ("no incident area or point light in glass", ("glossy","transmission")),
    1648: ("no local sources in glass", ("glossy","transmission")),
    1651: ("fixed at 1688", ()),
    1652: ("without the solar disc", ("SUN",)),
    1653: ("without the point lights", ("POINT",)),
    1654: ("without the area lights", ("AREA",)),
    1655: ("without the spot lights", ("SPOT",)),
    1656: ("only world and emitter", ("SUN","POINT","AREA","SPOT")),
    1657: ("no chimney", ("chimney",)),
}


def build(sc,draft,picks):
    check(all(k in TESTS for k in picks),"ほやの比較試験")
    actual=1688 if min(picks)>1650 else FRAME
    check(all((k>1650)==(actual==1688) for k in picks),"試験のコマを混在させない")
    pose,card = orbit.build(sc,draft,[1591,actual])
    lamps = {obj:(obj.visible_glossy,obj.visible_transmission)
             for obj in sc.objects if obj.type=="LIGHT"}
    roles=("Moonlight •","Planks •","Brass •","Lantern •")
    sky=("Gunwale •","Trough •","Silver edge","Raking moon","Crest •","Deck •")
    def active(k,obj):
        if k==1645:
            return obj.name.startswith(roles)
        if k==1646:
            return obj.name.startswith(sky)
        if k==1647:
            return obj.data.type in ("POINT","AREA")
        return k==1648 or obj.data.type=="AREA"
    def setup(k):
        sc.frame_set(actual)
        pose(actual)
        if k>=1651:
            for obj in lamps:
                obj.hide_render=obj.data.type in TESTS[k][1]
            sc.objects["Handblown chimney • 2.2mm"].hide_render=k==1657
        for obj,(gloss,transmission) in lamps.items():
            hide=TESTS[k][1] if active(k,obj) else ()
            obj.visible_glossy=gloss and "glossy" not in hide
            obj.visible_transmission=transmission and "transmission" not in hide
        bpy.context.view_layer.update()
    def report(sc,k):
        check(sc.frame_current==actual,"各条件を同じ炎で比較")
        data=card(sc,actual)
        data.update(diagnostic=TESTS[k][0],actual_frame=actual,
                    changed_lamps=[o.name for o,v in lamps.items()
                                   if o.hide_render or v!=(o.visible_glossy,o.visible_transmission)])
        return data
    return setup,report
