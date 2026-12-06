"""Actual Drakensberg elevations staged in the distant savanna basin."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Vector, noise

from .s02_skies import mix_colors, socket_look_keys, vector_node
from .spec import TRIPO_ASSETS, resolve_texture
from .s02_terrain import (
    direction, distance_haze, height, map_texture, math_node, mesh_object, noise_texture, pbr,
    ramp_texture, smoothstep, stage,
)


def _scan(tree, coords, key, previs_root, linear=False):
    path = resolve_texture(key, previs_root)
    if path is None:
        raise FileNotFoundError(f"Missing a Scene 2 rock map: {key}")
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(path), check_existing=True)
    if linear:
        node.image.colorspace_settings.name = "Non-Color"
    node.projection = "BOX"
    node.projection_blend = 0.27
    tree.links.new(coords,node.inputs["Vector"])
    return node.outputs[0]


def _rock_material(name, air_range, air_tint, previs_root, *, surface_tint=(1.0, 1.0, 1.0), pursuit_tint=None):
    material, tree, stone = pbr(name)
    coord = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    normal = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo.outputs["Normal"], normal.inputs[0])
    z = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo.outputs["Position"], z.inputs[0])

    disarray = noise_texture(tree, coord, 0.025, 3.5, 0.68)
    warp = vector_node(tree,"SCALE",disarray.outputs["Color"],8.1)
    drift = vector_node(tree,"ADD",coord,warp)
    walls_uv = vector_node(tree,"MULTIPLY",drift,(0.047,0.049,0.073))
    shelves_uv = vector_node(tree,"MULTIPLY",coord,(0.032,0.033,0.057))
    weathered = _scan(tree,walls_uv,"s02_rock_face_color",previs_root)
    soil = _scan(tree,shelves_uv,"s02_rocky_terrain_color",previs_root)
    relief = _scan(tree,walls_uv,"s02_rock_face_relief",previs_root,linear=True)
    rough_ao = _scan(tree,walls_uv,"s02_rock_face_arm",previs_root,linear=True)
    shelf_relief = _scan(tree,shelves_uv,"s02_rocky_terrain_relief",previs_root,linear=True)
    channels = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(rough_ao,channels.inputs[0])
    tree.links.new(channels.outputs["Green"],stone.inputs["Roughness"])

    strata_coord = vector_node(tree,"MULTIPLY",drift,(0.043,0.039,0.21))
    seams = noise_texture(tree,strata_coord,1.51,3.5,0.70)
    seams.inputs["Distortion"].default_value = 1.34
    deposits = noise_texture(tree,coord,0.052,4.0,0.70)
    iron = math_node(tree,"ADD",math_node(tree,"MULTIPLY",seams.outputs["Fac"],0.55),
                    math_node(tree,"MULTIPLY",deposits.outputs["Fac"],0.45))
    minerals = ramp_texture(tree, iron, (
        (0.15, (0.16, 0.19, 0.24)), (0.37, (0.34, 0.31, 0.28)), (0.52, (0.86, 0.67, 0.49)),
        (0.66, (1.36, 1.00, 0.66)), (0.83, (1.63, 1.19, 0.74)),
    ))
    cliff = mix_colors(tree,"MULTIPLY",0.82,weathered,minerals)
    cliff = mix_colors(tree,"MULTIPLY",0.37,cliff,channels.outputs["Red"])
    scrub_tone = ramp_texture(tree,deposits.outputs["Fac"],(
        (0.19,(0.10,0.21,0.23)), (0.35,(0.26,0.43,0.32)),
        (0.53,(0.47,0.65,0.35)), (0.71,(0.89,0.83,0.44)),
    ))
    grassy = mix_colors(tree,"MULTIPLY",0.80,soil,scrub_tone)
    shelves = map_texture(tree,normal.outputs["Z"],0.40,0.89)
    # Compact oxidized bands sit on the more exposed faces. The cool joins
    # between ledges also stay legible underneath atmospheric scatter.
    exposed = math_node(tree,"SUBTRACT",1.0,map_texture(tree,normal.outputs["Z"],0.49,0.93))
    layers = map_texture(tree,seams.outputs["Fac"],0.43,0.70)
    high_rock = map_texture(tree,z.outputs["Z"],9.0,53.0)
    deposits = map_texture(tree,deposits.outputs["Fac"],0.31,0.61)
    sunbaked = math_node(tree,"MULTIPLY",exposed,math_node(tree,"MULTIPLY",high_rock,deposits))
    ledge = math_node(tree,"MULTIPLY",sunbaked,layers)
    incidence = vector_node(tree, "DOT_PRODUCT", geo.outputs["Normal"], direction(0.74, -0.57, 0.37))
    direct = map_texture(tree, incidence, -0.16, 0.56)
    cold_wall = math_node(tree, "MULTIPLY", exposed, math_node(tree, "SUBTRACT", 1.0, direct))
    cliff = mix_colors(tree, "MULTIPLY", cold_wall, cliff, (0.36, 0.57, 0.94, 1.0))
    cliff = mix_colors(tree, "MIX", math_node(tree,"MULTIPLY",cold_wall,0.61),
                       cliff, (0.048, 0.092, 0.160, 1.0))
    lit_ledge = math_node(tree, "SQRT", math_node(tree, "MULTIPLY", ledge, direct), 0.0)
    sunlit_wall = math_node(tree, "MULTIPLY", direct, math_node(tree, "MULTIPLY", exposed, high_rock))
    iron_in_sun = math_node(tree, "ADD", math_node(tree, "MULTIPLY", lit_ledge, 0.79),
                            math_node(tree, "MULTIPLY", sunlit_wall, 0.36))
    oxidized = ramp_texture(tree, seams.outputs["Fac"], (
        (0.18, (0.097, 0.065, 0.050)), (0.40, (0.247, 0.142, 0.075)),
        (0.63, (0.524, 0.281, 0.100)), (0.82, (0.590, 0.374, 0.160)),
    ))
    cliff = mix_colors(tree, "MIX", iron_in_sun, cliff, oxidized)
    color = mix_colors(tree,"MIX",shelves,cliff,grassy)
    color = mix_colors(tree, "MULTIPLY", 1.0, color, (*surface_tint, 1.0))
    pursuit = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit, ((1,0.0),(214,0.0),(244,0.46),(292,1.0),(312,1.0)))
    weathering = noise_texture(tree, drift, 0.095, 5.6, 0.73)
    drainage = ramp_texture(tree, weathering.outputs["Fac"], (
        (0.18,(0.29,0.34,0.38)),(0.40,(0.54,0.58,0.47)),
        (0.60,(1.12,0.99,0.67)),(0.78,(1.57,1.27,0.87)),
    ))
    weathered_gain = math_node(tree, "MULTIPLY", pursuit, 0.76)
    color = mix_colors(tree, "MULTIPLY", weathered_gain, color, drainage)
    if pursuit_tint is not None:
        color = mix_colors(tree, "MULTIPLY", pursuit, color, (*pursuit_tint,1.0))
    tree.links.new(color,stone.inputs["Base Color"])
    relief = math_node(tree,"ADD",relief,math_node(tree,"MULTIPLY",seams.outputs["Fac"],0.31))
    detail = mix_colors(tree,"MIX",shelves,relief,shelf_relief)
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 1.08
    bump.inputs["Strength"].default_value = 0.77
    tree.links.new(detail,bump.inputs["Height"])
    tree.links.new(bump.outputs[0],stone.inputs["Normal"])

    distance = tree.nodes.new("ShaderNodeCameraData").outputs["View Distance"]
    depth = map_texture(tree,distance,*air_range)
    hollow = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, z.outputs["Z"], -21.2, 19.0))
    fog_pockets = map_texture(tree, disarray.outputs["Fac"], 0.14, 0.75)
    fog_pockets = math_node(tree, "ADD", 0.09, math_node(tree, "MULTIPLY", fog_pockets, 0.42))
    ground_fog = math_node(tree, "MULTIPLY", hollow, fog_pockets)
    air = math_node(tree, "MULTIPLY", depth, math_node(tree, "ADD", 0.72, ground_fog))
    sunlight = math_node(tree, "ADD", math_node(tree, "MULTIPLY", lit_ledge, 0.35),
                         math_node(tree, "MULTIPLY", sunlit_wall, 0.22))
    air = math_node(tree, "MULTIPLY", air, math_node(tree, "SUBTRACT", 1.0, sunlight))
    nearby = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, distance, 475.0, 1090.0))
    clear_slope = math_node(tree, "MULTIPLY", nearby, math_node(tree, "MULTIPLY", pursuit, 0.47))
    air = math_node(tree, "MULTIPLY", air, math_node(tree, "SUBTRACT", 1.0, clear_slope))
    if pursuit_tint is not None:
        air = math_node(tree,"MULTIPLY",air,math_node(tree,"SUBTRACT",1.0,math_node(tree,"MULTIPLY",pursuit,0.24)))
    scatter = tree.nodes.new("ShaderNodeEmission")
    sky_light = mix_colors(tree, "MIX", ground_fog, (*air_tint, 1.0), (0.46, 0.39, 0.31, 1.0))
    tree.links.new(sky_light,scatter.inputs["Color"])
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(air,mix.inputs[0])
    tree.links.new(stone.outputs[0],mix.inputs[1])
    tree.links.new(scatter.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes.get("Material Output").inputs["Surface"])
    return material


def _terrain_array(key, previs_root):
    path = resolve_texture(key, previs_root)
    if path is None:
        raise FileNotFoundError(f"Missing Scene 2 elevation map {key}")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    data = np.empty(w*h*4, dtype=np.float32)
    img.pixels.foreach_get(data)
    return data.reshape((h,w,4))[:, :, 0].copy()


def _mount(name, elevation, angle, lateral, near, width, length, tall, mat):
    ny, nx = elevation.shape
    alpha = math.radians(angle)
    ss, cc = math.sin(alpha), math.cos(alpha)
    verts = []
    for j, row in enumerate(elevation):
        v = j/(ny-1)
        d = near + length*v
        shoulder = smoothstep(0, 0.16, v) * (1.0-smoothstep(0.82, 1, v))
        for i, value in enumerate(row):
            u = i/(nx-1)
            x = (u-0.5)*width + lateral
            xw, yw = x*cc+d*ss, -x*ss+d*cc
            lip = shoulder * smoothstep(0.0,0.11,u) * (1.0-smoothstep(0.89,1.0,u))
            z = height(xw,yw)-1.45-8.4*(1.0-lip)**2+0.68*lip+lip*(tall*float(value)**1.04)
            verts.append(stage(xw,yw,z))
    faces = [(i, i+1, i+nx+1, i+nx) for i in range(nx*(ny-1)) if i%nx!=nx-1]
    obj = mesh_object(name,verts,faces,mat)
    obj.data.polygons.foreach_set("use_smooth",[True]*len(faces))


def _landmark_bluff(name, elevation, angle, distance, width, length, peak, material):
    ny, nx = elevation.shape
    sn, cs = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    vertices = []
    # A broad tableland with unequal shelves and ravines descending into its
    # lower eastern spur. The sampled rock relief roughens the full surface.
    for j,row in enumerate(elevation):
        v = j/(ny-1)
        d = distance+length*(v-0.5)
        for i,h in enumerate(row):
            u = i/(nx-1)
            x = width*(u-0.5)
            boundary = noise.fractal(Vector((u*5.7,v*5.8,28.7)),1.03,2.2,3)
            erosion = noise.fractal(Vector((u*23.0,v*6.3,4.0)),1.05,2.06,4)
            spur = math.sin(19.4*u+1.6*boundary)*0.053 + erosion*0.044
            jog = v + boundary*0.115 + spur + (u-0.5)*0.20
            shelves = 0.32*smoothstep(0.02,0.43,jog) + 0.29*smoothstep(0.395,0.53,jog)
            shelves += 0.39*smoothstep(0.52,0.64,jog)
            shelves *= 1.0-smoothstep(0.74,0.994,jog)
            profile = (smoothstep(0.00,0.31,u+spur) *
                       (1.0-smoothstep(0.63,0.995,u+0.45*spur)))
            crest = (0.93 + 0.094*smoothstep(0.31,0.42,u)
                     - 0.19*smoothstep(0.56,0.76,u) + 0.033*math.sin(15.0*u + boundary))
            flank = shelves*profile
            xw,yw = x*cs+d*sn, -x*sn+d*cs
            z = height(xw,yw)-1.62-8.1*(1.0-flank)**2+0.57*flank
            rim = smoothstep(0.67,0.91,flank)
            surface = crest+(0.40-0.27*rim)*float(h)+(0.175-0.092*rim)*erosion+0.061*boundary
            z += peak*flank*surface
            vertices.append(stage(xw,yw,z))
    polygons = [(i,i+1,i+1+nx,i+nx) for i in range(nx*(ny-1)) if i%nx!=nx-1]
    obj = mesh_object(name,vertices,polygons,material)
    obj.data.polygons.foreach_set("use_smooth",[True]*len(polygons))


def _sandstone_shelves(tripo_dir):
    path = tripo_dir / TRIPO_ASSETS["s02_sandstone_shelves"]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [obj for obj in bpy.data.objects if obj not in before and obj.type == "MESH"]
    if len(meshes) != 1:
        raise ValueError(f"Expected a single rock outcrop in {path.name}")
    rock = meshes[0]
    rock.name = "Tripo • sandstone shelves in the western foothills"
    x, y = 164.0, 668.0
    # Sit the slab down into the eroded slope, with only the exposed upper
    # seams catching the light. The main massif uses the sampled elevation mesh.
    rock.location = stage(x, y, height(x, y) + 4.3)
    rock.rotation_euler.z = math.radians(29.0)
    rock.scale = (295.0, 320.0, 126.0)
    for material in rock.data.materials:
        tree = material.node_tree
        stone = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
        albedo = stone.inputs["Base Color"]
        shade = mix_colors(tree, "MULTIPLY", 1.0, albedo.links[0].from_socket, (0.72, 0.78, 0.84, 1.0))
        tree.links.new(shade, albedo)
        distance_haze(tree, stone.outputs[0], 170.0, 1160.0, (0.235, 0.335, 0.49), 0.87)


def escarpments(previs_root, tripo_dir):
    before = set(bpy.data.objects)
    tugela = _terrain_array("s02_tugela_relief", previs_root)
    draken = _terrain_array("s02_draken_relief", previs_root)
    rock = _rock_material("Weathered sandstone and brush", (205.0, 1560.0), (0.108, 0.224, 0.451), previs_root)
    tableland = _rock_material("Sandstone crowns in sunlight", (350.0, 1590.0), (0.123, 0.246, 0.441), previs_root,
                              surface_tint=(0.82, 0.91, 0.97))
    distant = _rock_material("Blue air on distant cliffs", (175.0, 1460.0), (0.187, 0.333, 0.603),
                            previs_root, surface_tint=(0.28, 0.46, 0.74))
    foothill = _rock_material("Muted scrub across the low saddles", (130.0, 900.0), (0.23, 0.35, 0.51), previs_root)
    eastern_foothill = _rock_material("Ochre eastern shelves above the acacias", (130.0,900.0),
                                       (0.23,0.35,0.51), previs_root, pursuit_tint=(0.81,0.72,0.48))
    shaded_slope = _rock_material("Slate and olive in the western folds", (140.0, 1120.0),
                                 (0.074, 0.166, 0.317), previs_root, surface_tint=(0.30, 0.54, 0.74))
    talus = _rock_material("Weathered olive talus beneath the escarpment", (225.0, 1140.0),
                           (0.122, 0.232, 0.364), previs_root, surface_tint=(0.49, 0.69, 0.66))
    low_folds = _rock_material("Hazy folds above the grass", (74.0, 740.0),
                               (0.173, 0.264, 0.369), previs_root, surface_tint=(0.48, 0.70, 0.69))
    for name, raster, angle, offset, near, span, length, height_max, mat in (
        ("Blue range beyond the eastern face", tugela[::3,::-3], 39, 155, 1790, 2200, 850, 211, distant),
        ("Northern grey-blue range",draken[::3,::3],-3,-48,1140,2080,920,143,distant),
        ("Northern range behind the sandstone",tugela[::-3,::3],19,263,1530,2820,986,161,distant),
        ("Eastern crest behind the basin", draken[::2,::2], 74, -172, 980, 1570, 690, 69, rock),
        ("Northwest backslope",tugela[::3,::3],-26,-278,1320,2300,1150,151,distant),
        ("Southern cliff towers",draken[::2,::-2],144,51,498,1190,618,64,rock),
        ("Southwest ranges",tugela[::3,::3],189,53,1290,1750,870,139,distant),
        ("Near foothills through the acacias", tugela[::3,::-3], -91, -44, 610, 1220, 590, 41, rock),
        ("Western skyline above the running valley", tugela[::2,::-2], -51, 12, 721, 1080, 546, 133, shaded_slope),
        ("Western saddle between the acacias and skyline", draken[::-3,::3], -40, 23, 382, 626, 411, 50, low_folds),
        ("Ochre talus at the valley head", draken[::2,::2], 28, -138, 398, 795, 292, 16.8, foothill),
        ("Blue western range behind the valley", tugela[::3,::-3], -9, -97, 1410, 1970, 729, 220, distant),
        ("Sloped western terraces in open shade", draken[::2,::-2], 1, -143, 656, 948, 352, 60, shaded_slope),
        ("North basin • intermediate ridge", tugela[::2,::2], 17, -81, 798, 754, 296, 77, shaded_slope),
        ("Central • green talus and eroded gullies", draken[::-2,::2], 34.0, 108, 720, 1174, 496, 57.5, talus),
        ("Slate foothills below the western crest", draken[::-3,::-3], 8, -160, 515, 725, 270, 64.4, shaded_slope),
        ("Eastern serrated approach to the tableland", tugela[::3,::-3], 49, -140, 761, 870, 310, 61, talus),
        ("Blue backslope behind the eastern mesa", draken[::3,::3], 35, 335, 1280, 1160, 477, 153, distant),
        ("Scrub-covered folds in the western valley", tugela[::-3,::3], 9, -91, 292, 549, 269, 25, shaded_slope),
        ("First eroded folds above the western grass", draken[::3,::-3], -3, -44, 321, 302, 239, 27, low_folds),
        ("Low eastern spur above the morning mist", tugela[::3,::3], 36, 74, 445, 433, 296, 36, low_folds),
        ("Lower angular shelves in the east", draken[::3,::3], 57, 112, 444, 775, 322, 41, eastern_foothill),
        ("Wide eastern foothills", tugela[::3,::3], 70, 118, 560, 1080, 365, 29, eastern_foothill),
        ("Low ridge beyond the yellow grass", draken[::3,::-3], -5, -43, 640, 1060, 470, 35, foothill),
        ("Distant blue ridge between the crests", draken[::3,::-3], 48, 92, 1440, 1880, 930, 148, distant),
    ):
        _mount(name,raster,angle,offset,near,span,length,height_max,mat)
    _landmark_bluff("Central • sandstone tableland", tugela[::2,::2], 34.0, 1050, 1110, 655, 154.0, tableland)
    _landmark_bluff("West • high eroded spur beyond the acacias", tugela[::-2,::2], -45, 972, 710, 463, 126.0, rock)
    _landmark_bluff("West • lower staggered tableland", draken[::2,::-2], -21, 760, 610, 392, 89.0, tableland)
    _landmark_bluff("West • escarpment behind the acacia basin", tugela[::2,::-2], -11, 945, 840, 516, 124.0, rock)
    _landmark_bluff("East • eroded amber shelves", draken[::2,::-2], 84, 1064, 1430, 680, 109.0, rock)
    _landmark_bluff("East • layered sandstone escarpment", tugela[::-2,::2], 91, 1130, 845, 570, 166.0, tableland)
    _landmark_bluff("South • distant plateau",tugela[::3,::-3],144,687,1040,473,83.0,rock)
    _sandstone_shelves(tripo_dir)
    receivers = bpy.data.collections.new("Rock faces • low sun receivers")
    for obj in bpy.data.objects:
        if obj not in before:
            receivers.objects.link(obj)
    return receivers
