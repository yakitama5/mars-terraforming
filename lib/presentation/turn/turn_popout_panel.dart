import 'package:flutter/material.dart';

import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_iconic_widgets.dart';
import 'turn_panels.dart';

/// One compact translucent panel beside the edge rail. It is only as high as
/// its content and leaves the confirm dial free.
class TurnPopoutPanel extends StatefulWidget {
  const TurnPopoutPanel({
    super.key,
    required this.popout,
    required this.state,
    required this.current,
    required this.forecast,
    required this.selectedPlot,
    required this.enabled,
    required this.onPlan,
    required this.onClose,
    this.header,
    this.footer,
    this.blurred = true,
  });
  final TurnHudPopout popout;
  final TurnGameState state;
  final CityMultipliers current;
  final TurnForecast forecast;
  final int selectedPlot;

  /// False while saving and after the last turn.
  final bool enabled;
  final ValueChanged<TurnPlan> onPlan;

  final VoidCallback onClose;

  /// Luna's guide, where the screen has no room for her bubble. It scrolls with
  /// the content below it.
  final Widget? header;

  /// The plan summary, where the screen has no other room for it.
  final Widget? footer;

  /// See [HudPanelFrame.blurred].
  final bool blurred;

  @override
  State<TurnPopoutPanel> createState() => _TurnPopoutPanelState();
}

class _TurnPopoutPanelState extends State<TurnPopoutPanel> {
  /// The details that are open, by the id of their `?`.
  final _expandedInfo = <String>{};

  TurnGameState get state => widget.state;
  CityMultipliers get current => widget.current;
  TurnForecast get forecast => widget.forecast;
  int get selectedPlot => widget.selectedPlot;
  bool get enabled => widget.enabled;
  ValueChanged<TurnPlan> get onPlan => widget.onPlan;

  @override
  void didUpdateWidget(covariant TurnPopoutPanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    // Open details would otherwise pass over to another plot or turn.
    if (oldWidget.popout != widget.popout ||
        oldWidget.selectedPlot != widget.selectedPlot ||
        oldWidget.state.turn != widget.state.turn ||
        oldWidget.state.worldId != widget.state.worldId) {
      _expandedInfo.clear();
    }
  }

  void _toggle(String id) => setState(() {
    if (!_expandedInfo.remove(id)) _expandedInfo.add(id);
  });

  Widget _info(String id, String subject) => TurnInfoToggleButton(
    id: id,
    subject: subject,
    expanded: _expandedInfo.contains(id),
    onToggle: () => _toggle(id),
  );

  Widget _detail(String id, List<String> lines) => TurnExpandableDetail(
    id: id,
    expanded: _expandedInfo.contains(id),
    lines: lines,
  );

  @override
  Widget build(BuildContext context) {
    final (icon, title) = switch (widget.popout) {
      TurnHudPopout.doctrine => (Icons.auto_awesome_outlined, 'ドクトリン'),
      TurnHudPopout.balance => (Icons.analytics_outlined, '収支と目標'),
      _ => (Icons.apartment_outlined, '区画と建設'),
    };
    return HudPanelFrame(
      icon: icon,
      title: title,
      closeLabel: '$titleを閉じる',
      closeKey: const Key('turn-popout-close'),
      onClose: widget.onClose,
      scrollKey: ValueKey('turn-panel-${widget.popout.name}'),
      footer: widget.footer,
      blurred: widget.blurred,
      children: [
        ?widget.header,
        ...switch (widget.popout) {
          TurnHudPopout.doctrine => _doctrine(),
          TurnHudPopout.balance => _balance(),
          _ => _plot(),
        },
      ],
    );
  }

