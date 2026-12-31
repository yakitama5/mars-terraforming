import 'dart:math' as math;
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:vector_math/vector_math.dart' as vm;

import 'city_snapshot.dart';

/// One coordinate system for the land mesh, buildings, boundaries and picking.
/// Geography is an authored game map, not surveyed Earth/Mars elevation data.
class CityTerrain {
  CityTerrain({
    required this.earth,
    this.moon = false,
    required this.columns,
    required this.rows,
    required this.plots,
  }) : centers = [
         for (final plot in plots)
           vm.Vector3(
             ((plot.index % columns) +
                     ((plot.index ~/ columns).isOdd ? .5 : 0) -
                     (columns - 1) / 2 -
                     .2) *
                 math.sqrt(3),
             0,
             ((plot.index ~/ columns) - (rows - 1) / 2) * 1.5,
           ),
       ];

  final bool earth, moon;
  final int columns, rows;
  final List<ScenePlot> plots;
  final List<vm.Vector3> centers;

  double get halfWidth => columns * math.sqrt(3) / 2 + 2.6;
  double get halfDepth => rows * .75 + 2.5;
  bool get hasCoast => earth && plots.any((plot) => plot.terrain == 'coast');

  /// A finite circular slice, with enough scenery outside every buildable hex.
  /// This changes the presentation boundary, never the domain's plot layout.
  double get landRadius => math.max(
    2.6,
    centers.fold<double>(
          0,
          (radius, point) => math.max(
            radius,
            math.sqrt(point.x * point.x + point.z * point.z),
          ),
        ) +
        2.0,
  );
  static const waterLevel = -.045;
  double get baseY => -1.35;
  bool get hasRiver => earth;

  bool containsLand(double x, double z, {double inset = 0}) =>
      x * x + z * z <= math.pow(math.max(0, landRadius - inset), 2);

  /// The stream occupies the scenic strip beyond the final construction row.
  /// Its wide meanders remain independent of which facilities are constructed.
  double riverCenterZ(double x) =>
      (rows - 1) * .75 +
      1.60 +
      .32 * math.sin(x * .72 + .45) +
      .18 * math.cos(x * 1.17 - .65) +
      .28 * math.exp(-math.pow((x + 2.4) / 1.3, 2));
  double riverHalfWidth(double x) => .36 + .065 * math.sin(x * .67 + .8);
  double riverDistance(double x, double z) =>
      (z - riverCenterZ(x)).abs() - riverHalfWidth(x);

  /// Negative values mean visible liquid water. Mars keeps a dry valley.
  double waterDistance(double x, double z) => earth
      ? math.min(
          hasCoast ? coastDistance(x, z) + .20 : double.infinity,
          riverDistance(x, z),
        )
      : double.infinity;
  bool isWater(double x, double z) =>
      containsLand(x, z) && waterDistance(x, z) < 0;

  vm.Vector3 center(int index) {
    final offset = plots.indexWhere((plot) => plot.index == index);
    final point = centers[offset];
    return vm.Vector3(point.x, height(point.x, point.z), point.z);
  }

  /// Shared physical pads for meshes, hit targets and construction previews.
  vm.Vector3 buildingCenter(
    int index,
    int slotIndex, {
    bool occupiesWholePlot = false,
  }) {
    final c = center(index);
    final x =
        c.x +
        (occupiesWholePlot
            ? 0
            : slotIndex == 0
            ? -.40
            : .40);
    return surfacePoint(x, c.z, offset: .035);
  }

  vm.Vector3 legacyBuildingCenter(int index, {bool baseLab = false}) {
    if (baseLab) return surfacePoint(1.05, 5.72, offset: .04);
    final point = _legacyPosition(index);
    return surfacePoint(point.x, point.y, offset: .04);
  }

  vm.Vector2 _legacyPosition(int index) {
    final angle = -.94 + (index % 12) * .171;
    final radius = landRadius - .70 - (index ~/ 12) * .85;
    return vm.Vector2(math.sin(angle) * radius, -math.cos(angle) * radius);
  }

  List<vm.Vector3> boundary(int index) {
    final point = center(index);
    return [
      for (var corner = 0; corner < 6; corner++)
        surfacePoint(
          point.x + math.cos((corner * 60 - 30) * math.pi / 180),
          point.z + math.sin((corner * 60 - 30) * math.pi / 180),
          offset: .035,
        ),
    ];
  }

