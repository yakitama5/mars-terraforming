"""Block A: the Scene 1 match frame, the Sun reveal and the savanna pursuit."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Quaternion, Vector

from ..blender_common import add_light
from ..s02_grass import keep_below_lens
from ..s02_mammoth_motion import FIRST_STRIKE
from ..s02_performers import PURSUIT_LAYOUT, build_performers, runner_track
from ..s02_skies import (
    MARS_RADIUS, SUN_DIRECTION, build_clouds, frozen_endpoint, ignite_surface, ignition_corona,
    render_window, set_keys, set_look_keys, sky_transition,
)
from ..s02_terrain import (
    TRAVEL_YAW, build_landscape, direction, height, interpolate_rail as _at, smoothstep, stage, track,
)
from ..s02_timing import (
    GRASS_HOLD, MAMMOTH_CLEAR, MAMMOTH_ENTRY, PURSUE_FROM, SIDE_VIEW, TREMOR_START,
    look_frame, motion_frame, motion_keys, scene_frame, screen_frame,
)
from ..spec import FPS, SCENE_BY_ID, resolve_tripo_dir
from .s01_space_aurora_mars import build_scene as build_scene1

LANDSCAPE_VISIBLE_FROM = 76
# Begin with the tallest ridge below the image, then meet the original descent.
LANDSCAPE_REVEAL_OFFSET = (
    (1, (0, 0, -96)), (LANDSCAPE_VISIBLE_FROM, (0, 0, -96)),
    (97, (0, 0, 0)), (312, (0, 0, 0)),
)


def _camera_position(along, lateral, clearance):
    x, y = track(along, lateral)
    return stage(x, y, height(x, y) + clearance)


def _camera_rotation(yaw, pitch):
    azimuth, elevation = map(math.radians, (yaw, pitch))
    sight = direction(math.sin(azimuth) * math.cos(elevation),
                      math.cos(azimuth) * math.cos(elevation), math.sin(elevation))
    return sight.to_track_quat("-Z", "Y")


# Distance along the run, lateral offset, clearance, yaw, elevation, lens.
_DESCENT = (
    (1, 0.0, 0.0, 24.0, 0.0, 14.5, 37.4),
    (26, -0.04, -0.01, 24.0, -0.5, 14.4, 37.05),
    (32, -0.16, -0.04, 24.0, 0.0, 14.5, 36.83),
    (47, -0.64, -0.22, 23.97, 16.5, 15.0, 33.5),
    (69, -1.30, -0.46, 23.88, 14.9, 15.3, 31.0),
    (98, -2.70, -1.21, 22.8, 13.6, 16.4, 27.5),
    # Begin turning across the valley high above the grass. Share the turn
    # and fall across the descent, then ease both into the close-up.
    (113, -2.66, -1.40, 19.10, 10.8, 14.0, 25.35),
    (129, -2.40, -1.43, 13.10, 5.7, 10.9, 23.3),
    (144, -1.90, -1.03, 7.45, -2.4, 5.9, 23.96),
    (157, -1.30, -0.68, 3.75, -12.7, 0.0, 25.1),
    (170, -0.84, -0.37, 1.58, -23.9, -7.5, 26.36),
    (181, -0.69, -0.13, 0.63, -31.2, -11.9, 27.04),
    (187, -0.662, -0.084, 0.47, -33.3, -12.7, 27.18),
    (GRASS_HOLD, -0.66, -0.08, 0.410, -34.0, -12.9, 27.2),
)
_PASSAGE = (
    (MAMMOTH_ENTRY, *_DESCENT[-1][1:]),
    (317, -0.66, -0.22, 0.416, -33.1, -5.0, 24.0),
    (FIRST_STRIKE, -0.62, -0.12, 0.370, -30.4, 11.0, 17.2),
    (329, -0.56, 0.13, 0.333, -30.0, 22.5, 15.4),
    (337, -0.45, 0.17, 0.340, -30.8, 17.4, 16.4),
    (MAMMOTH_CLEAR, -0.29, 0.34, 0.435, -31.0, 5.8, 18.7),
    (362, -0.14, 0.26, 0.510, -31.0, 5.2, 19.7),
    (PURSUE_FROM, 0.17, -0.40, 0.590, TRAVEL_YAW + 2.0, 4.9, 20.5),
)


def _camera_pose(edit_frame):
    frame = motion_frame(edit_frame)
    route = _DESCENT if frame < MAMMOTH_ENTRY else _PASSAGE
    along, lateral, clearance, yaw, pitch, lens = (
        _at(tuple((point[0], point[i]) for point in route), frame) for i in range(1, 7)
    )
    hold = _camera_position(along, lateral, clearance)
    shoe_height = smoothstep(315, 321, frame) * (1.0 - smoothstep(324, 330, frame))
    hold.z += 0.18 * shoe_height
    rotation = _camera_rotation(yaw, pitch)
    # Follow the lead runner with the lens while leaving the clearing open
    # for the other two. Truck left once the last runner clears the camera.
    follow = _at(((PURSUE_FROM, 0.0), (398, 0.018), (404, 0.057), (413, 0.34),
                  (433, 0.93), (SIDE_VIEW, 1.0)), frame)
    pan = _at(((PURSUE_FROM, 0.0), (398, 0.065), (404, 0.11), (414, 0.40),
               (433, 0.93), (SIDE_VIEW, 1.0)), frame)
    if follow:
        lead = runner_track(edit_frame, *PURSUIT_LAYOUT[0])[0]
        group = sum(runner_track(edit_frame, *hunter)[0] for hunter in PURSUIT_LAYOUT) / len(PURSUIT_LAYOUT)
        open_view = smoothstep(SIDE_VIEW, 482, frame)
        # Keep the two trailing silhouettes apart as the view opens across
        # the meadow. Carry the lens along their route through the pullback.
        keep_spacing = smoothstep(446, 482, frame)
        beside = _camera_position(group - 0.63 - 2.05 * open_view + 2.65 * keep_spacing,
                                  -7.0 - 3.2 * open_view, 1.36 + 0.59 * open_view + 0.19 * keep_spacing)
        look_at = _camera_position(lead + 1.16 + 0.23 * open_view, 0.41, 1.28 + 0.04 * open_view)
        hold = hold.lerp(beside, follow)
        rotation = rotation.slerp((look_at - beside).to_track_quat("-Z", "Y"), pan)
        lens += follow * (4.3 - 1.7 * open_view)
    return hold, rotation, lens


def _ground_tremor(edit_frame, position, rotation, footfalls):
    # A sharp downstroke reads at twelve frames per second. The faster,
    # damped rebounds are keyed on the edit clock, even through the slow step.
    vertical = lateral = pitch = 0.0
    for contact, x, y in footfalls:
        motion = motion_frame(contact)
        age = (edit_frame - contact) / FPS
        if motion < TREMOR_START or not 0.0 <= age < 0.29:
            continue
        separation = (stage(x, y, 0.0).xy - position.xy).length
        approach = smoothstep(TREMOR_START, FIRST_STRIKE, motion)
        settle = 1.0 - smoothstep(FIRST_STRIKE + 2, MAMMOTH_CLEAR + 2, motion)
        strength = (0.014 + 0.074 * approach) * (0.83 + 0.17 / (1.0 + separation / 2.9)) * settle
        kick = -math.exp(-age * 10.8) * (1.0 - smoothstep(0.031, 0.075, age))
        rebound = 0.84 * math.sin(age * math.tau * 4.65) * math.exp(-age * 14.5) * smoothstep(0.035, 0.073, age)
        rattle = 0.34 * math.sin(age * math.tau * 10.2) * math.exp(-age * 19.2) * smoothstep(0.019, 0.046, age)
        vertical += strength * (kick + rebound + rattle)
        lateral += strength * (0.14 * rebound + 0.31 * rattle)
        pitch += strength * (0.15 * kick - 0.16 * rebound + 0.23 * rattle)
    right = rotation @ Vector((1.0, 0.0, 0.0))
    return Vector((0.0, 0.0, vertical)) + lateral * right, Quaternion((1, 0, 0), pitch)


def _strike_look(motion, position, rotation, lens, impact):
    # Keep the sole and the grass it meets in the image until the weight
    # settles. Then lead the eye up and through the legs.
    study = smoothstep(MAMMOTH_ENTRY, 319.6, motion) * (1.0 - smoothstep(324.1, 331.9, motion))
    if not study:
        return rotation, lens
    _, x, y = impact
    aim = stage(x - 0.08, y - 0.045, height(x, y) + 0.15)
    return rotation.slerp((aim - position).to_track_quat("-Z", "Y"), study), lens + study * (20.3 - lens)


def _approach_sole(motion, position, rotation):
    """Frame the near edge of the sole across the gap in the foreground stems."""
    opening = smoothstep(314.2, 319.0, motion) * (1.0 - smoothstep(322.8, 327.25, motion))
    right = rotation @ Vector((1, 0, 0))
    right.z = 0.0
    return position + opening * (Vector((0, 0, 0.105)) - 0.11 * right.normalized())


def _hold_footprint(motion, position, rotation, lens, impact):
    """Keep the grass and soil under the sole framed through the compression."""
    hold = smoothstep(316.0, 318.5, motion) * (1.0 - smoothstep(323.2, 326.7, motion))
    _, x, y = impact
    anchor = _camera_position(-0.626, -0.241, 0.660)
    target = stage(x - 0.08, y - 0.045, height(x, y) + 0.15)
    angle = (target - anchor).to_track_quat("-Z", "Y")
    return position.lerp(anchor, hold), rotation.slerp(angle, hold), lens + hold * (20.3 - lens)


def _underpass_drop(motion):
    """Ease the lens below the trailing guard hairs inside the stride."""
    return 0.125 * smoothstep(330, 336, motion) * (1.0 - smoothstep(343, 350, motion))


def _clear_the_foreleg(motion, rotation):
    """Slide into the gap after the hoof has settled, before lifting the lens."""
    clearance = smoothstep(323.18, 324.9, motion) * (1.0 - smoothstep(328.0, 333.5, motion))
    right = rotation @ Vector((1.0, 0.0, 0.0))
    right.z = 0.0
    return clearance * (-0.09 * right.normalized() + Vector((0.0, 0.0, -0.04)))


def _limit_pursuit_curve(owner, data_path, bound, value, *, start, blend):
    animation = owner.animation_data
    channels = (strip.channelbag(animation.action_slot) for layer in animation.action.layers for strip in layer.strips)
    curve = next(curve for bag in channels if bag is not None
                 for curve in bag.fcurves if curve.data_path == data_path)
    limit = curve.modifiers.new("LIMITS")
    setattr(limit, f"use_{bound}_y", True)
    setattr(limit, f"{bound}_y", value)
    limit.use_restricted_range = True
    limit.frame_start = scene_frame(start)
    limit.frame_end = scene_frame(312.0) + 1.0
    limit.blend_in = scene_frame(start + blend) - scene_frame(start)


def _set_camera_and_sun(scene, camera, camera_start, mars, lights, mammoth):
    _daylight, rake, softbox, earth, reflection, _dust, skin_light, hunter_rim = lights
    lens_width = camera.data.sensor_width
    lens_height = lens_width * scene.render.resolution_y / scene.render.resolution_x
    origin = mars.location.copy()
    distant_mars = origin.length
    dark_side_fill = bpy.data.objects.get("Fill_Mars_DarkSide_Local")
    fill_offset = dark_side_fill.location - origin if dark_side_fill is not None else None
    camera.name = "Block A • unbroken camera"
    set_look_keys(camera.data, "clip_start", ((1, 0.5), (28, 0.5), (117, 0.065), (144, 0.035)))
    set_keys(mars, "visible_shadow", motion_keys(((1, mars.visible_shadow), (74, False))))
    set_keys(mars, "visible_diffuse", motion_keys(((1, mars.visible_diffuse), (74, False))))
    render_window(mars, 1, round(screen_frame(69)))
    set_keys(camera.data.dof, "use_dof", motion_keys(((1, False), (143, True))))
    set_keys(camera.data.dof, "focus_distance", motion_keys((
        (1, 28.0), (143, 8.0), (157, 4.25), (169, 1.92), (179, 0.94), (185, 0.755),
        (GRASS_HOLD, 0.71), (MAMMOTH_ENTRY, 0.71),
        (318, 1.04), (FIRST_STRIKE, 1.30), (325, 1.33), (329, 0.88), (338, 1.36), (MAMMOTH_CLEAR, 3.4),
        (PURSUE_FROM, 1.45), (403, 2.3), (413, 3.8), (SIDE_VIEW, 7.7), (472, 11.9), (492, 13.0),
    )))
    set_keys(camera.data.dof, "aperture_fstop", motion_keys((
        (1, 7.1), (158, 6.5), (169, 5.4), (179, 3.98), (185, 3.62),
        (GRASS_HOLD, 3.5), (MAMMOTH_ENTRY, 3.5), (319, 8.9),
        (FIRST_STRIKE, 17.5), (322.45, 24.0), (324.9, 26.0), (329, 23.1),
        (339, 14.1), (PURSUE_FROM, 12.5),
        (SIDE_VIEW, 18.2), (492, 20.0),
    )))

    poses = []
    for frame in range(1, scene.frame_end + 1):
        motion = motion_frame(frame)
        pos, rotation, lens = _camera_pose(frame)
        match = smoothstep(1, 12, motion)
        position = camera_start[0].lerp(pos, match)
        rotation = camera_start[1].slerp(rotation, match)
        lens = camera_start[2] + match * (lens - camera_start[2])
        ground_rotation, ground_lens = rotation, lens
        close_position = _approach_sole(motion, position, rotation)
        rotation, lens = _strike_look(motion, close_position, rotation, lens, mammoth["near_hoof"])
        close_position, rotation, lens = _hold_footprint(motion, close_position, rotation, lens, mammoth["near_hoof"])
        displacement, shimmy = _ground_tremor(frame, position, rotation, mammoth["footfalls"])
        settled_rotation = rotation @ shimmy
        lens_rail = close_position + displacement + _clear_the_foreleg(motion, settled_rotation)
        camera.location = lens_rail - Vector((0, 0, _underpass_drop(motion)))
        camera.rotation_quaternion = settled_rotation
        camera.data.lens = lens
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_quaternion", frame=frame)
        camera.data.keyframe_insert("lens", frame=frame)
        poses.append((position, ground_rotation, ground_lens, ground_rotation @ Vector((0, 0, -1))))
        v = rotation @ Vector((0, 0, -1))
        f = look_frame(frame)
        if motion <= 69:
            # Hand the shrinking Mars over to a world-space Sun while the
            # surface becomes transparent. The celestial bearing stays fixed.
            reach = smoothstep(31, 51, motion)
            ray = origin.normalized().slerp(SUN_DIRECTION, reach)
            diameter = _at(((1, 0.887), (29, 0.887), (36, 0.75), (47, 0.47),
                            (56, 0.245), (64, 0.114), (69, 0.09)), motion)
            radius = math.sin(math.atan(diameter * lens_height / (2.0 * lens))) * distant_mars
            mars.location = origin if frame == 1 else ray * distant_mars
            mars.scale = (1.0 if frame == 1 else radius * ray.dot(v) / MARS_RADIUS,) * 3
            mars.keyframe_insert("location", frame=frame)
            mars.keyframe_insert("scale", frame=frame)
            if fill_offset is not None:
                dark_side_fill.location = mars.location + fill_offset
                dark_side_fill.keyframe_insert("location", frame=frame)
        if f >= 123:
            right = rotation @ Vector((1,0,0))
            forward = rotation @ Vector((0,0,-1))
            # The bounce is broad and cool. A separate, harder ray reveals the
            # edge of the coat, leather and skin from the sunward side.
            chase = smoothstep(198, 236, f)
            grazing = ((0.67-0.02*chase)*right + (1.06-0.26*chase)*forward
                       + Vector((0, 0, 0.61+0.43*chase))).normalized()
            run_rim = 0.55*smoothstep(215, 242, f)
            rim_direction = (0.62*right + 1.29*forward + Vector((0,0,0.81))).normalized()
            grazing = grazing.slerp(rim_direction, run_rim)
            arch_light = smoothstep(173, 181, f) * (1.0 - smoothstep(187, 196, f))
            grazing = grazing.slerp((rotation @ Vector((-0.54, 0.41, -1.22))).normalized(), arch_light)
            rake.rotation_mode = "QUATERNION"
            rake.rotation_quaternion = (-grazing).to_track_quat("-Z","Y")
            rake.keyframe_insert("rotation_quaternion", frame=frame)
            underpass = smoothstep(169, 177, f) * (1.0-smoothstep(189, 199, f))
            bounce_direction = ((0.89-1.63*underpass-0.11*chase)*right+(0.24-0.66*chase)*forward
                                + Vector((0, 0, 0.42-0.10*chase))).normalized()
            reflection.rotation_mode = "QUATERNION"
            reflection.rotation_quaternion = (-bounce_direction).to_track_quat("-Z","Y")
            reflection.keyframe_insert("rotation_quaternion",frame=frame)
            bounce = rotation @ Vector((-3.1,2.15,1.8))
            softbox.location = position + bounce
            softbox.rotation_mode = "QUATERNION"
            softbox.rotation_quaternion = (2.7*forward-bounce).to_track_quat("-Z","Y")
            softbox.keyframe_insert("location", frame=frame)
            softbox.keyframe_insert("rotation_quaternion", frame=frame)
            floor_bounce = Vector((-1.55, -0.26, 0.65)).lerp(Vector((-0.68, -0.45, 0.18)), arch_light)
            foot_fill = Vector((0.24, 0.78, -1.8)).lerp(Vector((0.12, 1.15, -1.80)), arch_light)
            ground = rotation @ floor_bounce
            lifted = rotation @ foot_fill
            earth.location = position + ground
            earth.rotation_quaternion = (lifted-ground).to_track_quat("-Z","Y")
            earth.keyframe_insert("location", frame=frame)
            earth.keyframe_insert("rotation_quaternion", frame=frame)
        if f >= 199:
            # Broad reflected light skimmed across exposed arms and shoulders.
            skin_ray = right + 0.34*forward + Vector((0,0,0.54))
            skin_light.rotation_mode = "QUATERNION"
            skin_light.rotation_quaternion = (-skin_ray).to_track_quat("-Z", "Y")
            skin_light.keyframe_insert("rotation_quaternion", frame=frame)
        if f >= 218:
            rim_ray = 1.38*forward + 0.64*right + Vector((0,0,0.55))
            hunter_rim.rotation_mode = "QUATERNION"
            hunter_rim.rotation_quaternion = (-rim_ray).to_track_quat("-Z","Y")
            hunter_rim.keyframe_insert("rotation_quaternion",frame=frame)
    entry, strike, clear = (round(screen_frame(f)) for f in (MAMMOTH_ENTRY, FIRST_STRIKE, MAMMOTH_CLEAR))
    return [pose[0] for pose in poses[entry - 1:clear]], poses[strike - 1]


def _day_lights(ridge_receivers, cloud_receivers, actors):
    sun = add_light("Savanna • warm sunlight", "SUN", SUN_DIRECTION * 1000.0,
                    energy=0.0,color=(1.0,0.86,0.65),target=(0,0,0),angle_deg=1.14)
    set_look_keys(sun.data, "energy", ((1, 0.0), (75, 0.0), (108, 4.75), (149, 5.45), (312, 5.85)))
    actors_collection = bpy.data.collections.new("Mammoth and hunters • light receivers")
    hunter_collection = bpy.data.collections.new("Hunters • skin and leather bounce receivers")
    for actor in actors:
        for mesh in actor["lit_meshes"]:
            actors_collection.objects.link(mesh)
    for hunter in actors[1:]:
        for mesh in hunter["meshes"]:
            hunter_collection.objects.link(mesh)
    impact = actors[0]["near_hoof"]
    close_pebbles = f"Earth clast 0.{impact[0]}." if impact is not None else None
    if impact is not None:
        near_fill = bpy.data.collections.new("Close footprint • soil bounce receivers")
        small_stones = bpy.data.collections.new("Close footprint • pebble bounce receivers")
        for obj in actors[0]["meshes"]:
            near_fill.objects.link(obj)
        for obj in bpy.data.objects:
            if obj.name.startswith(close_pebbles):
                small_stones.objects.link(obj)
            elif obj.name.startswith("Crushed grass • hoof rim") and int(obj.name.rsplit(" ", 1)[1]) > 42:
                near_fill.objects.link(obj)
        _, x, y = impact
        z = height(x, y)
        pad_fill = add_light("Hoof • pale light rebounding off the patch", "AREA", stage(x + 0.20, y - 0.76, z + 0.28),
                             energy=0.0, color=(1.0, 0.90, 0.71), target=stage(x, y, z + 0.11), size=0.74)
        pad_fill.light_linking.receiver_collection = near_fill
        pad_fill.data.specular_factor = 0.16
        set_keys(pad_fill.data, "energy", motion_keys((
            (314, 0.0), (319.3, 27.0), (320.9, 22.0), (322.1, 16.0), (324.1, 15.0), (329.0, 0.0),
        )))
        gravel_fill = add_light("Pebbles • soft ground bounce", "AREA", stage(x - 0.24, y - 0.56, z + 0.44),
                                energy=0.0, color=(1.0, 0.85, 0.68), target=stage(x, y - 0.24, z + 0.07), size=0.71)
        gravel_fill.light_linking.receiver_collection = small_stones
        gravel_fill.data.specular_factor = 0.0
        gravel_fill.data.use_shadow = False
        contact = impact[0]
        set_keys(gravel_fill.data, "energy", ((contact-1, 0.0), (contact+1, 6.2), (contact+10, 5.1), (contact+22, 0.0)))

    # Low-angle side light skims the erosion channels and exposed sandstone.
    cliff = add_light("Cliff faces • east light", "SUN", direction(0.74,-0.57,0.37),
                      energy=0.0,color=(1.0,0.85,0.62),target=(0,0,0),angle_deg=1.85)
    cliff.light_linking.receiver_collection = ridge_receivers
    set_look_keys(cliff.data, "energy", ((1, 0.0), (85, 0.0), (119, 5.41), (240, 4.31), (312, 4.44)))
    sunrise = add_light("East ridge • amber on exposed ledges", "SUN", direction(-0.64,-0.56,0.32),
                        energy=0.0,color=(1.0,0.79,0.49),target=(0,0,0),angle_deg=4.8)
    sunrise.light_linking.receiver_collection = ridge_receivers
    set_look_keys(sunrise.data,"energy",((1,0.0),(83,0.0),(119,2.14),(157,0.62),(223,1.25),(277,1.69),(300,1.93),(312,2.03)))
    stone_fill = add_light("Cliff gullies • blue sky", "SUN", direction(-0.53,-0.42,0.45),
                          energy=0.0,color=(0.47,0.66,1.0),target=(0,0,0),angle_deg=23.0)
    stone_fill.light_linking.receiver_collection = ridge_receivers
    set_look_keys(stone_fill.data,"energy",((1,0.0),(90,0.0),(119,0.61),(312,0.74)))
    eastern_fill = add_light("Pursuit • soft sunlight across the eastern ridges", "SUN",
                             direction(-0.64,0.39,0.47), energy=0.0, color=(0.93,0.82,0.67),
                             target=(0,0,0), angle_deg=33.0)
    eastern_fill.light_linking.receiver_collection = ridge_receivers
    eastern_fill.data.use_shadow = False
    set_look_keys(eastern_fill.data, "energy", ((1,0.0),(214,0.0),(252,0.48),(285,1.4),(312,1.5)))
    amber_faces = bpy.data.collections.new("Eastern sandstone • sunlit walls")
    for name in ("East • layered sandstone escarpment", "East • eroded amber shelves"):
        amber_faces.objects.link(bpy.data.objects[name])
    shale_light = add_light("Eastern sandstone • light on the exposed faces", "SUN",
                            direction(-0.76, -0.62, 0.38), energy=0.0, color=(1.0,0.76,0.48),
                            target=(0,0,0), angle_deg=6.0)
    shale_light.light_linking.receiver_collection = amber_faces
    set_look_keys(shale_light.data, "energy", ((1,0.0),(218,0.0),(251,0.30),(288,3.4),(312,3.62)))

    cloud_glow = add_light("Clouds • honey light along the edges", "SUN", direction(-0.39,-0.64,0.64),
                           energy=0.0,color=(1.0,0.82,0.55),target=(0,0,0),angle_deg=6.5)
    cloud_glow.light_linking.receiver_collection = cloud_receivers
    set_look_keys(cloud_glow.data, "energy", (
        (1, 0.0), (81, 0.0), (115, 7.9), (121, 7.6), (150, 4.30), (240, 4.94), (312, 4.99),
    ))

    rake = add_light("Actors • sunlight along the coat and shoulder", "SUN", direction(0.86,0.55,0.36),
                     energy=0.0,color=(1.0,0.84,0.56),target=(0,0,0),angle_deg=1.2)
    rake.light_linking.receiver_collection = actors_collection
    set_look_keys(rake.data, "energy", (
        (1, 0.0), (124, 0.0), (150, 3.8), (178, 8.7), (219, 10.8), (242, 14.6), (302, 13.9), (312, 13.9),
    ))
    set_look_keys(rake.data, "color", ((1, (1.0,0.84,0.56)), (176, (1.0,0.73,0.39)),
                                   (189, (1.0,0.72,0.40)), (221, (1.0,0.81,0.52)), (242, (1.0,0.76,0.39)), (312, (1.0,0.77,0.43))))
    set_look_keys(rake.data, "angle", tuple((frame, math.radians(degrees)) for frame, degrees in (
        (1, 1.2), (162, 1.8), (175, 4.6), (185, 7.2), (195, 4.1), (235, 3.8), (312, 3.8),
    )))
    softbox = add_light("Actors • skylight reflected between the shadows", "AREA", stage(0.5,-3.6,2.3),
                        energy=0.0,color=(0.69,0.78,1.0),target=stage(0,1,0.8),size=5.9)
    softbox.light_linking.receiver_collection = actors_collection
    set_look_keys(softbox.data, "energy", ((1, 0.0), (124, 0.0), (152, 224.0), (180, 119.0), (209, 121.0), (240, 102.0), (312, 127.0)))
    set_look_keys(softbox.data, "color", ((1, (0.69, 0.78, 1.0)), (163, (0.69, 0.78, 1.0)),
                                     (178, (1.0, 0.86, 0.63)), (190, (1.0, 0.88, 0.68)),
                                     (215, (0.82, 0.87, 1.0)), (238, (0.85, 0.89, 1.0))))
    earth = add_light("Under the mammoth • reflected straw and soil", "AREA", stage(-1.65,-1.02,0.38),
                      energy=0.0,color=(1.0,0.84,0.63),target=stage(-0.81,0.98,1.10),size=3.3)
    earth.light_linking.receiver_collection = actors_collection
    earth.data.use_shadow = False
    earth.data.specular_factor = 0.23
    set_look_keys(earth.data, "energy", (
        (1, 0.0), (143, 0.0), (160, 42.0), (175, 183.0), (180, 297.0), (182, 303.0),
        (185, 322.0), (191, 178.0), (207, 0.0),
    ))
    sky_fill = add_light("Actors • open shade fill", "SUN", direction(-0.73,-0.31,0.57),
                         energy=0.0,color=(0.72,0.84,1.0),target=(0,0,0),angle_deg=26.0)
    sky_fill.light_linking.receiver_collection = actors_collection
    set_look_keys(sky_fill.data, "energy", ((1, 0.0), (133, 0.0), (167, 0.49), (182, 0.35), (238, 0.57), (312, 0.42)))
    dust_receivers = bpy.data.collections.new("Footfalls • raking light receivers")
    for obj in bpy.data.objects:
        if obj.name.startswith(("Contact plume ", "Earth clast ")):
            if close_pebbles is None or not obj.name.startswith(close_pebbles):
                dust_receivers.objects.link(obj)
    dust_light = add_light("Dust • warm light below the runners", "SUN", SUN_DIRECTION,
                           energy=0.0,color=(1.0,0.70,0.37),target=(0,0,0),angle_deg=3.2)
    dust_light.light_linking.receiver_collection = dust_receivers
    set_look_keys(dust_light.data, "energy", (
        (1, 0.0), (141, 0.0), (170, 2.85), (179, 4.12), (219, 6.12), (237, 8.92), (278, 8.51), (312, 8.67),
    ))
    set_look_keys(dust_light.data, "color", ((1, (1.0, 0.79, 0.39)), (202, (1.0, 0.83, 0.49)),
                                       (240, (1.0, 0.75, 0.35)), (312, (1.0, 0.79, 0.42))))
    grass_sidelight = add_light("Grass • low warm light across seed heads", "SUN", direction(0.71,0.31,0.39),
                               energy=0.0,color=(1.0,0.87,0.61),target=(0,0,0),angle_deg=3.8)
    grasses = bpy.data.collections.new("Seed heads • side light receivers")
    for obj in bpy.data.objects:
        if "field layer" in obj.name or obj.name.startswith("Crushed grass • hoof rim"):
            grasses.objects.link(obj)
    grass_sidelight.light_linking.receiver_collection = grasses
    set_look_keys(grass_sidelight.data, "energy", (
        (1, 0.0), (102, 0.0), (119, 5.93), (138, 2.90), (160, 2.32), (175, 2.63), (240, 5.63),
        (300, 6.9), (312, 7.05),
    ))
    set_look_keys(grass_sidelight.data, "color", (
        (1, (1.0, 0.87, 0.61)), (119, (1.0, 0.73, 0.35)),
        (148, (1.0, 0.87, 0.61)), (246, (1.0, 0.88, 0.59)), (312, (1.0, 0.85, 0.56)),
    ))
    _limit_pursuit_curve(grass_sidelight.data,"energy","max",4.89,start=255.0,blend=27.0)
    basin_light = add_light("Valley floor • first morning highlights", "SUN", direction(-0.53,0.36,0.49),
                            energy=0.0,color=(1.0,0.84,0.60),target=(0,0,0),angle_deg=12.0)
    meadow_receivers = bpy.data.collections.new("Valley floor • early sun receivers")
    meadow_receivers.objects.link(bpy.data.objects["Serengeti basin • continuous eroded floor"])
    for obj in grasses.objects:
        meadow_receivers.objects.link(obj)
    basin_light.light_linking.receiver_collection = meadow_receivers
    set_look_keys(basin_light.data, "energy", ((1, 0.0), (104, 0.0), (119, 2.55), (143, 0.0), (312, 0.0)))
    straw_glint = add_light("Under the mammoth • slant light on the grass", "SUN", direction(0.86,0.55,0.31),
                            energy=0.0,color=(1.0,0.79,0.40),target=(0,0,0),angle_deg=9.5)
    straw_glint.light_linking.receiver_collection = grasses
    straw_glint.data.use_shadow = False
    set_look_keys(straw_glint.data,"energy",((1,0.0),(142,0.0),(161,0.65),(167,1.83),(175,2.11),(182,2.38),(196,0.0),(312,0.0)))
    seed_rim = add_light("Pursuit • low amber through the seed heads", "SUN", direction(0.57,0.64,0.22),
                         energy=0.0,color=(1.0,0.71,0.35),target=(0,0,0),angle_deg=13.0)
    seed_rim.light_linking.receiver_collection = grasses
    seed_rim.data.specular_factor = 0.48
    set_look_keys(seed_rim.data, "energy", ((1,0.0),(214,0.0),(243,0.95),(279,2.15),(312,2.42)))
    cool_turf = add_light("Pursuit • open skylight beneath the grass shadows", "SUN", direction(-0.76,0.12,0.57),
                          energy=0.0,color=(0.65,0.81,1.0),target=(0,0,0),angle_deg=37.0)
    cool_turf.light_linking.receiver_collection=grasses
    cool_turf.data.specular_factor=0.09
    set_look_keys(cool_turf.data,"energy",((1,0.0),(249,0.0),(278,0.67),(312,0.84)))
    reflection = add_light("Actors • warmer ground and shoulder bounce", "SUN", direction(0.91,-0.17,0.38),
                           energy=0.0,color=(1.0,0.86,0.65),target=(0,0,0),angle_deg=18.0)
    reflection.light_linking.receiver_collection = actors_collection
    set_look_keys(reflection.data, "energy", ((1, 0.0), (134, 0.0), (162, 0.32), (175, 0.79),
                                         (183, 1.28), (199, 0.47), (225, 1.20), (240, 1.87),
                                         (252, 2.05), (312, 2.19)))
    skin_light = add_light("Hunters • warm reflected light on exposed arms", "SUN", direction(0.9,-0.15,0.37),
                           energy=0.0,color=(1.0,0.83,0.61),target=(0,0,0),angle_deg=5.8)
    skin_light.light_linking.receiver_collection = hunter_collection
    skin_light.data.diffuse_factor = 0.70
    skin_light.data.specular_factor = 1.30
    set_look_keys(skin_light.data, "energy", ((1, 0.0), (199, 0.0), (219, 2.56), (242, 4.71), (274, 2.98), (312, 2.84)))
    rim_receivers = bpy.data.collections.new("Hunters • hair and clothing in backlight")
    for hunter in actors[1:]:
        for obj in hunter["lit_meshes"]:
            if not obj.name.startswith("Spear"):
                rim_receivers.objects.link(obj)
    hunter_rim = add_light("Hunters • thin amber fringe across shoulder and hair", "SUN", direction(0.64,0.72,0.42),
                           energy=0.0,color=(1.0,0.74,0.40),target=(0,0,0),angle_deg=3.7)
    hunter_rim.light_linking.receiver_collection = rim_receivers
    hunter_rim.data.diffuse_factor = 0.56
    hunter_rim.data.specular_factor = 1.54
    set_look_keys(hunter_rim.data,"energy",((1,0.0),(218,0.0),(243,2.4),(270,4.1),(297,6.5),(312,6.5)))
    # Sunlit straw bounces a broad, lower amber fill onto the performers.
    straw_bounce = add_light("Pursuit • amber bounced off the meadow", "SUN", direction(0.46,-0.74,-0.39),
                             energy=0.0,color=(1.0,0.73,0.43),target=(0,0,0),angle_deg=49.0)
    straw_bounce.light_linking.receiver_collection = actors_collection
    straw_bounce.data.use_shadow = False
    straw_bounce.data.specular_factor = 0.16
    set_look_keys(straw_bounce.data, "energy", ((1, 0.0), (202, 0.0), (223, 0.54), (246, 2.14),
                                         (270, 1.10), (298, 1.82), (312, 1.77)))
    mammoth = actors[0]
    under_coat = bpy.data.collections.new("Mammoth • meadow reflection receivers")
    for mesh in mammoth["lit_meshes"]:
        under_coat.objects.link(mesh)
    ground_glow = add_light("Pursuit • meadow bounce under the belly", "AREA", direction(2.27,-1.82,0.18),
                             energy=0.0,color=(1.0,0.71,0.40),target=direction(0.08,0.25,0.96),size=3.75)
    ground_glow.light_linking.receiver_collection = under_coat
    ground_glow.data.use_shadow = False
    ground_glow.data.specular_factor = 0.20
    follow = ground_glow.constraints.new("COPY_LOCATION")
    follow.target = mammoth["root"]
    follow.use_offset = True
    set_look_keys(ground_glow.data, "energy", ((1, 0.0), (201, 0.0), (223, 69.0), (242, 388.0),
                                        (254, 372.0), (278, 282.0), (298, 344.0), (312, 349.0)))
    cheek = add_light("Mammoth • reflected light across the cheek and tusks", "AREA",
                      direction(*track(3.8, -5.6), 3.1), energy=0.0, color=(1.0,0.82,0.61),
                      target=direction(*track(1.7, 0.0), 2.0),size=5.8)
    cheek.light_linking.receiver_collection = under_coat
    cheek.data.specular_factor = 0.27
    follow = cheek.constraints.new("COPY_LOCATION")
    follow.target = mammoth["root"]
    follow.use_offset = True
    set_look_keys(cheek.data, "energy", ((1,0.0),(214,0.0),(249,145.0),(282,388.0),(312,420.0)))
    return sun, rake, softbox, earth, reflection, dust_light, skin_light, hunter_rim


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None, extend_frames: int = 0) -> dict[str, Any]:
    archive = resolve_tripo_dir(tripo_dir)
    predecessor, camera_start = frozen_endpoint(scene, build_scene1, archive, previs_root)
    scene.frame_start = 1
    scene.frame_end = SCENE_BY_ID["s02_mars_sun_savanna"].num_frames + extend_frames
    camera, body = predecessor["camera"], predecessor["mars"]["object"]
    ignite_surface(predecessor["mars"], camera_start[1])
    ignition_corona(body, camera_start[1])
    sky_transition(scene, previs_root)
    cloud_receivers = build_clouds(previs_root)
    actors = build_performers(scene, archive, previs_root)
    landscape = bpy.data.objects.new("Savanna • reveal below the horizon", None)
    scene.collection.objects.link(landscape)
    scenery, ridges = build_landscape(
        archive, previs_root, hoof_impacts=actors[0]["footfalls"], near_hoof=actors[0]["near_hoof"],
    )
    for obj in scenery:
        obj.parent = landscape
        render_window(obj, scene_frame(LANDSCAPE_VISIBLE_FROM))
    set_look_keys(landscape, "location", (
        (1, (0, 0, -360)), (68, (0, 0, -245)), (91, (0, 0, -104)),
        (109, (0, 0, -34)), (119, (0, 0, -1.4)), (126, (0, 0, 0)), (312, (0, 0, 0)),
    ))
    set_look_keys(landscape, "delta_location", LANDSCAPE_REVEAL_OFFSET)
    lights = _day_lights(ridges, cloud_receivers, actors)
    camera_path, strike = _set_camera_and_sun(scene, camera, camera_start, body, lights, actors[0])
    keep_below_lens(camera_path, strike)
    scene.cycles.volume_bounces = 2
    scene.cycles.volume_step_rate = 1.24
    scene.cycles.sample_clamp_direct = 13.0
    scene.cycles.sample_clamp_indirect = 6.0
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = True
    set_look_keys(scene.render, "motion_blur_shutter", (
        (1,0.0),(124,0.0),(152,0.052),(167,0.025),(173,0.045),(179,0.036),(181,0.027),
        (182,0.028),(185,0.054),(187,0.079),
        (189,0.082),(198,0.077),(215,0.105),(225,0.117),(242,0.127),(248,0.134),
        (271,0.151),(302,0.143),(312,0.145),
    ))
    scene.frame_set(1)
    return {
        "camera": camera,
        "mars": predecessor["mars"],
        "mammoth": actors[0],
        "hunters": actors[1:],
        "lights": lights,
        "landscape": landscape,
        "ridges": ridges,
        "clouds": cloud_receivers,
    }
