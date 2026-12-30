import 'dart:math' as math;
import 'dart:typed_data';

import 'package:flutter/material.dart' show Color;
import 'package:flutter_scene/scene.dart' as fs;
import 'package:vector_math/vector_math.dart' as vm;

import 'city_geometry.dart';

/// The pixels of one PBR surface that repeats without a seam. They are built
/// without a GPU, so tests can inspect what the materials will show.
class CitySurfaceMaps {
  CitySurfaceMaps._(this.size)
    : color = Uint8List(size * size * 4),
      normal = Uint8List(size * size * 4),
      properties = Uint8List(size * size * 4);

  final int size;

  /// sRGB tint, tangent-space normal and roughness (G) with metalness (B).
  final Uint8List color, normal, properties;

  /// [shade] receives the pixel index and the finished relief, and returns the
  /// tint, roughness and metalness, each from 0 to 1.
  static CitySurfaceMaps _build(
    int size,
    Float32List relief,
    double steepness,
    (double r, double g, double b, double roughness, double metal) Function(
      int index,
    )
    shade,
  ) {
    final maps = CitySurfaceMaps._(size);
    int byte(double value) => (value.clamp(0.0, 1.0) * 255).round();
    for (var y = 0; y < size; y++) {
      final above = (y - 1) % size * size, below = (y + 1) % size * size;
      for (var x = 0; x < size; x++) {
        final index = y * size + x, o = index * 4;
        final nx =
            (relief[y * size + (x - 1) % size] -
                relief[y * size + (x + 1) % size]) *
            steepness;
        final ny = (relief[above + x] - relief[below + x]) * steepness;
        final scale = 127 / math.sqrt(nx * nx + ny * ny + 1);
        maps.normal[o] = (128 + nx * scale).round();
        maps.normal[o + 1] = (128 + ny * scale).round();
        maps.normal[o + 2] = (128 + scale).round();
        maps.normal[o + 3] = 255;
        final (r, g, b, roughness, metal) = shade(index);
        maps.color[o] = byte(r);
        maps.color[o + 1] = byte(g);
        maps.color[o + 2] = byte(b);
        maps.color[o + 3] = 255;
        maps.properties[o] = 255;
        maps.properties[o + 1] = byte(roughness);
        maps.properties[o + 2] = byte(metal);
        maps.properties[o + 3] = 255;
      }
    }
    return maps;
  }

  /// Value noise with whole periods, so that the last column meets the first.
  static Float32List _noise(int size, int columns, int rows, int seed) {
    final lattice = Float32List(columns * rows);
    for (var y = 0; y < rows; y++) {
      for (var x = 0; x < columns; x++) {
        lattice[y * columns + x] = CityTerrain.hash(
          x + seed * 131,
          y + seed * 57,
        );
      }
    }
    final result = Float32List(size * size);
    for (var y = 0; y < size; y++) {
      final v = y * rows / size, iy = v.floor();
      final ty = v - iy, sy = ty * ty * (3 - 2 * ty);
      final top = iy * columns, bottom = (iy + 1) % rows * columns;
      for (var x = 0; x < size; x++) {
        final u = x * columns / size, ix = u.floor(), next = (ix + 1) % columns;
        final tx = u - ix, sx = tx * tx * (3 - 2 * tx);
        final a = lattice[top + ix], b = lattice[top + next];
        final c = lattice[bottom + ix], d = lattice[bottom + next];
        final upper = a + (b - a) * sx;
        result[y * size + x] = upper + (c + (d - c) * sx - upper) * sy;
      }
    }
    return result;
  }

  /// Octaves from [frequency] upwards, each half as strong as the previous.
  static Float32List _fractal(int size, int frequency, int octaves, int seed) {
    final result = Float32List(size * size);
    var weight = 0.0;
    for (var octave = 0; octave < octaves; octave++) {
      final amplitude = math.pow(.5, octave).toDouble();
      final layer = _noise(
        size,
        frequency << octave,
        frequency << octave,
        seed + octave,
      );
      for (var i = 0; i < result.length; i++) {
        result[i] += layer[i] * amplitude;
      }
      weight += amplitude;
    }
    for (var i = 0; i < result.length; i++) {
      result[i] /= weight;
    }
    return result;
  }