  List<Widget> _plot() {
    final city = state.city.definition;
    final type = state.city.districts[selectedPlot];
    final before = current.plots[selectedPlot];
    final after = (forecast.after ?? current).plots[selectedPlot];
    final planned = state.plan.construction;
    final projection = forecast.projection;
    final isTarget = planned?.plotIndex == selectedPlot;
    final replaced = planned == null
        ? null
        : state.city.districts[planned.plotIndex];
    // The city with this turn's doctrine but without a building.
    final base = TurnResolver.forecast(
      state,
      planWithConstruction(state.plan, null),
    ).report?.ledger;
    return [
      TurnInfoRow(
        toggle: _info('plot-detail', plotName(selectedPlot)),
        child: Wrap(
          spacing: 6,
          runSpacing: 4,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              plotName(selectedPlot),
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
            ),
            TurnTagChip(
              terrainName(city, selectedPlot),
              icon: Icons.terrain_outlined,
              semanticLabel: '地形 ${terrainName(city, selectedPlot)}',
            ),
            TurnTagChip(
              type == null ? '空き地' : districtShortName(type),
              icon: type == null ? null : districtIcon(type),
              semanticLabel: type == null ? '空き地' : districtName(type),
            ),
          ],
        ),
      ),
      if (after != null)
        HudCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '${districtShortName(after.type)} '
                '${before == null || before.type != after.type ? formatMultiplier(after.outputPpm) : formatMultiplierChange(before.outputPpm, after.outputPpm)}',
                key: const Key('turn-plot-multiplier'),
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 4),
              TurnResourceChipWrap(
                children: [
                  if (after.effects.isEmpty)
                    const TurnTagChip(
                      '基本 ×1.0',
                      semanticLabel: 'ドクトリンがないため、基本の倍率です',
                    )
                  else
                    for (final effect in after.effects)
                      _effectChip(effect, before, after.type),
                  TurnTagChip(
                    shortSpecializationTag(after),
                    icon: Icons.hub_outlined,
                    tone: after.isSpecialized
                        ? HudMetricTone.positive
                        : HudMetricTone.neutral,
                    semanticLabel: specializationText(after),
                  ),
                ],
              ),
            ],
          ),
        ),
      _detail('plot-detail', [
        if (after == null)
          '空き地です。地区を建てると倍率が表示されます。'
        else ...[
          if (isTarget && before != null)
            '建て替え前は${districtName(before.type)} '
                '${formatMultiplier(before.outputPpm)}',
          if (after.effects.isEmpty)
            'ドクトリンがないため、基本の倍率です'
          else
            for (final effect in after.effects)
              _effectText(effect, before, after.type),
          specializationText(after),
        ],
      ]),
      if (planned != null && projection != null) ...[
        const SizedBox(height: 8),
        HudCard(
          selected: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TurnInfoRow(
                toggle: _info('plan', '計画中の建設'),
                child: TurnResourceChipWrap(
                  children: [
                    TurnTagChip(
                      shortConstructionTag(planned, replaced: replaced),
                      icon: Icons.push_pin_outlined,
                      iconColor: hudAmberBright,
                      semanticLabel:
                          '計画：${constructionText(planned, replaced: replaced)}',
                    ),
                    ...influenceChips(projection),
                    for (final shortage in projection.report.ledger.shortages)
                      TurnResourceChip.shortage(shortage),
                  ],
                ),
              ),
              _detail('plan', [
                constructionText(planned, replaced: replaced),
                '周囲への影響：${influenceText(projection)}',
                for (final shortage in projection.report.ledger.shortages)
                  '${shortageText(shortage)}。',
              ]),
              const SizedBox(height: 6),
              OutlinedButton(
                key: const Key('turn-remove-construction'),
                onPressed: enabled
                    ? () => onPlan(planWithConstruction(state.plan, null))
                    : null,
                child: const Text('解除', semanticsLabel: '建設を計画から外す'),
              ),
            ],
          ),
        ),
      ],
      if (!state.isEnded) ...[
        const SizedBox(height: 4),
        TurnInfoRow(
          toggle: _info('build-legend', '収支チップの見方'),
          child: TurnShortHeading(
            type == null ? '建設' : '建て替え',
            semanticsLabel: type == null ? 'ここに建てる地区' : '建て替える地区',
          ),
        ),
        _detail('build-legend', const [
          '矢印は、今回建てない場合 → 建てた場合の街の収支です。',
          '▲は増加、▼は減少、三角の「!」は赤字か不足です。',
        ]),
        for (final candidate in TurnDistrictType.values)
          _districtOption(candidate, base),
      ],
    ];
  }

  /// The tier before the plan, if the plan changes it.
  DoctrineTier? _oldTier(
    DoctrineEffect effect,
    PlotMultiplier? before,
    TurnDistrictType type,
  ) {
    final old = before?.type != type
        ? null
        : before!.effects.where((other) => other.id == effect.id).firstOrNull;
    return old == null || old.tier == effect.tier ? null : old.tier;
  }

  String _effectText(
    DoctrineEffect effect,
    PlotMultiplier? before,
    TurnDistrictType type,
  ) {
    final old = _oldTier(effect, before, type);
    final notes = [
      if (effect.tier != DoctrineTier.none) formatBonus(effect.bonusPpm),
      ?missingText(effect, type),
    ];
    return '${doctrineName(effect.id)}  '
        '${old == null ? '' : '${tierLabel(old)} → '}${tierLabel(effect.tier)}'
        '${notes.isEmpty ? '' : '（${notes.join('、')}）'}';
  }

  /// What is missing stays in the chip of its doctrine; apart, it could wrap
  /// next to another one. The bonus so far is left to the details then.
  Widget _effectChip(
    DoctrineEffect effect,
    PlotMultiplier? before,
    TurnDistrictType type,
  ) {
    final old = _oldTier(effect, before, type);
    final missing = shortMissingTag(effect, type);
    final tier = [
      if (old != null) '${tierSymbol(old)}→',
      if (old != null || missing == null || effect.tier != DoctrineTier.none)
        tierSymbol(effect.tier),
    ].join();
    return TurnTagChip(
      [
        doctrineName(effect.id),
        if (missing == null)
          '$tier${formatBonus(effect.bonusPpm)}'
        else ...[
          if (tier.isNotEmpty) tier,
          missing,
        ],
      ].join(' '),
      tone: effect.tier == DoctrineTier.full
          ? HudMetricTone.positive
          : HudMetricTone.neutral,
      semanticLabel: _effectText(effect, before, type),
    );
  }

  Widget _districtOption(TurnDistrictType type, TurnLedger? base) {
    final construction = TurnConstruction(plotIndex: selectedPlot, type: type);
    final definition = TurnGameContent.districts[type]!;
    final plan = planWithConstruction(state.plan, construction);
    final preview = TurnResolver.forecast(state, plan);
    final after = preview.after?.plots[selectedPlot];
    final next = preview.report?.ledger;
    final selected = state.plan.construction == construction;
    final terrain = state.city.definition.terrainAt(selectedPlot);
    final before = current.plots[selectedPlot];
    final changes = base == null || next == null
        ? const <LedgerChange>[]
        : ledgerChanges(base, next);
    final shortages = next?.shortages ?? const <TurnShortage>[];
    final resolved =
        next != null &&
        shortages.isEmpty &&
        (base?.shortages.isNotEmpty ?? false);
    final facts = after == null
        ? [issueText(preview.issue!)]
        : [
            '基本の生産：${baseOutputText(type, definition.outputOn(terrain))}',
            '基本の維持：${upkeepText(definition)}',
            if (before != null)
              '建て替え：${districtName(before.type)} '
                  '${formatMultiplier(before.outputPpm)} → '
                  '${definition.name} ${formatMultiplier(after.outputPpm)}',
          ];
    final id = 'build-${type.name}';
    return _OptionCard(
      key: Key('turn-$id'),
      icon: selected ? Icons.check_circle : districtIcon(type),
      title: [
        districtShortName(type),
        if (after != null) formatMultiplier(after.outputPpm),
      ].join('  '),
      selected: selected,
      onTap: enabled && after != null && !selected ? () => onPlan(plan) : null,
      semanticLabel: [
        definition.name,
        if (selected) '計画中',
        if (after != null) '倍率${formatMultiplier(after.outputPpm)}',
        for (final change in changes) change.text,
        if (next != null) shortagesText(next) ?? (resolved ? '不足を解消' : '不足なし'),
        ...facts,
      ].join('、'),
      chips: [
        for (final change in changes) TurnResourceDeltaChip.change(change),
        for (final shortage in shortages) TurnResourceChip.shortage(shortage),
        if (resolved)
          const TurnTagChip(
            '解消',
            icon: Icons.check_rounded,
            tone: HudMetricTone.positive,
          ),
        if (after == null)
          TurnTagChip(shortIssueText(preview.issue!), icon: Icons.block),
      ],
      toggle: _info(id, definition.name),
      detail: _detail(id, [
        ...facts,
        for (final shortage in shortages) '${shortageText(shortage)}。',
      ]),
    );
  }

  List<Widget> _doctrine() {
    final candidates = TurnResolver.doctrineCandidates(state);
    final next = state.scenario.doctrineTurns
        .where((turn) => turn > state.turn)
        .firstOrNull;
    // The rule goes with the choice, or with what was chosen before.
    final rule = _info('doctrine-rule', 'ドクトリンのルール');
    final ruleDetail = _detail('doctrine-rule', [doctrineRuleText]);
    final owned = Wrap(
      spacing: 6,
      runSpacing: 4,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        const TurnShortHeading('採用中', semanticsLabel: '採用中のドクトリン'),
        if (next != null)
          TurnTagChip(
            '次T$next',
            icon: Icons.schedule_outlined,
            semanticLabel: '次に選べるのは$nextターン目です',
          ),
      ],
    );
    return [
      if (candidates.isNotEmpty) ...[
        TurnInfoRow(
          toggle: rule,
          child: const Wrap(
            spacing: 6,
            runSpacing: 4,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              TurnShortHeading('方針を選択', semanticsLabel: 'ドクトリンを1つ選ぶ'),
              TurnTagChip(
                '変更不可',
                icon: Icons.lock_outline,
                semanticLabel: '一度選ぶと、最後まで変えられません',
              ),
            ],
          ),
        ),
        ruleDetail,
        for (final id in candidates) _doctrineOption(id),
        if (state.plan.doctrineId == DoctrineId.compactCore) _centerPicker(),
        const SizedBox(height: 12),
        owned,
      ] else ...[
        TurnInfoRow(toggle: rule, child: owned),
        ruleDetail,
      ],
      if (state.city.doctrines.isEmpty)
        const Padding(padding: EdgeInsets.only(top: 4), child: Text('未採用')),
      for (final doctrine in state.city.doctrines) _ownedDoctrine(doctrine),
    ];
  }

  String _countText(CityMultipliers multipliers, DoctrineId id) =>
      '◎満額${multipliers.fullCounts[id]}地区・'
      '△途中${multipliers.partialCounts[id]}地区';

  Widget _doctrineOption(DoctrineId id) {
    final selected = state.plan.doctrineId == id;
    final plan = selected
        ? state.plan
        : TurnPlan(construction: state.plan.construction, doctrineId: id);
    final preview = TurnResolver.forecast(state, plan);
    final without = TurnResolver.forecast(
      state,
      TurnPlan(construction: state.plan.construction),
    ).report;
    final adopted = preview.issue == null ? preview.projection : null;
    final name = doctrineName(id);
    final facts = [
      doctrineCondition(id),
      doctrineBonusText(id),
      if (adopted == null || without == null)
        '中心を選ぶと、当てはまる地区と必要量がわかります'
      else ...[
        '今の計画では ${_countText(adopted.after, id)}',
        doctrineDemandText(without.ledger, adopted.report.ledger),
        for (final shortage in adopted.report.ledger.shortages)
          shortageText(shortage),
      ],
    ];
    final infoId = 'doctrine-${id.name}';
    return _OptionCard(
      key: Key('turn-$infoId'),
      icon: selected
          ? Icons.radio_button_checked
          : Icons.radio_button_unchecked,
      title: name,
      selected: selected,
      onTap: enabled && !selected ? () => onPlan(plan) : null,
      semanticLabel: [name, if (selected) '選択中', ...facts].join('、'),
      diagram: DoctrineHexDiagram(doctrine: id, selected: selected),
      tags: [
        TurnTagChip(doctrineBonusBadge(id), tone: HudMetricTone.positive),
        if (doctrineCostTag(id) case final tag?)
          TurnTagChip(
            tag,
            icon: Icons.trending_down_rounded,
            tone: HudMetricTone.positive,
          ),
        TurnTagChip(doctrineShortCondition(id)),
        if (adopted != null) TurnTagChip(doctrineCountBadge(adopted.after, id)),
      ],
      chips: [
        if (adopted == null || without == null)
          const TurnTagChip(
            '中心未定',
            icon: Icons.stars_rounded,
            iconColor: hudAmberBright,
          )
        else
          ..._demandChips(without.ledger, adopted.report.ledger),
      ],
      toggle: _info(infoId, name),
      detail: _detail(infoId, facts),
    );
  }

  /// What the city needs without and with a doctrine.
  List<Widget> _demandChips(TurnLedger without, TurnLedger adopted) => [
    TurnResourceDeltaChip(
      kind: TurnResourceKind.workers,
      before: formatTenths(without.workersRequired),
      after: '${formatTenths(adopted.workersRequired)}万',
      tone: adopted.workerShortage > 0
          ? HudMetricTone.warning
          : HudMetricTone.neutral,
      showTrendMark: false,
    ),
    TurnResourceDeltaChip(
      kind: TurnResourceKind.power,
      before: formatTenths(without.powerDemand),
      after: formatTenths(adopted.powerDemand),
      tone: adopted.powerShortage > 0
          ? HudMetricTone.warning
          : HudMetricTone.neutral,
      showTrendMark: false,
    ),
  ];

  Widget _centerPicker() {
    final center = state.plan.compactCenter;
    return HudCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TurnResourceChipWrap(
            children: [
              TurnTagChip(
                center == null ? '中心未定' : plotName(center),
                icon: Icons.stars_rounded,
                iconColor: hudAmberBright,
                semanticLabel: center == null
                    ? '中心にする区画を地図で選んでください'
                    : 'コンパクトの中心：${plotName(center)}',
              ),
            ],
          ),
          const SizedBox(height: 6),
          FilledButton(
            key: const Key('turn-set-center'),
            onPressed: enabled && center != selectedPlot
                ? () => onPlan(planWithCenter(state.plan, selectedPlot))
                : null,
            child: Text(
              '${plotName(selectedPlot)}を★中心',
              semanticsLabel: '${plotName(selectedPlot)}を中心にする',
            ),
          ),
        ],
      ),
    );
  }

  Widget _ownedDoctrine(OwnedDoctrine doctrine) {
    final id = doctrine.id;
    final center = doctrine.centerPlot;
    final infoId = 'owned-${id.name}';
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: HudCard(
        padding: const EdgeInsets.all(8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                DoctrineHexDiagram(doctrine: id, size: 40),
                const SizedBox(width: 8),
                Expanded(
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerLeft,
                    child: Text(
                      '${doctrineName(id)}  T${doctrine.acquiredTurn}',
                      semanticsLabel:
                          '${doctrineName(id)}（${doctrine.acquiredTurn}ターン目）',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ),
                ),
                _info(infoId, doctrineName(id)),
              ],
            ),
            const SizedBox(height: 4),
            TurnResourceChipWrap(
              children: [
                TurnTagChip(
                  doctrineShortCondition(id),
                  semanticLabel:
                      '${doctrineCondition(id)}。${doctrineBonusText(id)}',
                ),
                TurnTagChip(
                  doctrineCountBadge(current, id),
                  semanticLabel: _countText(current, id),
                ),
                TurnTagChip(
                  '育${formatMultiplier(current.growthPpm[id]!)}',
                  semanticLabel:
                      '効果の育ち${formatMultiplier(current.growthPpm[id]!)}',
                ),
                if (center != null)
                  TurnTagChip(
                    '#${center + 1}',
                    icon: Icons.stars_rounded,
                    iconColor: hudAmberBright,
                    semanticLabel: '中心：${plotName(center)}',
                  ),
              ],
            ),
            _detail(infoId, [
              doctrineCondition(id),
              doctrineBonusText(id),
              '${_countText(current, id)}、'
                  '効果の育ち${formatMultiplier(current.growthPpm[id]!)}',
            ]),
          ],
        ),
      ),
    );
  }

  List<Widget> _balance() {
    final report = forecast.report;
    if (report == null) {
      return [
        TurnLedgerSection(
          id: 'balance-now',
          title: '今の街',
          spokenTitle: '今の街の収支（このまま続けた場合の1ターン分）',
          worldId: state.worldId,
          turn: state.turn,
          ledger: TurnResolver.outlook(state.city),
        ),
      ];
    }
    return [
      TurnLedgerSection(
        id: 'balance-now',
        title: '今T',
        spokenTitle: 'このターンの見込み（今の計画を確定した場合）',
        worldId: state.worldId,
        turn: state.turn,
        ledger: report.ledger,
      ),
      const SizedBox(height: 8),
      TurnLedgerSection(
        id: 'balance-next',
        title: '次T（無建設）',
        spokenTitle: '次のターンの見込み（その次に何も建てない場合）',
        worldId: state.worldId,
        turn: state.turn,
        ledger: forecast.outlook!,
        compact: true,
      ),
      const SizedBox(height: 8),
      TurnGoalView(forecast: forecast, state: state),
    ];
  }
}

