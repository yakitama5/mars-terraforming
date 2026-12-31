part of 'city_models.dart';

/// One animated site. Every part is created once; a frame only moves, scales
/// or hides nodes, so no geometry is uploaded while the sequence plays.
class CityConstructionTrackNode {
  CityConstructionTrackNode._(
    this.trackId,
    this._terrain,
    this._base,
    this._s,
    this._reach, {
    required this.sharesPlot,
  }) : root = fs.Node(name: '建築中の用地'),
       _site = fs.Node(name: '工事の重機と資材') {
    _site
      ..position = _base
      ..scale = vm.Vector3.all(_s);
    root.add(_site);
  }

  static const particleCount = 6;

  final int trackId;

  /// Whether a district was laid out beside facilities on the same plot.
  final bool sharesPlot;
  final fs.Node root;
  final CityTerrain _terrain;
  final vm.Vector3 _base;

  /// World size of one site unit: smaller pads get smaller machines.
  final double _s;

  /// Half width of the finished building relative to a facility's. Machines
  /// and dust keep this much further away from the middle of the site.
  final double _reach;
  final fs.Node _site;
  fs.Node? _old;
  late final fs.Node _completed, _foundation, _frame, _marker, _scaffold;
  late final fs.Node _grader, _rover, _crane, _module, _ring;
  final _dust = <fs.Node>[], _sparks = <fs.Node>[];

  void applyPose(ConstructionFramePose pose) {
    final phase = pose.phase, p = pose.phaseProgress;
    void stage(fs.Node node, ConstructionPhase when) {
      if (!_show(node, phase == when)) return;
      _place(
        node,
        pose.buildingScaleXZ,
        pose.buildingScaleY,
        pose.buildingOffsetY,
        vm.Vector3.zero(),
      );
    }

    // Site children use site units; whole buildings are placed in the world.
    stage(_foundation, ConstructionPhase.foundation);
    stage(_frame, ConstructionPhase.structure);
    if (_show(_completed, phase == ConstructionPhase.complete)) {
      _place(
        _completed,
        pose.buildingScaleXZ,
        pose.buildingScaleY,
        pose.buildingOffsetY * _s,
        _base,
      );
    }
    final old = _old;
    if (old != null && _show(old, pose.oldBuildingScaleY > 0)) {
      _place(
        old,
        1,
        pose.oldBuildingScaleY,
        pose.oldBuildingOffsetY * _s,
        _base,
      );
    }
    final preparing = phase == ConstructionPhase.sitePrep;
    if (_show(_marker, pose.markerScale > .01)) {
      _marker.scale = vm.Vector3.all(pose.markerScale);
    }
    _show(
      _scaffold,
      pose.trigger == ConstructionTrigger.upgrade &&
          phase != ConstructionPhase.complete,
    );
    if (_show(
      _grader,
      preparing && pose.trigger != ConstructionTrigger.rebuild,
    )) {
      // The grader crosses the plot parallel to its front edge.
      _drive(_grader, (-.72 + 1.44 * p) * _reach, .12, math.pi / 2);
    }
    if (_show(_rover, pose.roverScale > .01)) {
      // Machines stay outside the building's half width, on the open corner.
      final radius = (.88 - .22 * pose.roverProgress) * _reach;
      const side = math.pi * .30;
      _rover.scale = vm.Vector3.all(pose.roverScale);
      _drive(
        _rover,
        math.sin(side) * radius,
        math.cos(side) * radius,
        side + math.pi,
      );
    }
    if (_show(_crane, pose.craneScale > .01)) {
      _crane
        ..scale = vm.Vector3.all(pose.craneScale)
        ..rotation = _yaw(pose.craneYawRadians);
    }
    final offset = pose.dropModuleOffsetY;
    if (_show(_module, offset != null)) {
      _module.position = vm.Vector3(0, .30 + offset!, 0);
    }
    _applyDust(pose);
    for (var i = 0; i < _sparks.length; i++) {
      _show(
        _sparks[i],
        pose.sparkVisible && i < (_sparks.length * pose.particleDensity).ceil(),
      );
    }
  }

