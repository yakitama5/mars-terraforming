import 'dart:math' as math;
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/rendering/city_geometry.dart';
import 'package:mars_terraforming/rendering/city_look.dart';
import 'package:mars_terraforming/rendering/city_models.dart';
import 'package:mars_terraforming/rendering/city_scenery.dart';
import 'package:mars_terraforming/rendering/city_snapshot.dart';
import 'package:mars_terraforming/rendering/city_surface.dart';
import 'package:vector_math/vector_math.dart' as vm;

CityTerrain terrainFor(CityDefinition city) => CityTerrain(
  earth: city.planet == 'earth',
  moon: city.planet == 'moon',
  columns: city.width,
  rows: city.height,
  plots: [
    for (var index = 0; index < city.plotCount; index++)
      ScenePlot(
        index: index,
        terrain: city.terrainAt(index),
        terrainName: GameContent.terrainNames[city.terrainAt(index)]!,
      ),
  ],
);

void main() {
  // Vector3 stores Float32 coordinates; compare geometry within 1e-5 world
  // units (far below a one-unit hex radius), not Dart double precision.
  const geometryTolerance = 1e-5;
  // Neither a Scene nor GPU resources are initialized here. These checks use
  // the same camera and land coordinates that the interactive map uses.
  for (final city in GameContent.cities.values) {
    test(
      '${city.id}: terrain, shared hex edges and domain neighbors agree',
      () {
        final terrain = terrainFor(city);
        expect(terrain.centers, hasLength(25));
        for (var index = 0; index < city.plotCount; index++) {
          final center = terrain.center(index);
          expect(
            center.y,
            closeTo(terrain.height(center.x, center.z), geometryTolerance),
          );
          final boundary = terrain.boundary(index);
          expect(boundary, hasLength(6));
          for (final corner in boundary) {
            final dx = corner.x - center.x;
            final dz = corner.z - center.z;
            expect(math.sqrt(dx * dx + dz * dz), closeTo(1, geometryTolerance));
            // Grid lines sit just above the land, not on a separate flat board.
            expect(
              corner.y - terrain.height(corner.x, corner.z),
              closeTo(.035, geometryTolerance),
            );
          }
          final neighbors = city.adjacentPlots(index).toSet();
          for (var other = 0; other < city.plotCount; other++) {
            if (other == index) continue;
            final destination = terrain.center(other);
            final dx = center.x - destination.x;
            final dz = center.z - destination.z;
            final distance = math.sqrt(dx * dx + dz * dz);
            if (neighbors.contains(other)) {
              expect(
                distance,
                closeTo(math.sqrt(3), geometryTolerance),
                reason: '$index and $other must share a hex edge',
              );
              final otherBoundary = terrain.boundary(other);
              final sharedCorners = boundary.where(
                (corner) => otherBoundary.any(
                  (candidate) =>
                      (corner - candidate).length < geometryTolerance,
                ),
              );
              expect(
                sharedCorners,
                hasLength(2),
                reason: '$index and $other must share both XZ and height',
              );
            } else {
              expect(
                distance,
                greaterThan(math.sqrt(3) + .1),
                reason: '$index must not visually touch non-neighbor $other',
              );
            }
          }
        }
      },
    );

    test(
      '${city.id}: all 25 projected centers remain selectable after orbit and resize',
      () {
        final terrain = terrainFor(city);
        for (final size in [const Size(480, 260), const Size(960, 640)]) {
          for (final view in [
            (
              azimuth: CityMapProjection.neighborhoodAzimuth,
              elevation: CityMapProjection.overviewElevation,
              zoom: CityMapProjection.overviewZoom,
            ),
            (azimuth: -.9, elevation: .85, zoom: .9),
            (azimuth: 2.2, elevation: 1.12, zoom: 1.0),
          ]) {
            final projection = CityMapProjection(
              terrain: terrain,
              azimuth: view.azimuth,
              elevation: view.elevation,
              zoom: view.zoom,
            );
            for (var index = 0; index < city.plotCount; index++) {
              final position = projection.center(index, size);
              final reason = '${city.id}: plot $index, viewport $size, $view';
              expect(
                (Offset.zero & size).contains(position),
                isTrue,
                reason: reason,
              );
              expect(
                projection.camera.worldToScreen(terrain.center(index), size),
                position,
                reason: 'Picking and rendered buildings must share a camera',
              );
              expect(
                projection.polygon(index, size).contains(position),
                isTrue,
                reason: reason,
              );
              expect(
                projection.pickPlot(position, size),
                index,
                reason: reason,
              );
            }
            for (final outside in [
              const Offset(-1, 100),
              const Offset(100, -1),
              Offset(size.width + 1, size.height / 2),
              Offset(size.width / 2, size.height + 1),
            ]) {
              expect(projection.pickPlot(outside, size), isNull);
            }
            final beyondLand = projection.camera.worldToScreen(
              terrain.surfacePoint(
                terrain.halfWidth + 2,
                terrain.halfDepth + 2,
              ),
              size,
            )!;
            expect(projection.pickPlot(beyondLand, size), isNull);
          }
        }
      },
    );
  }

  test(
    'neighborhood view enlarges streets while every edge remains inspectable',
    () {
      for (final city in GameContent.cities.values) {
        final terrain = terrainFor(city);
        for (final size in [const Size(480, 260), const Size(960, 640)]) {
          final neighborhood = CityMapProjection(terrain: terrain);
          final overview = CityMapProjection(
            terrain: terrain,
            elevation: CityMapProjection.overviewElevation,
            zoom: CityMapProjection.overviewZoom,
          );
          final closeBounds = neighborhood.polygon(12, size).getBounds();
          final fullBounds = overview.polygon(12, size).getBounds();
          expect(closeBounds.width, greaterThan(fullBounds.width * 1.8));
          for (final index in [7, 8, 12, 13, 17]) {
            final position = neighborhood.center(index, size);
            expect(neighborhood.pickPlot(position, size), index);
          }
          for (var index = 0; index < city.plotCount; index++) {
            final focus = terrain.center(index);
            final closeup = CityMapProjection(
              terrain: terrain,
              zoom: CityMapProjection.maxZoom,
              panX: focus.x,
              panZ: focus.z,
            );
            final position = closeup.center(index, size);
            expect((Offset.zero & size).contains(position), isTrue);
            expect(closeup.pickPlot(position, size), index);
          }
        }
      }
    },
  );

  test(
    'development border removes shared edges and joins into closed outlines',
    () {
      final terrain = terrainFor(GameContent.cities['earth_delta']!);
      final single = terrain.boundaryEdges({12});
      expect(single, hasLength(6));
      expect(terrain.boundaryEdges({12, 13}), hasLength(10));
      final perimeter = terrain.boundaryEdges(
        terrain.plots.map((p) => p.index).toSet(),
      );
      expect(perimeter, hasLength(38));
      final degrees = <String, int>{};
      for (final edge in perimeter) {
        for (final point in [edge.$1, edge.$2]) {
          final key =
              '${(point.x * 10000).round()}:${(point.z * 10000).round()}';
          degrees.update(key, (count) => count + 1, ifAbsent: () => 1);
        }
      }
      expect(degrees.values.every((degree) => degree == 2), isTrue);
    },
  );

  test(
    'terrain color blends across ice and soil instead of a sharp hex seam',
    () {
      final terrain = CityTerrain(
        earth: false,
        columns: 2,
        rows: 1,
        plots: const [
          ScenePlot(index: 0, terrain: 'ice', terrainName: '氷層'),
          ScenePlot(index: 1, terrain: 'plain', terrainName: '平地'),
        ],
      );
      final first = terrain.center(0);
      final second = terrain.center(1);
      final seam = (first.x + second.x) / 2;
      final left = terrain.colorAt(seam - 1e-4, first.z);
      final right = terrain.colorAt(seam + 1e-4, first.z);
      expect(left.r, closeTo(right.r, .001));
      expect(left.g, closeTo(right.g, .001));
      expect(left.b, closeTo(right.b, .001));
      expect(
        terrain.colorAt(first.x, first.z).b,
        greaterThan(terrain.colorAt(second.x, second.z).b + .15),
      );
    },
  );

  test('sRGB terrain colors are decoded before entering linear PBR albedo', () {
    expect(CityTerrain.linearChannel(0), 0);
    expect(CityTerrain.linearChannel(1), closeTo(1, 1e-10));
    expect(CityTerrain.linearChannel(.5), closeTo(.21404114, 1e-7));
    expect(CityTerrain.linearChannel(.04045), closeTo(.0031308, 1e-7));
  });

  test(
    'all building centers retain flat pads after terrain detail is added',
    () {
      for (final city in GameContent.cities.values) {
        final terrain = terrainFor(city);
        for (var index = 0; index < city.plotCount; index++) {
          final center = terrain.center(index);
          for (final offset in [
            const Offset(.35, 0),
            const Offset(-.35, 0),
            const Offset(0, .35),
            const Offset(0, -.35),
          ]) {
            expect(
              terrain.height(center.x + offset.dx, center.z + offset.dy),
              closeTo(center.y, geometryTolerance),
              reason:
                  '${city.id} plot $index must support a level main building',
            );
          }
        }
      }
    },
  );

  test('crater rims remain continuous at the neighboring terrain boundary', () {
    final terrain = CityTerrain(
      earth: false,
      columns: 2,
      rows: 1,
      plots: const [
        ScenePlot(index: 0, terrain: 'crater', terrainName: 'クレーター'),
        ScenePlot(index: 1, terrain: 'plain', terrainName: '平地'),
      ],
    );
    final crater = terrain.center(0);
    final plain = terrain.center(1);
    final boundaryX = (crater.x + plain.x) / 2;
    // Crossing the closest-plot boundary must not switch a whole rim on/off.
    // The original discontinuity was about .29 world units here; numerical
    // sampling of a continuous slope is far smaller than .001 world units.
    final left = terrain.height(boundaryX - 1e-5, crater.z);
    final right = terrain.height(boundaryX + 1e-5, crater.z);
    expect(left, closeTo(right, .001));
  });

  test('picking rejects the rectangle corners outside a projected hex', () {
    final terrain = CityTerrain(
      earth: true,
      columns: 1,
      rows: 1,
      plots: const [ScenePlot(index: 0, terrain: 'plain', terrainName: '平地')],
    );
    const size = Size(480, 320);
    for (final azimuth in [.18, .8, 2.2]) {
      final projection = CityMapProjection(terrain: terrain, azimuth: azimuth);
      final polygon = projection.polygon(0, size);
      final bounds = polygon.getBounds();
      final center = projection.center(0, size);
      expect(projection.pickPlot(center, size), 0);
      final inset = math.min(bounds.width, bounds.height) * .02;
      final rectangularCorners = [
        bounds.topLeft + Offset(inset, inset),
        bounds.topRight + Offset(-inset, inset),
        bounds.bottomLeft + Offset(inset, -inset),
        bounds.bottomRight - Offset(inset, inset),
      ];
      final hexExterior = rectangularCorners.where(
        (point) => !polygon.contains(point),
      );
      expect(hexExterior.length, greaterThanOrEqualTo(2));
      for (final point in hexExterior) {
        expect(bounds.contains(point), isTrue);
        expect(projection.pickPlot(point, size), isNull);
      }
      final corners = projection.corners(0, size);
      for (var edge = 0; edge < corners.length; edge++) {
        final midpoint =
            (corners[edge] + corners[(edge + 1) % corners.length]) / 2;
        final direction = midpoint - center;
        expect(projection.pickPlot(center + direction * .9, size), 0);
        expect(projection.pickPlot(center + direction * 1.1, size), isNull);
      }
    }
  });

  test(
    'construction and upgrades keep the same land position and boundary',
    () {
      final city = GameContent.cities['earth_delta']!;
      final original = terrainFor(city);
      final developed = CityTerrain(
        earth: true,
        columns: city.width,
        rows: city.height,
        plots: [
          for (final plot in original.plots)
            ScenePlot(
              index: plot.index,
              terrain: plot.terrain,
              terrainName: plot.terrainName,
              districtId: plot.index == 0 ? 'housing' : null,
              districtName: plot.index == 0 ? '住宅地区' : null,
              level: plot.index == 0 ? 2 : 0,
              workState: plot.index == 1
                  ? SceneWorkState.building
                  : SceneWorkState.none,
            ),
        ],
      );
      for (var index = 0; index < city.plotCount; index++) {
        expect(developed.center(index), original.center(index));
        expect(developed.boundary(index), original.boundary(index));
      }
    },
  );

  for (final city in GameContent.cities.values) {
    test('${city.id}: detailed land stays continuous away from the pads', () {
      final terrain = terrainFor(city);
      const step = 1e-5;
      for (var i = 0; i < 4000; i++) {
        final radius = terrain.landRadius * math.sqrt((i + .5) / 4000);
        final x = math.cos(i * 2.399963) * radius;
        final z = math.sin(i * 2.399963) * radius;
        final height = terrain.height(x, z);
        expect(height.isFinite, isTrue);
        expect(terrain.height(x + step, z), closeTo(height, .001));
        expect(terrain.height(x, z + step), closeTo(height, .001));
      }
    });

    test('${city.id}: the land meets the round cut without a cliff', () {
      final terrain = terrainFor(city);
      double rim(int i) {
        final angle = i / CityTerrain.meshSegments * math.pi * 2;
        return terrain.height(
          math.cos(angle) * terrain.landRadius,
          math.sin(angle) * terrain.landRadius,
        );
      }

      for (var i = 0; i < CityTerrain.meshSegments; i++) {
        expect((rim(i + 1) - rim(i)).abs(), lessThan(.25));
      }
    });

    test(
      '${city.id}: the cut shows six undulating beds with outward normals',
      () {
        final terrain = terrainFor(city);
        final wall = terrain.sideData;
        const columns = CityTerrain.meshSegments + 1;
        final perBed = wall.vertexCount ~/ CityTerrain.strataCount;
        final rows = perBed ~/ columns;
        vm.Vector3 read(List<double> values, int i) =>
            vm.Vector3(values[i * 3], values[i * 3 + 1], values[i * 3 + 2]);
        for (var column = 0; column < columns; column++) {
          final angle = column / CityTerrain.meshSegments * math.pi * 2;
          final x = math.cos(angle) * terrain.landRadius;
          final z = math.sin(angle) * terrain.landRadius;
          // The wall closes the land above and ends level below.
          final top = read(wall.positions, column * rows);
          expect((top - terrain.surfacePoint(x, z)).length, lessThan(1e-4));
          final last = (CityTerrain.strataCount - 1) * perBed + column * rows;
          expect(
            read(wall.positions, last + rows - 1).y,
            closeTo(terrain.baseY, geometryTolerance),
          );
          for (var bed = 0; bed < CityTerrain.strataCount; bed++) {
            final first = bed * perBed + column * rows;
            for (var row = 0; row < rows; row++) {
              final point = read(wall.positions, first + row);
              final normal = read(wall.normals!, first + row);
              expect(normal.length, closeTo(1, 1e-4));
              expect(normal.x * point.x + normal.z * point.z, greaterThan(0));
              expect(
                math.sqrt(point.x * point.x + point.z * point.z),
                lessThan(terrain.landRadius + 1e-4),
              );
              if (row > 0) {
                expect(
                  point.y,
                  lessThan(read(wall.positions, first + row - 1).y),
                  reason: 'Beds must never fold over each other',
                );
              }
            }
            if (bed > 0) {
              expect(
                read(wall.positions, first),
                read(wall.positions, first - perBed + rows - 1),
                reason: 'Neighboring beds must share their boundary',
              );
            }
          }
        }
        // Relief, not a smooth cylinder: the wall leaves the plain taper.
        final insets = [
          for (var column = 0; column < columns; column++)
            () {
              final p = read(wall.positions, 2 * perBed + column * rows + 2);
              return math.sqrt(p.x * p.x + p.z * p.z);
            }(),
        ];
        expect(
          insets.reduce(math.max) - insets.reduce(math.min),
          greaterThan(.04),
        );
      },
    );

    test('${city.id}: deposits lie on the land and below every building', () {
      final terrain = terrainFor(city);
      expect(
        CityTerrain.mineralOverlayOffset - CityTerrain.overlayOffset,
        closeTo(.001, 1e-9),
        reason: 'Touching deposits must not share a plane',
      );
      for (final (kind, coverage, offset) in [
        ('ice', terrain.iceCoverage, CityTerrain.overlayOffset),
        ('mineral', terrain.mineralCoverage, CityTerrain.mineralOverlayOffset),
      ]) {
        final overlay = terrain.overlayData(coverage, offset: offset);
        final present =
            city.planet != 'earth' &&
            terrain.plots.any((plot) => plot.terrain == kind);
        expect(overlay != null, present, reason: '${city.id}: $kind');
        if (overlay == null) continue;
        final p = overlay.positions, colors = overlay.colors!;
        for (var i = 0; i < overlay.vertexCount; i++) {
          final gap = p[i * 3 + 1] - terrain.height(p[i * 3], p[i * 3 + 2]);
          // Districts stand at least .01 and roads .018 above the land.
          expect(gap, closeTo(offset, 1e-4));
          expect(colors[i * 4 + 3], inInclusiveRange(0, 1));
        }
        expect(
          overlay.indices!.every((i) => i >= 0 && i < overlay.vertexCount),
          isTrue,
        );
        for (final plot in terrain.plots) {
          if (plot.terrain == kind || kind != 'ice') continue;
          final center = terrain.center(plot.index);
          expect(coverage(center.x, center.z), lessThan(.25));
        }
      }
    });

    test('${city.id}: scenery fills the rim without touching the plots', () {
      final terrain = terrainFor(city);
      final headquarters = city.id == 'earth_delta';
      final plan = CitySceneryPlan.of(terrain, headquarters: headquarters);
      expect(plan, CitySceneryPlan.of(terrain, headquarters: headquarters));
      expect(plan.length, inInclusiveRange(50, 75));
      final widths = plan.map((item) => item.width);
      expect(widths.reduce(math.max), greaterThan(widths.reduce(math.min) * 2));
      final allowed = CitySceneryPlan.assetIds(
        earth: terrain.earth,
        moon: terrain.moon,
      );
      for (final item in plan) {
        expect(allowed, contains(item.assetId));
        expect(item.sink, inInclusiveRange(.02, .04));
        expect(
          terrain.containsLand(item.x, item.z, inset: item.width / 2),
          isTrue,
        );
        expect(terrain.isWater(item.x, item.z), isFalse);
        for (final center in terrain.centers) {
          final dx = item.x - center.x, dz = item.z - center.z;
          expect(math.sqrt(dx * dx + dz * dz), greaterThan(.95));
        }
      }
    });

    test('${city.id}: shadows cover the land in every overview', () {
      final terrain = terrainFor(city);
      final sun = CityLook.of(earth: terrain.earth, moon: terrain.moon).sun();
      // The engine fades shadows over the last tenth of their range.
      final reach =
          sun.shadowMaxDistance -
          math.max(sun.shadowFadeRange, sun.shadowMaxDistance * .1);
      for (var turn = 0; turn < 12; turn++) {
        final camera = CityMapProjection(
          terrain: terrain,
          azimuth: turn * math.pi / 6,
          elevation: CityMapProjection.overviewElevation,
          zoom: CityMapProjection.overviewZoom,
        ).camera;
        final forward = (camera.target - camera.position).normalized();
        for (var i = 0; i < 72; i++) {
          final x = math.cos(i * math.pi / 36) * terrain.landRadius;
          final z = math.sin(i * math.pi / 36) * terrain.landRadius;
          for (final y in [terrain.height(x, z), terrain.baseY]) {
            final depth = (vm.Vector3(x, y, z) - camera.position).dot(forward);
            expect(depth, inInclusiveRange(1, reach));
          }
        }
      }
    });

    test('${city.id}: the closest view stays in range at every pan limit', () {
      expect(CityMapProjection.cameraDistance, 12.0);
      final terrain = terrainFor(city);
      const size = Size(960, 640);
      final sun = CityLook.of(earth: terrain.earth, moon: terrain.moon).sun();
      final reach =
          sun.shadowMaxDistance -
          math.max(sun.shadowFadeRange, sun.shadowMaxDistance * .1);
      // CityScene lets the closest view pan by the full half extents.
      for (final elevation in [
        CityMapProjection.neighborhoodElevation,
        CityMapProjection.overviewElevation,
      ]) {
        for (var turn = 0; turn < 12; turn++) {
          for (final (sideX, sideZ) in [
            (0, 0),
            (-1, 0),
            (1, 0),
            (0, -1),
            (0, 1),
            (-1, -1),
            (-1, 1),
            (1, -1),
            (1, 1),
          ]) {
            final projection = CityMapProjection(
              terrain: terrain,
              azimuth: turn * math.pi / 6,
              elevation: elevation,
              zoom: CityMapProjection.maxZoom,
              panX: terrain.halfWidth * sideX,
              panZ: terrain.halfDepth * sideZ,
            );
            final camera = projection.camera;
            final forward = (camera.target - camera.position).normalized();
            final reason = '$elevation, turn $turn, pan $sideX/$sideZ';
            var visible = 0;
            void check(vm.Vector3 point) {
              final screen = camera.worldToScreen(point, size);
              expect(screen, isNotNull, reason: reason);
              expect(screen!.isFinite, isTrue, reason: reason);
              final depth = (point - camera.position).dot(forward);
              // Land outside the frame may pass behind the camera unseen.
              if (!(Offset.zero & size).contains(screen)) return;
              visible++;
              // Inside the clipping planes (.1 to 60) and the shadow range.
              expect(depth, inInclusiveRange(1, reach), reason: reason);
            }

            for (var ring = 0; ring <= 12; ring++) {
              for (var i = 0; i < 48; i++) {
                final radius = terrain.landRadius * ring / 12;
                final x = math.cos(i * math.pi / 24) * radius;
                final z = math.sin(i * math.pi / 24) * radius;
                check(terrain.surfacePoint(x, z));
                if (ring == 12) check(vm.Vector3(x, terrain.baseY, z));
              }
            }
            // Panning is limited by a rectangle whose corners lie off the disc.
            if (sideX == 0 || sideZ == 0) {
              expect(visible, greaterThan(0), reason: reason);
            }
            for (final plot in terrain.plots) {
              final center = projection.center(plot.index, size);
              expect(center.isFinite, isTrue, reason: reason);
            }
          }
        }
      }
    });
  }

  for (final (name, axis) in [
    ('along x', vm.Vector3(1, 0, 0)),
    ('along z', vm.Vector3(0, 0, 1)),
    ('against x', vm.Vector3(-1, 0, 0)),
    ('up', vm.Vector3(0, 1, 0)),
    ('down', vm.Vector3(0, -1, 0)),
    ('sloping up', vm.Vector3(.8, .3, -.5)),
    ('sloping down', vm.Vector3(-.4, -.6, .7)),
  ]) {
    test('pipes face outward when running $name', () {
      // The insulated main, the pressure line and the joint ring on Mars.
      for (final (radius, length) in [(.023, .4), (.011, .4), (.032, .026)]) {
        final direction = axis.normalized();
        final start = vm.Vector3(.7, .2, -.4);
        final end = start + direction * length;
        final middle = (start + end) * .5;
        final positions = cityTubePositions(start, end, radius);
        // Eight sides of two triangles, and eight triangles on each cap.
        expect(positions, hasLength(32 * 9));
        var sides = 0, caps = 0;
        for (var i = 0; i < positions.length; i += 9) {
          final [a, b, c] = [
            for (var corner = 0; corner < 9; corner += 3)
              vm.Vector3.array(positions, i + corner),
          ];
          final normal = (b - a).cross(c - a)..normalize();
          final outward = (a + b + c) / 3 - middle;
          final along = direction * outward.dot(direction);
          final reason = 'radius $radius, triangle ${i ~/ 9}';
          if (normal.dot(direction).abs() > .5) {
            caps++;
            expect(
              normal.dot(along.normalized()),
              greaterThan(.99),
              reason: reason,
            );
          } else {
            sides++;
            expect(
              normal.dot((outward - along).normalized()),
              greaterThan(.9),
              reason: reason,
            );
          }
        }
        expect((sides, caps), (16, 16));
      }
    });
  }

  test('facilities outside the plots stand on level ground', () {
    for (final city in GameContent.cities.values) {
      if (city.planet == 'earth') continue;
      final terrain = terrainFor(city);
      for (var index = 0; index < 12; index++) {
        final pad = terrain.legacyBuildingCenter(index);
        for (var i = 0; i < 8; i++) {
          final angle = i * math.pi / 4;
          expect(
            terrain.height(
              pad.x + math.cos(angle) * .30,
              pad.z + math.sin(angle) * .30,
            ),
            closeTo(pad.y - .04, 1e-4),
          );
        }
      }
    }
  });

  group('surface maps', () {
    final maps = {
      'mars': CitySurfaceMaps.marsGround(),
      'moon': CitySurfaceMaps.moonGround(),
      'earth': CitySurfaceMaps.earthGround(),
      'wall': CitySurfaceMaps.rockWall(),
      'water': CitySurfaceMaps.water(),
      'ice': CitySurfaceMaps.ice(),
      'ore': CitySurfaceMaps.ore(),
    };
    double mean(Uint8List pixels, int channel) {
      var sum = 0;
      for (var i = channel; i < pixels.length; i += 4) {
        sum += pixels[i];
      }
      return sum * 4 / pixels.length / 255;
    }

    test('ground, wall and water hold 512 pixels, with unit normals', () {
      for (final MapEntry(:key, :value) in maps.entries) {
        expect(value.size, key == 'ice' || key == 'ore' ? 256 : 512);
        for (var i = 0; i < value.normal.length; i += 4) {
          final x = (value.normal[i] - 128) / 127;
          final y = (value.normal[i + 1] - 128) / 127;
          final z = (value.normal[i + 2] - 128) / 127;
          if ((x * x + y * y + z * z - 1).abs() > .03 || z <= 0) {
            fail('$key: normal $x, $y, $z');
          }
        }
      }
    });

    test('tiles repeat without a seam', () {
      double jump(CitySurfaceMaps map, int from, int to, bool vertical) {
        var sum = 0;
        for (var i = 0; i < map.size; i++) {
          final a = vertical ? from * map.size + i : i * map.size + from;
          final b = vertical ? to * map.size + i : i * map.size + to;
          for (var channel = 0; channel < 3; channel++) {
            sum += (map.color[a * 4 + channel] - map.color[b * 4 + channel])
                .abs();
            sum += (map.normal[a * 4 + channel] - map.normal[b * 4 + channel])
                .abs();
          }
        }
        return sum / map.size;
      }

      for (final MapEntry(:key, :value) in maps.entries) {
        for (final vertical in [false, true]) {
          // The seam may differ as much as neighbors inside the tile do.
          final inside = [
            for (var i = 1; i < value.size; i++)
              jump(value, i - 1, i, vertical),
          ].reduce(math.max);
          expect(
            jump(value, value.size - 1, 0, vertical),
            lessThanOrEqualTo(inside * 1.2 + 1),
            reason: key,
          );
        }
      }
    });

    test('each world has its own tint and gloss', () {
      final mars = maps['mars']!, moon = maps['moon']!, earth = maps['earth']!;
      expect(mean(mars.color, 0), greaterThan(mean(mars.color, 1)));
      expect(mean(mars.color, 1), greaterThan(mean(mars.color, 2)));
      expect(mean(earth.color, 1), greaterThan(mean(earth.color, 0)));
      expect(
        mean(moon.color, 0),
        closeTo(mean(moon.color, 2), .02),
        reason: 'Lunar soil is gray',
      );
      expect(mean(moon.properties, 1), greaterThan(.9));
      expect(mean(maps['ice']!.properties, 1), lessThan(.85));
      for (final ground in [mars, moon, earth, maps['wall']!, maps['ice']!]) {
        expect(mean(ground.properties, 2), 0, reason: 'Only ore is metal');
      }
      expect(mean(maps['ore']!.properties, 2), greaterThan(.4));
    });
  });
}