/// One choice. Three siblings share the card: a single button with everything
/// in its label, the `?` above its corner and the details below it. Neither of
/// the last two selects anything, by touch or through a screen reader.
class _OptionCard extends StatelessWidget {
  const _OptionCard({
    super.key,
    required this.icon,
    required this.title,
    required this.semanticLabel,
    required this.selected,
    required this.onTap,
    required this.chips,
    required this.toggle,
    required this.detail,
    this.diagram,
    this.tags = const [],
  });
  final IconData icon;
  final String title, semanticLabel;
  final bool selected;
  final VoidCallback? onTap;
  final Widget? diagram;

  /// Beside the diagram; [chips] take the whole width below.
  final List<Widget> tags, chips;
  final Widget toggle, detail;

  @override
  Widget build(BuildContext context) {
    final color = selected
        ? hudAmberBright
        : onTap == null
        ? hudSteelMuted
        : hudTitanium;
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: HudCard(
        selected: selected,
        padding: EdgeInsets.zero,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Stack(
              children: [
                _choice(color),
                Positioned(top: 0, right: 0, child: toggle),
              ],
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 4),
              child: detail,
            ),
          ],
        ),
      ),
    );
  }

  Widget _choice(Color color) => Semantics(
    container: true,
    button: true,
    selected: selected,
    enabled: onTap != null,
    label: semanticLabel,
    // The ink below is excluded, so its action has to be repeated here.
    onTap: onTap,
    child: HudSilentSemantics(
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(7),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(8, 0, 0, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    if (diagram case final diagram?) ...[
                      diagram,
                      const SizedBox(width: 8),
                    ],
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Row(
                            children: [
                              Expanded(child: _title(color)),
                              // Keeps the place of the `?` above it free.
                              const SizedBox.square(dimension: hudMinTouch),
                            ],
                          ),
                          if (tags.isNotEmpty)
                            Padding(
                              padding: const EdgeInsets.only(right: 4),
                              child: TurnResourceChipWrap(children: tags),
                            ),
                        ],
                      ),
                    ),
                  ],
                ),
                if (chips.isNotEmpty)
                  Padding(
                    padding: EdgeInsets.only(
                      top: tags.isEmpty ? 0 : 4,
                      right: 4,
                    ),
                    child: TurnResourceChipWrap(children: chips),
                  ),
              ],
            ),
          ),
        ),
      ),
    ),
  );

  /// Shrinks rather than breaking a name in two beside a large `?`.
  Widget _title(Color color) => FittedBox(
    fit: BoxFit.scaleDown,
    alignment: Alignment.centerLeft,
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 18, color: color),
        const SizedBox(width: 6),
        Text(
          title,
          style: TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w700,
            color: color,
          ),
        ),
      ],
    ),
  );
}