  /// Visits every pixel of [count] round marks scattered over the tile. The
  /// distance runs from 0 in the middle of a mark to 1 at its edge.
  static void _scatter(
    int size,
    int count,
    double smallest,
    double largest,
    int seed,
    void Function(int index, double distance, double radius) visit,
  ) {
    for (var mark = 0; mark < count; mark++) {
      final cx = CityTerrain.hash(mark, seed) * size;
      final cy = CityTerrain.hash(mark + 7001, seed) * size;
      // Many small marks and a few large ones.
      final spread = math.pow(CityTerrain.hash(mark + 14009, seed), 3);
      final radius = smallest + (largest - smallest) * spread;
      for (var y = (cy - radius).ceil(); y <= cy + radius; y++) {
        for (var x = (cx - radius).ceil(); x <= cx + radius; x++) {
          final dx = x - cx, dy = y - cy;
          final distance = math.sqrt(dx * dx + dy * dy) / radius;
          if (distance >= 1) continue;
          visit(y % size * size + x % size, distance, radius);
        }
      }
    }
  }

  static double _step(double start, double end, double value) {
    final t = ((value - start) / (end - start)).clamp(0.0, 1.0);
    return t * t * (3 - 2 * t);
  }

  /// Grains of regolith, oblique wind ripples and basalt pebbles.
  static CitySurfaceMaps marsGround({int size = 512}) {
    final broad = _fractal(size, 4, 3, 11), grain = _fractal(size, 48, 3, 23);
    final relief = Float32List(size * size), stones = Float32List(size * size);
    for (var y = 0; y < size; y++) {
      for (var x = 0; x < size; x++) {
        final i = y * size + x;
        final u = x / size, v = y / size;
        // Ripples gather in drifts, and leave the stony ground between them.
        final phase = 2 * math.pi * (9 * u + 26 * v) + broad[i] * 9;
        final ripple = .5 + .5 * math.sin(phase);
        relief[i] =
            grain[i] * .52 +
            broad[i] * .5 +
            ripple * ripple * .30 * _step(.42, .66, broad[i]);
      }
    }
    _scatter(size, 900, .9, 3.6, 41, (i, distance, radius) {
      stones[i] = math.max(stones[i], 1 - distance * distance * distance);
      relief[i] += math.sqrt(1 - distance * distance) * radius * .13;
    });
    return _build(size, relief, 1.9, (i) {
      final dust = _step(.40, .70, broad[i]), stone = stones[i];
      final light = .80 + .10 * dust + .20 * (grain[i] - .5) - .17 * stone;
      return (
        light + .04,
        light - .005,
        light - .03 + .02 * stone,
        .97 - .10 * (1 - dust) - .20 * stone,
        0,
      );
    });
  }

  /// Regolith pitted by craters of every size, with no wind to smooth it.
  static CitySurfaceMaps moonGround({int size = 512}) {
    final broad = _fractal(size, 5, 3, 71), grain = _fractal(size, 40, 3, 83);
    final relief = Float32List(size * size), rims = Float32List(size * size);
    for (var i = 0; i < relief.length; i++) {
      relief[i] = grain[i] * .55 + broad[i] * .7;
    }
    _scatter(size, 210, 3, 24, 97, (i, distance, radius) {
      // A bowl inside, a raised rim, and nothing left at the outer edge.
      final bowl = distance < .72
          ? -1 + 1.45 * _step(.10, .72, distance)
          : .45 * (1 - _step(.72, 1, distance));
      relief[i] += bowl * radius * .085;
      rims[i] += bowl;
    });
    return _build(size, relief, 1.7, (i) {
      final light =
          .84 +
          .11 * (broad[i] - .5) +
          .13 * (grain[i] - .5) +
          .055 * rims[i].clamp(-1.0, 1.0);
      return (light, light, light + .008, .985 - .05 * grain[i], 0);
    });
  }

  /// Meadow blades over darker soil.
  static CitySurfaceMaps earthGround({int size = 512}) {
    final broad = _fractal(size, 5, 3, 131), grain = _fractal(size, 48, 2, 139);
    final blades = _noise(size, 256, 64, 149),
        tufts = _noise(size, 96, 96, 151);
    final relief = Float32List(size * size);
    for (var i = 0; i < relief.length; i++) {
      relief[i] =
          blades[i] * .42 + tufts[i] * .34 + grain[i] * .30 + broad[i] * .3;
    }
    return _build(size, relief, 1.15, (i) {
      final soil = _step(.56, .74, broad[i]) * (1 - .5 * tufts[i]);
      final light = .80 + .13 * tufts[i] + .10 * (blades[i] - .5);
      return (
        light - .05 + .10 * soil,
        light + .035 - .05 * soil,
        light - .12 + .02 * soil,
        .94 - .08 * tufts[i],
        0,
      );
    });
  }

