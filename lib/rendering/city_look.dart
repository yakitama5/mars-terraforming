import 'package:flutter/material.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:vector_math/vector_math.dart' as vm;

import 'city_geometry.dart';

/// One light of a look: travel direction, linear color and strength.
typedef _Beam = (
  double x,
  double y,
  double z,
  double r,
  double g,
  double b,
  double intensity,
);

/// Light, reflections, grading and backdrop of the map on one world. A low key
/// light models the relief, a fill stands for light scattered by the ground or
/// the sky, and a rim from behind separates silhouettes from the land.
class CityLook {
  const CityLook._({
    required this._key,
    required this._fill,
    required this._rim,
    required this.reflections,
    required this.shadowAmbient,
    required this.exposure,
    required this.contrast,
    required this.saturation,
    required this.temperature,
    required this.backdrop,
    required this.grid,
  });

  factory CityLook.of({required bool earth, required bool moon}) => moon
      ? _moon
      : earth
      ? _earth
      : _mars;

  final _Beam _key, _fill, _rim;

  /// Strength of the image-based light, which is what metal and glass show.
  final double reflections;

  /// How far a cast shadow also dims the ambient light.
  final double shadowAmbient;
  final double exposure, contrast, saturation, temperature;

  /// Colors from the middle of the backdrop to its edge.
  final List<Color> backdrop;

  /// Borders of plots that are neither selected nor offered.
  final Color grid;

  static const _mars = CityLook._(
    key: (.78, -.62, -.30, 1, .87, .72, 3.4),
    fill: (-.58, -.22, -.66, 1, .60, .44, 1.0),
    rim: (-.25, -.40, .88, 1, .80, .64, .70),
    reflections: .72,
    shadowAmbient: .28,
    exposure: 1.0,
    contrast: 1.05,
    saturation: 1.02,
    temperature: .03,
    backdrop: [Color(0xff7d4a35), Color(0xff43271f), Color(0xff150d0d)],
    grid: Color(0x1ef6e3cb),
  );
  static const _earth = CityLook._(
    key: (.66, -.84, -.34, 1, .95, .86, 2.9),
    fill: (-.58, -.26, -.64, .60, .78, 1, .80),
    rim: (-.20, -.42, .86, 1, .88, .70, .45),
    reflections: .62,
    shadowAmbient: .24,
    exposure: .92,
    contrast: 1.08,
    saturation: 1.12,
    temperature: 0,
    backdrop: [Color(0xff4d7078), Color(0xff274047), Color(0xff0f1d22)],
    grid: Color(0x182d452f),
  );
  static const _moon = CityLook._(
    key: (.82, -.56, -.26, 1, .98, .95, 3.7),
    fill: (-.58, -.22, -.64, .52, .68, 1, .60),
    rim: (-.25, -.36, .88, .70, .82, 1, .60),
    reflections: .60,
    shadowAmbient: .30,
    exposure: 1.0,
    contrast: 1.08,
    saturation: 1.0,
    temperature: -.02,
    backdrop: [Color(0xff2b3242), Color(0xff121723), Color(0xff05070c)],
    grid: Color(0x1ec5d2e2),
  );

  RadialGradient get background => RadialGradient(
    center: const Alignment(0, -.15),
    radius: 1.05,
    colors: backdrop,
    stops: const [0, .52, 1],
  );

  fs.EnvironmentSettings environment(fs.EnvironmentMap environment) =>
      fs.EnvironmentSettings(
        environment: environment,
        environmentIntensity: reflections,
        toneMapping: fs.ToneMappingMode.aces,
        exposure: exposure,
        colorGradingEnabled: true,
        contrast: contrast,
        saturation: saturation,
        temperature: temperature,
        // Only beacons, welding sparks and hard glints exceed the threshold.
        bloomEnabled: true,
        bloomThreshold: 1.35,
        bloomIntensity: .10,
        bloomScatter: .62,
        vignetteEnabled: true,
        vignetteIntensity: .14,
        vignetteRadius: .92,
        // Tight contact shading grounds roofs, vegetation and walls. The half
        // size buffer bounds the extra passes on mobile and in the Web build.
        ambientOcclusionEnabled: true,
        ambientOcclusionMethod: fs.AmbientOcclusionMethod.groundTruth,
        ambientOcclusionRadius: .20,
        ambientOcclusionIntensity: .80,
        ambientOcclusionHalfResolution: true,
      );

  fs.DirectionalLight sun() => _light(_key)
    ..direction = _direction(_key)
    ..priority = 1
    ..castsShadow = true
    ..cacheStaticShadows = true
    ..shadowCasterFaces = fs.ShadowCasterFaces.both
    ..shadowAmbientStrength = shadowAmbient
    ..shadowCascadeCount = 1
    ..shadowMaxDistance = CityMapProjection.shadowDistance
    ..shadowMapResolution = 2048
    ..shadowSoftness = .028
    ..shadowDepthBias = .004
    ..shadowNormalBias = .014;

  fs.Node accentLights() => fs.Node(name: '補助光と輪郭光')
    ..addComponent(
      fs.DirectionalLightComponent.aimed(_light(_fill), _direction(_fill)),
    )
    ..addComponent(
      fs.DirectionalLightComponent.aimed(_light(_rim), _direction(_rim)),
    );

  static vm.Vector3 _direction(_Beam beam) =>
      vm.Vector3(beam.$1, beam.$2, beam.$3).normalized();

  static fs.DirectionalLight _light(_Beam beam) => fs.DirectionalLight(
    color: vm.Vector3(beam.$4, beam.$5, beam.$6),
    intensity: beam.$7,
  );
}