  /// Edges shared by two plots are interior roads, not the edge of the city.
  /// Quantized XZ keys tolerate Float32 coordinates without changing geometry.
  List<(vm.Vector3, vm.Vector3)> boundaryEdges(Set<int> indices) {
    final edges = <String, (vm.Vector3, vm.Vector3)>{};
    String vertexKey(vm.Vector3 point) =>
        '${(point.x * 10000).round()}:${(point.z * 10000).round()}';
    for (final plot in plots.where((plot) => indices.contains(plot.index))) {
      final points = boundary(plot.index);
      for (var i = 0; i < points.length; i++) {
        final a = points[i];
        final b = points[(i + 1) % points.length];
        final ak = vertexKey(a);
        final bk = vertexKey(b);
        final key = ak.compareTo(bk) < 0 ? '$ak/$bk' : '$bk/$ak';
        if (edges.containsKey(key)) {
          edges.remove(key);
        } else {
          edges[key] = (a, b);
        }
      }
    }
    return edges.values.toList();
  }

  vm.Vector3 surfacePoint(double x, double z, {double offset = 0}) =>
      vm.Vector3(x, height(x, z) + offset, z);

  double _terrainHeight(String terrain) => switch (terrain) {
    'ridge' => earth ? .95 : 1.00,
    'mineral' => .40,
    'ice' => .17,
    'coast' => .075,
    'crater' => -.08,
    _ => .22,
  };

  /// Weights of all plots at a point, and how much of them is [kind]. The share
  /// fades out beyond the city, so no deposit ends at the edge of a hex.
  double depositShare(String kind, double x, double z) {
    var weights = 0.0, matching = 0.0;
    for (var i = 0; i < centers.length; i++) {
      final dx = x - centers[i].x, dz = z - centers[i].z;
      final weight = math.exp(-(dx * dx + dz * dz) * 1.1);
      weights += weight;
      if (plots[i].terrain == kind) matching += weight;
    }
    return weights > 1e-10
        ? matching / weights * _smooth(.03, .50, weights)
        : 0;
  }

  /// Opacity of the glossy layer over an ice field. Its edge is ragged, and
  /// continuous, so that frost thins out into dust.
  double iceCoverage(double x, double z) => earth
      ? 0
      : .92 *
            _smooth(
              .44,
              .76,
              depositShare('ice', x, z) +
                  .24 * (noise(x * 1.9 + 3, z * 1.9) - .5) +
                  .08 * (noise(x * 4.7, z * 4.7 + 9) - .5),
            );

  /// Opacity of the metallic layer over an ore field, strongest on its veins.
  double mineralCoverage(double x, double z) => earth
      ? 0
      : .88 *
            _smooth(
              .52,
              .92,
              depositShare('mineral', x, z) * (.62 + .50 * _vein(x, z)),
            );

  /// Winding bands, 1 along the middle of a vein.
  static double _vein(double x, double z) {
    final bend = noise(x * 1.7 - 4, z * 1.7 + 6);
    return _smooth(
      .62,
      .96,
      1 - (2 * noise(x * 1.5 + bend, z * 2.2) - 1).abs(),
    );
  }

  /// Level ground for the facilities outside the plots, beyond the Earth's
  /// river landscape. The pads exist whether or not anything stands on them.
  late final List<vm.Vector3> _outskirtPads = [
    if (!earth)
      for (var index = 0; index < 12; index++) _outskirtPad(index),
  ];

  vm.Vector3 _outskirtPad(int index) {
    final point = _legacyPosition(index);
    return vm.Vector3(point.x, _landHeight(point.x, point.y), point.y);
  }

  double height(double x, double z) {
    var elevation = _landHeight(x, z);
    for (final pad in _outskirtPads) {
      final dx = x - pad.x, dz = z - pad.z;
      final distance = dx * dx + dz * dz;
      if (distance >= .52 * .52) continue;
      final level = 1 - _smooth(.32, .52, math.sqrt(distance));
      elevation += (pad.y - elevation) * level;
    }
    return elevation;
  }