  /// The cut through the ground: level beds, crossed by upright cracks.
  static CitySurfaceMaps rockWall({int size = 512}) {
    final beds = _noise(size, 3, 26, 163), laminae = _noise(size, 5, 104, 167);
    final cracks = _noise(size, 34, 4, 173), grain = _fractal(size, 40, 3, 179);
    final relief = Float32List(size * size), joints = Float32List(size * size);
    for (var i = 0; i < relief.length; i++) {
      joints[i] = _step(.93, 1, 1 - (2 * cracks[i] - 1).abs());
      relief[i] =
          beds[i] * 1.5 + laminae[i] * .55 + grain[i] * .45 - joints[i] * .9;
    }
    return _build(size, relief, 1.5, (i) {
      final light =
          .84 +
          .20 * (beds[i] - .5) +
          .16 * (laminae[i] - .5) +
          .10 * (grain[i] - .5) -
          .26 * joints[i];
      return (light + .015, light, light - .015, .97 - .16 * beds[i], 0);
    });
  }

  /// Long swell crossed by short ripples.
  static CitySurfaceMaps water({int size = 512}) {
    final drift = _fractal(size, 4, 2, 191), relief = Float32List(size * size);
    for (var y = 0; y < size; y++) {
      for (var x = 0; x < size; x++) {
        final u = 2 * math.pi * x / size, v = 2 * math.pi * y / size;
        final bend = drift[y * size + x] * 5;
        relief[y * size + x] =
            2.4 * math.sin(3 * u + 5 * v + bend) +
            1.5 * math.sin(7 * u - 4 * v + bend * 1.4) +
            .50 * math.sin(17 * u + 11 * v - bend * 2) +
            .35 * math.sin(23 * v - 9 * u + bend * 1.7);
      }
    }
    return _build(size, relief, 1.4, (i) {
      final light = .95 + .05 * drift[i];
      return (light, light, light, .82 + .18 * drift[i], 0);
    });
  }

  /// Clear ice, split by white fractures and dulled by patches of frost.
  static CitySurfaceMaps ice({int size = 256}) {
    final broad = _fractal(size, 3, 3, 211),
        crystal = _noise(size, 48, 48, 223);
    final bends = _fractal(size, 4, 3, 227);
    final relief = Float32List(size * size), cracks = Float32List(size * size);
    for (var i = 0; i < relief.length; i++) {
      cracks[i] = math.max(
        .55 * _step(.975, 1, 1 - (2 * bends[i] - 1).abs()),
        .30 * _step(.96, 1, 1 - (2 * broad[i] - 1).abs()),
      );
      relief[i] = crystal[i] * .16 + broad[i] * .9 - cracks[i] * .22;
    }
    return _build(size, relief, 1.6, (i) {
      final frost = _step(.52, .74, broad[i]);
      final white = math.max(frost * .75, cracks[i]);
      return (
        .46 + .30 * white,
        .66 + .20 * white,
        .78 + .13 * white,
        .62 + .38 * white,
        0,
      );
    });
  }

  /// Dark iron ore with bright metallic veins.
  static CitySurfaceMaps ore({int size = 256}) {
    final broad = _fractal(size, 4, 3, 233), grain = _fractal(size, 32, 2, 239);
    final relief = Float32List(size * size), veins = Float32List(size * size);
    for (var i = 0; i < relief.length; i++) {
      veins[i] = _step(.80, .97, 1 - (2 * broad[i] - 1).abs());
      relief[i] = grain[i] * .55 + broad[i] * .5 + veins[i] * .55;
    }
    return _build(size, relief, 1.7, (i) {
      final vein = veins[i], rough = .12 * (grain[i] - .5);
      return (
        .42 + .20 * vein + rough,
        .29 + .32 * vein + rough,
        .27 + .39 * vein + rough,
        1 - .30 * vein,
        .45 + .55 * vein,
      );
    });
  }
}