  void _applyDust(ConstructionFramePose pose) {
    final p = pose.phaseProgress, strength = pose.dustIntensity;
    final wide =
        pose.phase == ConstructionPhase.complete ||
        (pose.phase == ConstructionPhase.sitePrep &&
            pose.trigger == ConstructionTrigger.rebuild);
    if (_show(_ring, wide && strength > .03)) {
      final diameter = (.9 + .9 * p) * _reach;
      _ring.scale = vm.Vector3(diameter, .4 + 2 * strength, diameter);
    }
    final visible = (particleCount * pose.particleDensity).round();
    for (var i = 0; i < _dust.length; i++) {
      final node = _dust[i];
      if (!_show(node, i < visible && strength > .03)) continue;
      // Thrown outward in a low arc; the spread differs between particles.
      final angle = i * math.pi * 2 / visible + trackId * .7;
      final flight = (p + i * .13).clamp(0.0, 1.0);
      final distance = (.30 + .48 * flight) * _reach;
      node
        ..position = vm.Vector3(
          math.sin(angle) * distance,
          .04 + (.22 + i % 3 * .07) * 4 * flight * (1 - flight),
          math.cos(angle) * distance,
        )
        ..scale = vm.Vector3.all((.07 + i % 2 * .03) * (.4 + .6 * strength));
    }
  }

  void _drive(fs.Node node, double x, double z, double yaw) {
    final ground = _terrain.height(_base.x + x * _s, _base.z + z * _s);
    node
      ..position = vm.Vector3(x, (ground - _base.y) / _s, z)
      ..rotation = _yaw(yaw);
  }

  static bool _show(fs.Node node, bool visible) => node.visible = visible;

  static void _place(
    fs.Node node,
    double xz,
    double y,
    double offset,
    vm.Vector3 base,
  ) => node
    ..position = base + vm.Vector3(0, offset, 0)
    ..scale = vm.Vector3(xz, y, xz);
}

vm.Quaternion _yaw(double radians) =>
    vm.Quaternion.axisAngle(vm.Vector3(0, 1, 0), radians);