  double _landHeight(double x, double z) {
    final mars = !earth && !moon;
    var sum = 0.0;
    var weights = 0.0;
    var closestDistance = double.infinity;
    var closest = 0;
    var craterRim = 0.0;
    for (var i = 0; i < centers.length; i++) {
      final point = centers[i];
      final dx = x - point.x, dz = z - point.z;
      final distance = dx * dx + dz * dz;
      final weight = math.exp(-distance * .9);
      if (!earth && plots[i].terrain == 'crater') {
        // Each crater contributes continuously on both sides of a plot edge.
        // A nearest-terrain gate would jump when a shared vertex rounds to the
        // neighboring cell. Max keeps overlapping rims bounded and continuous.
        craterRim = math.max(
          craterRim,
          _craterProfile(math.sqrt(distance), math.atan2(dz, dx) + i),
        );
      }
      weights += weight;
      sum += _terrainHeight(plots[i].terrain) * weight;
      if (distance < closestDistance) {
        closestDistance = distance;
        closest = i;
      }
    }
    // Fade smoothly into the surrounding countryside. A hard minimum-weight
    // cutoff produces visible cliffs where the city ends.
    var elevation = (sum + .18 * .04) / (weights + .04);
    final distance = math.sqrt(closestDistance);
    // Flatten only the building footprint, while slopes connect the plots.
    final footprint = 1 - _smooth(.44, .80, distance);
    final open = 1 - footprint;
    if (mars) {
      // Broad uplands break into ledges, as layered sediment does.
      final ledges = _smooth(.42, .62, elevation);
      elevation += (_terrace(elevation, .26) - elevation) * ledges * .75;
    }
    elevation =
        elevation * open + _terrainHeight(plots[closest].terrain) * footprint;
    elevation +=
        open *
        (.16 * math.sin(x * .84 + z * .22) +
            .10 * math.cos(z * .9 - x * .30) +
            .04 * math.sin(x * 2.4 + z * 1.2));
    if (!earth) elevation += open * _regolith(x, z);
    elevation += craterRim * open;
    // A northern range frames the tiny world without raising facility pads.
    // Its flanks sink before the round cut, which would otherwise end in a cliff.
    final flank = 1 - _smooth(.40, .80, x.abs() / landRadius);
    elevation += open * flank * (mars ? _mesa(x, z) : _ridge(x, z));
    if (hasCoast) {
      // Match the water mesh's bank exactly. Applying this after the ridge
      // also prevents a raised, blue-colored mountain underneath the sea.
      final shore = coastDistance(x, z) + .20;
      if (shore < .65) {
        final shoreHeight = shore < 0
            ? waterLevel - .28 + .28 * _smooth(-.85, 0, shore)
            : waterLevel + (elevation - waterLevel) * _smooth(0, .65, shore);
        // Coastal building pads lie inland. Fade their protection out at the
        // bank, otherwise a tiny pad weight can lift submerged terrain above
        // the water surface and turn the shoreline into a blue ledge.
        final padProtection = footprint * _smooth(0, .25, shore);
        elevation += (shoreHeight - elevation) * (1 - padProtection);
      }
    }
    final channelDistance = riverDistance(x, z);
    if (!moon && channelDistance < .38) {
      final double channelHeight;
      if (earth) {
        channelHeight = channelDistance < 0
            ? waterLevel - .24 + .24 * _smooth(-.34, 0, channelDistance)
            : waterLevel +
                  (elevation - waterLevel) * _smooth(0, .38, channelDistance);
      } else {
        // A dry valley: sand bars on its floor and steep, undercut walls.
        final bars =
            .030 * math.sin(x * 2.9 + 1.6 * math.sin(z * 2.3)) +
            .022 * (noise(x * 3.3, z * 5.1) - .5);
        channelHeight = channelDistance < 0
            ? -.17 + bars + .21 * _smooth(-.20, 0, channelDistance)
            : .04 +
                  bars +
                  (elevation - .04 - bars) * _smooth(0, .26, channelDistance);
      }
      // Protect the complete flat footprint, including small custom test maps.
      elevation += (channelHeight - elevation) * open;
    }
    return elevation;
  }

  /// A steep inner wall, a rim of uneven height and a long apron of ejecta.
  static double _craterProfile(double distance, double angle) {
    if (distance > 1.9) return 0;
    final rim =
        .34 *
        (1 + .16 * math.sin(angle * 2 + .7) + .09 * math.sin(angle * 5 - 1));
    if (distance < .82) return rim * _smooth(.50, .82, distance);
    final apron = distance - .82;
    return rim *
        (.62 * math.exp(-math.pow(apron / .16, 2)) +
            .38 * math.exp(-apron * 4)) *
        (1 - _smooth(1.45, 1.9, distance));
  }

