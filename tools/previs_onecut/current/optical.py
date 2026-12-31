"""第1章の遠くなる機体。記録した画角内で、光学処理の前に高密度の線形露光を重ねる。"""
import math

from kit import require, sha


def window(record, width):
    """V7 は上端起点、V4・5 は下端起点。両辺の余白を捨てずに新しい画素へ写す。"""
    require(width >= 1280 and width % 32 == 0, width)
    if "xywh" in record:
        x, top, w, h = record["xywh"]
        y = 720-top-h
    else:
        x, y, w, h = record["crop_xywh_bottom"]
    require(0 <= x < x+w <= 1280 and 0 <= y < y+h <= 720, record)
    scale = width/1280
    left, bottom = math.floor(x*scale), math.floor(y*scale)
    dx, dy = math.ceil((x+w)*scale)-left, math.ceil((y+h)*scale)-bottom
    return left, bottom, dx, dy


def collect(scene, sensor, record, target, samples):
    """各出力画素の16×16区画をEXRから線形光で平均。空間・時間の別露光は混ぜない。"""
    import bpy
    import numpy as np
    r, cy = scene.render, scene.cycles
    w, h = r.resolution_x, r.resolution_y
    x, y, dx, dy = window(record, w)
    factor = record.get("factor", record.get("scale"))
    assert factor == 16 and (sensor.width, sensor.height) == (w, h)
    assert r.use_compositing and not r.use_border and r.image_settings.file_format == "PNG"
    assert r.image_settings.color_depth == "8" and r.image_settings.color_mode == "RGB"
    assert not target.exists()
    before = cy.samples, cy.adaptive_min_samples, cy.adaptive_threshold
    saved = r.filepath
    count = min(samples, record["samples"])
    try:
        r.resolution_x, r.resolution_y = w*factor, h*factor
        require((r.resolution_x, r.resolution_y) == (w*factor, h*factor), "積分領域が画寸上限を超える")
        r.use_border = r.use_crop_to_border = True
        margin = .25/factor
        r.border_min_x, r.border_max_x = (x+margin)/w, (x+dx+margin)/w
        r.border_min_y, r.border_max_y = (y+margin)/h, (y+dy+margin)/h
        r.use_compositing = False
        r.image_settings.file_format = "OPEN_EXR"
        r.image_settings.color_depth = "32"
        r.filepath = str(target)
        cy.samples, cy.adaptive_min_samples = count, min(record["minimum"], count)
        cy.adaptive_threshold = record["threshold"]
        require("FINISHED" in bpy.ops.render.render(write_still=True), "機体の面積積分")
        source = bpy.data.images.load(str(target), check_existing=False)
        try:
            assert tuple(source.size) == (dx*factor, dy*factor), tuple(source.size)
            values = np.empty((dy*factor, dx*factor, 4), dtype=np.float32)
            source.pixels.foreach_get(values.ravel())
        finally:
            bpy.data.images.remove(source)
    finally:
        cy.samples, cy.adaptive_min_samples, cy.adaptive_threshold = before
        r.use_compositing = True
        r.use_border = r.use_crop_to_border = False
        r.resolution_x, r.resolution_y = w, h
        r.image_settings.file_format = "PNG"
        r.image_settings.color_depth, r.image_settings.color_mode = "8", "RGB"
        r.image_settings.compression = 15
        r.filepath = saved
    require(np.isfinite(values).all() and np.all(values[:, :, 3] == 1.), target)
    area = values.reshape(dy, factor, dx, factor, 4).mean(axis=(1, 3))
    yy, xx = np.indices((dy, dx))
    rim = np.minimum(np.minimum(yy, dy-1-yy), np.minimum(xx, dx-1-xx))
    gain = record.get("weight", 1.)
    area[:, :, 3] = gain*np.clip(rim/(5.*w/1280.), 0., 1.)
    sensor.pixels.fill(0.)
    sensor.pixels[y:y+dy, x:x+dx] = area
    sensor.image.pixels.foreach_set(sensor.pixels.ravel())
    sensor.image.update()
    return dict(crop_xywh_bottom=[x, y, dx, dy], factor=factor, weight=gain, samples=count,
                sha256=sha(target), original=record["sha256"])
