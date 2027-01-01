import 'dart:collection';

import '../game_content.dart';

/// What the turn-based prototype can be played as.
enum TurnScenarioMode {
  /// The first playable scenario: Arcadia, turns 25 to 40.
  marsFrontier,

  /// Free building on the Earth, the Moon and Mars, all open from the start.
  threePlanetsSandbox,
}

enum SandboxPlanet {
  earth(cityId: 'earth_delta', cityName: 'デルタ湾岸', shortLabel: '地球'),
  moon(cityId: 'moon_south_pole', cityName: '南極月面拠点', shortLabel: '月'),
  mars(cityId: 'mars_arcadia', cityName: 'アルカディア', shortLabel: '火星');

  const SandboxPlanet({
    required this.cityId,
    required this.cityName,
    required this.shortLabel,
  });

  final String cityId, cityName, shortLabel;

  /// Named apart from the values themselves, as an enum requires.
  bool get isEarth => this == earth;
  bool get isMoon => this == moon;

  /// The terrain comes from the shared content, never from a copy here.
  CityDefinition get definition => GameContent.cities[cityId]!;
}

/// A district grows in levels; a facility fills its plot at once.
enum SandboxBuildKind { district, facility }

class SandboxBuildable {
  const SandboxBuildable({
    required this.id,
    required this.planet,
    required this.kind,
    required this.sceneId,
    required this.shortLabel,
    required this.fullLabel,
    required this.maxLevel,
    this.habitatStyle,
    this.inRadial = false,
  });

  /// Stored in the save, so it never changes.
  final String id;
  final SandboxPlanet planet;
  final SandboxBuildKind kind;

  /// The scene's district id, or the catalog id of a facility.
  final String sceneId;
  final String shortLabel, fullLabel;
  final int maxLevel;
  final String? habitatStyle;

  /// One of the six main choices placed directly in the tile menu.
  final bool inRadial;
}

abstract final class SandboxCatalog {
  static final List<SandboxBuildable> all = List.unmodifiable([
    _district(_earth, 'earth_housing', 'housing', '住宅', '住宅地区', 3),
    _district(_earth, 'earth_campus', 'campus', '研究', '研究地区', 2),
    _district(_earth, 'earth_industry', 'industry', '工業', '工業地区', 2),
    _district(_earth, 'earth_solar', 'solar', '発電', '発電地区', 2),
    _district(_earth, 'earth_spaceport', 'spaceport', '宇宙港', '宇宙港地区', 2),
    _district(
      _earth,
      'earth_space_elevator',
      'space_elevator',
      '昇降機',
      '宇宙エレベーター',
      1,
    ),
    _facility(_earth, 'M25', '再使用棟', '再使用機の回収・整備棟'),
    ..._sharedFacilities(_earth),

    _district(_moon, 'moon_outpost', 'moon_outpost', '基地', '月面基地', 2),
    _district(_moon, 'moon_solar', 'moon_solar', '発電', '月面発電地区', 2),
    _district(_moon, 'moon_extractor', 'moon_extractor', '採掘', '月面資源地区', 2),
    _district(_moon, 'moon_spaceport', 'moon_spaceport', '宇宙港', '月面打ち上げ基地', 2),
    _facility(_moon, 'M13', 'シャトル', '月面シャトル整備棟', inRadial: true),
    _facility(_moon, 'R05', '採氷区', '採氷区', inRadial: true),
    ..._sharedFacilities(_moon),

    _district(
      _mars,
      'mars_hab_dome',
      'mars_habitat',
      'ドーム',
      'ドーム居住地区',
      3,
      habitatStyle: 'dome',
    ),
    _district(
      _mars,
      'mars_hab_ug',
      'mars_habitat',
      '地下居住',
      '地下居住地区',
      3,
      habitatStyle: 'underground',
    ),
    _district(_mars, 'mars_ice_mine', 'turn_ice_mine', '採氷', '採氷地区', 3),
    _district(_mars, 'mars_greenhouse', 'greenhouse', '温室', '温室地区', 3),
    _district(_mars, 'mars_workshop', 'turn_workshop', '工房', '工房地区', 3),
    _district(_mars, 'mars_solar', 'solar', '発電', '発電地区（Lv3:RTG）', 3),
    _district(
      _mars,
      'mars_lab',
      'mars_lab',
      '研究',
      '現地研究地区',
      2,
      inRadial: false,
    ),
    _facility(_mars, 'R05', '採氷区', '採氷区'),
    ..._sharedFacilities(_mars),
  ]);