/// Deterministic PBR materials of one celestial body. They ship as code and
/// need neither remote assets nor an image decode during offline play. Broad
/// terrain colors remain in CityTerrain; this adds fine detail without extra
/// geometry or changing buildable land.
class CitySurface {
  /// Bodies already on screen share their textures. The cache holds nothing by
  /// itself: a closed map leaves its textures to the garbage collector.
  factory CitySurface({bool earth = false, bool moon = false}) {
    final key = moon
        ? 'moon'
        : earth
        ? 'earth'
        : 'mars';
    final cached = _cache[key]?.target;
    if (cached != null) return cached;
    final surface = CitySurface._(earth: earth && !moon, moon: moon);
    _cache[key] = WeakReference(surface);
    return surface;
  }

  CitySurface._({required this.earth, required this.moon});

  static final _cache = <String, WeakReference<CitySurface>>{};

  final bool earth, moon;

  // Each material is built on first use; Mars never pays for water.
  late final fs.PhysicallyBasedMaterial ground = _material(
    moon
        ? CitySurfaceMaps.moonGround()
        : earth
        ? CitySurfaceMaps.earthGround()
        : CitySurfaceMaps.marsGround(),
    normalScale: moon
        ? .70
        : earth
        ? .42
        : .60,
  );

  late final fs.PhysicallyBasedMaterial soil = _material(
    CitySurfaceMaps.rockWall(),
    normalScale: .85,
  );

  late final fs.PhysicallyBasedMaterial water = _material(
    CitySurfaceMaps.water(),
    normalScale: .42,
    roughness: .15,
    metallic: 0,
  );

  late final fs.PhysicallyBasedMaterial iceSheet = _material(
    CitySurfaceMaps.ice(),
    normalScale: .55,
    roughness: .24,
  )..alphaMode = fs.AlphaMode.blend;

  late final fs.PhysicallyBasedMaterial oreVein = _material(
    CitySurfaceMaps.ore(),
    normalScale: .80,
    roughness: .42,
    metallic: .68,
  )..alphaMode = fs.AlphaMode.blend;

  static fs.PhysicallyBasedMaterial _material(
    CitySurfaceMaps maps, {
    required double normalScale,
    double roughness = 1,
    double metallic = 1,
  }) {
    fs.Texture2D texture(Uint8List pixels, fs.TextureContent content) =>
        fs.Texture2D.fromPixels(pixels, maps.size, maps.size, content: content);
    return fs.PhysicallyBasedMaterial(
        baseColorTexture: texture(maps.color, fs.TextureContent.color),
        metallicRoughnessTexture: texture(
          maps.properties,
          fs.TextureContent.data,
        ),
        normalTexture: texture(maps.normal, fs.TextureContent.normal),
      )
      ..metallicFactor = metallic
      ..roughnessFactor = roughness
      ..normalScale = normalScale;
  }

  /// Glossy ice over the frozen ground, or null where there is none.
  fs.MeshGeometry? iceOverlayGeometry(CityTerrain terrain) =>
      _overlay(terrain.overlayData(terrain.iceCoverage));

  /// Metallic veins over the ore fields, or null where there are none.
  fs.MeshGeometry? mineralOverlayGeometry(CityTerrain terrain) => _overlay(
    terrain.overlayData(
      terrain.mineralCoverage,
      offset: CityTerrain.mineralOverlayOffset,
    ),
  );

  static fs.MeshGeometry? _overlay(fs.MeshData? data) => data == null
      ? null
      : fs.MeshGeometry.fromMeshData(data, retainCpuData: false);

