import 'package:flutter/material.dart';

import '../application/game_controller.dart';
import '../domain/game_content.dart';
import '../domain/game_state.dart';
import '../rendering/city_scene.dart';
import 'city_scene_data.dart';
import 'city_buildings.dart';
import 'city_facility_palette.dart';
import 'district_location_impact.dart';
import 'first_run_coach.dart';
import 'habitat_choice_dialog.dart';
import 'investment_comparison.dart';
import 'strategy_widgets.dart';

class CityDevelopment extends StatefulWidget {
  const CityDevelopment({
    super.key,
    required this.controller,
    required this.cityId,
    required this.onCityChanged,
    required this.onOpenResearch,
    required this.onSaveInvestment,
    this.savedInvestment,
    this.renderScene = true,
    this.onOpenGlobe,
    this.onOpenOperations,
    this.guidedFirstBuild = false,
    this.initialMapBuildingId,
  });
  final GameController controller;
  final bool renderScene;
  final bool guidedFirstBuild;
  final VoidCallback? onOpenGlobe, onOpenOperations;
  final String cityId;
  final String? initialMapBuildingId;
  final ValueChanged<String> onCityChanged;
  final ValueChanged<String> onOpenResearch;
  final InvestmentCandidate? savedInvestment;
  final ValueChanged<InvestmentCandidate?> onSaveInvestment;

  @override
  State<CityDevelopment> createState() => _CityDevelopmentState();
}

class _CityDevelopmentState extends State<CityDevelopment> {
  int selectedPlot = 12;
  bool showInspector = true;
  bool choosingFacility = true;
  bool placementMode = false;
  bool hasPlotSelection = false;
  String? selectedDistrict;
  String? selectedMapBuildingId;
  String? selectedBuildingInstanceId;
  bool movingMapBuilding = false;
  int selectedMapBuildingSlot = 0;
  int buildingWorkTargetPlot = 12;
  GameState get game => widget.controller.state;
  CityDefinition get city => GameContent.cities[widget.cityId]!;
  bool get _narrowTutorial =>
      widget.guidedFirstBuild && MediaQuery.sizeOf(context).width < 650;
  bool get _awaitingTutorialStart =>
      game.plans
          .where((plan) => plan.id == game.firstRunTutorialPlanId)
          .firstOrNull
          ?.requiresManualStart ==
      true;
  String get _tutorialInstruction => switch (game.firstRunTutorial) {
    FirstRunTutorialStep.placeHousing =>
      selectedDistrict == null
          ? (_narrowTutorial ? '下の「住宅地区」を選択。' : '右の「住宅地区」を選択。')
          : !hasPlotSelection
          ? '海沿いの光る空地をタップ。'
          : '右下の「着工する」へ。',
    FirstRunTutorialStep.finishConstruction =>
      _awaitingTutorialStart ? '右のボタンで、以前の住宅計画を着工。' : '右のボタンで頼んでください。',
    _ => '上の数字を見て、研究へ。',
  };
  List<DistrictDefinition> get available => GameContent.districts.values
      .where((district) => district.planet == city.planet)
      .where((district) => game.districtResearchUnlocked(district.id))
      .toList();

  String? get _newDistrict => available
      .where((district) => district.id == selectedDistrict)
      .firstOrNull
      ?.id;

  @override
  void initState() {
    super.initState();
    _restoreTutorialPlot();
    final requested = widget.initialMapBuildingId;
    if (!widget.guidedFirstBuild &&
        requested != null &&
        game.mapBuildingUnlocked(requested) &&
        GameContent.mapBuildingDefinitions[requested]!.allowedPlanets.contains(
          city.planet,
        )) {
      _chooseMapBuilding(requested, notify: false);
    }
  }

  void _restoreTutorialPlot() {
    if (!widget.guidedFirstBuild) return;
    final plan = game.plans
        .where((plan) => plan.id == game.firstRunTutorialPlanId)
        .firstOrNull;
    if (plan?.plotIndex case final plot?) {
      selectedPlot = plot;
      hasPlotSelection = true;
      selectedDistrict = 'housing';
      choosingFacility = false;
      placementMode = false;
    }
  }

  @override
  void didUpdateWidget(covariant CityDevelopment oldWidget) {
    super.didUpdateWidget(oldWidget);
    _restoreTutorialPlot();
    if (oldWidget.cityId != widget.cityId) {
      if (!movingMapBuilding ||
          _mapDefinition?.allowedPlanets.contains(city.planet) != true) {
        selectedMapBuildingId = null;
        selectedBuildingInstanceId = null;
        movingMapBuilding = false;
      }
      final previousDistrict =
          selectedDistrict ??
          game.districtAt(oldWidget.cityId, selectedPlot)?.districtId ??
          widget.savedInvestment?.districtId;
      selectedPlot = 12;
      hasPlotSelection = false;
      selectedDistrict = available.any((item) => item.id == previousDistrict)
          ? previousDistrict
          : null;
      placementMode = selectedDistrict != null;
      choosingFacility = selectedDistrict == null;
      showInspector = true;
    }
  }

  List<MapBuildingDefinition> get mapBuildingChoices => GameContent
      .mapBuildingDefinitions
      .values
      .where((definition) => game.mapBuildingUnlocked(definition.id))
      .where((definition) => definition.allowedPlanets.contains(city.planet))
      .where(
        (definition) =>
            !definition.isBaseLab ||
            game
                .cityBuildings(city.id)
                .any((building) => building.technologyId == definition.id),
      )
      .toList();

  MapBuildingDefinition? get _mapDefinition =>
      GameContent.mapBuildingDefinitions[selectedMapBuildingId];
  CityBuildingSnapshot? get _mapBuilding => preferredMapBuilding(
    (movingMapBuilding
            ? GameContent.cities.values.expand(
                (item) => game.cityBuildings(item.id),
              )
            : game.cityBuildings(city.id))
        .where(
          (building) => selectedBuildingInstanceId != null
              ? building.id == selectedBuildingInstanceId
              : building.technologyId == selectedMapBuildingId,
        ),
  );
  bool get _mapPlacement =>
      _mapDefinition != null && (movingMapBuilding || _mapBuilding == null);
  Set<int> get _availableBuildingSlots => {
    if (_mapDefinition != null)
      for (final slot in [0, 1])
        if (game
            .buildingPreview(
              movingMapBuilding
                  ? selectedBuildingInstanceId ?? selectedMapBuildingId!
                  : selectedMapBuildingId!,
              cityId: city.id,
              plotIndex: selectedPlot,
              slotIndex: slot,
              relocation: movingMapBuilding,
            )
            .isValid)
          slot,
  };
  Set<int> get _buildingPlots => {
    if (_mapDefinition != null)
      for (var index = 0; index < city.plotCount; index++)
        if ([0, 1].any(
          (slot) => game
              .buildingPreview(
                movingMapBuilding
                    ? selectedBuildingInstanceId ?? selectedMapBuildingId!
                    : selectedMapBuildingId!,
                cityId: city.id,
                plotIndex: index,
                slotIndex: slot,
                relocation: movingMapBuilding,
              )
              .isValid,
        ))
          index,
  };