/// Placement of authored models and the assembly of animated sites.
extension CityConstructionModels on CityModels {
  /// Builds the parts for [pose]'s track. [plot] or [building] describes the
  /// finished state; [center] and [buildingScale] locate a facility.
  CityConstructionTrackNode buildConstructionTrackNode(
    CityTerrain terrain,
    ConstructionFramePose pose, {
    ScenePlot? plot,
    SceneBuilding? building,
    vm.Vector3? center,
    double buildingScale = .48,
    CityGameModels? gameModels,
  }) {
    assert(plot != null || (building != null && center != null));
    _game = gameModels;
    final earth = terrain.earth, moon = terrain.moon;
    final vm.Vector3 base;
    final double unit;
    final CitySiteVehicles vehicles;
    final String foundation, frame;
    if (building != null) {
      base = center!;
      unit = buildingScale * 1.2;
      vehicles = CityModelCatalog.resolveBuildingVehicles(
        earth: earth,
        moon: moon,
      );
      foundation = CityModelCatalog.resolveBuildingFoundationAsset(building);
      frame = CityModelCatalog.resolveBuildingFrameAsset(building);
    } else {
      base = _districtBase(terrain, plot!);
      unit = plot.buildings.isEmpty ? 1 : .5;
      vehicles = CityModelCatalog.resolvePlotVehicles(
        earth: earth,
        moon: moon,
        plot: plot,
      );
      foundation = CityModelCatalog.resolvePlotFoundationAsset(plot);
      frame = CityModelCatalog.resolvePlotFrameAsset(plot);
    }
    final reach = building != null ? 1.0 : CityModels.districtWidth / 1.04;
    final track = CityConstructionTrackNode._(
      pose.trackId,
      terrain,
      base,
      unit,
      reach,
      sharesPlot: plot?.buildings.isNotEmpty ?? false,
    );

    // Buildings are authored in world coordinates. The pivot at ground level
    // lets them sink and bounce without leaving their place.
    fs.Node whole(void Function(fs.Node content) build) {
      final content = fs.Node()..position = -base;
      build(content);
      final pivot = fs.Node()
        ..position = base
        ..add(content);
      track.root.add(pivot);
      return pivot;
    }

    void district(fs.Node content, ScenePlot value) {
      final mesh = _CityMesh();
      _placeDistrict(
        content,
        mesh,
        terrain,
        value,
        terrain.center(value.index),
      );
      mesh.attach(content, '工事区画の建物');
    }

    void facility(fs.Node content, SceneBuilding value) => _researchBuilding(
      content,
      terrain,
      pose.plotIndex ?? 0,
      value,
      centerOverride: base,
      scaleOverride: buildingScale,
    );

    track._completed = whole(
      (content) => building != null
          ? facility(content, building)
          : district(content, plot!),
    );
    final previousId = pose.previousDistrictId;
    if (previousId != null) {
      track._old = whole(
        (content) => building != null
            ? facility(
                content,
                SceneBuilding(
                  id: building.id,
                  catalogId: previousId,
                  name: building.name,
                  slotIndex: building.slotIndex,
                  occupiesWholePlot: building.occupiesWholePlot,
                ),
              )
            : district(
                content,
                ScenePlot(
                  index: plot!.index,
                  terrain: plot.terrain,
                  terrainName: plot.terrainName,
                  districtId: previousId,
                  habitatStyle: pose.previousHabitatStyle,
                  level: pose.previousLevel,
                  buildings: plot.buildings,
                ),
              ),
      );
    }

    fs.Node part(
      String? assetId,
      double width,
      void Function(_CityMesh mesh) fallback, {
      vm.Vector3? position,
    }) {
      final node = fs.Node(name: assetId ?? '')
        ..position = position ?? vm.Vector3.zero();
      if (_model(node, assetId, vm.Vector3.zero(), width: width) == null) {
        final mesh = _CityMesh();
        fallback(mesh);
        mesh.attach(node, '工事の簡易模型');
      }
      track._site.add(node);
      return node;
    }

    track
      .._foundation = part(foundation, 1.12 * reach, _foundationMesh)
      .._frame = part(
        frame,
        1.05 * reach,
        (mesh) => _frameMesh(mesh, dome: frame == 'const_frame_dome_v1'),
      )
      .._marker = part(
        CityModelCatalog.siteMarker,
        1.2 * reach,
        _buildingReservation,
      )
      .._scaffold = part(
        CityModelCatalog.scaffold,
        .34,
        _scaffoldMesh,
        position: vm.Vector3(-.62 * reach, 0, -.30),
      )
      .._grader = part(
        CityModelCatalog.resolveGraderAsset(earth: earth, moon: moon),
        .32,
        (mesh) => _roverMesh(mesh, blade: true),
      )
      .._rover = part(vehicles.rover, .32, _roverMesh)
      .._crane = part(
        vehicles.crane,
        .84,
        _craneMesh,
        position: _onGround(terrain, base, unit, .56 * reach, -.50 * reach),
      )
      .._module = part(CityModelCatalog.dropModule, .32, _moduleMesh);

    final dust = moon
        ? p.moonDust
        : earth
        ? _sand
        : p.dust;
    track._ring = p.part(
      track._site,
      p.ring,
      dust,
      vm.Vector3(0, .03, 0),
      vm.Vector3.all(1),
    );
    for (var i = 0; i < CityConstructionTrackNode.particleCount; i++) {
      track._dust.add(
        p.part(
          track._site,
          p.rock,
          dust,
          vm.Vector3.zero(),
          vm.Vector3.all(.08),
        ),
      );
    }
    for (final (x, z) in const [(-.40, .34), (.38, .10)]) {
      track._sparks.add(
        p.part(
          track._site,
          p.box,
          _weldingLight,
          vm.Vector3(x, .38, z),
          vm.Vector3.all(.045),
        ),
      );
    }
    for (final effect in [track._ring, ...track._dust, ...track._sparks]) {
      effect.shadowCastingMode = fs.ShadowCastingMode.off;
    }
    _markDynamic(track.root);
    track.applyPose(pose);
    return track;
  }