  /// Wind ripples over low swells of loose rock.
  double _regolith(double x, double z) {
    final swell = .055 * (noise(x * 1.6 + 11, z * 1.6 - 7) - .5);
    if (moon) return swell + .035 * (noise(x * 3.6, z * 3.6) - .5);
    return swell +
        .030 * (noise(x * 3.7 - 5, z * 3.7 + 2) - .5) +
        .013 * math.sin(x * 5.2 + z * 3.1 + 1.5 * math.sin(z * 1.4 + x * .5));
  }

  double _ridge(double x, double z) =>
      1.55 *
      math.exp(-math.pow((z + (rows - 1) * .75 + 1.8) / .72, 2)) *
      (.45 + .55 * math.pow(math.cos(x * .69 + .30), 2));

  /// Three steps of a sedimentary table, notched by old gullies.
  double _mesa(double x, double z) {
    final inland = -(rows - 1) * .75 - .98 - z;
    if (inland < -.6) return 0;
    final rise =
        _smooth(
          0,
          1.55,
          inland +
              .20 * math.sin(x * 1.45 + .6) +
              .36 * (noise(x * 1.25 + 2, z * 1.25) - .5),
        ) *
        (.40 + .60 * math.pow(math.cos(x * .50 + .24), 2));
    return .50 * _smooth(.13, .33, rise) +
        .48 * _smooth(.42, .62, rise) +
        .40 * _smooth(.70, .90, rise) +
        .12 * rise;
  }

  static double _terrace(double value, double step) {
    final level = value / step;
    final base = level.floorToDouble();
    return (base + _smooth(.18, .82, level - base)) * step;
  }

  /// Curved shoreline outside the coastal building pads. The terrain remains
  /// deterministic and authored; this does not change buildable game plots.
  double coastDistance(double x, double z) =>
      x -
      (-columns * math.sqrt(3) / 2 -
          .40 +
          .35 * math.sin(z * .58 + .40) +
          .14 * math.sin(z * 1.1 - 1.2));

  static double _smooth(double start, double end, double value) {
    final t = ((value - start) / (end - start)).clamp(0.0, 1.0);
    return t * t * (3 - 2 * t);
  }

  /// Integer arithmetic stays exactly reproducible in native Dart and JS.
  static double hash(int x, int y) {
    var n = (x * 374761393 + y * 668265263 + 9517) & 0x7fffffff;
    n = ((n ^ (n >> 13)) * 127412) & 0x7fffffff;
    n ^= n >> 16;
    return (n & 65535) / 65535;
  }

  /// Smooth value noise from 0 to 1, with one cell per unit.
  static double noise(double x, double z) {
    final ix = x.floor(), iz = z.floor();
    final tx = x - ix, tz = z - iz;
    final sx = tx * tx * (3 - 2 * tx), sz = tz * tz * (3 - 2 * tz);
    final a = hash(ix, iz), b = hash(ix + 1, iz);
    final c = hash(ix, iz + 1), d = hash(ix + 1, iz + 1);
    return (a + (b - a) * sx) * (1 - sz) + (c + (d - c) * sx) * sz;
  }