  void _chooseMapBuilding(String technologyId, {bool notify = true}) {
    void choose() {
      selectedMapBuildingId = technologyId;
      final existing = preferredMapBuilding(
        game
            .cityBuildings(city.id)
            .where((building) => building.technologyId == technologyId),
      );
      selectedBuildingInstanceId = existing?.id;
      movingMapBuilding = false;
      placementMode = false;
      choosingFacility = false;
      showInspector = true;
      if (existing != null) {
        selectedPlot = existing.plotIndex < 0 ? 12 : existing.plotIndex;
        hasPlotSelection = existing.plotIndex >= 0;
        selectedMapBuildingSlot = existing.slotIndex;
      } else {
        selectedMapBuildingSlot = 0;
        if (hasPlotSelection && _availableBuildingSlots.isNotEmpty) {
          selectedMapBuildingSlot = _availableBuildingSlots.first;
        }
      }
    }

    if (notify) {
      setState(choose);
    } else {
      choose();
    }
  }

  void _selectMapBuilding(String instanceId) {
    final building = preferredMapBuilding(
      game.cityBuildings(city.id).where((item) => item.id == instanceId),
    );
    if (building == null) return;
    _chooseMapBuilding(building.technologyId);
    setState(() => selectedBuildingInstanceId = instanceId);
  }

  void _cancelMapBuilding() => setState(() {
    selectedMapBuildingId = null;
    selectedBuildingInstanceId = null;
    movingMapBuilding = false;
    choosingFacility = true;
    placementMode = false;
  });

  Future<void> _confirmMapBuilding() async {
    final technologyId = selectedMapBuildingId;
    if (technologyId == null || !hasPlotSelection) return;
    if (movingMapBuilding && selectedBuildingInstanceId != null) {
      await widget.controller.relocateMapBuilding(
        selectedBuildingInstanceId!,
        cityId: city.id,
        plotIndex: selectedPlot,
        slotIndex: selectedMapBuildingSlot,
      );
    } else {
      await widget.controller.constructMapBuilding(
        technologyId,
        cityId: city.id,
        plotIndex: selectedPlot,
        slotIndex: selectedMapBuildingSlot,
      );
    }
    if (!mounted) return;
    final built = game
        .cityBuildings(city.id)
        .where(
          (item) =>
              item.technologyId == technologyId &&
              item.plotIndex == selectedPlot &&
              item.slotIndex == selectedMapBuildingSlot,
        )
        .firstOrNull;
    if (built != null) {
      setState(() {
        selectedBuildingInstanceId = built.id;
        movingMapBuilding = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) => Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(child: _overview()),
        if (showInspector) ...[
          const VerticalDivider(width: 1, color: strategyLine),
          SizedBox(
            width: constraints.maxWidth > 1100
                ? 308
                : constraints.maxWidth < 650
                ? constraints.maxWidth * .44
                : 280,
            child: ColoredBox(
              color: strategySurface,
              child: _narrowTutorial
                  ? Column(
                      children: [
                        FirstRunCoach(
                          step: game.firstRunTutorial,
                          constructionAwaitingStart: _awaitingTutorialStart,
                          instruction: _tutorialInstruction,
                          portraitVisible: false,
                        ),
                        Expanded(child: _rightPanel()),
                      ],
                    )
                  : _rightPanel(),
            ),
          ),
        ],
      ],
    ),
  );