  /// River and coast share one level, clipped to the same finite circular
  /// boundary as the terrain. Marching polygons follow each bank continuously.
  fs.MeshGeometry waterGeometry(CityTerrain terrain) {
    final positions = <double>[];
    final normals = <double>[];
    final colors = <double>[];
    final uvs = <double>[];
    final indices = <int>[];
    int vertex(double x, double y, double z, vm.Vector3 normal, Color color) {
      final index = positions.length ~/ 3;
      positions.addAll([x, y, z]);
      normals.addAll([normal.x, normal.y, normal.z]);
      uvs.addAll([x / 2.4, z / 2.4]);
      colors.addAll([
        CityTerrain.linearChannel(color.r),
        CityTerrain.linearChannel(color.g),
        CityTerrain.linearChannel(color.b),
        1,
      ]);
      return index;
    }

    Color colorAt(double x, double z) {
      final riverDepth =
          (-terrain.riverDistance(x, z) / terrain.riverHalfWidth(x)).clamp(
            0.0,
            1.0,
          );
      final seaDepth = terrain.hasCoast
          ? (-terrain.coastDistance(x, z) - .20).clamp(0.0, 1.0)
          : 0.0;
      final depth = math.max(riverDepth * .65, seaDepth);
      return Color.lerp(
        const Color(0xff63b6ac),
        const Color(0xff246b83),
        depth,
      )!;
    }

    final up = vm.Vector3(0, 1, 0);
    final radius = terrain.landRadius;
    final steps = (radius * 2 / .16).ceil();
    final step = radius * 2 / steps;
    for (var row = 0; row < steps; row++) {
      final z = -radius + row * step;
      for (var col = 0; col < steps; col++) {
        final x = -radius + col * step;
        var polygon = [
          vm.Vector2(x, z),
          vm.Vector2(x, z + step),
          vm.Vector2(x + step, z + step),
          vm.Vector2(x + step, z),
        ];
        polygon = _clip(polygon, (p) => terrain.waterDistance(p.x, p.y));
        if (polygon.length < 3) continue;
        polygon = _clip(
          polygon,
          (p) => math.sqrt(p.x * p.x + p.y * p.y) - radius,
        );
        if (polygon.length < 3) continue;
        final first = positions.length ~/ 3;
        for (final p in polygon) {
          vertex(
            p.x,
            CityTerrain.waterLevel + .008,
            p.y,
            up,
            colorAt(p.x, p.y),
          );
        }
        for (var i = 1; i < polygon.length - 1; i++) {
          indices.addAll([first, first + i, first + i + 1]);
        }
      }
    }
    // Close the visible cut where a stream or the coast reaches the glass rim.
    // This is the water's cross-section, not a waterfall or infinite sea plane.
    const segments = 384;
    for (var i = 0; i < segments; i++) {
      final angle = i / segments * math.pi * 2;
      final nextAngle = (i + 1) / segments * math.pi * 2;
      var a = vm.Vector2(math.cos(angle) * radius, math.sin(angle) * radius);
      var b = vm.Vector2(
        math.cos(nextAngle) * radius,
        math.sin(nextAngle) * radius,
      );
      final da = terrain.waterDistance(a.x, a.y);
      final db = terrain.waterDistance(b.x, b.y);
      if (da >= 0 && db >= 0) continue;
      if (da >= 0 || db >= 0) {
        final t = da / (da - db);
        final crossing = a + (b - a) * t;
        if (da >= 0) {
          a = crossing;
        } else {
          b = crossing;
        }
      }
      final normal = vm.Vector3(math.cos(angle), 0, math.sin(angle));
      final first = vertex(
        a.x,
        CityTerrain.waterLevel + .008,
        a.y,
        normal,
        colorAt(a.x, a.y),
      );
      vertex(
        b.x,
        CityTerrain.waterLevel + .008,
        b.y,
        normal,
        colorAt(b.x, b.y),
      );
      vertex(
        b.x,
        math.min(terrain.height(b.x, b.y), CityTerrain.waterLevel),
        b.y,
        normal,
        const Color(0xff1a6476),
      );
      vertex(
        a.x,
        math.min(terrain.height(a.x, a.y), CityTerrain.waterLevel),
        a.y,
        normal,
        const Color(0xff1a6476),
      );
      indices.addAll([
        first,
        first + 1,
        first + 2,
        first,
        first + 2,
        first + 3,
      ]);
    }
    return fs.MeshGeometry.fromArrays(
      positions: Float32List.fromList(positions),
      normals: Float32List.fromList(normals),
      colors: Float32List.fromList(colors),
      texCoords: Float32List.fromList(uvs),
      indices: indices,
      retainCpuData: false,
    );
  }

  static List<vm.Vector2> _clip(
    List<vm.Vector2> polygon,
    double Function(vm.Vector2) distance,
  ) {
    if (polygon.isEmpty) return polygon;
    final result = <vm.Vector2>[];
    var previous = polygon.last;
    var previousDistance = distance(previous);
    for (final current in polygon) {
      final currentDistance = distance(current);
      if ((previousDistance <= 0) != (currentDistance <= 0)) {
        final t = previousDistance / (previousDistance - currentDistance);
        result.add(previous + (current - previous) * t);
      }
      if (currentDistance <= 0) result.add(current);
      previous = current;
      previousDistance = currentDistance;
    }
    return result;
  }
}