  Color colorAt(double x, double z) {
    // Blend terrain fields instead of coloring the nearest plot's whole
    // Voronoi region. This keeps ice, rock and soil in natural broad patches,
    // including beyond the development boundary.
    var weights = 0.0;
    var red = 0.0, green = 0.0, blue = 0.0;
    for (var i = 0; i < centers.length; i++) {
      final point = centers[i];
      final distance =
          (x - point.x) * (x - point.x) + (z - point.z) * (z - point.z);
      final weight = math.exp(-distance * 1.1);
      final color = moon
          ? switch (plots[i].terrain) {
              'ice' => const Color(0xffbac5cf),
              'mineral' => const Color(0xff87868b),
              'ridge' => const Color(0xffa7a7ad),
              'crater' => const Color(0xff72747b),
              _ => const Color(0xff97989f),
            }
          : switch (plots[i].terrain) {
              'coast' => const Color(0xffb1a36a),
              'ice' =>
                earth ? const Color(0xffb6cdd2) : const Color(0xffa9c6d2),
              'mineral' =>
                earth ? const Color(0xff989270) : const Color(0xff6b382c),
              'ridge' =>
                earth ? const Color(0xff84926e) : const Color(0xffa45c40),
              'crater' => const Color(0xff704538),
              _ => earth ? const Color(0xff91a55b) : const Color(0xffb1643f),
            };
      weights += weight;
      red += color.r * weight;
      green += color.g * weight;
      blue += color.b * weight;
    }
    final wilderness = moon
        ? const Color(0xff8d8f96)
        : earth
        ? const Color(0xff829c52)
        : const Color(0xffaf623e);
    var base = weights > 1e-10
        ? Color.lerp(
            wilderness,
            Color.from(
              alpha: 1,
              red: red / weights,
              green: green / weights,
              blue: blue / weights,
            ),
            _smooth(.03, .50, weights),
          )!
        : wilderness;
    final patch =
        .5 +
        .25 * math.sin(x * .66 + z * .32) +
        .25 * math.cos(z * .93 - x * .24);
    base = Color.lerp(
      base,
      moon
          ? const Color(0xff5e6068)
          : earth
          ? const Color(0xff34582e)
          : const Color(0xff713925),
      .12 * patch,
    )!;
    if (!earth) base = _depositColor(base, x, z);
    if (hasCoast) {
      final distance = coastDistance(x, z) + .20;
      final beach = 1 - _smooth(.10, .65, distance);
      base = Color.lerp(base, const Color(0xffb8ae76), beach * .65)!;
      final water = _smooth(0, .30, -distance);
      final depth = _smooth(.30, 2.0, -distance);
      final sea = Color.lerp(
        const Color(0xff348782),
        const Color(0xff173f70),
        depth,
      )!;
      base = Color.lerp(base, sea, water)!;
      // A thin, soft surf line follows the shore without a texture or network.
      final surf = math.exp(-math.pow((distance + .03) / .075, 2));
      base = Color.lerp(base, const Color(0xffb3d5ba), surf * .48)!;
    }
    final river = riverDistance(x, z);
    final bank = 1 - _smooth(.03, .40, river.abs());
    if (!moon) {
      base = Color.lerp(
        base,
        earth ? const Color(0xffbcb789) : const Color(0xffc48d63),
        bank * (earth ? .82 : .40),
      )!;
    }
    if (!moon && river < 0) {
      base = Color.lerp(
        base,
        earth ? const Color(0xff348d8b) : const Color(0xff6d4232),
        _smooth(0, .16, -river) * (earth ? 1 : .80),
      )!;
    }
    final ridge = _smooth(.8, 1.6, height(x, z));
    base = Color.lerp(
      base,
      moon
          ? const Color(0xffb8b9bf)
          : earth
          ? const Color(0xff9b9b83)
          : const Color(0xffc08a64),
      ridge * (earth || moon ? .70 : .55),
    )!;
    return base;
  }

  /// Bright dust, dark sand, frost and ore veins between the broad fields.
  /// Each is a continuous function of the position, never of the nearest plot.
  Color _depositColor(Color base, double x, double z) {
    final ice = depositShare('ice', x, z);
    final bare = 1 - .85 * ice;
    final drift = _smooth(.48, .82, noise(x * .62 + 7, z * .62 - 3));
    final sand = _smooth(.52, .86, noise(x * 1.05 - 11, z * 1.35 + 5));
    var color = Color.lerp(
      base,
      moon ? const Color(0xffb4b5bb) : const Color(0xffd0986b),
      drift * bare * (moon ? .26 : .44),
    )!;
    color = Color.lerp(
      color,
      moon ? const Color(0xff595b63) : const Color(0xff57362c),
      sand * bare * (moon ? .30 : .38),
    )!;
    // Dust settles in the thin frost around an ice field.
    color = Color.lerp(
      color,
      moon ? const Color(0xffc6cbd2) : const Color(0xffd9c4b8),
      4 * ice * (1 - ice) * .30,
    )!;
    final ore = depositShare('mineral', x, z);
    return Color.lerp(
      color,
      moon ? const Color(0xff555962) : const Color(0xff6c6f79),
      ore * _vein(x, z) * .62,
    )!;
  }

  /// Bedding planes show where loose material cannot rest on a slope.
  Color _slopeColor(Color base, double x, double y, double z, double up) {
    final steep = _smooth(.12, .40, 1 - up);
    if (steep == 0) return base;
    if (earth) {
      return Color.lerp(base, const Color(0xff857c66), steep * .45)!;
    }
    final bed = .5 + .5 * math.sin(y * 24 + 2.4 * noise(x * .8, z * .8));
    return Color.lerp(
      base,
      moon
          ? Color.lerp(const Color(0xff63656d), const Color(0xffa3a4aa), bed)!
          : Color.lerp(const Color(0xff74402f), const Color(0xffc68d64), bed)!,
      steep * (moon ? .45 : .66),
    )!;
  }