  Widget _rightPanel() {
    if (widget.guidedFirstBuild) {
      if (game.firstRunTutorial != FirstRunTutorialStep.placeHousing) {
        return _tutorialResult();
      }
      if (choosingFacility) {
        return ListView(
          padding: const EdgeInsets.all(10),
          children: [
            FilledButton.icon(
              key: const Key('district-option-housing'),
              onPressed: () => _chooseFacility('housing'),
              icon: const Icon(Icons.apartment),
              label: const Text('住宅地区'),
            ),
            const Text(
              '人口と税収を増やす',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12, color: strategyMuted),
            ),
          ],
        );
      }
      return _tutorialPlacementInspector();
    }
    final inspectingWork =
        hasPlotSelection &&
        (game.districtAt(city.id, selectedPlot) != null ||
            game.districtPlanAt(city.id, selectedPlot) != null);
    final definition = _mapDefinition;
    final panel = definition != null
        ? MapBuildingInspector(
            controller: widget.controller,
            definition: definition,
            cityId: city.id,
            building: _mapBuilding,
            hasPlotSelection: hasPlotSelection,
            plotIndex: selectedPlot,
            slotIndex: selectedMapBuildingSlot,
            availableSlots: _availableBuildingSlots,
            moving: movingMapBuilding,
            onSlotSelected: (slot) =>
                setState(() => selectedMapBuildingSlot = slot),
            workTargetPlot: buildingWorkTargetPlot,
            onWorkTargetSelected: (plot) =>
                setState(() => buildingWorkTargetPlot = plot),
            onConfirm: _confirmMapBuilding,
            onCancel: _cancelMapBuilding,
            onRelocate: () => setState(() {
              movingMapBuilding = true;
              hasPlotSelection = false;
            }),
          )
        : choosingFacility || (!inspectingWork && _newDistrict == null)
        ? _facilityPalette()
        : _inspector();
    final buildings = hasPlotSelection
        ? game
              .cityBuildings(city.id)
              .where((building) => building.plotIndex == selectedPlot)
              .toList()
        : <CityBuildingSnapshot>[];
    if (buildings.isEmpty) return panel;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          child: Wrap(
            spacing: 4,
            children: [
              for (final building in {
                for (final item in buildings) item.id: item,
              }.values)
                ActionChip(
                  key: Key('select-map-building-${building.id}'),
                  label: Text(building.name),
                  onPressed: () => _selectMapBuilding(building.id),
                ),
            ],
          ),
        ),
        Expanded(child: panel),
      ],
    );
  }

  Widget _facilityPalette() => CityFacilityPalette(
    districts: available,
    selectedId: _newDistrict,
    onSelected: _chooseFacility,
    lockReason: _facilityLockReason,
    additionalChoices: [
      if (mapBuildingChoices.isNotEmpty)
        const Padding(
          padding: EdgeInsets.symmetric(vertical: 8),
          child: Text(
            '研究施設・生産設備',
            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
          ),
        ),
      for (final definition in mapBuildingChoices)
        MapBuildingChoice(
          definition: definition,
          controller: widget.controller,
          cityId: city.id,
          onSelected: () => _chooseMapBuilding(definition.id),
        ),
    ],
  );

  Widget _overview() {
    final development = game.cityDevelopment(city.id);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.guidedFirstBuild)
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 5, 8, 5),
            child: Text(
              game.cityName(city.id),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
            ),
          )
        else
          Container(
            decoration: const BoxDecoration(
              color: strategySurface,
              border: Border(bottom: BorderSide(color: strategyLine)),
            ),
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: Row(
              children: [
                if (widget.onOpenGlobe != null)
                  IconButton(
                    key: const Key('city-to-globe'),
                    tooltip: '惑星全体へ戻る',
                    onPressed: widget.onOpenGlobe,
                    icon: const Icon(Icons.public, size: 19),
                  ),
                Text(
                  '${planetLabel(city.planet)} / ',
                  style: const TextStyle(color: strategyMuted, fontSize: 12),
                ),
                Expanded(
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      key: const Key('city-selector'),
                      value: city.id,
                      isExpanded: true,
                      items: [
                        for (final item in GameContent.cities.values.where(
                          (item) => game.planetUnlocked(item.planet),
                        ))
                          DropdownMenuItem(
                            value: item.id,
                            child: Text(
                              game.cityName(item.id),
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ),
                      ],
                      onChanged: (value) {
                        if (value != null) widget.onCityChanged(value);
                      },
                    ),
                  ),
                ),
                IconButton(
                  key: const Key('city-inspector-toggle'),
                  tooltip: showInspector ? '地図を広く表示' : '区画の詳細を表示',
                  onPressed: () =>
                      setState(() => showInspector = !showInspector),
                  icon: Icon(
                    showInspector ? Icons.open_in_full : Icons.close_fullscreen,
                    size: 18,
                  ),
                ),
              ],
            ),
          ),
        Expanded(
          child: Stack(
            fit: StackFit.expand,
            children: [
              CityScene(
                key: ValueKey('city-scene-${city.id}'),
                // 初回案内では地図の左下に立ち絵の髪が重なる。左上の設備メニューは出ない。
                gestureHintTop: widget.guidedFirstBuild ? 10 : null,
                cityId: city.id,
                cityName: game.cityName(city.id),
                earth: city.planet == 'earth',
                moon: city.planet == 'moon',
                columns: city.width,
                rows: city.height,
                plots: scenePlotsForCity(game, city),
                selectedPlot: hasPlotSelection ? selectedPlot : -1,
                adjacentPlots: hasPlotSelection
                    ? city.adjacentPlots(selectedPlot).toSet()
                    : const {},
                constructionMode: placementMode || _mapPlacement,
                buildablePlots: _mapPlacement
                    ? _buildingPlots
                    : _buildablePlots,
                selectedBuildingId: selectedBuildingInstanceId,
                onBuildingSelected: _selectMapBuilding,
                selectedBuildingSlot: hasPlotSelection
                    ? selectedMapBuildingSlot
                    : null,
                onBuildingSlotSelected: (slot) =>
                    setState(() => selectedMapBuildingSlot = slot),
                buildingPlacementMode: _mapPlacement,
                buildingOccupiesWholePlot:
                    _mapDefinition?.occupiesWholePlot ?? false,
                availableBuildingSlots: _availableBuildingSlots,
                legacyBuildings: sceneLegacyBuildingsForCity(game, city),
                renderScene: widget.renderScene,
                onPlotSelected:
                    widget.guidedFirstBuild &&
                        (game.firstRunTutorial !=
                                FirstRunTutorialStep.placeHousing ||
                            selectedDistrict == null)
                    ? (_) {}
                    : _selectPlot,
              ),
              if (!widget.guidedFirstBuild &&
                  game
                      .cityBuildings(city.id)
                      .any(
                        (building) =>
                            building.legacySite || building.plotIndex < 0,
                      ))
                Positioned(
                  left: 8,
                  top: 8,
                  child: PopupMenuButton<String>(
                    key: const Key('legacy-buildings-menu'),
                    tooltip: '本部・既存敷地の設備',
                    onSelected: _selectMapBuilding,
                    itemBuilder: (_) => [
                      for (final building in game.cityBuildings(city.id))
                        if (building.legacySite || building.plotIndex < 0)
                          PopupMenuItem(
                            key: Key('legacy-building-${building.id}'),
                            value: building.id,
                            child: Text(building.name),
                          ),
                    ],
                    child: const Chip(
                      avatar: Icon(Icons.science_outlined, size: 17),
                      label: Text('本部・既存敷地', style: TextStyle(fontSize: 11)),
                    ),
                  ),
                ),
              if (_narrowTutorial)
                Positioned(
                  left: 0,
                  bottom: 0,
                  child: FirstRunPortrait(
                    step: game.firstRunTutorial,
                    size: FirstRunPortrait.sizeFor(context),
                  ),
                ),
            ],
          ),
        ),
        if (widget.guidedFirstBuild && !_narrowTutorial)
          FirstRunCoach(
            step: game.firstRunTutorial,
            constructionAwaitingStart: _awaitingTutorialStart,
            instruction: _tutorialInstruction,
          )
        else if (!widget.guidedFirstBuild)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: const BoxDecoration(
              color: strategySurface,
              border: Border(top: BorderSide(color: strategyLine)),
            ),
            child: Text(
              '${development.stageName} · 完成 ${development.completedPlots}/${city.plotCount}区画 · 総Lv.${development.totalLevels} · 空地 ${development.availablePlots}',
              key: const Key('city-development-summary'),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: strategyMint, fontSize: 11),
            ),
          ),
      ],
    );
  }

  String? _facilityLockReason(DistrictDefinition definition) {
    if (!game.cityUnlocked(city.id)) {
      return _discoverySafeReason(
        game.cityLockReason(city.id),
        city.requiredResearch,
      );
    }
    final research = definition.requiredResearchIds
        .where((id) => !game.research.contains(id))
        .firstOrNull;
    if (research != null) {
      return _discoverySafeReason(
        '前提研究：${GameContent.tasks[research]!.name}',
        research,
      );
    }
    if (definition.id == 'mars_habitat' && game.habitatChoice == null) {
      return '居住方式を選択してください';
    }
    return null;
  }

  String? _discoverySafeReason(String? reason, String? researchId) {
    if (reason == null ||
        researchId == null ||
        game.isResearchDiscovered(researchId)) {
      return reason;
    }
    final name = GameContent.tasks[researchId]?.name;
    return name != null && reason.contains(name)
        ? '研究を進めて新しい手掛かりを探してください'
        : reason;
  }

  bool get _needsFirstDelivery =>
      city.planet == 'mars' && !game.achievements.contains('first_landing');

  String? _requiredResearch(
    DistrictDefinition definition,
    DistrictState? existing,
  ) {
    // A first landing unlocks Mars before city-specific research is checked.
    if (_needsFirstDelivery) return null;
    final candidates = [
      ?city.requiredResearch,
      ...definition.requiredResearchIds,
      if (existing != null && existing.level < definition.maxLevel)
        definition.researchForUpgrade(existing.level + 1),
    ];
    return candidates.where((id) => !game.research.contains(id)).firstOrNull;
  }

  Set<int> get _buildablePlots => !placementMode || _newDistrict == null
      ? const {}
      : {
          for (var index = 0; index < city.plotCount; index++)
            if (game.districtAt(city.id, index) == null &&
                game.districtPlanAt(city.id, index) == null &&
                game
                    .districtPreview(city.id, index, selectedDistrict!)
                    .isValid &&
                (!widget.guidedFirstBuild || city.terrainAt(index) == 'coast'))
              index,
        };

  void _chooseFacility(String id) => setState(() {
    if (widget.guidedFirstBuild && id != 'housing') return;
    selectedMapBuildingId = null;
    selectedBuildingInstanceId = null;
    movingMapBuilding = false;
    if (!available.any((district) => district.id == id)) return;
    selectedDistrict = id;
    choosingFacility = false;
    placementMode = true;
    showInspector = true;
    if (game.districtAt(city.id, selectedPlot) != null ||
        game.districtPlanAt(city.id, selectedPlot) != null) {
      hasPlotSelection = false;
    }
  });

  void _selectPlot(int index) => setState(() {
    if (widget.guidedFirstBuild &&
        (game.firstRunTutorial != FirstRunTutorialStep.placeHousing ||
            selectedDistrict == null ||
            !_buildablePlots.contains(index))) {
      return;
    }
    selectedPlot = index;
    hasPlotSelection = true;
    showInspector = true;
    if (_mapPlacement) {
      if (!_availableBuildingSlots.contains(selectedMapBuildingSlot) &&
          _availableBuildingSlots.isNotEmpty) {
        selectedMapBuildingSlot = _availableBuildingSlots.first;
      }
      return;
    }
    selectedMapBuildingId = null;
    selectedBuildingInstanceId = null;
    movingMapBuilding = false;
    final existing = game.districtAt(city.id, index);
    final reserved = game.districtPlanAt(city.id, index);
    if (existing != null || reserved != null) {
      placementMode = false;
      choosingFacility = false;
    } else if (selectedDistrict != null) {
      placementMode = true;
      choosingFacility = false;
    } else {
      choosingFacility = true;
    }
  });

  void _cancelPlacement() => setState(() {
    placementMode = false;
    hasPlotSelection = false;
    choosingFacility = true;
  });

  Widget _inspector() {
    final existing = hasPlotSelection
        ? game.districtAt(city.id, selectedPlot)
        : null;
    final plan = hasPlotSelection
        ? game.districtPlanAt(city.id, selectedPlot)
        : null;
    final id =
        existing?.districtId ??
        plan?.definition.districtId ??
        _newDistrict ??
        available.firstOrNull?.id;
    if (id == null) return _facilityPalette();
    final definition = GameContent.districts[id]!;
    final maxLevel = existing != null && existing.level >= definition.maxLevel;
    final requiredResearch = _requiredResearch(definition, existing);
    final preview = game.districtPreview(
      city.id,
      selectedPlot,
      id,
      upgrade: existing != null,
    );
    final candidate = InvestmentCandidate(
      cityId: city.id,
      plotIndex: selectedPlot,
      districtId: id,
      targetLevel: preview.targetLevel,
    );
    final canCompare = hasPlotSelection && plan == null && !maxLevel;
    final saved = widget.savedInvestment;
    final isSaved = saved != null && _sameInvestment(saved, candidate);
    final terrain = GameContent.terrainNames[city.terrainAt(selectedPlot)];
    final reason = _discoverySafeReason(
      hasPlotSelection
          ? preview.blockedReason
          : _facilityLockReason(definition),
      requiredResearch,
    );
    final effects = [
      if (preview.researchBonusDelta != 0)
        '研究 ${signedNumber(preview.researchBonusDelta)}%',
      if (preview.factoryBonusDelta != 0)
        '製造 ${signedNumber(preview.factoryBonusDelta)}%',
      if (preview.launchBonusDelta != 0)
        '輸送 ${signedNumber(preview.launchBonusDelta)}%',
      if (preview.marsBonusDelta != 0)
        '火星建設 ${signedNumber(preview.marsBonusDelta)}%',
    ];
    return Column(
      children: [
        Expanded(
          child: ListView(
            key: const Key('district-inspector'),
            padding: const EdgeInsets.all(12),
            children: [
              DistrictSelectionHeading(
                districtId: id,
                title:
                    '${definition.name}${existing == null ? '' : ' Lv.${existing.level}'}',
              ),
              const SizedBox(height: 6),
              Text(
                hasPlotSelection
                    ? '区画 ${selectedPlot + 1}  ·  $terrain'
                    : '2  地図で建設する区画を選択',
                key: const Key('placement-step'),
                style: TextStyle(
                  color: districtAccent(id),
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 8),
              if (plan != null)
                _workStatus(plan)
              else if (maxLevel)
                const SizedBox.shrink()
              else if (hasPlotSelection) ...[
                Row(
                  children: [
                    Expanded(
                      child: StrategyStat(
                        '投資費用',
                        dollars(preview.cost),
                        color: districtAccent(id),
                      ),
                    ),
                    Expanded(
                      child: StrategyStat(
                        '工期',
                        gameDuration(preview.durationMs),
                        color: districtAccent(id),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                const Text(
                  '完成後',
                  style: TextStyle(fontSize: 11, color: strategyMuted),
                ),
                StrategyOutcome(
                  '収支 ${signedDollars(preview.netDeltaPerMinute)}/分',
                  tone: preview.netDeltaPerMinute > 0
                      ? StrategyTone.benefit
                      : preview.netDeltaPerMinute < 0
                      ? StrategyTone.loss
                      : StrategyTone.neutral,
                ),
                if (effects.isNotEmpty)
                  Text(
                    effects.join(' · '),
                    style: const TextStyle(
                      fontSize: 12,
                      color: strategyBenefit,
                    ),
                  ),
                const SizedBox(height: 8),
                if (!widget.guidedFirstBuild)
                  DistrictLocationImpact(
                    game: game,
                    cityId: city.id,
                    plotIndex: selectedPlot,
                    preview: preview,
                  ),
                if (preview.isValid && game.money < preview.cost)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      preview.cost > game.moneyCapacity
                          ? '必要な建設費が資金の保有上限を超えています。人口を増やして資金の保有上限を広げましょう。'
                          : '必要な資金を用意してから着工できます。',
                      key: const Key('district-funding-warning'),
                      style: const TextStyle(
                        fontSize: 11,
                        color: strategyCopper,
                      ),
                    ),
                  ),
              ] else ...[
                Text(districtPurpose(id), style: const TextStyle(fontSize: 13)),
                const SizedBox(height: 6),
                Text(
                  '基準 ${dollars(definition.cost)} · ${gameDuration(definition.durationSeconds * 1000)}',
                  style: const TextStyle(fontSize: 12, color: strategyMuted),
                ),
                const SizedBox(height: 8),
                Text(
                  reason ??
                      '六角の空地を選択（${_buildablePlots.length}区画）。費用と土地の効果を比べられます。',
                  style: TextStyle(
                    fontSize: 12,
                    color: reason == null ? strategyMint : strategyCopper,
                  ),
                ),
              ],
              if (!widget.guidedFirstBuild && requiredResearch != null)
                TextButton.icon(
                  key: const Key('district-required-research'),
                  onPressed: () => widget.onOpenResearch(requiredResearch),
                  icon: const Icon(Icons.account_tree_outlined, size: 16),
                  label: const Text('必要な研究を確認'),
                ),
              if (_needsFirstDelivery && widget.onOpenOperations != null)
                TextButton.icon(
                  key: const Key('district-required-delivery'),
                  onPressed: widget.onOpenOperations,
                  icon: const Icon(Icons.rocket_launch_outlined, size: 16),
                  label: const Text('輸送の準備を確認'),
                ),
              if (id == 'mars_habitat' && game.habitatChoice == null)
                Wrap(
                  children: [
                    for (final choice in [
                      ('dome', 'ドーム居住'),
                      ('underground', '地下居住'),
                    ])
                      TextButton(
                        key: Key('choose-${choice.$1}'),
                        onPressed:
                            !game.achievements.contains('first_landing') ||
                                widget.controller.busy
                            ? null
                            : () => confirmHabitatChoice(
                                context,
                                widget.controller,
                                choice.$1,
                              ),
                        child: Text(choice.$2),
                      ),
                  ],
                ),
            ],
          ),
        ),
        Container(
          padding: const EdgeInsets.fromLTRB(10, 5, 10, 8),
          decoration: BoxDecoration(
            color: districtPanelTint(id),
            border: Border(
              top: BorderSide(color: districtAccent(id).withValues(alpha: .4)),
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (hasPlotSelection && plan == null && reason != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 5),
                  child: Text(
                    reason,
                    key: const Key('district-blocked-reason'),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 12, color: strategyCopper),
                  ),
                ),
              if (plan?.requiresManualStart == true)
                FilledButton.icon(
                  key: Key('start-district-plan-${plan!.id}'),
                  onPressed: widget.controller.busy
                      ? null
                      : () => widget.controller.command(
                          (engine) => engine.startPlan(plan.id),
                        ),
                  icon: const Icon(Icons.play_arrow_outlined, size: 17),
                  label: const Text('着工する'),
                )
              else if (plan != null && widget.onOpenOperations != null)
                OutlinedButton.icon(
                  key: const Key('district-open-operations'),
                  onPressed: widget.onOpenOperations,
                  icon: const Icon(Icons.view_timeline_outlined, size: 17),
                  label: const Text('設備・進行で確認'),
                )
              else
                FilledButton.icon(
                  key: const Key('confirm-district'),
                  onPressed:
                      !hasPlotSelection ||
                          !preview.isValid ||
                          game.money < preview.cost ||
                          (city.planet == 'moon' && game.moonKits == 0) ||
                          (city.planet == 'mars' && game.marsKits == 0) ||
                          widget.controller.busy ||
                          (widget.guidedFirstBuild &&
                              widget.controller.error != null)
                      ? null
                      : () => _confirmDistrict(id, existing),
                  icon: const Icon(Icons.construction, size: 17),
                  label: Text(
                    existing == null ? '着工する' : '地区を強化',
                    semanticsLabel: existing == null
                        ? 'この区画で建設を開始'
                        : 'この地区を強化する',
                  ),
                ),
              if (!widget.guidedFirstBuild)
                Row(
                  children: [
                    _toolbarAction(
                      id: 'city-change-facility',
                      icon: Icons.grid_view_outlined,
                      label: existing != null || plan != null ? '新設' : '用途',
                      tooltip: '建設する施設を選ぶ',
                      onPressed: () => setState(() {
                        choosingFacility = true;
                        placementMode = false;
                      }),
                    ),
                    if (placementMode)
                      _toolbarAction(
                        id: 'city-cancel-placement',
                        icon: Icons.close,
                        label: '解除',
                        tooltip: '配置をやめる',
                        onPressed: _cancelPlacement,
                      ),
                    if (canCompare)
                      _toolbarAction(
                        id: 'city-save-investment',
                        icon: isSaved
                            ? Icons.bookmark
                            : Icons.bookmark_add_outlined,
                        label: isSaved ? '保存済' : '保存',
                        tooltip: isSaved ? 'この比較候補は保存済み' : 'この候補を比較に保存',
                        onPressed: isSaved
                            ? null
                            : () => widget.onSaveInvestment(candidate),
                      ),
                    if (canCompare && saved != null)
                      _toolbarAction(
                        id: 'city-compare-investments',
                        icon: Icons.compare_arrows,
                        label: '比較',
                        tooltip: '保存した候補と比較',
                        onPressed: isSaved
                            ? null
                            : () => _showInvestmentComparison(saved, candidate),
                      ),
                    if (hasPlotSelection)
                      _toolbarAction(
                        id: 'city-open-details',
                        icon: Icons.subject,
                        label: '詳細',
                        tooltip: '費用・効果と投資比較',
                        onPressed: _openDetails,
                      ),
                  ],
                ),
            ],
          ),
        ),
      ],
    );
  }

  Future<void> _confirmDistrict(String id, DistrictState? existing) async {
    final targetCity = city.id;
    final targetPlot = selectedPlot;
    final controller = widget.controller;
    await controller.command(
      (engine) => existing == null
          ? engine.enqueueDistrict(targetCity, targetPlot, id)
          : engine.upgradeDistrict(targetCity, targetPlot),
    );
    if (!mounted) return;
    // A save conflict stops the controller and clears its
    // engine before the parent removes this screen.
    final state = controller.engine?.state;
    if (city.id == targetCity &&
        selectedPlot == targetPlot &&
        state?.districtPlanAt(targetCity, targetPlot) != null) {
      setState(() => placementMode = false);
    }
  }

  Widget _tutorialPlacementInspector() {
    final preview = game.districtPreview(city.id, selectedPlot, 'housing');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: ListView(
            key: const Key('district-inspector'),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            children: [
              if (!hasPlotSelection) ...[
                const Text(
                  '海沿いの光る区画を選択',
                  style: TextStyle(fontSize: 13, color: strategyBlue),
                ),
                const SizedBox(height: 6),
                OutlinedButton(
                  key: const Key('tutorial-select-coast'),
                  onPressed: () => _selectPlot(1),
                  child: const Text('区画 2（海岸）を選択'),
                ),
              ] else ...[
                Text(
                  '区画 ${selectedPlot + 1} · 海岸',
                  style: const TextStyle(fontSize: 12, color: strategyBlue),
                ),
                StrategyFact('費用', dollars(preview.cost)),
                StrategyOutcome(
                  '収支の増加 ${signedDollars(preview.netDeltaPerMinute)}/分',
                  tone: StrategyTone.benefit,
                ),
                Text(
                  '通常 ${gameDuration(preview.durationMs)} · 今回はルナが短縮',
                  style: const TextStyle(fontSize: 12, color: strategyMuted),
                ),
              ],
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(10),
          child: FilledButton.icon(
            key: const Key('confirm-district'),
            onPressed:
                !hasPlotSelection ||
                    !preview.isValid ||
                    widget.controller.busy ||
                    widget.controller.error != null
                ? null
                : () => _confirmDistrict('housing', null),
            icon: const Icon(Icons.construction, size: 17),
            label: const Text('着工する'),
          ),
        ),
      ],
    );
  }

  Widget _tutorialResult() {
    final completing =
        game.firstRunTutorial == FirstRunTutorialStep.finishConstruction;
    final plan = game.plans
        .where((plan) => plan.id == game.firstRunTutorialPlanId)
        .firstOrNull;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: ListView(
            key: const Key('first-run-result'),
            padding: const EdgeInsets.all(14),
            children: [
              Text(
                completing
                    ? _awaitingTutorialStart
                          ? '住宅の着工待ち'
                          : '住宅を建設中'
                    : '住宅が完成！',
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 10),
              if (completing) ...[
                if (plan != null) _workStatus(plan),
                const SizedBox(height: 8),
                const Text(
                  '最初の1棟だけ、ルナが工期を短縮します。次からは通常の時間で完成します。',
                  style: TextStyle(fontSize: 13),
                ),
              ] else ...[
                StrategyFact('毎分の税収', dollars(game.taxPerMinute)),
                StrategyFact('毎分の維持費', dollars(game.upkeepPerMinute)),
                StrategyOutcome(
                  '収支 ${signedDollars(game.netPerMinute)}/分',
                  tone: game.netPerMinute >= 0
                      ? StrategyTone.benefit
                      : StrategyTone.loss,
                ),
                const SizedBox(height: 10),
                const Text(
                  '収支がプラスなら、待っている間も資金が増えます。この収入で研究を進めましょう。',
                  style: TextStyle(fontSize: 13),
                ),
              ],
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(10),
          child: FilledButton.icon(
            key: Key(
              _awaitingTutorialStart
                  ? 'tutorial-start-preserved-construction'
                  : completing
                  ? 'tutorial-complete-construction'
                  : 'tutorial-continue-income',
            ),
            onPressed: widget.controller.busy || widget.controller.error != null
                ? null
                : () async {
                    if (_awaitingTutorialStart && plan != null) {
                      await widget.controller.command((engine) {
                        if (engine.state.facilities['factory'] != true) {
                          final reason = engine.setFacilityEnabled(
                            'factory',
                            true,
                          );
                          if (reason != null) return reason;
                        }
                        return engine.startPlan(plan.id);
                      });
                    } else if (completing) {
                      await widget.controller.completeTutorialConstruction();
                    } else {
                      await widget.controller.continueFirstRunTutorial();
                    }
                  },
            icon: Icon(
              completing ? Icons.auto_fix_high : Icons.arrow_forward,
              size: 18,
            ),
            label: Text(
              _awaitingTutorialStart
                  ? game.facilities['factory'] == true
                        ? '着工する'
                        : '工場を再開して着工'
                  : completing
                  ? 'ルナに完成を頼む'
                  : '研究へ進む',
            ),
          ),
        ),
      ],
    );
  }

  Widget _toolbarAction({
    required String id,
    required IconData icon,
    required String label,
    required String tooltip,
    VoidCallback? onPressed,
  }) => Expanded(
    child: Semantics(
      label: tooltip,
      button: true,
      enabled: onPressed != null,
      onTap: onPressed,
      excludeSemantics: true,
      child: Tooltip(
        message: tooltip,
        excludeFromSemantics: true,
        child: TextButton(
          key: Key(id),
          onPressed: onPressed,
          style: TextButton.styleFrom(
            minimumSize: const Size(0, 44),
            padding: const EdgeInsets.symmetric(horizontal: 1, vertical: 4),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 17),
              Text(label, style: const TextStyle(fontSize: 10)),
            ],
          ),
        ),
      ),
    ),
  );

  bool _sameInvestment(InvestmentCandidate a, InvestmentCandidate b) =>
      a.cityId == b.cityId &&
      a.plotIndex == b.plotIndex &&
      a.districtId == b.districtId &&
      a.targetLevel == b.targetLevel;

  Future<void> _showInvestmentComparison(
    InvestmentCandidate saved,
    InvestmentCandidate current,
  ) => showDialog<void>(
    context: context,
    builder: (context) => ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) => widget.controller.engine == null
          ? AlertDialog(
              key: const Key('investment-comparison-stopped'),
              title: const Text('進行を停止しました'),
              content: Text(widget.controller.error ?? '保存状態を確認してください。'),
              actions: [
                TextButton(
                  key: const Key('close-investment-comparison'),
                  onPressed: () => Navigator.of(context).pop(),
                  child: const Text('地図へ戻る'),
                ),
              ],
            )
          : InvestmentComparison(
              game: widget.controller.state,
              saved: saved,
              current: current,
            ),
    ),
  );

  Widget _workStatus(PlannedTask plan) => Column(
    key: const Key('district-work-status'),
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Text(
        plan.stopReason.isNotEmpty
            ? '待機・停止中 · ${plan.stopReason}'
            : plan.status == 'running'
            ? '建設中'
            : '要着手',
        style: const TextStyle(color: strategyCopper),
      ),
      if (plan.status == 'running') ...[
        const SizedBox(height: 6),
        LinearProgressIndicator(value: plan.progress.clamp(0, 1)),
        const SizedBox(height: 6),
        Text('残り ${gameDuration(plan.remainingMs)}'),
        const Text(
          '着工費は確保済み',
          style: TextStyle(fontSize: 11, color: strategyMuted),
        ),
      ],
    ],
  );

  Future<void> _openDetails() => showDialog<void>(
    context: context,
    builder: (dialogContext) => Dialog(
      insetPadding: const EdgeInsets.all(16),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 580, maxHeight: 760),
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 4, 4),
              child: Row(
                children: [
                  const Expanded(
                    child: Text(
                      '費用・効果と投資比較',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  IconButton(
                    key: const Key('close-district-details'),
                    tooltip: '地図へ戻る',
                    onPressed: () => Navigator.of(dialogContext).pop(),
                    icon: const Icon(Icons.close),
                  ),
                ],
              ),
            ),
            const Divider(height: 1, color: strategyLine),
            Expanded(
              child: ListenableBuilder(
                listenable: widget.controller,
                builder: (_, _) => widget.controller.engine == null
                    ? Padding(
                        key: const Key('district-detail-stopped'),
                        padding: const EdgeInsets.all(20),
                        child: Text(
                          widget.controller.error ??
                              '進行を停止しています。地図へ戻って状態を確認してください。',
                        ),
                      )
                    : _detail(),
              ),
            ),
          ],
        ),
      ),
    ),
  );

  Widget _detail() {
    final existing = game.districtAt(city.id, selectedPlot);
    final districts = available;
    final reserved = game.districtPlanAt(city.id, selectedPlot);
    final selected =
        existing?.districtId ??
        reserved?.definition.districtId ??
        _newDistrict ??
        districts.firstOrNull?.id;
    if (selected == null) return _facilityPalette();
    final definition = GameContent.districts[selected]!;
    final maxLevel = existing != null && existing.level >= definition.maxLevel;
    final requiredResearch = _requiredResearch(definition, existing);
    final investmentResearch = existing != null && !maxLevel
        ? definition.researchForUpgrade(existing.level + 1)
        : definition.requiredResearch;
    final preview = game.districtPreview(
      city.id,
      selectedPlot,
      selected,
      upgrade: existing != null,
    );
    final candidate = InvestmentCandidate(
      cityId: city.id,
      plotIndex: selectedPlot,
      districtId: selected,
      targetLevel: preview.targetLevel,
    );
    final plans = game.plans.where(
      (plan) =>
          plan.cityId == city.id &&
          plan.plotIndex == selectedPlot &&
          !plan.isFinished,
    );
    final plan = plans.firstOrNull;
    final terrain =
        GameContent.terrainNames[city.terrainAt(selectedPlot)] ??
        city.terrainAt(selectedPlot);
    return Column(
      children: [
        Expanded(
          child: ListView(
            key: const Key('district-detail'),
            padding: const EdgeInsets.all(14),
            children: [
              StrategyHeading(
                '区画 ${selectedPlot + 1}  ·  $terrain',
                reserved != null
                    ? 'この区画の予約と工事状況を確認します。'
                    : existing == null
                    ? '地形と隣接効果を確認し、この場所に建設します。'
                    : '完成した地区を強化し、都市の能力を高めます。',
              ),
              if (plan != null) ...[
                StrategyCard(
                  key: const Key('district-work-status-detail'),
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        plan.stopReason.isNotEmpty
                            ? '待機・停止中'
                            : plan.status == 'running'
                            ? '建設中'
                            : '要着手',
                        style: const TextStyle(
                          color: strategyCopper,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      if (plan.stopReason.isNotEmpty) Text(plan.stopReason),
                      if (plan.status == 'running') ...[
                        const SizedBox(height: 8),
                        LinearProgressIndicator(
                          value: plan.progress.clamp(0, 1),
                        ),
                        const SizedBox(height: 6),
                        Text('残り ${gameDuration(plan.remainingMs)}'),
                        const Text(
                          '着工費は確保済みです。工期は着工時の条件で進みます。',
                          style: TextStyle(fontSize: 11, color: strategyMuted),
                        ),
                      ] else
                        const Text(
                          '設備の順番と必要条件が揃うと、費用を確保して着工します。',
                          style: TextStyle(fontSize: 11, color: strategyMuted),
                        ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
              ],
              if (!game.cityUnlocked(city.id)) ...[
                StrategyCard(
                  child: Text(
                    _discoverySafeReason(
                          game.cityLockReason(city.id),
                          city.requiredResearch,
                        ) ??
                        '都市の開発条件を満たしていません',
                    style: const TextStyle(color: strategyCopper),
                  ),
                ),
                if (_needsFirstDelivery && widget.onOpenOperations != null)
                  TextButton.icon(
                    key: const Key('district-required-delivery-detail'),
                    onPressed: () {
                      Navigator.of(context).pop();
                      widget.onOpenOperations!();
                    },
                    icon: const Icon(Icons.rocket_launch_outlined),
                    label: const Text('輸送の準備を確認'),
                  ),
                const SizedBox(height: 12),
              ],
              DistrictSelectionHeading(
                districtId: selected,
                title:
                    '${definition.name}${existing == null
                        ? ''
                        : existing.level >= definition.maxLevel
                        ? ' Lv.${existing.level}（最大）'
                        : ' Lv.${existing.level} → ${existing.level + 1}'}',
                fontSize: 18,
              ),
              const SizedBox(height: 8),
              Text(
                definition.description,
                style: const TextStyle(fontSize: 12, color: strategyMuted),
              ),
              const SizedBox(height: 12),
              if (maxLevel)
                const StrategyCard(
                  child: Text('この地区は最大レベルです。別の区画への展開を検討してください。'),
                )
              else if (plan == null) ...[
                StrategyCard(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '建設前の見積もり',
                        style: TextStyle(
                          fontWeight: FontWeight.w700,
                          color: districtAccent(selected),
                        ),
                      ),
                      StrategyFact('現在の資金', dollars(game.money)),
                      InvestmentEstimate(
                        game: game,
                        preview: preview,
                        cityId: city.id,
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                DistrictLocationImpact(
                  game: game,
                  cityId: city.id,
                  plotIndex: selectedPlot,
                  preview: preview,
                  expanded: true,
                ),
              ],
              OutlinedButton.icon(
                key: const Key('save-investment'),
                onPressed: maxLevel || plan != null
                    ? null
                    : () {
                        widget.onSaveInvestment(candidate);
                        Navigator.of(context).pop();
                      },
                icon: const Icon(Icons.bookmark_add_outlined, size: 18),
                label: const Text('比較に保存'),
              ),
              if (widget.savedInvestment case final saved?) ...[
                const SizedBox(height: 8),
                StrategyCard(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Text(
                        '保存した候補',
                        style: TextStyle(color: strategyMint, fontSize: 11),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        '${saved.titleFor(game)}\n${saved.action}',
                        style: const TextStyle(fontSize: 12),
                      ),
                      const SizedBox(height: 5),
                      const Text(
                        '別の区画・都市を選ぶと、現在の候補と比較できます。',
                        style: TextStyle(color: strategyMuted, fontSize: 11),
                      ),
                      TextButton.icon(
                        key: const Key('compare-investments'),
                        onPressed: maxLevel || plan != null
                            ? null
                            : () {
                                Navigator.of(context).pop();
                                _showInvestmentComparison(saved, candidate);
                              },
                        icon: const Icon(Icons.compare_arrows, size: 18),
                        label: const Text('候補を比較'),
                      ),
                      TextButton(
                        key: const Key('clear-investment'),
                        onPressed: () {
                          widget.onSaveInvestment(null);
                          Navigator.of(context).pop();
                        },
                        child: const Text('比較候補を解除'),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 12),
              if (investmentResearch != null)
                StrategyFact(
                  '必要研究',
                  game.isResearchDiscovered(investmentResearch)
                      ? GameContent.tasks[investmentResearch]!.name
                      : '研究を進めると判明します',
                ),
              if (requiredResearch != null)
                TextButton.icon(
                  key: const Key('district-required-research-detail'),
                  onPressed: () {
                    Navigator.of(context).pop();
                    widget.onOpenResearch(requiredResearch);
                  },
                  icon: const Icon(Icons.account_tree_outlined, size: 17),
                  label: const Text('必要な研究を確認'),
                ),
              if (definition.id == 'mars_habitat' &&
                  game.habitatChoice == null) ...[
                const SizedBox(height: 12),
                const Text(
                  '居住方式を選ぶ',
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    color: strategyCopper,
                  ),
                ),
                const SizedBox(height: 5),
                const Text(
                  'ドームは平地、地下居住はクレーターで効果が高まります。この方針は一度だけ選択します。',
                  style: TextStyle(fontSize: 12, color: strategyMuted),
                ),
                Wrap(
                  spacing: 8,
                  children: [
                    TextButton(
                      key: const Key('choose-dome'),
                      onPressed:
                          !game.achievements.contains('first_landing') ||
                              widget.controller.busy
                          ? null
                          : () => confirmHabitatChoice(
                              context,
                              widget.controller,
                              'dome',
                            ),
                      child: const Text('ドーム居住'),
                    ),
                    TextButton(
                      key: const Key('choose-underground'),
                      onPressed:
                          !game.achievements.contains('first_landing') ||
                              widget.controller.busy
                          ? null
                          : () => confirmHabitatChoice(
                              context,
                              widget.controller,
                              'underground',
                            ),
                      child: const Text('地下居住'),
                    ),
                  ],
                ),
              ],
              if (preview.blockedReason != null)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  child: Text(
                    _discoverySafeReason(
                      preview.blockedReason,
                      requiredResearch,
                    )!,
                    key: const Key('district-blocked-reason-detail'),
                    style: const TextStyle(color: strategyCopper, fontSize: 12),
                  ),
                ),
              if (preview.isValid && game.money < preview.cost)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 8),
                  child: Text(
                    preview.cost > game.moneyCapacity
                        ? '必要な建設費が資金の保有上限を超えています。人口を増やして資金の保有上限を広げましょう。'
                        : '資金不足 · 必要な資金を用意してから着工できます。'
                              '${city.planet == 'earth' ? ' 受注や税収で資金を蓄えましょう。' : ''}',
                    key: const Key('district-funding-warning-detail'),
                    style: const TextStyle(fontSize: 12, color: strategyCopper),
                  ),
                ),
              if (preview.isValid &&
                  ((city.planet == 'mars' && game.marsKits == 0) ||
                      (city.planet == 'moon' && game.moonKits == 0)))
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 8),
                  child: Text(
                    '資材不足 · キットが到着するまで着工を待ちます。',
                    style: TextStyle(fontSize: 12, color: strategyCopper),
                  ),
                ),
              const SizedBox(height: 8),
              const Text(
                '着工すると地図に工事現場が現れ、完成・増強で建物が変わります。費用は着工時に確保します。',
                style: TextStyle(color: strategyMuted, fontSize: 11),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
