import 'dart:math' as math;

import 'city_geometry.dart';
import 'city_model_catalog.dart';

enum SceneryKind { rock, ice, mineral, tree }

/// One natural object outside the building plots.
typedef SceneryItem = ({
  SceneryKind kind,
  String assetId,
  double x,
  double z,

  /// Extent on the ground and depth of the part buried in it.
  double width,
  double sink,
  double yaw,
});

/// Where rocks, ice and trees stand around the city. The plan needs no GPU and
/// depends on the land alone, so a map looks the same whenever it is rebuilt.
class CitySceneryPlan {
  static const maximum = 72;

  /// The models a plan for this body may use.
  static Set<String> assetIds({required bool earth, required bool moon}) =>
      CityModelCatalog.resolveEnvironmentAssets(
        earth: earth,
        moon: moon,
      ).where((id) => id.startsWith('env_')).toSet();

  /// [headquarters] keeps the older settlement on the southern bank clear.
  static List<SceneryItem> of(
    CityTerrain terrain, {
    bool headquarters = false,
  }) {
    final items = <SceneryItem>[];
    // A few landmarks first, then groups around them, then loose stones.
    for (final (count, smallest, largest, spacing)
        in terrain.earth
            ? const [
                (18, .38, .48, .72),
                (34, .28, .38, .40),
                (20, .18, .28, .30),
              ]
            : const [
                (9, .46, .68, 1.5),
                (24, .25, .40, .58),
                (39, .12, .23, .26),
              ]) {
      _fill(
        terrain,
        items,
        count: count,
        smallest: smallest,
        largest: largest,
        spacing: spacing,
        headquarters: headquarters,
      );
    }
    return items;
  }

  static void _fill(
    CityTerrain terrain,
    List<SceneryItem> items, {
    required int count,
    required double smallest,
    required double largest,
    required double spacing,
    required bool headquarters,
  }) {
    // An even spiral, visited in a scattered order: a limit on the number thins
    // out the whole rim instead of cutting off its last part.
    const samples = 1597, stride = 610;
    final seed = items.length + 1;
    var added = 0;
    for (var n = 0; n < samples && added < count; n++) {
      final i = (n * stride + seed * 37) % samples;
      final random = CityTerrain.hash(i, seed);
      final radius = terrain.landRadius * math.sqrt((i + .5) / samples);
      final angle = i * 2.399963 + seed;
      final x = math.cos(angle) * radius, z = math.sin(angle) * radius;
      final width = smallest + (largest - smallest) * random;
      if (!_isFree(terrain, x, z, width, headquarters)) continue;
      if (CityTerrain.hash(i, seed + 500) > _attraction(terrain, x, z)) {
        continue;
      }
      if (items.any((item) {
        final dx = x - item.x, dz = z - item.z;
        final gap = math.max(spacing, (item.width + width) * .56);
        return dx * dx + dz * dz < gap * gap;
      })) {
        continue;
      }
      final kind = _kind(terrain, x, z, i);
      items.add((
        kind: kind,
        assetId: _asset(terrain, kind, x, z, i),
        x: x,
        z: z,
        width: width,
        sink: .02 + .02 * CityTerrain.hash(i, seed + 900),
        yaw: CityTerrain.hash(i, seed + 1300) * math.pi * 2,
      ));
      added++;
    }
  }

  static bool _isFree(
    CityTerrain terrain,
    double x,
    double z,
    double width,
    bool headquarters,
  ) {
    final half = width / 2;
    if (!terrain.containsLand(x, z, inset: .12 + half)) return false;
    bool near(double px, double pz, double distance) {
      final dx = x - px, dz = z - pz;
      return dx * dx + dz * dz < distance * distance;
    }

    if (terrain.centers.any((plot) => near(plot.x, plot.z, .98 + half))) {
      return false;
    }
    for (var index = 0; index < 12; index++) {
      final pad = terrain.legacyBuildingCenter(index);
      if (near(pad.x, pad.z, .42 + half)) return false;
    }
    final river = terrain.riverDistance(x, z);
    if (terrain.earth) {
      // Leave room for the water, its reeds and the path along the bank.
      if (terrain.waterDistance(x, z) < .22 + half || river < .52 + half) {
        return false;
      }
      if (terrain.height(x, z) < .03) return false;
      if (headquarters && z > 5.35 && x > -2.6 && x < 2.6) return false;
    } else if (!terrain.moon && river > -.12 - half && river < .20 + half) {
      // Boulders lie on the valley floor or above it, not on its walls.
      return false;
    }
    return terrain.normalAt(x, z).y > (width > .45 ? .84 : .76);
  }

  /// How likely an object is to lie here, from 0 to 1.
  static double _attraction(CityTerrain terrain, double x, double z) {
    if (terrain.earth) return .35 + .65 * CityTerrain.noise(x * .9, z * .9);
    final range = -(terrain.rows - 1) * .75 - .9;
    if (z < range) return .85;
    for (var i = 0; i < terrain.centers.length; i++) {
      if (terrain.plots[i].terrain != 'crater') continue;
      final dx = x - terrain.centers[i].x, dz = z - terrain.centers[i].z;
      if (dx * dx + dz * dz < 1.9 * 1.9) return .95;
    }
    if (!terrain.moon && terrain.riverDistance(x, z) < .8) return .9;
    return .20 + .60 * CityTerrain.noise(x * .8 + 5, z * .8);
  }

  static SceneryKind _kind(CityTerrain terrain, double x, double z, int i) {
    if (terrain.earth) {
      return CityTerrain.hash(i, 41) < .78
          ? SceneryKind.tree
          : SceneryKind.rock;
    }
    // Deposits continue a little beyond the plots that hold them.
    if (CityTerrain.hash(i, 43) < 3.2 * terrain.depositShare('ice', x, z)) {
      return SceneryKind.ice;
    }
    if (!terrain.moon &&
        CityTerrain.hash(i, 47) < 3.2 * terrain.depositShare('mineral', x, z)) {
      return SceneryKind.mineral;
    }
    return SceneryKind.rock;
  }

  static String _asset(
    CityTerrain terrain,
    SceneryKind kind,
    double x,
    double z,
    int i,
  ) {
    if (kind == SceneryKind.tree) return CityModelCatalog.resolveTreeAsset(i);
    return CityModelCatalog.resolveOutcropAsset(
      earth: terrain.earth,
      moon: terrain.moon,
      terrain: switch (kind) {
        SceneryKind.ice => 'ice',
        SceneryKind.mineral => 'mineral',
        // Layered blocks below the tables, weathered ones everywhere else.
        _ =>
          z < -(terrain.rows - 1) * .75 - .6
              ? 'ridge'
              : const ['plain', 'crater', 'plain'][i % 3],
      },
      variation: i,
    );
  }
}