  /// Moving casters must never enter the cached shadow map.
  void _markDynamic(fs.Node node) {
    node.shadowStatic = false;
    node.children.forEach(_markDynamic);
  }

  vm.Vector3 _onGround(
    CityTerrain terrain,
    vm.Vector3 base,
    double unit,
    double x,
    double z,
  ) => vm.Vector3(
    x,
    (terrain.height(base.x + x * unit, base.z + z * unit) - base.y) / unit,
    z,
  );

  /// Adds an authored model scaled to [width], standing on [position]. Returns
  /// null while neither it nor a substitute is loaded.
  fs.Node? _model(
    fs.Node parent,
    String? assetId,
    vm.Vector3 position, {
    required double width,
    double yaw = 0,
  }) {
    if (assetId == null) return null;
    final found = _game?.instantiateFirst([
      assetId,
      ...CityModelCatalog.fallbackAssetIds(assetId),
    ]);
    if (found == null) return null;
    final footprint = CityModelCatalog.find(found.assetId)?.footprint ?? 1;
    // The import root keeps its own transform; placement stays outside it.
    final node = fs.Node(name: found.assetId)
      ..position = position
      ..scale = vm.Vector3.all(width / footprint)
      ..add(found.node);
    if (yaw != 0) node.rotation = _yaw(yaw);
    parent.add(node);
    return node;
  }

  /// Spacecraft are upright, so their height decides the scale.
  bool _spacecraft(
    fs.Node parent,
    String catalogId,
    vm.Vector3 position,
    double height,
  ) {
    final assetId = CityModelCatalog.resolveSpacecraftAsset(catalogId);
    final node = _model(parent, assetId, position, width: 1);
    if (node == null) return false;
    final bounds = node.children.first.combinedLocalBounds;
    final extent = bounds == null ? 0.0 : bounds.max.y - bounds.min.y;
    node.scale = vm.Vector3.all(extent > 0 ? height / extent : height);
    return true;
  }

  /// Plots that also hold facilities keep their district on pad A.
  vm.Vector3 _districtBase(CityTerrain terrain, ScenePlot plot) {
    final center = terrain.center(plot.index);
    return plot.buildings.isEmpty
        ? center
        : terrain.surfacePoint(center.x - .40, center.z);
  }

  bool _districtModel(
    fs.Node root,
    _CityMesh mesh,
    CityTerrain terrain,
    ScenePlot plot,
  ) {
    final compact = plot.buildings.isNotEmpty;
    final base = _districtBase(terrain, plot);
    final level = plot.level.clamp(1, 3);
    final width =
        CityModels.districtWidth * (compact ? .5 : 1) * (1 + .06 * (level - 1));
    final assetId = CityModelCatalog.resolvePlotCompletedAsset(
      earth: terrain.earth,
      moon: terrain.moon,
      plot: plot,
    );
    // A crater rim may rise inside the footprint; lift the model part way.
    final highest = _highestGround(terrain, base, width / 2);
    final floor = base.y + ((highest - base.y) * .5).clamp(.01, .06);
    final model = _model(
      root,
      assetId,
      vm.Vector3(base.x, floor, base.z),
      width: width,
    );
    if (model == null) return false;
    // The foundation follows the outline of the model, not its longest side.
    final bounds = model.children.first.combinedLocalBounds;
    final scale = model.scale.x;
    _groundPlinth(
      mesh,
      terrain,
      vm.Vector3(base.x, floor, base.z),
      bounds == null ? width / 2 : (bounds.max.x - bounds.min.x) / 2 * scale,
      bounds == null ? width / 2 : (bounds.max.z - bounds.min.z) / 2 * scale,
      compact ? .5 : 1,
    );
    if (compact) return true;
    // The roads leave through the flat sides of the hex. Its two points stay
    // free for a launcher, equipment and visitors, varied from plot to plot.
    double vary(int salt) => CityTerrain.hash(plot.index, salt) - .5;
    final launches = _spacecraft(
      root,
      plot.districtId!,
      terrain.surfacePoint(base.x, base.z + .80, offset: -.005),
      .55,
    );
    final front = launches || plot.index.isEven ? -1.0 : 1.0;
    final accents = CityModelCatalog.resolveAccents(
      earth: terrain.earth,
      moon: terrain.moon,
      plot: plot,
    );
    _model(
      root,
      accents.prop,
      terrain.surfacePoint(
        base.x - .15 + vary(3) * .06,
        base.z + front * (.80 + vary(5) * .05),
        offset: -.012,
      ),
      width: .22 + vary(7) * .05,
      yaw: vary(9) * 1.4 + (front > 0 ? 0 : math.pi),
    );
    _model(
      root,
      accents.visitor,
      terrain.surfacePoint(
        base.x + .17 + vary(11) * .06,
        base.z + front * (.78 + vary(13) * .05),
        offset: -.004,
      ),
      width: .22,
      yaw: math.pi / 2 + vary(15) * 1.8,
    );
    return true;
  }