  static const _earth = SandboxPlanet.earth;
  static const _moon = SandboxPlanet.moon;
  static const _mars = SandboxPlanet.mars;

  static final Map<String, SandboxBuildable> _byId = {
    for (final item in all) item.id: item,
  };
  static final Map<SandboxPlanet, List<SandboxBuildable>> _byPlanet = {
    for (final planet in SandboxPlanet.values)
      planet: List.unmodifiable(all.where((item) => item.planet == planet)),
  };

  static SandboxBuildable? find(String id) => _byId[id];

  static List<SandboxBuildable> forPlanet(SandboxPlanet planet) =>
      _byPlanet[planet]!;

  static List<SandboxBuildable> ofKind(
    SandboxPlanet planet,
    SandboxBuildKind kind,
  ) => [
    for (final item in forPlanet(planet))
      if (item.kind == kind) item,
  ];

  static List<SandboxBuildable> radialFor(SandboxPlanet planet) => [
    for (final item in forPlanet(planet))
      if (item.inRadial) item,
  ];

  /// The city each body opens with, showing off its own models and terrain.
  static Map<int, SandboxPlotPlacement> samplePlacements(
    SandboxPlanet planet,
  ) => {
    for (final (plot, id, level) in switch (planet) {
      SandboxPlanet.earth => const [
        (0, 'earth_spaceport', 2),
        (4, 'earth_solar', 2),
        (5, 'earth_housing', 3),
        (6, 'earth_housing', 1),
        (7, 'earth_campus', 2),
        (8, 'earth_industry', 2),
        (11, 'earth_fac_m25', 1),
        (12, 'earth_space_elevator', 1),
        (13, 'earth_industry', 1),
        (15, 'earth_housing', 2),
        (17, 'earth_campus', 1),
      ],
      SandboxPlanet.moon => const [
        (1, 'moon_extractor', 2),
        (2, 'moon_solar', 2),
        (7, 'moon_outpost', 2),
        (9, 'moon_solar', 1),
        (11, 'moon_outpost', 1),
        (12, 'moon_spaceport', 2),
        (13, 'moon_fac_m13', 1),
        (14, 'moon_fac_r05', 1),
        (19, 'moon_extractor', 1),
      ],
      SandboxPlanet.mars => const [
        (1, 'mars_ice_mine', 2),
        (4, 'mars_solar', 3),
        (6, 'mars_hab_dome', 2),
        (7, 'mars_hab_dome', 3),
        (8, 'mars_workshop', 3),
        (9, 'mars_solar', 2),
        (11, 'mars_greenhouse', 2),
        (12, 'mars_greenhouse', 3),
        (13, 'mars_workshop', 2),
        (14, 'mars_hab_ug', 2),
        (15, 'mars_lab', 2),
        (23, 'mars_fac_r05', 1),
      ],
    })
      plot: SandboxPlotPlacement(buildableId: id, level: level),
  };

  static SandboxBuildable _district(
    SandboxPlanet planet,
    String id,
    String sceneId,
    String shortLabel,
    String fullLabel,
    int maxLevel, {
    String? habitatStyle,
    bool inRadial = true,
  }) => SandboxBuildable(
    id: id,
    planet: planet,
    kind: SandboxBuildKind.district,
    sceneId: sceneId,
    shortLabel: shortLabel,
    fullLabel: fullLabel,
    maxLevel: maxLevel,
    habitatStyle: habitatStyle,
    inRadial: inRadial,
  );

  static SandboxBuildable _facility(
    SandboxPlanet planet,
    String catalogId,
    String shortLabel,
    String fullLabel, {
    bool inRadial = false,
  }) => SandboxBuildable(
    id: '${planet.name}_fac_${catalogId.toLowerCase()}',
    planet: planet,
    kind: SandboxBuildKind.facility,
    sceneId: catalogId,
    shortLabel: shortLabel,
    fullLabel: fullLabel,
    maxLevel: 1,
    inRadial: inRadial,
  );

