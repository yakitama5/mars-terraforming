"""Surface material and flush maintenance hardware for the AURORA panels."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from .aurora_foil import normalize_wrap_uv
from .spec import resolve_texture


PANEL_UV = "PanelWrap"


def wrap_panels(obj: Any, axial_length: float, phase: float) -> None:
    normalize_wrap_uv(obj)
    uv = obj.data.uv_layers.active
    uv.name = PANEL_UV
    coverage = 0.976 * axial_length / 8.25
    for loop in uv.data:
        u, v = loop.uv
        loop.uv = (u + phase, 0.5 - 0.5*coverage + coverage*v)


def make_panel_material(bpy: Any, previs_root: Path | None) -> Any:
    material = bpy.data.materials.new("Mat_AURORA_ServicedPanels")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = PANEL_UV
    uv.location = (-760, 50)
    images = {}
    for name, channel, x, y in (
        ("color", "sRGB", -540, 280),
        ("finish", "Non-Color", -540, -20),
        ("normal", "Non-Color", -540, -320),
    ):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.label = f"AURORA panel {name}"
        path = resolve_texture(f"aurora_panels_{name}", previs_root)
        if path is None:
            raise FileNotFoundError(f"Missing AURORA panel {name} map")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = channel
        node.location = (x, y)
        tree.links.new(uv.outputs["UV"], node.inputs["Vector"])
        images[name] = node

    packed = tree.nodes.new("ShaderNodeSeparateColor")
    packed.label = "Clear coat, roughness, metal"
    packed.mode = "RGB"
    packed.location = (-280, -20)
    tree.links.new(images["finish"].outputs["Color"], packed.inputs["Color"])
    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.uv_map = PANEL_UV
    normal.inputs["Strength"].default_value = 0.96
    normal.location = (-280, -280)
    tree.links.new(images["normal"].outputs["Color"], normal.inputs["Color"])
    coat_roughness = tree.nodes.new("ShaderNodeMath")
    coat_roughness.operation = "MULTIPLY"
    coat_roughness.inputs[1].default_value = 0.68
    coat_roughness.location = (-100, -110)
    tree.links.new(packed.outputs["Green"], coat_roughness.inputs[0])

    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (140, 280)
    bsdf.inputs["Specular IOR Level"].default_value = 0.39
    bsdf.inputs["Coat IOR"].default_value = 1.46
    tree.links.new(images["color"].outputs["Color"], bsdf.inputs["Base Color"])
    tree.links.new(packed.outputs["Red"], bsdf.inputs["Coat Weight"])
    tree.links.new(packed.outputs["Green"], bsdf.inputs["Roughness"])
    tree.links.new(packed.outputs["Blue"], bsdf.inputs["Metallic"])
    tree.links.new(coat_roughness.outputs[0], bsdf.inputs["Coat Roughness"])
    tree.links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    tree.links.new(normal.outputs["Normal"], bsdf.inputs["Coat Normal"])
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (440, 280)
    tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return material


def _finish_material(
    bpy: Any, name: str, color: tuple[float, float, float], metallic: float, roughness: float,
) -> Any:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    space = tree.nodes.new("ShaderNodeTexCoord")
    grain = tree.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 27.0
    grain.inputs["Detail"].default_value = 2.6
    tree.links.new(space.outputs["Generated"], grain.inputs["Vector"])
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*(channel*.88 for channel in color),1)
    mix.inputs[2].default_value = (*color,1)
    tree.links.new(grain.outputs["Fac"], mix.inputs[0])
    tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    return material


def _mesh(bpy: Any, ship: Any, name: str, vertices: list, faces: list, materials: list, indices: list) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for material in materials:
        mesh.materials.append(material)
    for polygon, material_index in zip(mesh.polygons, indices):
        polygon.material_index = material_index
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = ship
    mesh.update()
    return obj


def _point(radius: float, axial: float, angle: float, tangent: float, lift: float = 0.0) -> tuple[float, float, float]:
    theta = angle + tangent/radius
    return ((radius+lift)*math.cos(theta), axial, (radius+lift)*math.sin(theta))


def _hatch(bpy: Any, ship: Any, angle: float, materials: list) -> None:
    radius, axial = 3.16, -4.92
    half_width, half_height, corner = 0.78, 0.69, 0.135
    contour = []
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(6):
            theta = math.radians(i*90 + 18*j)
            contour.append((
                u*(half_width-corner) + corner*math.cos(theta),
                v*(half_height-corner) + corner*math.sin(theta),
            ))
    dense_contour = []
    for index, start in enumerate(contour):
        end = contour[(index+1)%len(contour)]
        count = max(1,math.ceil(math.dist(start,end)/.067))
        for step in range(count):
            t=step/count
            dense_contour.append(tuple(a+t*(b-a) for a,b in zip(start,end)))
    count = len(dense_contour)

    # Subdivide the long sides and fill the hatch in rings so that it follows the cylinder.
    rings = ((1.0,.006),(.979,.011),(.951,.023),(.75,.025),(.55,.025),(.34,.025),(.15,.025))
    vertices = [
        _point(radius,axial+u*scale,angle,v*scale,lift)
        for scale,lift in rings
        for u,v in dense_contour
    ]
    vertices.append(_point(radius,axial,angle,0.0,.025))
    faces,indices=[],[]
    for ring in range(len(rings)-1):
        for index in range(count):
            new = (index+1)%count
            base=ring*count
            faces.append((base+index,base+new,base+count+new,base+count+index))
            indices.append(min(ring,2))
    begin = (len(rings)-1)*count
    for index in range(count):
        faces.append((begin+index,begin+(index+1)%count,len(vertices)-1))
        indices.append(2)
    cover = _mesh(bpy,ship,"AURORA_FlushServiceHatch",vertices,faces,materials,indices)
    for polygon in cover.data.polygons:
        polygon.use_smooth = polygon.material_index == 2

    hardware_v,hardware_f,hardware_i=[],[],[]
    for u,v in ((-.58,-.51),(.58,-.51),(-.58,.51),(.58,.51),(0.0,-.57),(0.0,.57)):
        base=len(hardware_v)
        n=8
        for size,lift in ((.037,.026),(.033,.038),(.012,.039),(.009,.034)):
            for step in range(n):
                phi=math.tau*step/n
                hardware_v.append(_point(radius,axial+u+size*math.cos(phi),angle,v+size*math.sin(phi),lift))
        for layer in range(3):
            for k in range(n):
                a=base+layer*n+k
                j=base+layer*n+(k+1)%n
                hardware_f.append((a,j,j+n,a+n))
                hardware_i.append(1 if layer<2 else 0)
        hardware_f.append(tuple(base+3*n+k for k in range(n)))
        hardware_i.append(0)
    _mesh(bpy,ship,"AURORA_ServiceHatchFasteners",hardware_v,hardware_f,materials,hardware_i)


def _collar(bpy: Any, ship: Any, materials: list) -> None:
    radius, axial, count = 3.10, 8.19, 96
    profile = ((-.105,.006),(-.072,.018),(-.038,.028),(.046,.028),(.082,.017),(.108,.006))
    vertices = [
        _point(radius, axial+along, math.tau*part/count, 0.0, raised)
        for along,raised in profile for part in range(count)
    ]
    faces,indices=[],[]
    for row in range(len(profile)-1):
        for part in range(count):
            idx=row*count+part
            following=row*count+(part+1)%count
            faces.append((idx,idx+count,following+count,following))
            indices.append(0 if row in (0,len(profile)-2) else 1)
    collar = _mesh(bpy,ship,"AURORA_ForwardPanelCollar",vertices,faces,materials,indices)
    for polygon in collar.data.polygons:
        polygon.use_smooth = True

    studs, stud_faces, stud_materials = [], [], []
    sides = 8
    for number in range(14):
        angle = math.tau*(number+.25)/14
        base = len(studs)
        for head_radius,lift in ((.041,.027),(.034,.039),(.013,.040)):
            for step in range(sides):
                phase = math.tau*step/sides
                studs.append(_point(radius, axial+head_radius*math.cos(phase),
                                    angle, head_radius*math.sin(phase), lift))
        for ring in range(2):
            for step in range(sides):
                a = base+ring*sides+step
                b = base+ring*sides+(step+1)%sides
                stud_faces.append((a,b,b+sides,a+sides))
                stud_materials.append(1)
        stud_faces.append(tuple(base+2*sides+j for j in range(sides)))
        stud_materials.append(0)
    _mesh(bpy,ship,"AURORA_ForwardCollarFasteners",studs,stud_faces,materials,stud_materials)


def add_panel_hardware(bpy: Any, ship: Any) -> None:
    gasket=_finish_material(bpy,"Mat_AURORA_PanelGasket",(.115,.087,.064),.38,.51)
    edge=_finish_material(bpy,"Mat_AURORA_HatchEdge",(.31,.258,.203),.62,.40)
    painted=_finish_material(bpy,"Mat_AURORA_HatchPaint",(.610,.558,.497),.038,.45)
    materials=[gasket,edge,painted]
    for angle in (math.radians(42),math.radians(222)):
        _hatch(bpy,ship,angle,materials)
    _collar(bpy,ship,materials)