  double _highestGround(CityTerrain terrain, vm.Vector3 base, double radius) {
    var highest = base.y;
    for (var i = 0; i < 16; i++) {
      final angle = i * math.pi / 8;
      highest = math.max(
        highest,
        terrain.height(
          base.x + math.cos(angle) * radius,
          base.z + math.sin(angle) * radius,
        ),
      );
    }
    return highest;
  }

  /// An engineered base below a model of the given half extents: a paneled deck
  /// on a lower step, whose sloped skirt is buried all around. Each point of the
  /// skirt meets the ground on its own, so no gap opens on a slope.
  void _groundPlinth(
    _CityMesh mesh,
    CityTerrain terrain,
    vm.Vector3 center,
    double halfX,
    double halfZ,
    double detail,
  ) {
    final (deck, seam, step, skirt) = terrain.moon
        ? const (
            Color(0xff9196a0),
            Color(0xff5d616a),
            Color(0xff7b7f88),
            Color(0xff63666e),
          )
        : terrain.earth
        ? const (
            CityModels.paving,
            Color(0xff858069),
            Color(0xff9b947d),
            Color(0xff7f785f),
          )
        : const (
            Color(0xff8c7565),
            Color(0xff644e44),
            Color(0xff866453),
            Color(0xff6f4333),
          );
    // Chamfered corners, with points along every side to follow the ground.
    List<vm.Vector2> outline(double margin) {
      final x = halfX + margin, z = halfZ + margin;
      final cut = math.min(halfX, halfZ) * .30;
      final corners = [
        vm.Vector2(x, z - cut),
        vm.Vector2(x - cut, z),
        vm.Vector2(cut - x, z),
        vm.Vector2(-x, z - cut),
        vm.Vector2(-x, cut - z),
        vm.Vector2(cut - x, -z),
        vm.Vector2(x - cut, -z),
        vm.Vector2(x, cut - z),
      ];
      return [
        for (var i = 0; i < corners.length; i++)
          for (var part = 0; part < 4; part++)
            corners[i] +
                (corners[(i + 1) % corners.length] - corners[i]) * (part / 4),
      ];
    }

    vm.Vector3 at(vm.Vector2 p, double y) =>
        vm.Vector3(center.x + p.x, y, center.z + p.y);
    final deckY = center.y + .004, stepY = center.y - .016 * detail;
    final upper = outline(.030 * detail), lower = outline(.068 * detail);
    final foot = outline(.125 * detail);
    double buried(vm.Vector2 p) =>
        math.min(stepY, terrain.height(center.x + p.x, center.z + p.y)) - .035;
    final middle = vm.Vector3(center.x, deckY, center.z);
    for (var i = 0; i < upper.length; i++) {
      final next = (i + 1) % upper.length;
      mesh.triangle(middle, at(upper[next], deckY), at(upper[i], deckY), deck);
      mesh.quad(
        at(upper[i], deckY),
        at(upper[next], deckY),
        at(upper[next], stepY),
        at(upper[i], stepY),
        seam,
      );
      mesh.quad(
        at(upper[i], stepY),
        at(upper[next], stepY),
        at(lower[next], stepY),
        at(lower[i], stepY),
        step,
      );
      mesh.quad(
        at(lower[i], stepY),
        at(lower[next], stepY),
        at(foot[next], buried(foot[next])),
        at(foot[i], buried(foot[i])),
        skirt,
      );
    }
    // Joints between the deck panels.
    for (final share in const [-.62, -.22, .22, .62]) {
      final width = .009 * detail;
      mesh.box(
        middle + vm.Vector3(halfX * share, 0, 0),
        vm.Vector3(width, .003, halfZ * 1.96),
        seam,
      );
      mesh.box(
        middle + vm.Vector3(0, 0, halfZ * share),
        vm.Vector3(halfX * 1.96, .003, width),
        seam,
      );
    }
    // Marker posts stand on the step at the chamfered corners.
    final reachX = halfX + .048 * detail, reachZ = halfZ + .048 * detail;
    final cut = math.min(halfX, halfZ) * .15;
    for (final x in const [-1, 1]) {
      for (final z in const [-1, 1]) {
        final foot = vm.Vector3(
          center.x + x * (reachX - cut),
          stepY,
          center.z + z * (reachZ - cut),
        );
        mesh.box(
          foot + vm.Vector3(0, .026 * detail, 0),
          vm.Vector3(.020, .056, .020) * detail,
          CityModels.steel,
        );
        mesh.box(
          foot + vm.Vector3(0, .060 * detail, 0),
          vm.Vector3(.026, .014, .026) * detail,
          CityModels.orange,
        );
      }
    }
  }