  static List<SandboxBuildable> _sharedFacilities(SandboxPlanet planet) => [
    for (final (catalogId, shortLabel, fullLabel) in const [
      ('base_lab', '基礎研', '基礎研究所'),
      ('B01', '水耕温室', '水耕温室'),
      ('B13', '食品保管', '食品検査・保管棟'),
      ('R01', '資源分析', '資源分析所'),
      ('R07', '水処理', '水処理棟'),
      ('R15', '造形工房', '部品造形工房'),
      ('E09', '蓄電池', '蓄電池棟'),
      ('E10', '水電解', '水電解・ガス貯蔵棟'),
      ('E13', '配電棟', '配電センター'),
      ('M08', '整備棟', '整備センター'),
    ])
      _facility(planet, catalogId, shortLabel, fullLabel),
  ];
}

class SandboxPlotPlacement {
  const SandboxPlotPlacement({required this.buildableId, this.level = 1});
  final String buildableId;
  final int level;

  SandboxBuildable get buildable => SandboxCatalog.find(buildableId)!;
  bool get canUpgrade => level < buildable.maxLevel;

  Map<String, dynamic> toJson() => {'id': buildableId, 'level': level};
}

/// One body's 25 plots. Every change returns a new board, or this very one
/// when nothing would differ.
class SandboxBoard {
  /// Drops what the body has no plot or building for and limits every level,
  /// so that a board can always be shown.
  SandboxBoard({
    required this.planet,
    required Map<int, SandboxPlotPlacement> placements,
  }) : placements = UnmodifiableMapView(
         SplayTreeMap.of({
           for (final MapEntry(key: plot, value: placement)
               in placements.entries)
             if (_accepts(planet, plot, placement.buildableId))
               plot: SandboxPlotPlacement(
                 buildableId: placement.buildableId,
                 level: placement.level.clamp(1, placement.buildable.maxLevel),
               ),
         }),
       );

  factory SandboxBoard.sample(SandboxPlanet planet) => SandboxBoard(
    planet: planet,
    placements: SandboxCatalog.samplePlacements(planet),
  );

  factory SandboxBoard.empty(SandboxPlanet planet) =>
      SandboxBoard(planet: planet, placements: const {});

  final SandboxPlanet planet;

  /// By plot, in ascending order.
  final Map<int, SandboxPlotPlacement> placements;

  int get builtCount => placements.length;
  SandboxPlotPlacement? placementAt(int plotIndex) => placements[plotIndex];

  static bool _accepts(SandboxPlanet planet, int plot, String id) =>
      plot >= 0 &&
      plot < planet.definition.plotCount &&
      SandboxCatalog.find(id)?.planet == planet;

  /// Builds or rebuilds on any terrain. Without a [level], the same building
  /// keeps its level and another one starts at the first.
  SandboxBoard place(int plotIndex, String buildableId, {int? level}) {
    if (!_accepts(planet, plotIndex, buildableId)) return this;
    final current = placementAt(plotIndex);
    final same = current?.buildableId == buildableId;
    final next = (level ?? (same ? current!.level : 1)).clamp(
      1,
      SandboxCatalog.find(buildableId)!.maxLevel,
    );
    if (same && current!.level == next) return this;
    return SandboxBoard(
      planet: planet,
      placements: {
        ...placements,
        plotIndex: SandboxPlotPlacement(buildableId: buildableId, level: next),
      },
    );
  }

  SandboxBoard upgrade(int plotIndex) => _changeLevel(plotIndex, 1);
  SandboxBoard downgrade(int plotIndex) => _changeLevel(plotIndex, -1);

  SandboxBoard _changeLevel(int plotIndex, int change) {
    final current = placementAt(plotIndex);
    return current == null
        ? this
        : place(plotIndex, current.buildableId, level: current.level + change);
  }

