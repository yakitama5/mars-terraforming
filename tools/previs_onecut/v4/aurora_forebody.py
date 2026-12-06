"""Build the AURORA's curved viewport wells and layered docking assembly."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .aurora_skin import PANEL_UV, _finish_material


SHOULDER = 11.20
NOSE_PROFILE = (
    (SHOULDER, 3.10), (11.52, 3.101), (11.92, 3.07), (12.36, 3.02),
    (12.84, 2.94), (13.33, 2.83), (13.84, 2.70), (14.35, 2.55),
    (14.84, 2.39), (15.25, 2.24), (15.66, 2.10), (15.78, 2.07),
)

PAINT, GASKET, EDGE, FRAME, GLASS, ANODIZED, ALLOY = range(7)


@dataclass(frozen=True)
class Port:
    axial: float
    degrees: float
    half_axial: float
    half_tangent: float
    corner: float
    sweep: float = 0.0
    taper: float = 0.0

    @property
    def angle(self) -> float:
        return math.radians(self.degrees)

    def bounds(self, radius: float) -> tuple[float, float, float, float]:
        u = self.half_axial + .17
        v = (self.half_tangent + .17 + abs(self.sweep)) / radius
        return self.axial-u, self.axial+u, self.angle-v, self.angle+v


HABITAT = tuple(
    Port(axial, angle, .47, .53, .15, sweep)
    for angle in (35, 215)
    for axial, sweep in ((5.40, .018), (6.82, -.018))
)
COCKPIT = (
    Port(13.42, 32, .68, .76, .21, .080, .20),
    Port(13.23, 72, .70, .65, .19, -.046, .10),
    Port(13.23, 108, .70, .65, .19, .046, .10),
    Port(13.42, 148, .68, .76, .21, -.080, .20),
)


def trim_original_forebody(axial: float, angle: float, radius: float) -> bool:
    if axial >= SHOULDER:
        return True
    if radius < 2.76:
        return False
    angle %= math.tau
    for port in HABITAT:
        low, high, left, right = port.bounds(3.10)
        if low < axial < high and left < angle < right:
            return True
    return False


def _nose_radius(axial: float) -> float:
    for (start, r0), (end, r1) in zip(NOSE_PROFILE, NOSE_PROFILE[1:]):
        if axial <= end:
            return r0 + (r1-r0) * (axial-start)/(end-start)
    return NOSE_PROFILE[-1][1]


def _fore_radius(axial: float) -> float:
    return 3.10 if axial <= SHOULDER else _nose_radius(axial)


class Surface:
    """Ship-local cylindrical surface with per-corner UVs across the wrap seam."""

    def __init__(self) -> None:
        self.vertices = []
        self.uvs = []
        self.faces = []
        self.materials = []

    def point(self, axial: float, angle: float, radius: float) -> int:
        index = len(self.vertices)
        self.vertices.append((radius*math.cos(angle), axial, radius*math.sin(angle)))
        self.uvs.append((angle/math.tau + .06, .988 - .976*(axial-2.95)/8.25))
        return index

    def face(self, vertices: tuple[int, ...], material: int) -> None:
        self.faces.append(vertices)
        self.materials.append(material)

    def bridge(self, outer: list[int], inner: list[int], material: int, *, closed: bool = True) -> None:
        count = len(outer)
        for i in range(count if closed else count-1):
            j = (i+1) % count
            self.face((outer[i], outer[j], inner[j], inner[i]), material)

    def create(self, bpy: Any, ship: Any, name: str, materials: list[Any], *, uv: bool = False) -> Any:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        for material in materials:
            mesh.materials.append(material)
        layer = mesh.uv_layers.new(name=PANEL_UV) if uv else None
        for polygon, material in zip(mesh.polygons, self.materials):
            polygon.material_index = material
            polygon.use_smooth = material != GLASS
            if layer is not None:
                uvs = [self.uvs[index] for index in polygon.vertices]
                crosses_wrap = max(u for u, _ in uvs) - min(u for u, _ in uvs) > .5
                for index, (u, v) in zip(polygon.loop_indices, uvs):
                    layer.data[index].uv = (u + (crosses_wrap and u < .5), v)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = ship
        return obj


def _rim_point(port: Port, u: float, v: float) -> tuple[float, float]:
    """Intersect a ray with the rounded, mildly swept outline of a viewport."""
    low, high = 0.0, 1.6
    for _ in range(13):
        fraction = (low+high)/2
        x = u*fraction
        y = v*fraction - port.sweep*x/port.half_axial
        half_v = port.half_tangent*(1 - port.taper*x/(2*port.half_axial))
        dx = abs(x) - port.half_axial + port.corner
        dy = abs(y) - half_v + port.corner
        distance = math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0)
        if distance <= port.corner:
            low = fraction
        else:
            high = fraction
    return u*low, v*low


def _build_port(surface: Surface, screws: Surface, port: Port, boundary: list[tuple[int, float, float]]) -> None:
    radius = _fore_radius(port.axial)
    coordinates = [
        _rim_point(port, axial-port.axial, (angle-port.angle)*radius)
        for _, axial, angle in boundary
    ]
    row = [index for index, _, _ in boundary]
    profile = (
        (1.043, .001, PAINT), (1.016, -.020, GASKET),
        (.984, .014, EDGE), (.952, .029, EDGE), (.830, .027, FRAME),
        (.803, -.011, EDGE), (.779, -.061, GASKET),
    )
    for scale, rise, material in profile:
        inner = []
        for u, v in coordinates:
            axial = port.axial + u*scale
            angle = port.angle + v*scale/radius
            inner.append(surface.point(axial, angle, _fore_radius(axial)+rise))
        surface.bridge(row, inner, material)
        row = inner

    # Each pane sits in a single plane tangent to the tapered hull.
    pitch = (_fore_radius(port.axial+.06)-_fore_radius(port.axial-.06))/.12
    pane = []
    for u, v in coordinates:
        offset = u*.757
        bearing = v*.757/radius
        glass_radius = (radius - .108 + pitch*offset)/math.cos(bearing)
        pane.append(surface.point(port.axial+offset, port.angle+bearing, glass_radius))
    surface.bridge(row, pane, GASKET)
    surface.face(tuple(pane), GLASS)

    for axial_sign, tangent_sign in ((-1, -1),(-1, 1),(1, -1),(1, 1)):
        u, v = _rim_point(port, axial_sign*port.half_axial, tangent_sign*port.half_tangent)
        axial = port.axial + u*1.105
        angle = port.angle + v*1.105/radius
        _fastener(screws, axial, angle, _fore_radius(axial), .035, .016)


def _build_body(
    bpy: Any, ship: Any, name: str, start: float, end: float, ports: tuple[Port, ...], materials: list[Any],
) -> tuple[Any, Any]:
    surface, screws = Surface(), Surface()
    bounds = [port.bounds(_fore_radius(port.axial)) for port in ports]
    count = math.ceil((end-start)/.105)
    axial = sorted(
        {start+(end-start)*i/count for i in range(count+1)}
        | {value for low, high, _, _ in bounds for value in (low, high)}
        | {value for value, _ in NOSE_PROFILE if start < value < end}
    )
    angles = sorted(
        {math.tau*i/192 for i in range(192)}
        | {value for _, _, left, right in bounds for value in (left, right)}
    )
    grid = [[surface.point(y, a, _fore_radius(y)) for a in angles] for y in axial]
    for i in range(len(axial)-1):
        middle_y = (axial[i]+axial[i+1])/2
        for j in range(len(angles)):
            following = (j+1)%len(angles)
            middle_a = (angles[j]+(angles[following] if following else math.tau))/2
            if any(low < middle_y < high and left < middle_a < right for low, high, left, right in bounds):
                continue
            surface.face((grid[i][j], grid[i+1][j], grid[i+1][following], grid[i][following]), PAINT)

    for port, (low, high, left, right) in zip(ports, bounds):
        first, last = axial.index(low), axial.index(high)
        near, far = angles.index(left), angles.index(right)
        indices = [
            *((i, near) for i in range(first, last)),
            *((last, j) for j in range(near, far)),
            *((i, far) for i in range(last, first, -1)),
            *((first, j) for j in range(far, near, -1)),
        ]
        _build_port(surface, screws, port, [(grid[i][j], axial[i], angles[j]) for i, j in indices])
    return surface.create(bpy, ship, name, materials, uv=True), screws.create(bpy, ship, f"{name}_Rivets", materials)


def _fastener(surface: Surface, axial: float, angle: float, radius: float, size: float, rise: float) -> None:
    rings = []
    for scale, height in ((1.0, 0), (.90, rise), (.38, rise+.002), (.27, rise*.64)):
        rings.append([
            surface.point(
                axial+size*scale*math.cos(phase),
                angle+size*scale*math.sin(phase)/radius,
                radius+height,
            )
            for phase in (math.tau*i/8 for i in range(8))
        ])
    for a, b, material in zip(rings, rings[1:], (GASKET, ALLOY, FRAME)):
        surface.bridge(a, b, material)
    surface.face(tuple(rings[-1]), GASKET)


def _turned(surface: Surface, profile: tuple, *, center: float = 0, sweep: float = math.tau) -> None:
    closed = sweep >= math.tau
    segments = 144 if closed else max(6, math.ceil(sweep*35))
    steps = segments if closed else segments+1
    angles = [center - .5*sweep + sweep*i/segments for i in range(steps)]
    rings = [[surface.point(y, angle, radius) for angle in angles] for y, radius, _ in profile]
    for (_, _, material), a, b in zip(profile, rings, rings[1:]):
        surface.bridge(b, a, material, closed=closed)
    if not closed:
        surface.face(tuple(row[0] for row in rings), profile[-1][2])
        surface.face(tuple(row[-1] for row in reversed(rings)), profile[-1][2])


def _build_docking_assembly(bpy: Any, ship: Any, materials: list[Any]) -> list[Any]:
    shoulder, neck, face, fittings = Surface(), Surface(), Surface(), Surface()
    _turned(shoulder, (
        (11.09, 3.099, GASKET), (11.105, 3.13, FRAME), (11.155, 3.16, EDGE),
        (11.235, 3.17, ALLOY), (11.295, 3.145, ANODIZED), (11.33, 3.104, GASKET),
    ))
    _turned(neck, (
        (15.63, 2.115, GASKET), (15.73, 2.162, FRAME), (15.88, 2.155, ALLOY),
        (16.01, 2.095, GASKET), (16.08, 2.066, ANODIZED), (16.49, 2.073, ANODIZED),
        (16.505, 2.085, FRAME), (16.555, 2.085, FRAME), (16.57, 2.075, ANODIZED),
        (16.66, 2.076, ANODIZED),
        (16.74, 2.168, EDGE), (16.85, 2.19, FRAME), (17.10, 2.11, GASKET),
    ))
    _turned(face, (
        (16.89, 2.09, GASKET), (16.97, 2.31, FRAME), (17.10, 2.40, ALLOY),
        (17.34, 2.42, EDGE), (17.45, 2.37, FRAME), (17.62, 2.36, FRAME),
        (17.78, 2.32, ALLOY), (17.91, 2.21, ALLOY), (17.91, 1.85, EDGE),
        (17.82, 1.75, GASKET), (17.62, 1.70, ANODIZED), (17.39, 1.53, GASKET),
        (17.39, 0.001, GASKET),
    ))

    for index in range(24):
        angle = math.tau*(index+.25)/24
        _fastener(fittings, 15.805, angle, 2.157, .045, .019)
        if index % 2 == 0:
            _fastener(fittings, 17.54, angle, 2.36, .055, .027)
            _fastener(fittings, 11.207, angle, 3.164, .048, .025)
        if index % 3 == 0:
            _turned(neck, (
                (16.02, 2.063, FRAME), (16.08, 2.128, ALLOY), (16.17, 2.16, FRAME),
                (16.60, 2.158, FRAME), (16.73, 2.13, ANODIZED), (16.77, 2.06, GASKET),
            ), center=angle, sweep=.176)
            _fastener(fittings, 16.185, angle, 2.155, .049, .023)
            _fastener(fittings, 16.57, angle, 2.155, .046, .022)
            _turned(face, (
                (17.06, 2.405, FRAME), (17.15, 2.53, ALLOY), (17.29, 2.55, FRAME),
                (17.56, 2.55, EDGE), (17.71, 2.47, ALLOY), (17.76, 2.35, GASKET),
            ), center=angle+.075, sweep=.151)
            _fastener(fittings, 17.43, angle+.075, 2.55, .060, .021)

    for degrees in (23, 56, 90, 124, 157, 248, 305):
        angle = math.radians(degrees)
        _fastener(fittings, 11.68, angle, _fore_radius(11.68)+.001, .055, .018)
        _fastener(fittings, 14.88, angle, _fore_radius(14.88)+.004, .043, .016)
    for degrees in (38, 143, 271):
        angle = math.radians(degrees)
        _turned(fittings, tuple(
            (axial, _fore_radius(axial)+depth, material)
            for axial, depth, material in (
                (14.61, .002, GASKET), (14.64, .033, ALLOY), (14.68, .043, FRAME),
                (14.86, .042, EDGE), (14.91, .024, FRAME), (14.94, -.002, GASKET),
            )
        ), center=angle, sweep=.154)
        for offset in (-.050, .050):
            _fastener(fittings, 14.75, angle+offset, _fore_radius(14.75)+.042, .032, .013)
    return [
        surface.create(bpy, ship, name, materials)
        for surface, name in (
            (shoulder, "AURORA_CabinFlange"), (neck, "AURORA_DockingNeck"),
            (face, "AURORA_DockingRing"), (fittings, "AURORA_ForebodyFasteners"),
        )
    ]


def build_forebody(bpy: Any, ship: Any, paint: Any) -> list[Any]:
    glass = _finish_material(bpy, "Mat_AURORA_ViewportGlass", (.019, .030, .048), .05, .24)
    glaze = glass.node_tree.nodes["Principled BSDF"]
    glaze.inputs["IOR"].default_value = 1.52
    glaze.inputs["Specular IOR Level"].default_value = .33
    glaze.inputs["Coat Weight"].default_value = .23
    glaze.inputs["Coat Roughness"].default_value = .22
    materials = [
        paint,
        _finish_material(bpy, "Mat_AURORA_RecessSeal", (.038, .031, .025), .23, .56),
        _finish_material(bpy, "Mat_AURORA_WornMachinedEdge", (.363,.333,.294), .56, .43),
        _finish_material(bpy, "Mat_AURORA_GlazingFrame", (.272,.249,.215), .48, .47),
        glass,
        _finish_material(bpy, "Mat_AURORA_DockingNeck", (.106,.124,.135), .66, .42),
        _finish_material(bpy, "Mat_AURORA_DockingAlloy", (.462,.401,.322), .62, .36),
    ]
    return [
        *_build_body(bpy, ship, "AURORA_CleanCeramicFwd", 2.95, SHOULDER, HABITAT, materials),
        *_build_body(bpy, ship, "AURORA_CockpitShell", SHOULDER, NOSE_PROFILE[-1][0], COCKPIT, materials),
        *_build_docking_assembly(bpy, ship, materials),
    ]