  /// Static view of work in progress on a plot, for games with real build
  /// times. Each missing model is replaced by its procedural counterpart.
  void _plotWork(
    fs.Node root,
    _CityMesh mesh,
    CityTerrain terrain,
    ScenePlot plot,
    vm.Vector3 c,
  ) {
    if (plot.workState == SceneWorkState.queued) {
      if (_model(root, CityModelCatalog.siteMarker, c, width: 1.45) == null) {
        _reservation(mesh, terrain, c);
      }
      return;
    }
    final vehicles = CityModelCatalog.resolvePlotVehicles(
      earth: terrain.earth,
      moon: terrain.moon,
      plot: plot,
    );
    final framed = CityModelCatalog.showsFrame(plot.workProgress);
    // An operating district keeps its buildings while it is extended.
    final stage = plot.isDeveloped
        ? _model(
            root,
            CityModelCatalog.scaffold,
            terrain.surfacePoint(c.x - .74, c.z - .30),
            width: .30,
          )
        : _model(
            root,
            framed
                ? CityModelCatalog.resolvePlotFrameAsset(plot)
                : CityModelCatalog.resolvePlotFoundationAsset(plot),
            c + vm.Vector3(0, .01, 0),
            width: 1.28,
          );
    final crane = _model(
      root,
      vehicles.crane,
      terrain.surfacePoint(c.x + .67, c.z - .60),
      width: .84,
      yaw: .6,
    );
    _construction(
      mesh,
      terrain,
      c,
      upgrade: plot.isDeveloped || stage != null,
      drawCrane: crane == null,
    );
    if (!framed) {
      _model(
        root,
        vehicles.rover,
        terrain.surfacePoint(c.x + .62, c.z + .52),
        width: .30,
        yaw: math.pi * .8,
      );
    }
  }

  void _foundationMesh(_CityMesh mesh) {
    mesh.box(
      vm.Vector3(0, .03, 0),
      vm.Vector3(1.08, .10, 1.04),
      CityModels.steel,
    );
    mesh.box(
      vm.Vector3(0, .085, 0),
      vm.Vector3(.92, .02, .88),
      CityModels.paving,
    );
    for (final x in [-.46, .46]) {
      for (final z in [-.44, .44]) {
        mesh.box(
          vm.Vector3(x, .14, z),
          vm.Vector3(.05, .14, .05),
          CityModels.orange,
        );
      }
    }
  }