  SandboxBoard clearPlot(int plotIndex) => !placements.containsKey(plotIndex)
      ? this
      : SandboxBoard(
          planet: planet,
          placements: {...placements}..remove(plotIndex),
        );

  SandboxBoard clearAll() => SandboxBoard.empty(planet);
  SandboxBoard resetToSample() => SandboxBoard.sample(planet);

  List<Map<String, dynamic>> toJson() => [
    for (final MapEntry(key: plot, value: placement) in placements.entries)
      {'plot': plot, ...placement.toJson()},
  ];

  /// An empty list is a cleared board; only a missing one shows the sample.
  static SandboxBoard _fromJson(SandboxPlanet planet, Object? json) {
    if (json is! List) return SandboxBoard.sample(planet);
    final placements = <int, SandboxPlotPlacement>{};
    for (final entry in json) {
      if (entry is! Map) continue;
      final plot = entry['plot'], id = entry['id'], level = entry['level'];
      if (plot is! int || id is! String || !_accepts(planet, plot, id)) {
        continue;
      }
      placements[plot] = SandboxPlotPlacement(
        buildableId: id,
        level: level is int ? level : 1,
      );
    }
    return SandboxBoard(planet: planet, placements: placements);
  }
}

/// Everything the free building mode stores. It shares nothing with the worlds
/// of the scenario or the original game.
class TurnSandboxState {
  TurnSandboxState._({
    required this.activePlanet,
    required Map<SandboxPlanet, SandboxBoard> boards,
    required this.lastScenario,
  }) : boards = Map.unmodifiable(boards);

  factory TurnSandboxState.initial({
    SandboxPlanet activePlanet = SandboxPlanet.earth,
    TurnScenarioMode? lastScenario,
  }) => TurnSandboxState._(
    activePlanet: activePlanet,
    lastScenario: lastScenario,
    boards: {
      for (final planet in SandboxPlanet.values)
        planet: SandboxBoard.sample(planet),
    },
  );

  /// Never throws: only the damaged parts fall back to their defaults.
  factory TurnSandboxState.fromJson(Map<String, dynamic> json) {
    final boards = json['boards'];
    if (json['schemaVersion'] != schemaVersion || boards is! Map) {
      return TurnSandboxState.initial();
    }
    return TurnSandboxState._(
      activePlanet:
          SandboxPlanet.values
              .where((planet) => planet.name == json['activePlanet'])
              .firstOrNull ??
          SandboxPlanet.earth,
      lastScenario: TurnScenarioMode.values
          .where((mode) => mode.name == json['lastScenario'])
          .firstOrNull,
      boards: {
        for (final planet in SandboxPlanet.values)
          planet: SandboxBoard._fromJson(planet, boards[planet.name]),
      },
    );
  }

  static const schemaVersion = 1;

  final SandboxPlanet activePlanet;
  final Map<SandboxPlanet, SandboxBoard> boards;
  final TurnScenarioMode? lastScenario;

  SandboxBoard get currentBoard => boards[activePlanet]!;
  int get totalBuiltCount =>
      boards.values.fold(0, (sum, board) => sum + board.builtCount);

  TurnSandboxState withActivePlanet(SandboxPlanet planet) =>
      planet == activePlanet
      ? this
      : TurnSandboxState._(
          activePlanet: planet,
          boards: boards,
          lastScenario: lastScenario,
        );

  TurnSandboxState withBoard(SandboxBoard board) =>
      identical(board, boards[board.planet])
      ? this
      : TurnSandboxState._(
          activePlanet: activePlanet,
          boards: {...boards, board.planet: board},
          lastScenario: lastScenario,
        );

  TurnSandboxState withLastScenario(TurnScenarioMode scenario) =>
      scenario == lastScenario
      ? this
      : TurnSandboxState._(
          activePlanet: activePlanet,
          boards: boards,
          lastScenario: scenario,
        );

  Map<String, dynamic> toJson() => {
    'schemaVersion': schemaVersion,
    'activePlanet': activePlanet.name,
    'lastScenario': lastScenario?.name,
    'boards': {
      for (final planet in SandboxPlanet.values)
        planet.name: boards[planet]!.toJson(),
    },
  };
}