  // FlutterScene's PBR shader multiplies vertex RGB directly into linear
  // albedo. Flutter Color is sRGB; feeding it raw washes out grass and red soil.
  static double linearChannel(double srgb) => srgb <= .04045
      ? srgb / 12.92
      : math.pow((srgb + .055) / 1.055, 2.4).toDouble();

  /// Smooth normals follow the same continuous height field used for placement.
  /// Sharing vertices also avoids the former triangle-by-triangle color bands.
  vm.Vector3 normalAt(double x, double z) {
    const step = .035;
    return vm.Vector3(
      height(x - step, z) - height(x + step, z),
      step * 2,
      height(x, z - step) - height(x, z + step),
    ).normalized();
  }

  static const meshSegments = 240;
  static const meshRingSpacing = .13;

  /// Polar rings end exactly at the round cut, with no rectangular apron. The
  /// deposits reuse these vertices, so they can never cut through the land.
  late final fs.MeshData surfaceData = _surfaceData();

  fs.MeshData _surfaceData() {
    const segments = meshSegments;
    final rings = (landRadius / meshRingSpacing).ceil();
    final count = 1 + rings * segments;
    final positions = Float32List(count * 3), normals = Float32List(count * 3);
    final colors = Float32List(count * 4), uvs = Float32List(count * 2);
    final indices = <int>[];
    var next = 0;
    void vertex(double x, double z) {
      final y = height(x, z);
      final normal = normalAt(x, z);
      final color = _slopeColor(colorAt(x, z), x, y, z, normal.y);
      positions.setAll(next * 3, [x, y, z]);
      normals.setAll(next * 3, [normal.x, normal.y, normal.z]);
      uvs.setAll(next * 2, [x / 3.2, z / 3.2]);
      colors.setAll(next * 4, [
        linearChannel(color.r),
        linearChannel(color.g),
        linearChannel(color.b),
        1,
      ]);
      next++;
    }

    vertex(0, 0);
    for (var ring = 1; ring <= rings; ring++) {
      final radius = landRadius * ring / rings;
      for (var i = 0; i < segments; i++) {
        final angle = i / segments * math.pi * 2;
        vertex(math.cos(angle) * radius, math.sin(angle) * radius);
      }
    }
    for (var i = 0; i < segments; i++) {
      indices.addAll([0, 1 + (i + 1) % segments, 1 + i]);
    }
    for (var ring = 1; ring < rings; ring++) {
      final inner = 1 + (ring - 1) * segments;
      final outer = inner + segments;
      for (var i = 0; i < segments; i++) {
        final next = (i + 1) % segments;
        indices.addAll([
          inner + i,
          inner + next,
          outer + next,
          inner + i,
          outer + next,
          outer + i,
        ]);
      }
    }
    return fs.MeshData(
      positions: positions,
      vertexCount: count,
      normals: normals,
      texCoords: uvs,
      colors: colors,
      indices: Uint32List.fromList(indices),
    );
  }

  fs.MeshGeometry mesh() =>
      fs.MeshGeometry.fromMeshData(surfaceData, retainCpuData: false);

  /// Ice and ore meet at plot borders, so each lies at its own height.
  static const overlayOffset = .007;
  static const mineralOverlayOffset = .008;

  /// The part of the land that a deposit covers, raised by a hair and faded by
  /// vertex alpha. Null when nothing is covered.
  fs.MeshData? overlayData(
    double Function(double x, double z) coverage, {
    double textureSize = 1.6,
    double offset = overlayOffset,
  }) {
    final land = surfaceData;
    final p = land.positions, n = land.normals!, triangles = land.indices!;
    final alpha = Float32List(land.vertexCount);
    for (var i = 0; i < land.vertexCount; i++) {
      alpha[i] = coverage(p[i * 3], p[i * 3 + 2]);
    }
    final remap = <int, int>{};
    final positions = <double>[], normals = <double>[];
    final colors = <double>[], uvs = <double>[];
    final indices = <int>[];
    int vertex(int i) => remap.putIfAbsent(i, () {
      final x = p[i * 3], z = p[i * 3 + 2];
      positions.addAll([x, p[i * 3 + 1] + offset, z]);
      normals.addAll([n[i * 3], n[i * 3 + 1], n[i * 3 + 2]]);
      uvs.addAll([x / textureSize, z / textureSize]);
      colors.addAll([1, 1, 1, alpha[i]]);
      return remap.length;
    });
    for (var i = 0; i < triangles.length; i += 3) {
      final a = triangles[i], b = triangles[i + 1], c = triangles[i + 2];
      if (math.max(alpha[a], math.max(alpha[b], alpha[c])) < .004) continue;
      indices.addAll([vertex(a), vertex(b), vertex(c)]);
    }
    if (indices.isEmpty) return null;
    return fs.MeshData(
      positions: Float32List.fromList(positions),
      vertexCount: positions.length ~/ 3,
      normals: Float32List.fromList(normals),
      texCoords: Float32List.fromList(uvs),
      colors: Float32List.fromList(colors),
      indices: Uint32List.fromList(indices),
    );
  }