  void _frameMesh(_CityMesh mesh, {required bool dome}) {
    _foundationMesh(mesh);
    if (dome) {
      _domeFrame(mesh, vm.Vector3(0, .09, 0), .96, .84);
      return;
    }
    const height = .50;
    for (final x in [-.44, 0.0, .44]) {
      for (final z in [-.40, .40]) {
        mesh.box(
          vm.Vector3(x, .08 + height / 2, z),
          vm.Vector3(.045, height, .045),
          CityModels.orange,
        );
      }
      mesh.beam(
        vm.Vector3(x, .08 + height, -.40),
        vm.Vector3(x, .08 + height, .40),
        .04,
        CityModels.steel,
      );
    }
    for (final z in [-.40, .40]) {
      mesh.beam(
        vm.Vector3(-.44, .08 + height, z),
        vm.Vector3(.44, .08 + height, z),
        .04,
        CityModels.steel,
      );
      mesh.beam(
        vm.Vector3(-.44, .10, z),
        vm.Vector3(0, .08 + height, z),
        .022,
        CityModels.steel,
      );
    }
  }

  void _scaffoldMesh(_CityMesh mesh) {
    for (final x in [-.12, .12]) {
      for (final z in [-.15, .15]) {
        mesh.box(
          vm.Vector3(x, .24, z),
          vm.Vector3(.02, .48, .02),
          CityModels.steel,
        );
      }
    }
    for (final y in [.20, .40]) {
      mesh.box(
        vm.Vector3(0, y, 0),
        vm.Vector3(.27, .02, .34),
        CityModels.orange,
      );
    }
  }

  void _roverMesh(_CityMesh mesh, {bool blade = false}) {
    mesh.box(
      vm.Vector3(0, .08, 0),
      vm.Vector3(.14, .05, .30),
      CityModels.orange,
    );
    mesh.box(
      vm.Vector3(0, .13, .08),
      vm.Vector3(.12, .07, .10),
      CityModels.windows,
    );
    mesh.box(
      vm.Vector3(0, .13, -.06),
      vm.Vector3(.12, .05, .14),
      CityModels.steel,
    );
    for (final x in [-.08, .08]) {
      for (final z in [-.11, 0.0, .11]) {
        mesh.box(
          vm.Vector3(x, .035, z),
          vm.Vector3(.035, .07, .07),
          const Color(0xff373e39),
        );
      }
    }
    if (blade) {
      mesh.box(
        vm.Vector3(0, .05, .19),
        vm.Vector3(.22, .08, .02),
        CityModels.steel,
      );
    }
  }

  /// Origin at the foot of the mast, so a turn swings the whole boom.
  void _craneMesh(_CityMesh mesh) {
    mesh.beam(
      vm.Vector3.zero(),
      vm.Vector3(0, .91, 0),
      .045,
      CityModels.orange,
    );
    mesh.beam(
      vm.Vector3(-.60, .89, 0),
      vm.Vector3(.16, .89, 0),
      .042,
      CityModels.orange,
    );
    mesh.beam(
      vm.Vector3(-.54, .89, 0),
      vm.Vector3(-.54, .52, 0),
      .009,
      CityModels.steel,
    );
    mesh.box(
      vm.Vector3(.12, .81, 0),
      vm.Vector3(.14, .13, .12),
      CityModels.warmWalls,
    );
  }

  void _moduleMesh(_CityMesh mesh) {
    mesh.box(
      vm.Vector3(0, .07, 0),
      vm.Vector3(.32, .14, .24),
      CityModels.walls,
    );
    mesh.box(
      vm.Vector3(0, .15, 0),
      vm.Vector3(.26, .02, .18),
      CityModels.orange,
    );
    mesh.beam(
      vm.Vector3(0, .15, 0),
      vm.Vector3(0, .34, 0),
      .012,
      CityModels.steel,
    );
  }
}
