"""現行上映Gから、画寸を変更できる採用テイクと露光時刻を求める。"""

# 現行上映G、章番号、露光番号と上映Gの差、テイク名。第5章の散水以降は物理時計p。
DIRECT = (
    (1, 60, 1, 0, "final01"),
    (61, 213, 1, 0, "Quartz01"),
    (214, 220, 1, 0, "Hull01"),
    (221, 254, 1, 0, "Integral02"),
    (255, 343, 1, 0, "final01"),
    (344, 360, 1, 0, "out03"),
    (361, 577, 2, 360, "stars01"),
    (578, 730, 2, 360, "Terrace04"),
    (731, 916, 2, 360, "Tension02"),
    (917, 1081, 2, 360, "sward37D"),
    (1082, 1084, 2, 328, "orchard38F"),
    (1085, 1186, 3, 1084, "orchard38F"),
    (1187, 1230, 3, 1084, "Sable02"),
    (2551, 2704, 3, 2404, "Sable02"),
    (2705, 2720, 4, 2704, "final01"),
    (2721, 2748, 4, 2704, "still86B"),
    (2749, 2761, 4, 2704, "Cloth02"),
    (2762, 2801, 4, 2704, "Book01"),
    (2802, 2950, 4, 2704, "Lining01"),
    (2951, 2962, 4, 2704, "Book01"),
    (2963, 2974, 4, 2704, "Lining01"),
    (2975, 3069, 4, 2704, "Fibre01"),
    (3070, 3098, 4, 2704, "Book01"),
    (3099, 3127, 4, 2704, "still86B"),
    (3128, 3132, 4, 2704, "Paper01"),
    (3133, 3176, 4, 2704, "Emerge01"),
    (3177, 3209, 4, 2704, "Paper01"),
    (3210, 3253, 4, 2704, "Keel01"),
    (3254, 3302, 5, 3253, "Inshore02"),
    (3303, 3326, 5, 3108, "Flight02"),
    (3327, 3331, 5, 3108, "Strike02"),
    (3332, 3337, 5, 3108, "Flash01"),
    (3338, 3551, 5, 3108, "Flight02"),
    (3552, 3581, 5, 3108, "Rise01"),
    (3590, 3927, 6, 3584, "Regolith01"),
    (3928, 3944, 6, 3584, "Landing01"),
    (3945, 3960, 7, 3944, "suit54B"),
    (3961, 4016, 7, 3944, "Shield01"),
    (4017, 4128, 7, 3944, "Signal01"),
    (4129, 4363, 7, 3944, "Quartz01"),
    (4364, 4503, 7, 3944, "Hull01"),
    (4504, 4504, 7, 3944, "masterV6_01"),
)


# 主露光の前後を滑らかにつなぐための別露光。同じ章Fで同じ時刻。
SECONDARY = (
    (61, 63, "Hull01"),
    (198, 213, "Hull01"),
    (221, 254, "Hull01"),
    (546, 599, "final02"),
    (731, 738, "final01"),
    (917, 922, "masterV6_01"),
    (1067, 1081, "orchard38F"),
    (1181, 1186, "final01"),
    (2762, 2881, "Cloth02"),
    (2882, 2952, "still86B"),
    (3210, 3246, "Paper01"),
    (3247, 3253, "Prior01"),
    (3247, 3253, "Jetty01"),
    (3303, 3319, "masterV6_01"),
    (3921, 3927, "Landing01"),
    (3921, 3927, "Traverse01"),
    (4017, 4023, "Shield01"),
    (4335, 4363, "Hull01"),
)


def leaf_start(g):
    """同時露光で草の光量を合わせる最初のコマ。部分修正でもここから計測する。"""
    return 731 if 731 <= g <= 748 else g


def bed_required(g):
    # 旧版の ground.clear は901以前の散乱を受け取らない。1167以降は視野内に旧煙がない。
    return 902 <= g <= 1166


def additional(g):
    return tuple(name for low, high, name in SECONDARY if low <= g <= high)


def select(g, layer=None):
    for low, high, chapter, offset, take in DIRECT:
        if low <= g <= high:
            if layer is not None and layer not in additional(g):
                raise ValueError(f"G{g} に {layer} の重ね撮りはありません")
            number = g-offset
            if layer == "orchard38F":
                number += 32
            if chapter == 5 and layer == "masterV6_01":
                number -= 99
            return chapter, number, layer or take
    if 1231 <= g <= 2550:
        raise ValueError(f"G{g} は current/voyage.py の上映Gを指定")
    raise ValueError(f"G{g} は個別の撮影器を使用。current/lineage.py --frame {g} で入口を確認")