  static const strataCount = 6;
  static const _strataRows = 4;

  /// From the loose top soil down to the bedrock. Hard beds stand out of the
  /// cut, soft ones are eroded back between them.
  List<(Color, double)> get _strata => moon
      ? const [
          (Color(0xff83858c), .20),
          (Color(0xff9c9da3), .85),
          (Color(0xff6c6e77), .15),
          (Color(0xff888a92), .90),
          (Color(0xff6b6e78), .30),
          (Color(0xff595c66), .70),
        ]
      : earth
      ? const [
          (Color(0xff4f5733), .20),
          (Color(0xff7d6044), .10),
          (Color(0xffb8956a), .85),
          (Color(0xff8b6d4e), .25),
          (Color(0xffa38c6d), .95),
          (Color(0xff75614e), .50),
        ]
      : const [
          (Color(0xff9a5638), .20),
          (Color(0xffc98d60), .90),
          (Color(0xff81462f), .10),
          (Color(0xffb0714b), .85),
          (Color(0xff7d4937), .20),
          (Color(0xff694539), .75),
        ];

  /// Undulating rock strata make the land read as a thick terrarium slice.
  /// Adjacent beds duplicate vertices to retain their distinct soil colors, yet
  /// share the normals of one continuous wall.
  late final fs.MeshData sideData = _sideData();

  fs.MeshData _sideData() {
    const segments = meshSegments;
    const rows = strataCount * _strataRows;
    final strata = _strata;
    // Shares of the wall above each bed, before the beds undulate.
    const depths = [0.0, .09, .27, .40, .62, .77, 1.0];
    final wall = <List<vm.Vector3>>[];
    for (var i = 0; i < segments; i++) {
      final angle = i / segments * math.pi * 2;
      final cx = math.cos(angle), cz = math.sin(angle);
      final top = height(cx * landRadius, cz * landRadius);
      double boundary(int k) {
        if (k == 0) return top;
        if (k == strataCount) return baseY;
        final wave =
            .022 * math.sin(angle * 3 + k * 1.9) +
            .014 * math.sin(angle * 7 - k * 2.3) +
            .020 * (noise(cx * 4 + k * 7, cz * 4) - .5);
        return top + (baseY - top) * (depths[k] + wave);
      }

      wall.add([
        for (var row = 0; row <= rows; row++)
          () {
            final bed = math.min(row ~/ _strataRows, strataCount - 1);
            final t = (row - bed * _strataRows) / _strataRows;
            final y = boundary(bed) + (boundary(bed + 1) - boundary(bed)) * t;
            final depth = (top - y) / (top - baseY);
            // Broken blocks, only inward: the outline stays the round cut.
            final blocks =
                .075 * noise(cx * 9 + 20, cz * 9 + y * 3) +
                .045 * noise(cx * 21, cz * 21 + y * 7);
            final erosion =
                .085 * (1 - strata[bed].$2) * math.sin(math.pi * t).abs();
            final inset =
                .02 * landRadius * depth +
                (blocks + erosion) * _smooth(0, .07, depth);
            return vm.Vector3(
              cx * (landRadius - inset),
              y,
              cz * (landRadius - inset),
            );
          }(),
      ]);
    }
    vm.Vector3 normal(int i, int row) {
      final along =
          wall[(i + 1) % segments][row] - wall[(i - 1) % segments][row];
      final down =
          wall[i % segments][math.min(row + 1, rows)] -
          wall[i % segments][math.max(row - 1, 0)];
      return along.cross(down).normalized();
    }

    final positions = <double>[], normals = <double>[];
    final colors = <double>[], uvs = <double>[];
    final indices = <int>[];
    // A whole number of tiles keeps the texture closed around the wall.
    final tiles = (landRadius * math.pi * 2 / 2.4).round();
    for (var bed = 0; bed < strataCount; bed++) {
      final color = strata[bed].$1;
      final first = positions.length ~/ 3;
      for (var i = 0; i <= segments; i++) {
        for (var step = 0; step <= _strataRows; step++) {
          final row = bed * _strataRows + step;
          final point = wall[i % segments][row];
          final n = normal(i, row);
          positions.addAll([point.x, point.y, point.z]);
          normals.addAll([n.x, n.y, n.z]);
          uvs.addAll([i / segments * tiles, point.y / 1.2]);
          final shade =
              .84 +
              .26 * noise(point.x * 2.6 + bed * 5, point.z * 2.6 + point.y * 6);
          colors.addAll([
            linearChannel(color.r) * shade,
            linearChannel(color.g) * shade,
            linearChannel(color.b) * shade,
            1,
          ]);
          if (i == segments || step == _strataRows) continue;
          final a = first + i * (_strataRows + 1) + step;
          final b = a + _strataRows + 1;
          indices.addAll([a, b, b + 1, a, b + 1, a + 1]);
        }
      }
    }
    return fs.MeshData(
      positions: Float32List.fromList(positions),
      vertexCount: positions.length ~/ 3,
      normals: Float32List.fromList(normals),
      texCoords: Float32List.fromList(uvs),
      colors: Float32List.fromList(colors),
      indices: Uint32List.fromList(indices),
    );
  }

