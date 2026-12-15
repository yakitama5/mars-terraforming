#!/usr/bin/env python3
"""Scene 05 (Block B Intentional Multi-Cut Launch Climax, Frames 19-22):
Cut B1 (19): Cockpit Pair (Female + Male, Gold Visors Closed)
Cut B2 (20): 5x F-1 Engine Bells + Hold-Down Clamps + Golden Shock Diamonds
Cut B3 (21): Coastal Cape Rocket Road (Fixed Panorama, 70% Clear Morning Sky)
Cut B4 (22): Earth Orbit S-IVB 3rd Stage Separation (CSM + Docked Gold-Foil LM)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ..blender_common import (
    add_light,
    apply_mirror_gold_visor,
    build_earth_planet,
    build_moon_planet,
    build_starfield_world,
    create_camera,
    enable_compositor_bloom,
    keyframe_camera,
    load_tripo_asset,
    pose_tripo_biped,
    set_smooth_shading,
    smooth_all_fcurves,
)
from ..spec import SCENE_BY_ID


def _emissive_mat(bpy: Any, name: str, color: tuple[float, float, float], strength: float) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _solid_mat(bpy: Any, name: str, color: tuple[float, float, float], roughness: float = 0.6, metallic: float = 0.0) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _set_constant_interpolation(obj: Any) -> None:
    """Ensure hard cuts between Block B shots stay instantaneous (zero camera whip)."""
    for data_block in (obj, getattr(obj, "data", None)):
        ad = getattr(data_block, "animation_data", None)
        if not ad or not ad.action:
            continue
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def build_scene(scene: Any, *, tripo_dir: Path | None = None, previs_root: Path | None = None) -> dict[str, Any]:
    import bpy  # type: ignore[import-not-found]

    spec = SCENE_BY_ID["s05_launch_multicut"]
    f0 = 1
    f_end = spec.num_frames  # 240 frames (10.0s -> 4 cuts x 2.5s = 60 frames each)
    scene.frame_start = f0
    scene.frame_end = f_end

    def _f(t: float) -> int:
        return max(f0, min(f_end, int(round(f0 + t * (f_end - f0)))))

    enable_compositor_bloom(scene, threshold=1.8, size=7, mix=-0.25)

    # Grade only the ignition shot. Leave the coast and orbit linear input intact.
    comp = scene.node_tree
    output = next(n for n in comp.nodes if n.type == 'COMPOSITE')
    original = output.inputs[0].links[0].from_socket
    luminance=comp.nodes.new("CompositorNodeRGBToBW")
    comp.links.new(original,luminance.inputs[0])
    def scalar(kind, source, value):
        n=comp.nodes.new("CompositorNodeMath")
        n.operation=kind
        comp.links.new(source,n.inputs[0])
        n.inputs[1].default_value=value
        return n
    # Compress the surrounding haze while preserving the hot core.
    gate=comp.nodes.new("CompositorNodeValue")
    normalize=scalar("MULTIPLY",luminance.outputs[0],.029)
    ramp=comp.nodes.new("CompositorNodeValToRGB")
    ramp.color_ramp.elements[0].color=(.93,.89,.87,1)
    ramp.color_ramp.elements[1].color=(1,.97,.76,1)
    for cutoff,tint in ((.047,(1,.84,.65,1)),(.126,(1,.55,.14,1)),
                        (.26,(1,.32,.019,1)),(.47,(1,.45,.012,1)),(.72,(1,.65,.045,1))):
        ramp.color_ramp.elements.new(cutoff).color=tint
    comp.links.new(normalize.outputs[0],ramp.inputs[0])
    colorize=comp.nodes.new("CompositorNodeMixRGB")
    colorize.blend_type="MULTIPLY"
    colorize.inputs[0].default_value=1
    comp.links.new(original,colorize.inputs[1])
    comp.links.new(ramp.outputs[0],colorize.inputs[2])
    mix=comp.nodes.new("CompositorNodeMixRGB")
    comp.links.new(gate.outputs[0],mix.inputs[0])
    comp.links.new(original,mix.inputs[1])
    comp.links.new(colorize.outputs[0],mix.inputs[2])
    comp.links.new(mix.outputs[0],output.inputs[0])
    for f,value in ((1,0),(60,0),(61,0),(67,.15),(75,.91),(120,.91),(121,0)):
        gate.outputs[0].default_value=value
        gate.outputs[0].keyframe_insert("default_value",frame=f)

    # World switches per cut: morning sky for B1-B3 -> deep space for B4 (Frame 22)!
    world_info = build_starfield_world(
        scene,
        milky_way_strength=0.18,
        sky_blend=0.95,
        sky_horizon_color=(0.76, 0.85, 0.96),
        sky_zenith_color=(0.14, 0.36, 0.78),
        previs_root=previs_root,
    )
    mix_sky = world_info["mix_sky"]
    mix_sky.inputs[0].default_value = 0.0
    mix_sky.inputs[0].keyframe_insert("default_value", frame=1)
    mix_sky.inputs[0].keyframe_insert("default_value", frame=60)
    mix_sky.inputs[0].default_value = 0.95
    mix_sky.inputs[0].keyframe_insert("default_value", frame=61)
    mix_sky.inputs[0].default_value = 0.95
    mix_sky.inputs[0].keyframe_insert("default_value", frame=179)
    mix_sky.inputs[0].default_value = 0.0
    mix_sky.inputs[0].keyframe_insert("default_value", frame=180)  # Cut B4: deep space!

    # =========================================================================
    # SET B1 (X=0): Apollo Cockpit Interior — Female foreground + Male background
    # =========================================================================
    before_cabin = set(scene.objects)
    mat_cabin = _solid_mat(bpy, "Mat_ApolloCabin", (0.14, 0.16, 0.19), roughness=0.45, metallic=0.65)
    # Open curved rear/side bulkhead behind astronauts (never blocks front camera!)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, -1.25, 1.35))
    bulkhead = bpy.context.active_object
    bulkhead.scale = (2.1, 0.12, 1.45)
    bulkhead.data.materials.append(mat_cabin)

    prototypes = {}
    def detail(key, pos, height, yaw=0, pitch=0):
        # Repeated controls share texture memory and geometry.
        if (key,height) in prototypes:
            source = prototypes[key,height]
            root = source.copy()
            root.animation_data_clear()
            scene.collection.objects.link(root)
            for mesh in source.children:
                if mesh.type != "MESH" or mesh.children:
                    raise ValueError(f"Unexpected instance hierarchy: {key}")
                instance = mesh.copy()
                instance.parent = root
                scene.collection.objects.link(instance)
        else:
            asset = load_tripo_asset("s05_" + key, target_height=height, tripo_dir=tripo_dir)
            root = prototypes[key,height] = asset["root"]
        root.location = pos
        root.rotation_euler = (0, math.radians(pitch), math.radians(yaw))
        return root

    for x, y in ((.17, .27), (-.42, -.04)):
        detail("seat", (x, y+.02, .19), 1.37, 121)
    detail("ceiling_hatch", (.57, -.88, 1.10), 1.05, 90)
    detail("wall_pipes", (-.14, -1.02, .57), 1.2, 90)
    detail("window_frame", (-1.12, -.86, 1.07), .82, 90)

    for i in range(4):
        x = -1.05 + .66*i
        detail("console_main", (x, -.52, 1.69), .49, 90, 20)
        detail("panel_breaker", (x, 2.72, 1.24), .32, -90)
        for j in range(8):
            color = (.1,.74,1) if (i+j)%4 == 0 else (1,.37,.055)
            for y,z in ((-.14,1.77), (2.54,1.54)):
                bpy.ops.mesh.primitive_cube_add(size=1, location=(x-.26+j*.072,y,z))
                led = bpy.context.object
                led.scale = (.034,.012,.016)
                led.data.materials.append(_emissive_mat(bpy, "Annunciator", color, 2.0 if y<0 else 17.))
    for x in (-1.41, .98):
        for z in (.92,1.37,1.82):
            detail("panel_breaker", (x,.14,z), .42, 0 if x<0 else 180)

    # Tripo bipeds face +X -> rot_z=+90 deg faces +Y (straight toward cockpit camera at Y=+1.35!)
    astro_f = load_tripo_asset("s05_astro_female_4k", name="Cockpit_AstroFemale", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_f, include_dark_visor=True)
    astro_f["root"].location = (0.40, 0.38, -0.28)
    astro_f["root"].scale = (1.13, 1.13, 1.13)
    astro_f["root"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(82.0))
    if astro_f["armature"]:
        pose_tripo_biped(astro_f["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 74.0, 0.0), "R_Calf": (0.0, 74.0, 0.0),
            "L_Upperarm": (-54.0, 0.0, -40.0), "R_Upperarm": (54.0, 0.0, 40.0),
            "L_Forearm": (0.0, -46.0, -18.0), "R_Forearm": (0.0, -46.0, 18.0),
        })

    astro_m = load_tripo_asset("s05_astro_male_4k", name="Cockpit_AstroMale", target_height=1.84, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_m)
    astro_m["root"].location = (-0.32, 0.05, -0.35)
    astro_m["root"].rotation_euler = (math.radians(-16.0), 0.0, math.radians(98.0))
    if astro_m["armature"]:
        pose_tripo_biped(astro_m["armature"], {
            "L_Thigh": (0.0, -78.0, 0.0), "R_Thigh": (0.0, -78.0, 0.0),
            "L_Calf": (0.0, 74.0, 0.0), "R_Calf": (0.0, 74.0, 0.0),
            "L_Upperarm": (-54.0, 0.0, -38.0), "R_Upperarm": (54.0, 0.0, 38.0),
            "L_Forearm": (0.0, -44.0, -16.0), "R_Forearm": (0.0, -44.0, 16.0),
        })

    from mathutils import Vector
    for k, actor in enumerate((astro_f, astro_m)):
        root = actor["root"]
        arm = actor["armature"]
        root.scale = (2.06 if not k else 1.96,)*3
        root.rotation_euler = (math.radians(12),0,math.radians(126 if not k else 119))
        bpy.context.view_layer.update()
        hip = Vector((.17,.27,.865) if not k else (-.42,-.04,.89))
        root.location += hip - arm.matrix_world @ arm.pose.bones["Hip"].head
        bpy.context.view_layer.update()
        # Analytic visor normals remove the scan ripples without replacing the suit.
        center = arm.matrix_world @ arm.pose.bones["Head"].head
        center += root.matrix_world.to_3x3() @ Vector((.017 if not k else .019,0,.042))
        origin = bpy.data.objects.new(f"VisorCenter{k}",None)
        scene.collection.objects.link(origin)
        origin.parent = root
        origin.location = root.matrix_world.inverted() @ center
        for mesh in actor["meshes"]:
            for mat in mesh.data.materials:
                if not mat or not mat.use_nodes:
                    continue
                nt = mat.node_tree
                bsdf = nt.nodes.get("Principled BSDF")
                if not bsdf or not bsdf.inputs["Coat Weight"].is_linked:
                    continue
                # Age the woven suit using a low-contrast, nonuniform ochre tint.
                fabric=nt.nodes.new("ShaderNodeTexNoise")
                fabric.inputs["Scale"].default_value=45
                fabric.inputs["Detail"].default_value=4
                patina=nt.nodes.new("ShaderNodeValToRGB")
                patina.color_ramp.elements[0].color=(.32,.19,.08,1)
                patina.color_ramp.elements[1].color=(1,.94,.80,1)
                nt.links.new(fabric.outputs[0],patina.inputs[0])
                dye=nt.nodes.new("ShaderNodeMixRGB")
                dye.blend_type="MULTIPLY"
                dye.inputs[0].default_value=.78
                base = bsdf.inputs["Base Color"].links[0].from_node.inputs[6]
                nt.links.new(base.links[0].from_socket,dye.inputs[1])
                nt.links.new(patina.outputs[0],dye.inputs[2])
                nt.links.new(dye.outputs[0],base)
                mask = bsdf.inputs["Coat Weight"].links[0].from_socket
                coords = nt.nodes.new("ShaderNodeTexCoord")
                coords.object=origin
                rotate=nt.nodes.new("ShaderNodeVectorRotate")
                rotate.rotation_type="EULER_XYZ"
                rotate.inputs["Rotation"].default_value=root.rotation_euler
                nt.links.new(coords.outputs["Object"],rotate.inputs["Vector"])
                normal=nt.nodes.new("ShaderNodeVectorMath")
                normal.operation="NORMALIZE"
                nt.links.new(rotate.outputs[0],normal.inputs[0])
                mix=nt.nodes.new("ShaderNodeMixRGB")
                nt.links.new(mask,mix.inputs[0])
                original=bsdf.inputs["Normal"]
                suit=original.links[0].from_socket if original.is_linked else nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
                nt.links.new(suit,mix.inputs[1])
                nt.links.new(normal.outputs[0],mix.inputs[2])
                nt.links.new(mix.outputs[0],original)
                nt.links.new(mix.outputs[0],bsdf.inputs["Coat Normal"])
                bsdf.inputs["Emission Color"].default_value=(.08,.025,.001,1)
                nt.links.new(mask,bsdf.inputs["Emission Strength"])
        for side,sign in (("L",1),("R",-1)):
            grip = not k and side=="L"
            # Lift one wrist to the grip. The other gloves rest low on the controls.
            reach = (1,-sign*.11,.27) if grip else (1,sign*.14,-.58 if k else -.91)
            for bone,goal in (("Upperarm",(.46,sign*.20,-1)),("Forearm",reach)):
                b = arm.pose.bones[side+"_"+bone]
                matrix = b.matrix.copy()
                child = arm.pose.bones[side+("_Forearm" if bone=="Upperarm" else "_Hand")]
                rotation = (child.head-b.head).rotation_difference(Vector(goal))
                fixed = rotation.to_matrix().to_4x4() @ matrix
                fixed.translation = matrix.translation
                b.matrix = fixed
                bpy.context.view_layer.update()
            hand = arm.matrix_world @ arm.pose.bones[side+"_Hand"].head
            arm.pose.bones[side+"_Hand"].scale = (.85,)*3
            print("Glove", k, side, hand)
            if grip:
                from mathutils import Matrix
                for digit in ("Pinky","Ring","Mid","Index"):
                    for segment, angle in enumerate((-42,-48,-27),1):
                        finger = arm.pose.bones[f"L_{digit}{segment}"]
                        m = finger.matrix.copy()
                        bent = Matrix.Rotation(math.radians(angle),4,"Z") @ m
                        bent.translation = m.translation
                        finger.matrix = bent
                        bpy.context.view_layer.update()
                detail("control_stick", hand+Vector((-.167,.079,-.247)), .40, 90)
                detail("console_main", hand+Vector((-.17,.10,-.64)), .4, -90)
            else:
                detail("panel_breaker",hand+Vector((-.05,.22,-.21)),.14,90)

    # Forma-made triangular frame and inset glow on the right-hand cabin wall.
    from ..s04_workshop import _import_forma_glb
    window_root = bpy.data.objects.new("B1_WindowRoot", None)
    scene.collection.objects.link(window_root)
    forma_dir = (previs_root or Path(__file__).resolve().parent.parent) / "assets" / "forma_s05"
    _import_forma_glb(forma_dir / "cockpit_window.glb", "B1_WindowFrame", window_root,
                      (-1.12, -.70, 1.19), rot_deg=(90, 0, 0), scale=0.78)
    window_glow = _emissive_mat(bpy, "Mat_WindowIgnition", (1.0, 0.30, 0.03), 0.15)
    nt = window_glow.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions="4D"
    for f,w in ((1,0),(60,1.6)):
        noise.inputs["W"].default_value=w
        noise.inputs["W"].keyframe_insert("default_value",frame=f)
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.43
    ramp.color_ramp.elements[0].color = (.018,.003,.0001,1)
    ramp.color_ramp.elements[1].position = 0.565
    ramp.color_ramp.elements[1].color = (1.0, 0.32, 0.025, 1.0)
    wind=nt.nodes.new("ShaderNodeVectorMath")
    wind.operation="MULTIPLY"
    wind.inputs[1].default_value=(2.8,.86,1)
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"],wind.inputs[0])
    nt.links.new(wind.outputs[0],noise.inputs[0])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    emission = nt.nodes.get("Emission")
    nt.links.new(ramp.outputs["Color"], emission.inputs["Color"])
    for frame, strength in ((1, .025), (18, 1.15), (35, 10.0), (60, 7.0)):
        emission.inputs["Strength"].default_value = strength
        emission.inputs["Strength"].keyframe_insert("default_value", frame=frame)
    _import_forma_glb(forma_dir / "cockpit_window_glow.glb", "B1_WindowIgnition", window_root,
                      (-1.16, -.86, 1.205), rot_deg=(90, 0, 0), scale=0.82, material=window_glow)

    # Foreground service truss silhouettes between the glass and the ignition glow.
    tower = detail("launch_tower_section",(-1.20,-.71,1.13),.31,0)
    tower.scale=(.26,.03,1.0)
    # Backlit, drifting vapor between the window ribs and the exterior.
    for index in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12)
        puff=bpy.context.object
        puff.scale=(.17,.032,.132)
        fog=bpy.data.materials.new("WindowVapor")
        fog.use_nodes=True
        tree=fog.node_tree
        tree.nodes.clear()
        vol=tree.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value=(.5,.22,.058,1)
        noise=tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=4
        contrast=tree.nodes.new("ShaderNodeMapRange")
        for n,val in (("From Min",.43),("From Max",.63),("To Max",34)):
            contrast.inputs[n].default_value=val
        tree.links.new(noise.outputs[0],contrast.inputs[0])
        tree.links.new(contrast.outputs[0],vol.inputs["Density"])
        tree.links.new(vol.outputs[0],tree.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
        puff.data.materials.append(fog)
        for f in (1,30,60):
            puff.location=(-1.32+.14*index+.04*math.sin(f*.08+index),-.795,1.16+f*.004-.04*index)
            puff.keyframe_insert("location",frame=f)
    # The opposite viewport is only seen in the two mirror visors.
    for part,material in (("cockpit_window",None),("cockpit_window_glow",window_glow)):
        reflected = _import_forma_glb(forma_dir / (part + ".glb"),"Opposite_"+part,
                                     window_root,(-1.52,1.33 if material else 1.30,.94),
                                     rot_deg=(90,0,52),scale=1.95,material=material)
        for panel in reflected.children_recursive:
            panel.visible_camera=False
            panel.visible_diffuse=False
            panel.visible_shadow=False
    for row in range(3):
        for col in range(14):
            x=-1.82+.19*col
            bpy.ops.mesh.primitive_cube_add(size=1,location=(x,1.13,1.72+.11*row+.09*x*x))
            key=bpy.context.object
            key.scale=(.082,.035,.039)
            key.visible_camera=False
            key.visible_shadow=False
            key.visible_diffuse=False
            color=(1,.48,.09) if (col+row)%5 else (.03,.64,1)
            key.data.materials.append(_emissive_mat(bpy,"VisorKey",color,1.6))
    for ix in range(9):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(-1.92+.21*ix,1.32,1.73))
        shade = bpy.context.object
        shade.visible_camera=False
        shade.scale=(.025,.04,.56)
        shade.data.materials.append(mat_cabin)
    amber = add_light("Cabin_AmberIgnition", "AREA", (-1.1, 0.85, 1.65), energy=65.0, color=(1.0, 0.54, 0.16), target=(0.0, -0.1, 1.2), size=1.0)
    for frame, power in ((1, 10.0), (18, 20.0), (28, 47.0), (32, 35.0), (35, 65.0), (40, 44.0), (46, 57.0), (60, 45.0)):
        amber.visible_glossy = False
        amber.data.energy = power*(.17 if frame<=18 else .84)
        amber.data.keyframe_insert("energy", frame=frame)
    cyan = add_light("Cabin_CyanPanel", "AREA", (0.2, 1.15, 1.05), energy=4.0, color=(0.30, 0.84, 1.0), target=(0.0, -0.1, 1.3), size=0.8)

    # =========================================================================
    # SET B2 (X=200): 5x F-1 Engine Bells + Hold-Down Clamps + Golden Plume
    # =========================================================================
    cyan.visible_glossy = False
    for x, color in ((-.8,(1,.32,.035)),(.73,(.02,.6,1))):
        light = add_light("GlassReflection","AREA",(x,1.63,1.71),energy=2,color=color,target=(0,0,1.42),size=.72)
        light.data.shape="RECTANGLE"
        light.data.size_y=.14
    reflection = add_light("GoldHorizon","AREA",(-.45,1.84,1.21),energy=3,color=(1,.39,.05),target=(.1,0,1.36),size=1.5)
    reflection.data.shape="RECTANGLE"
    reflection.data.size_y=.12
    rim = add_light("CabinRim","AREA",(-.92,-.52,1.45),energy=24,color=(1,.42,.11),target=(.1,.55,1.21),size=.55)
    rim.visible_glossy=False
    for f,energy in ((1,3),(18,6),(30,39),(35,60),(41,31),(54,52),(60,38)):
        rim.data.energy=energy*2.1
        rim.data.keyframe_insert("energy",frame=f)
    flash=add_light("WindowSpill","AREA",(-.87,.24,1.48),energy=1,color=(1,.45,.095),target=(.22,.22,1.34),size=.53)
    flash.visible_glossy=False
    for f in range(1,61):
        t=min(1,max(0,(f-14)/23))
        flash.data.energy=1+t*(34+1.7*math.sin(f*.73)+1.2*math.sin(f*.42))
        flash.data.keyframe_insert("energy",frame=f)
    cabin_objects = set(scene.objects)-before_cabin
    before_pad = set(scene.objects)
    ox2 = 200.0
    mat_steam = bpy.data.materials.new("Mat_LaunchSteamVolume")
    mat_steam.use_nodes = True
    nt = mat_steam.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    volume = nt.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = (0.78, 0.72, 0.62, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.75
    noise.noise_dimensions="4D"
    for f,w in ((61,.1),(120,1.35)):
        noise.inputs["W"].default_value=w
        noise.inputs["W"].keyframe_insert("default_value",frame=f)
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.535
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.615
    ramp.color_ramp.elements[1].color = (1.9, 1.9, 1.9, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    uvw=nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    distance=nt.nodes.new("ShaderNodeVectorMath")
    distance.operation="DISTANCE"
    nt.links.new(uvw,distance.inputs[0])
    distance.inputs[1].default_value=(.5,.5,.5)
    fade=nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value=.23
    fade.inputs["From Max"].default_value=.49
    fade.inputs["To Min"].default_value=1.0
    fade.inputs["To Max"].default_value=0.0
    nt.links.new(distance.outputs["Value"],fade.inputs[0])
    vapor=nt.nodes.new("ShaderNodeMath")
    vapor.operation="MULTIPLY"
    nt.links.new(fade.outputs[0],vapor.inputs[0])
    nt.links.new(ramp.outputs["Color"],vapor.inputs[1])
    nt.links.new(vapor.outputs[0],volume.inputs["Density"])
    nt.links.new(volume.outputs["Volume"], out.inputs["Volume"])

    # Concrete flame trench floor
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(ox2, 0.0, -4.0))
    trench = bpy.context.active_object
    trench.scale = (20.0, 20.0, 1.0)
    trench.data.materials.append(_solid_mat(bpy, "Mat_TrenchConcrete", (0.28, 0.27, 0.25), roughness=0.92))

    # Saturn V aft thrust skirt above the 5 F-1 bells
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=4.81, depth=8.0, location=(ox2, 0.0, 13.5))
    skirt = bpy.context.active_object
    skirt.data.materials.append(_solid_mat(bpy, "Mat_S1C_Skirt", (0.84, 0.84, 0.82), roughness=0.42, metallic=0.25))

    # Five mouths measured at the bottom of the single imported assembly.
    engine = detail("rocket_engines_f1", (ox2,0,4.4), 7.15)
    for f in range(61,121):
        engine.location.x = ox2+.032*math.sin(f*1.44)*min(1,(f-61)/16)
        engine.keyframe_insert("location",frame=f)
    for side in (-1,1):
        mast = detail("launch_tower_section",(ox2+side*13,12,-3),21)
        for f in range(61,121):
            mast.rotation_euler.y=.002*math.sin(f*.92+side)*min(1,(f-61)/18)
            mast.keyframe_insert("rotation_euler",frame=f)
        detail("tail_service_mast",(ox2+side*8,4,-3),10,90)
        detail("water_deluge_manifold",(ox2+side*6,-1,-3),4,90)
        clamp = detail("hold_down_clamp",(ox2+.15+side*6.80,-2.35,-.21),6,180 if side>0 else 0)
        for f, angle in ((61,0),(75,0),(83,6),(91,10),(103,13),(120,16)):
            clamp.rotation_euler.y = math.radians(-angle)
            clamp.keyframe_insert("rotation_euler", frame=f)

    for i,(dx,dy) in enumerate(((.3,0),(-2,2.5),(2.3,2.5),(-2,-2.5),(2.3,-2.5))):
        # Bound the participating medium. Radial attenuation and advected
        # turbulence define the luminous gas inside a rounded, tapered domain.
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=32,location=(ox2+dx,dy,1))
        for v in bpy.context.object.data.vertices:
            v.co.z = math.tanh(3*v.co.z)/math.tanh(3)
            v.co.x *= 1-.31*v.co.z
            v.co.y *= 1-.31*v.co.z
        jet=bpy.context.object
        jet.name=f"Exhaust_{i}"
        mat=bpy.data.materials.new(jet.name)
        mat.use_nodes=True
        jet.data.materials.append(mat)
        nt=mat.node_tree
        nt.nodes.clear()
        def connect(v,socket):
            if isinstance(v,(float,int,tuple)):
                socket.default_value=v
            else:
                nt.links.new(v,socket)
        def op(kind,a,b=0):
            n=nt.nodes.new('ShaderNodeMath')
            n.operation=kind
            connect(a,n.inputs[0])
            connect(b,n.inputs[1])
            return n.outputs[0]
        uv=nt.nodes.new('ShaderNodeTexCoord').outputs['Generated']
        sep=nt.nodes.new('ShaderNodeSeparateXYZ')
        connect(uv,sep.inputs[0])
        x,y,z=sep.outputs
        def square(v):
            d=op('SUBTRACT',v,.5)
            return op('MULTIPLY',d,d)
        r=op('ADD',square(x),square(y))
        flow=nt.nodes.new('ShaderNodeVectorMath')
        flow.operation='ADD'
        connect(uv,flow.inputs[0])
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=7.5
        noise.inputs['Detail'].default_value=5
        connect(flow.outputs[0],noise.inputs[0])
        fac=op('MULTIPLY',3.1,op('SUBTRACT',noise.outputs['Fac'],.37))
        heat=op('MAXIMUM',0,op('SUBTRACT',op('ADD',fac,.11),op('MULTIPLY',r,op('ADD',2,op('MULTIPLY',z,8)))))
        core = op('MAXIMUM',0,op('SUBTRACT',1,op('MULTIPLY',r,op('ADD',16,op('MULTIPLY',z,23)))))
        wave = op("SINE",op("MULTIPLY",z,57))
        compression = op("ADD",.64,op("MULTIPLY",wave,.32))
        heat = op("ADD",heat,op("MULTIPLY",core,compression))
        # Stretch small turbulent eddies along the flow and concentrate the
        # radiance near the throat. The tail expands and cools as gas mixes.
        fine = nt.nodes.new("ShaderNodeTexNoise")
        stretch = nt.nodes.new("ShaderNodeVectorMath")
        stretch.operation="MULTIPLY"
        connect(flow.outputs[0],stretch.inputs[0])
        stretch.inputs[1].default_value=(2.4,2.4,1.1)
        connect(stretch.outputs[0],fine.inputs[0])
        fine.inputs["Scale"].default_value=15
        fine.inputs["Detail"].default_value=4
        veins = op("MAXIMUM",0,op("MULTIPLY",6,op("SUBTRACT",fine.outputs[0],.425)))
        heat=op("MULTIPLY",heat,op("ADD",.36,veins))
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color=(1,.14,.0002,1)
        ramp.color_ramp.elements.new(.82).color=(1,.42,.0001,1)
        ramp.color_ramp.elements[2].color=(1,.86,.21,1)
        connect(op("ADD",op("MULTIPLY",heat,.095),op("MULTIPLY",core,.95)),ramp.inputs[0])
        vol=nt.nodes.new('ShaderNodeVolumePrincipled')
        connect(op('MULTIPLY',heat,.044),vol.inputs['Density'])
        connect(ramp.outputs[0],vol.inputs['Emission Color'])
        vol.inputs["Color"].default_value=(1,.25,.01,1)
        power=nt.nodes.new('ShaderNodeValue').outputs[0]
        white = op("MULTIPLY",op("POWER",core,3),op("ADD",.68,op("MULTIPLY",op("POWER",z,9),10.5)))
        white = op("MULTIPLY",white,op("ADD",.16,veins))
        shell = op("MULTIPLY",heat,heat)
        intensity = op("ADD",white,op("MULTIPLY",shell,.28))
        connect(op("MULTIPLY",power,intensity),vol.inputs["Emission Strength"])
        connect(vol.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
        # Light the throat separately. Keep the volume bounds below the lip.
        throat=add_light(f"Throat_{i}", "POINT", (ox2+dx,dy,4.56),energy=0,
                         color=(1,.38,.032),size=.69)
        for f in range(61,121):
            t=min(1,max(0,(f-63-i*.7)/16))
            throat.data.energy = 880*t*t*(1+.07*math.sin(i+f*.86))
            throat.data.keyframe_insert('energy',frame=f)
            length=.02+10.8*t
            jet.scale=(2.18,2.18,length/2)
            # Keep the throat anchored while the hot stream spreads outward.
            drift=(.082 if dy<0 else -.021)*(1 if dx>0 else -1) if i else .02
            lean=t*(drift+.037*math.sin(i+f*.53))
            jet.rotation_euler.y=-lean
            jet.location.x=ox2+dx+math.sin(lean)*length/2
            jet.location.z=4.49-math.cos(lean)*length/2
            jet.keyframe_insert('rotation_euler',frame=f)
            jet.keyframe_insert('scale',frame=f)
            jet.keyframe_insert('location',frame=f)
            power.default_value=t*t*((6.1 if dy>0 else 4.5)+.36*math.sin(f*.76+i))
            power.keyframe_insert('default_value',frame=f)
            flow.inputs[1].default_value=(i,0,f*.063)
            flow.inputs[1].keyframe_insert('default_value',frame=f)

    # Billowing steam ONLY on sides & rear of trench (NEVER blocking camera at Y=-14!)
    for sx, sy, sz, sr in (
        (-4, -2, -3.1, 1.9),(4, -2, -3.1, 1.9),(-3.5,-2,-3.2,1.22),(3.5,-2,-3.2,1.22),(-5, 2, -3.1, 2.7), (5, 2, -3.1, 2.7), (-8,4,2,4),(8,4,2,4),(-11.0, 3.0, -0.5, 4.2), (11.0, 3.0, -0.5, 4.2),
        (-9.0, 9.0, 0.8, 5.2), (9.0, 9.0, 0.8, 5.2),
        (0.0, 12.5, 1.4, 5.8), (-13.0, -2.0, -1.2, 3.8), (13.0, -2.0, -1.2, 3.8),
    ):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=sr, location=(ox2 + sx, sy, sz))
        st = bpy.context.active_object
        set_smooth_shading(st, True)
        st.data.materials.append(mat_steam)
        for f,amount in ((61,.24),(68+abs(sx),.86),(94,1.32),(120,1.35)):
            st.scale=(amount,)*3
            st.location.z=sz+amount*(.28 if sy<0 else 1.66)
            st.keyframe_insert("scale",frame=int(f))
            st.keyframe_insert("location",frame=int(f))

    # Give the rising condensate a dense, corrugated boundary and a soft core.
    banks=mat_steam.copy()
    banks.name="RollingCondensate"
    for node in banks.node_tree.nodes:
        if node.type=="TEX_NOISE":
            node.inputs["Scale"].default_value=3.1
            node.inputs["Roughness"].default_value=.69
        if node.type=="VALTORGB":
            node.color_ramp.elements[0].position=.49
            node.color_ramp.elements[1].position=.565
            node.color_ramp.elements[1].color=(24,24,24,1)
        if node.type=="PRINCIPLED_VOLUME":
            node.inputs["Color"].default_value=(.36,.40,.47,1)
    # Short dark ignition transient before the luminous exhaust fills the trench.
    soot=banks.copy()
    for node in soot.node_tree.nodes:
        if node.type=="PRINCIPLED_VOLUME":
            node.inputs["Color"].default_value=(.13,.087,.06,1)
        if node.type=="VALTORGB":
            node.color_ramp.elements[1].color=(1.3,1.3,1.3,1)
    for j in range(13):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1)
        puff=bpy.context.object
        puff.data.materials.append(soot)
        for f,r in ((61,.001),(65,.42),(71,1.38),(78,1.9),(88,.001)):
            puff.scale=(r,r*.84,r*.9)
            puff.location=(ox2+(1 if j%2 else -1)*(.26+.19*(f-61)+.51*math.cos(j*2)),1.1-j*.28,.66+.095*(f-61)+.42*math.sin(j*3.54))
            puff.keyframe_insert("scale",frame=f)
            puff.keyframe_insert("location",frame=f)
    # Individual billows expand at different rates behind the foreground clamps.
    for j in range(36):
        side=(-1,1)[j%2]
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1)
        roll=bpy.context.object
        roll.name=f"Condensation_{j}"
        roll.data.materials.append(banks)
        for f in (61,72,88,105,120):
            t=min(1,max(.03,(f-64-j*.68)/36))
            radius=t*(2.23+.77*math.sin(j*2.3))
            roll.scale=(radius,)*3
            roll.location=(ox2+side*(3.55+.69*(j%5)+t),-.5+j%5,-1.7+t*(4.45+1.15*(j%5)))
            roll.keyframe_insert("scale",frame=f)
            roll.keyframe_insert("location",frame=f)
    for sign in (-1,1):
        bounce=add_light("TrenchBounce","AREA",(ox2+sign*2,-5,1),energy=0,
                         color=(1,.46,.047),target=(ox2+sign*6,-2,4),size=3)
        for f in range(61,121):
            t=min(1,max(0,(f-64)/25))
            bounce.data.energy=t*(790+90*math.cos(f*.72+sign))
            bounce.data.keyframe_insert("energy",frame=f)
    blast = add_light("F1_IgnitionBlast", "POINT", (ox2, -4.0, 1.8), energy=1800.0, color=(1.0, 0.72, 0.28), size=4.5)
    for frame, power in ((61, 12.), (67, 145.), (75, 1450.), (89, 3300.), (120, 4200.)):
        blast.data.energy = power
        blast.data.keyframe_insert("energy", frame=frame)
    for group,start,end in ((cabin_objects,1,60),(set(scene.objects)-before_pad,61,120)):
        for obj in group:
            if obj.type not in ('MESH','LIGHT'):
                continue
            for frame in (1,start,end,end+1):
                obj.hide_render = not start<=frame<=end
                obj.keyframe_insert("hide_render",frame=frame)
    b2_sun = add_light("F1_RimSun", "SUN", (ox2 + 40.0, -60.0, 25.0), energy=2.0, color=(1.0, 0.88, 0.72), target=(ox2, 0.0, 6.0), angle_deg=1.5)

    # =========================================================================
    # SET B3 (X=600): Fixed Coastal Cape Panorama — Vertical Rocket Road (9:24 style)
    # =========================================================================
    # Use Scene 4's actual dawn world (camera and glossy reflections), scoped to B3.
    from ..s04_launchpad import build_coastal_launchpad, PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z
    from .s04_workshop_to_pad import _build_s04_world
    previous_world = scene.world
    scene.world = bpy.data.worlds.new("S05_B3_S04_Dawn")
    dawn_info = _build_s04_world(scene)
    dawn_world = scene.world
    dawn_info["dawn_mode"].default_value = 1.0
    dawn_info["cirrus_blend"].default_value = 1.0
    dawn_info["dawn_camera_bg"].inputs["Strength"].default_value = 0.62
    dawn_info["dawn_glossy_bg"].inputs["Strength"].default_value = 0.65
    scene.world = previous_world
    # The all-scenes driver reuses one Blender process; never alter another scene's world.
    for handler in list(bpy.app.handlers.frame_change_pre):
        if getattr(handler, "_s05_world_handler", False):
            bpy.app.handlers.frame_change_pre.remove(handler)
    launch_world = bpy.data.worlds.new("S05_B2_Dawn")
    launch_world.use_nodes=True
    sky=launch_world.node_tree
    environment = sky.nodes.new("ShaderNodeTexEnvironment")
    environment.image = bpy.data.images.load("/content/v4_env_cache/hdri/kloofendal_48d_partly_cloudy_puresky_4k.exr")
    sky.links.new(environment.outputs[0],sky.nodes["Background"].inputs["Color"])
    sky.nodes["Background"].inputs["Strength"].default_value= .82
    hold = create_camera("S05_CoastalHold", lens=74.0, clip_end=25000.0)
    hold["s05_world_owner"] = True
    keyframe_camera(hold,180,(695.,-920.,31.),(800.,0.,96.),lens=74.)
    hold.animation_data_clear()
    hold.data.animation_data_clear()
    scene.camera = None
    def select_world(current_scene: Any) -> None:
        camera = current_scene.camera
        if camera is None or not camera.get("s05_world_owner", False):
            return
        current_scene.camera = hold if current_scene.frame_current == 180 else cam
        f = current_scene.frame_current
        current_scene.world = dawn_world if 121 <= f <= 180 else (launch_world if 61 <= f <= 120 else previous_world)
    select_world._s05_world_handler = True
    bpy.app.handlers.frame_change_pre.append(select_world)

    # Reuse the adopted Scene 4 coastline, tower, pad, VAB and dawn lighting.
    # Set visibility per cut: this very large landscape otherwise crosses the other sets.
    before_b3 = set(bpy.data.objects)
    pad = build_coastal_launchpad(tripo_dir=tripo_dir)
    # A long lens across the lagoon: only modify this scene's copy of the cape.
    import random
    import bmesh
    from ..s04_launchpad import _dune_height
    rng=random.Random(506)
    cape=bpy.data.objects["Pad_CoastalCape"]
    def shore(x):
        return -250+16*math.sin(x*.033)+8*math.sin(x*.083)
    for vertex in cape.data.vertices:
        x,y,z=vertex.co
        vertex.co.z=min(z, (y-shore(x))*.24)
    cape.data.update()
    bpy.ops.mesh.primitive_plane_add(size=2,location=(PAD_ORIGIN_X,-620,0))
    lagoon=bpy.context.object
    lagoon.name="B3_Lagoon"
    lagoon.scale=(800,430,1)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    water=_solid_mat(bpy,"Mat_Lagoon",(.008,.028,.049),roughness=.21)
    lagoon.data.materials.append(water)
    wn=water.node_tree
    surface=wn.nodes.get("Principled BSDF")
    surface.inputs["IOR"].default_value=1.333
    coords=wn.nodes.new("ShaderNodeTexCoord")
    bump_source=None
    for wavelength,amount in ((.24,.10),(1.45,.014)):
        stretch=wn.nodes.new("ShaderNodeVectorMath")
        stretch.operation="MULTIPLY"
        stretch.inputs[1].default_value=(.36,2.1,1)
        wn.links.new(coords.outputs["Object"],stretch.inputs[0])
        wave=wn.nodes.new("ShaderNodeTexNoise")
        wave.inputs["Scale"].default_value=wavelength
        wave.inputs["Detail"].default_value=3
        wn.links.new(stretch.outputs[0],wave.inputs[0])
        bump=wn.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value=amount
        bump.inputs["Strength"].default_value=.52
        wn.links.new(wave.outputs[0],bump.inputs["Height"])
        if bump_source is not None:
            wn.links.new(bump_source,bump.inputs["Normal"])
        bump_source=bump.outputs[0]
    wn.links.new(bump_source,surface.inputs["Normal"])
    # Low irregular belts of coastal scrub with a break at the road.
    mesh=bpy.data.meshes.new("Scrub")
    belt=bpy.data.objects.new("B3_Marsh",mesh)
    scene.collection.objects.link(belt)
    for i,color in enumerate(((.024,.042,.016),(.045,.057,.025),(.085,.076,.028),(.018,.036,.025))):
        mesh.materials.append(_solid_mat(bpy,f"Marsh_{i}",color,roughness=.92))
    bm=bmesh.new()
    for j in range(7500):
        x=rng.uniform(-255,255)
        y=shore(x)+rng.uniform(3,39)
        if abs(y+185-.7*(x+245))<7:continue
        z=min(_dune_height(x,y),(y-shore(x))*.24)
        r=rng.uniform(.35,1.95)*(.8+.3*math.sin(x*.09)+.23*math.sin(y*.22))
        height=r*rng.uniform(.5,1.65)
        mat=rng.randrange(4)
        verts=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)['verts']
        for v in verts:
            v.co=Vector((PAD_ORIGIN_X+x,y,z))+Vector((v.co.x*r,v.co.y*r,v.co.z*height))*rng.uniform(.72,1.3)
            for face in v.link_faces:face.material_index=mat
    bm.to_mesh(mesh)
    bm.free()
    b3_objects = set(bpy.data.objects) - before_b3
    for obj in b3_objects:
        for frame, hidden in ((1, True), (120, True), (121, False), (180, False), (181, True)):
            obj.hide_render = hidden
            obj.keyframe_insert(data_path="hide_render", frame=frame)
    rocket = pad["saturn"]["root"]
    # Saturn V nominal SI approximation. Compress 8.60 flight seconds
    # into this shot, integrating the rising thrust/weight ratio at 240 Hz.
    heights = {}
    speed, altitude = 1.5*.3048, 0.
    for frame in range(121,181):
        heights[frame] = altitude
        rocket.location = (PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + altitude)
        rocket.keyframe_insert("location",frame=frame)
        for step in range(35):
            t = ((frame-121)*35+step+.5)/240
            mass = (6500000-26000*t)*.45359237
            acceleration = 7500000*4.448221615/mass - 9.80665
            altitude += (speed+.5*acceleration/240)/240
            speed += acceleration/240

    # Noise-driven volume for exhaust: tapered column grows with the rocket.
    smoke = bpy.data.materials.new("Mat_B3_ExhaustVolume")
    smoke.use_nodes = True
    nodes = smoke.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    vol = nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.90, 0.91, 0.92, 1.0)
    tex = nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 5.0
    tex.inputs["Detail"].default_value = 3.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (0.32, 0.32, 0.32, 1.0)
    smoke.node_tree.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    smoke.node_tree.links.new(ramp.outputs["Color"], vol.inputs["Density"])
    smoke.node_tree.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=28.0, radius2=12.0, depth=1.0, location=(PAD_ORIGIN_X, PAD_ORIGIN_Y, PAD_TOP_Z + 30.0))
    plume = bpy.context.active_object
    plume.name = "B3_GrowingExhaustVolume"
    plume.data.materials.append(smoke)
    for frame, rise in heights.items():
        height = max(.1,rise)
        plume.scale.z = height
        plume.location.z = PAD_TOP_Z + height / 2
        plume.keyframe_insert("scale", frame=frame)
        plume.keyframe_insert("location", frame=frame)
    for frame, hidden in ((1, True), (120, True), (121, False), (180, False), (181, True)):
        plume.hide_render = hidden
        plume.keyframe_insert("hide_render", frame=frame)

    # Turbulent luminous base moves with the stage; scattered light stays at the pad.
    flame = smoke.copy()
    fn = flame.node_tree
    fv = next(n for n in fn.nodes if n.type=="PRINCIPLED_VOLUME")
    fv.inputs["Emission Color"].default_value=(1,.28,.008,1)
    grain = next(n for n in fn.nodes if n.type=="TEX_NOISE")
    grain.noise_dimensions='4D'
    grain.inputs["Scale"].default_value=5.2
    field=next(n for n in fn.nodes if n.type=="VALTORGB")
    field.color_ramp.elements[0].position=.49
    field.color_ramp.elements[1].position=.62
    field.color_ramp.elements[1].color=(1.35,1.35,1.35,1)
    fn.links.remove(fv.inputs["Density"].links[0])
    fv.inputs["Density"].default_value=.018
    fn.links.new(field.outputs[0],fv.inputs["Emission Strength"])
    # A feathered, eroded density field hides the edges of overlapping domains.
    links=smoke.node_tree.links
    coord=nodes.new('ShaderNodeTexCoord')
    radius_node=nodes.new('ShaderNodeVectorMath')
    radius_node.operation='DISTANCE'
    radius_node.inputs[1].default_value=(.5,.5,.5)
    links.new(coord.outputs['Generated'],radius_node.inputs[0])
    erode=nodes.new('ShaderNodeMath')
    erode.operation='MULTIPLY'
    links.new(radius_node.outputs['Value'],erode.inputs[0])
    links.new(radius_node.outputs['Value'],erode.inputs[1])
    mask=nodes.new('ShaderNodeMath')
    mask.operation='SUBTRACT'
    links.new(tex.outputs['Fac'],mask.inputs[0])
    links.new(erode.outputs[0],mask.inputs[1])
    links.new(mask.outputs[0],ramp.inputs[0])
    tex.noise_dimensions='4D'
    tex.inputs['Scale'].default_value=9
    tex.inputs['Detail'].default_value=5
    tex.inputs['Roughness'].default_value=.64
    for frame,w in ((121,0),(180,.67)):
        tex.inputs['W'].default_value=w
        tex.inputs['W'].keyframe_insert('default_value',frame=frame)
    ramp.color_ramp.elements[0].position=.39
    ramp.color_ramp.elements[1].position=.61
    ramp.color_ramp.elements[1].color=(.11,.11,.11,1)
    for j in range(73):
        hot=j<5
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1)
        cloud=bpy.context.object
        cloud.name=f"B3_PadVolume_{j}"
        cloud.data.materials.append(flame if hot else smoke)
        for f,rise in heights.items():
            t=(f-121)/59
            if hot:
                length=55+7*math.sin(.33*f+j)
                cloud.scale=(6.4+j,6.4+j,length)
                cloud.location=(PAD_ORIGIN_X+(j-2)*1.7,PAD_ORIGIN_Y-1,PAD_TOP_Z+rise-length+2.6)
                if j==0:
                    grain.inputs["W"].default_value=f*.065
                    grain.inputs["W"].keyframe_insert("default_value",frame=f)
            else:
                # Deluge outruns the vehicle. A second front rises behind the tower.
                age=max(.015,t*1.12+.86-(j%13)*.093)
                r=(35+15*math.sin(7.3*j))*age**.72
                side=1 if j%2 else -1
                cloud.scale=(1.28*r,r,r*(.83+.24*math.cos(3.73*j)))
                cloud.location=(PAD_ORIGIN_X+side*(19+age*(74+52*math.sin(j*1.74)))-26*t*t,
                                PAD_ORIGIN_Y+70+42*math.cos(j*2.7),
                                PAD_TOP_Z-12+age*(9+4.8*(j%7))+22*t*t)
                if j%4==0:
                    cloud.location=(PAD_ORIGIN_X-24-52*age+18*math.sin(j),
                                    PAD_ORIGIN_Y+67+16*math.cos(j),
                                    PAD_TOP_Z-15+age*(56+17*math.sin(j*3)))
                if j%4==1:
                    cloud.location=(PAD_ORIGIN_X+side*(52+age*98)*math.cos(j*3.1),
                                    PAD_ORIGIN_Y-55-18*math.cos(j*2.7),10+7*age)
                    cloud.scale=(1.3*r,r,r*.54)
                if j in (6,7,8,9,10,11):
                    cloud.location=(PAD_ORIGIN_X+(j-8.5)*10,-54,11)
                    cloud.scale=(26,20,16+9*t)
                cloud.rotation_euler.y=side*age*.17*math.cos(j)
                cloud.keyframe_insert("rotation_euler",frame=f)
            cloud.keyframe_insert("scale",frame=f)
            cloud.keyframe_insert("location",frame=f)
        for f,hidden in ((120,True),(121,False),(180,False),(181,True)):
            cloud.hide_render=hidden
            cloud.keyframe_insert("hide_render",frame=f)
    for side in (-1,1):
        spill=add_light("B3_TrenchSpill","POINT",(PAD_ORIGIN_X+side*43,-9,16),
                        energy=0,color=(1,.38,.07),size=15)
        for f,power in ((120,0),(121,2550000),(140,3200000),(161,1150000),(180,330000),(181,0)):
            spill.data.energy=power
            spill.data.keyframe_insert("energy",frame=f)
    glow=add_light("B3_PadBounce","POINT",(PAD_ORIGIN_X,PAD_ORIGIN_Y-7,PAD_TOP_Z+4),
                   energy=0,color=(1,.29,.04),size=9)
    for f,power in ((120,0),(121,1850000),(142,3700000),(165,1950000),(179,820000),(180,770000),(181,0)):
        glow.data.energy=power
        glow.data.keyframe_insert("energy",frame=f)

    # =========================================================================
    # SET B4 (X=1200): Earth Orbit S-IVB 3rd Stage Separation (CSM + Gold-Foil LM)
    # =========================================================================
    ox4 = 1200.0
    earth_arc = build_earth_planet("B4_EarthArc", location=(ox4 + 45.0, -10.0, -175.0), radius=130.0, previs_root=previs_root)
    # Confine atmospheric emission to a thin limb. Preserve the day map.
    et = earth_arc.data.materials[0].node_tree
    ocean = et.nodes.get("Principled BSDF")
    ocean.inputs["Emission Color"].default_value=(.035,.32,1.,1.)
    rim_power = et.nodes.new("ShaderNodeMath")
    rim_power.operation="POWER"
    rim_power.inputs[1].default_value=5
    tint=et.nodes.new("ShaderNodeMixRGB")
    tint.blend_type="MULTIPLY"
    tint.inputs[0].default_value=1.
    tint.inputs[2].default_value=(.23,.63,1,1)
    base=ocean.inputs["Base Color"]
    et.links.new(base.links[0].from_socket,tint.inputs[1])
    et.links.new(tint.outputs[0],base)
    weight = next(n for n in et.nodes if n.type=="LAYER_WEIGHT")
    gain = ocean.inputs["Emission Strength"].links[0].from_node
    et.links.new(weight.outputs["Facing"],rim_power.inputs[0])
    et.links.new(rim_power.outputs[0],gain.inputs[0])
    gain.inputs[1].default_value=3.2
    earth_arc.rotation_euler = (math.radians(32.0), math.radians(15.0), math.radians(45.0))
    build_moon_planet("B4_DistantMoon", location=(ox4 + 48.0, 160.0, 32.0), radius=4.8, emission_strength=0.85, previs_root=previs_root)

    # Docked CSM + LM after extraction
    csm = load_tripo_asset("apollo_csm", name="B4_ApolloCSM", target_length=11.0, ground_z=False, tripo_dir=tripo_dir)
    lm = load_tripo_asset("apollo_lm", name="B4_ApolloLM", target_length=6.8, ground_z=False, tripo_dir=tripo_dir)
    stack = bpy.data.objects.new("B4_CSM_LM_Stack", None)
    bpy.context.scene.collection.objects.link(stack)
    csm["root"].parent = stack
    csm["root"].location = (0.0, -3.5, 0.0)
    lm["root"].parent = stack
    lm["root"].location = (0.0, 3.5, 0.0)
    # Post-extraction coast in a local inertial frame. No continuous SPS burn.
    sivb = load_tripo_asset("sivb_stage", name="B4_SIVB_Spent", target_length=14.0, ground_z=False, tripo_dir=tripo_dir)
    stack.rotation_euler = tuple(map(math.radians,(18,-12,142)))
    stack_end=Vector((ox4+9,26,7.5))
    stage_end=Vector((ox4+12,37,-4.5))
    separation=(stack_end-stage_end).normalized()
    for f in range(180,241):
        seconds=(f-240)/24*4
        distance=1.2*.3048*seconds
        stack.location=stack_end+.48*distance*separation
        sivb["root"].location=stage_end-.52*distance*separation
        sivb["root"].rotation_euler=tuple(map(math.radians,(32,-22,-55+.18*seconds)))
        for obj in (stack,sivb["root"]):
            obj.keyframe_insert("location",frame=f)
        sivb["root"].keyframe_insert("rotation_euler",frame=f)

    add_light("B4_ShipFill", "AREA", (ox4 - 25.0, 10.0, 30.0), energy=18000.0, color=(0.68, 0.79, 1.0), target=(ox4, 20.0, 0.0), size=30.0)
    b4_sun = add_light("Sun_B4_Orbit", "SUN", (ox4 + 80.0, -60.0, 50.0), energy=3.0, color=(1.0, 0.96, 0.90), target=(ox4, 20.0, 0.0), angle_deg=0.5)

    for light, start, end in ((b2_sun, 61, 120), (b4_sun, 181, 240)):
        for frame, hidden in ((1, True), (start - 1, True), (start, False), (end, False), (min(240, end + 1), end < 240)):
            light.hide_render = hidden
            light.keyframe_insert("hide_render", frame=frame)

    # =========================================================================
    # Multi-Cut Camera (4 sharp cuts: B1 [1-60], B2 [61-120], B3 [121-180], B4 [181-240])
    # =========================================================================
    cam = create_camera("Cam_S05", lens=28.0, clip_end=25000.0)
    cam["s05_world_owner"] = True
    scene.camera = cam
    # Cut B1: Cockpit Pair (Frame 19) — unobstructed low-angle framing female+male gold visors!
    # A common damped camera mount response, below 6 Hz for the preview.
    for f in range(1,61):
        t=(f-1)/24
        u=(f-1)/59
        a=min(1,max(0,(t-.24)*2.4))*(.72+.28*math.cos(4.7*t))
        x=a*(.006*math.sin(19*t)+.003*math.sin(29*t))
        z=a*(.008*math.sin(25*t+.7)+.004*math.sin(11*t))
        keyframe_camera(cam,f,(.24+.06*u+x,1.98-.08*u,1.13+.01*u+z),
                        (-.114-.6*x,.10,1.31-.5*z),lens=37.)
    # Cut B2: 5x F-1 Engines Ultra-Low (Frame 20) — clear trench view looking up at all 5 gleaming bells!
    keyframe_camera(cam, 61, (ox2 + 0.25, -9.9, -2.82), (ox2, 0.0, 5.7), lens=27.0)
    keyframe_camera(cam, 120, (ox2 + 0.38, -9.35, -2.90), (ox2, 0.0, 5.54), lens=26.5)
    # Cut B3: Fixed Coastal Rocket Road Panorama (Frame 21)
    keyframe_camera(cam, 121, (695.,-920.,31.),(800.,0.,96.),lens=74.)
    keyframe_camera(cam, 179, (695.,-920.,31.),(800.,0.,96.),lens=74.)
    # Cut B4: Earth Orbit Stage Separation (Frame 22)
    keyframe_camera(cam, 180, (ox4 - 35.0, 49.0, 16.0), (ox4 + 6.0, 22.0, 5.5), lens=34.0)
    keyframe_camera(cam, 240, (ox4 - 35.0, 49.0, 16.0), (ox4 + 6.0, 22.0, 5.5), lens=34.0)
    _set_constant_interpolation(cam)

    return {"rocket": rocket, "stack": stack, "camera": cam, "csm": csm, "lm": lm, "sivb": sivb}