  fs.MeshGeometry sideMesh() =>
      fs.MeshGeometry.fromMeshData(sideData, retainCpuData: false);
}

/// Camera and polygon projection have no GPU dependency and can be tested with
/// the same geometry used by SceneView. Hex corners, not rectangular bounds,
/// decide whether a pointer belongs to a plot.
class CityMapProjection {
  CityMapProjection({
    required this.terrain,
    this.azimuth = neighborhoodAzimuth,
    this.elevation = neighborhoodElevation,
    this.zoom = neighborhoodZoom,
    this.panX = 0,
    this.panZ = 0,
  });

  // The initial overview exposes the complete circular land slice. A separate
  // close view retains readable roofs, walls and streets for placement.
  static const neighborhoodAzimuth = .24;
  static const neighborhoodElevation = .60;
  static const neighborhoodZoom = 2.3;
  static const overviewElevation = .68;
  static const overviewZoom = .70;
  static const minZoom = .60;
  static const maxZoom = 3.2;

  final CityTerrain terrain;
  final double azimuth, elevation, zoom, panX, panZ;

  /// A parallel projection looks the same from any distance. Shadows do not:
  /// their range starts at the camera, so it stands as close as the panned land
  /// allows. See [shadowDistance].
  static const cameraDistance = 12.0;
  static const shadowDistance = 22.0;

  fs.OrthographicCamera get camera => fs.OrthographicCamera(
    position: vm.Vector3(
      panX + math.sin(azimuth) * math.cos(elevation) * cameraDistance,
      math.sin(elevation) * cameraDistance,
      panZ + math.cos(azimuth) * math.cos(elevation) * cameraDistance,
    ),
    target: vm.Vector3(panX, .2, panZ),
    projection: fs.OrthographicProjection(
      size: fs.OrthographicSize.contain(
        (terrain.columns * math.sqrt(3) + 2.3) / zoom,
        (terrain.rows * 1.5 + 2.0) / zoom,
      ),
      near: .1,
      far: 60,
    ),
  );

  Offset center(int index, Size size) =>
      camera.worldToScreen(terrain.center(index), size)!;

  List<Offset> corners(int index, Size size) => [
    for (final point in terrain.boundary(index))
      camera.worldToScreen(point, size)!,
  ];

  Path polygon(int index, Size size) =>
      Path()..addPolygon(corners(index, size), true);

  int? pickPlot(Offset position, Size size) {
    if (!(Offset.zero & size).contains(position)) return null;
    final candidates = terrain.plots
        .where((plot) => polygon(plot.index, size).contains(position))
        .toList();
    if (candidates.isEmpty) return null;
    // Slopes can overlap near their silhouette. Pick the closest plot center.
    candidates.sort(
      (a, b) => (center(a.index, size) - position).distanceSquared.compareTo(
        (center(b.index, size) - position).distanceSquared,
      ),
    );
    return candidates.first.index;
  }
}
