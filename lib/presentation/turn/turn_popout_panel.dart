import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import 'turn_coach_tutorial.dart' show TurnCoachKeys;
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_panels.dart';

/// One compact translucent panel beside the edge rail. It is only as high as
/// its content and leaves the confirm dial free.
class TurnPopoutPanel extends StatelessWidget {
  const TurnPopoutPanel({
    super.key,
    required this.popout,
    required this.state,
    required this.current,
    required this.forecast,
    required this.selectedPlot,
    required this.enabled,
    required this.preferences,
    required this.onPlan,
    required this.onRestart,
    required this.onClose,
    this.header,
    this.footer,
  });
  final TurnHudPopout popout;
  final TurnGameState state;
  final CityMultipliers current;
  final TurnForecast forecast;
  final int selectedPlot;

  /// False while saving and after the last turn.
  final bool enabled;
  final TurnHudPreferencesController preferences;
  final ValueChanged<TurnPlan> onPlan;

  /// Asks for confirmation before replacing the world; null while saving.
  final VoidCallback? onRestart;
  final VoidCallback onClose;

  /// Luna's guide, where the screen has no room for her bubble. It scrolls with
  /// the content below it.
  final Widget? header;

  /// The plan summary, where the screen has no other room for it.
  final Widget? footer;

  @override
  Widget build(BuildContext context) {
    final (icon, title) = switch (popout) {
      TurnHudPopout.doctrine => (Icons.auto_awesome_outlined, 'ドクトリン'),
      TurnHudPopout.balance => (Icons.analytics_outlined, '収支と目標'),
      TurnHudPopout.settings => (Icons.tune_outlined, '画面の設定'),
      _ => (Icons.apartment_outlined, '区画と建設'),
    };
    return HudGlassSurface(
      panel: true,
      blurred: true,
      child: Material(
        type: MaterialType.transparency,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SizedBox(
              height: hudMinTouch,
              child: Row(
                children: [
                  const SizedBox(width: 12),
                  Icon(icon, size: 18, color: hudAmberBright),
                  const SizedBox(width: 8),
                  Expanded(
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      alignment: Alignment.centerLeft,
                      child: Semantics(
                        header: true,
                        child: Text(
                          title,
                          style: const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: hudTitanium,
                          ),
                        ),
                      ),
                    ),
                  ),
                  HudTouchTarget(
                    key: const Key('turn-popout-close'),
                    onTap: onClose,
                    semanticLabel: '$titleを閉じる',
                    child: const Icon(
                      Icons.close,
                      size: 20,
                      color: hudTitaniumSub,
                    ),
                  ),
                ],
              ),
            ),
            const Divider(height: 1, color: hudGlassBorder),
            Flexible(
              child: SingleChildScrollView(
                key: ValueKey('turn-panel-${popout.name}'),
                padding: const EdgeInsets.all(10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    ?header,
                    ...switch (popout) {
                      TurnHudPopout.doctrine => _doctrine(),
                      TurnHudPopout.balance => [..._balance(), _restart()],
                      TurnHudPopout.settings => [..._settings(), _restart()],
                      _ => _plot(),
                    },
                  ],
                ),
              ),
            ),
            if (footer case final footer?) ...[
              const Divider(height: 1, color: hudGlassBorder),
              footer,
            ],
          ],
        ),
      ),
    );
  }

  Widget _restart() => Padding(
    padding: const EdgeInsets.only(top: 20),
    child: OutlinedButton.icon(
      key: const Key('turn-restart'),
      onPressed: onRestart,
      icon: const Icon(Icons.restart_alt, size: 18),
      label: const Text('はじめからやり直す'),
    ),
  );

  List<Widget> _settings() => [
    ..._choice('メニューの大きさ', [
      for (final size in TurnHudSize.values)
        (
          'turn-hud-size-${size.name}',
          size.label,
          size == preferences.size,
          () => preferences.setSize(size),
        ),
    ]),
    const SizedBox(height: 12),
    ..._choice('メニューの位置', [
      for (final side in TurnHudSide.values)
        (
          'turn-hud-side-${side.name}',
          side.label,
          side == preferences.side,
          () => preferences.setSide(side),
        ),
    ]),
    const SizedBox(height: 8),
    _toggle(
      const Key('turn-hud-radial-toggle'),
      '箱庭タップでメニューを開く',
      'オフにすると、区画の詳細を開きます',
      preferences.radialMenuEnabled,
      preferences.setRadialMenuEnabled,
    ),
    _toggle(
      TurnCoachKeys.settingsCoachToggle,
      '操作ガイド（ルナ）を表示',
      '左下ルナの吹き出しと強調表示で初回操作を案内します',
      !preferences.coachTutorialDismissed,
      (value) => preferences.setCoachTutorialDismissed(!value),
    ),
    _toggle(
      const Key('turn-hud-future-toggle'),
      '将来の拡張枠を表示（開発予定）',
      null,
      preferences.showFutureSlots,
      preferences.setShowFutureSlots,
    ),
  ];

  Widget _toggle(
    Key key,
    String title,
    String? note,
    bool value,
    ValueChanged<bool> onChanged,
  ) => HudTouchTarget(
    key: key,
    onTap: () => onChanged(!value),
    toggled: value,
    semanticLabel: [title, ?note].join('。'),
    child: Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: TextStyle(
                  color: note == null ? hudSteelMuted : hudTitanium,
                ),
              ),
              if (note != null)
                Text(
                  note,
                  style: const TextStyle(fontSize: 12, color: hudSteelMuted),
                ),
            ],
          ),
        ),
        const SizedBox(width: 8),
        // The whole row is the control; the switch only shows its state.
        IgnorePointer(
          child: ExcludeFocus(
            child: Switch(value: value, onChanged: onChanged),
          ),
        ),
      ],
    ),
  );

  List<Widget> _choice(
    String title,
    List<(String, String, bool, VoidCallback)> options,
  ) => [
    Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
    const SizedBox(height: 6),
    Row(
      children: [
        for (final (index, (name, label, selected, onTap))
            in options.indexed) ...[
          if (index > 0) const SizedBox(width: 6),
          Expanded(
            child: HudTouchTarget(
              key: Key(name),
              onTap: onTap,
              selected: selected,
              semanticLabel: '$title、$label',
              child: HudCard(
                selected: selected,
                padding: const EdgeInsets.symmetric(vertical: 11),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    if (selected)
                      const Icon(Icons.check, size: 16, color: hudAmberBright),
                    Flexible(
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(label),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ],
    ),
  ];

  List<Widget> _plot() {
    final city = state.city.definition;
    final type = state.city.districts[selectedPlot];
    final before = current.plots[selectedPlot];
    final after = (forecast.after ?? current).plots[selectedPlot];
    final planned = state.plan.construction;
    final projection = forecast.projection;
    final isTarget = planned?.plotIndex == selectedPlot;
    // The city with this turn's doctrine but without a building.
    final base = TurnResolver.forecast(
      state,
      planWithConstruction(state.plan, null),
    ).report?.ledger;
    return [
      HudHeading(
        '${plotName(selectedPlot)}  ${terrainName(city, selectedPlot)}',
        type == null ? '空き地' : districtName(type),
      ),
      if (after != null)
        HudCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '${districtName(after.type)} '
                '${before == null || before.type != after.type ? formatMultiplier(after.outputPpm) : formatMultiplierChange(before.outputPpm, after.outputPpm)}',
                key: const Key('turn-plot-multiplier'),
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                ),
              ),
              if (isTarget && before != null)
                Text(
                  '建て替え前は${districtName(before.type)} '
                  '${formatMultiplier(before.outputPpm)}',
                ),
              const SizedBox(height: 6),
              if (after.effects.isEmpty)
                const Text('ドクトリンがないため、基本の倍率です')
              else
                for (final effect in after.effects)
                  _effectLine(effect, before, after.type),
              const SizedBox(height: 4),
              Text(specializationText(after)),
            ],
          ),
        ),
      if (planned != null && projection != null) ...[
        const SizedBox(height: 8),
        HudCard(
          selected: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '計画：${constructionText(planned, replaced: state.city.districts[planned.plotIndex])}',
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              Text('周囲への影響：${influenceText(projection)}'),
              for (final shortage in projection.report.ledger.shortages)
                HudOutcome(shortageText(shortage), tone: HudMetricTone.warning),
              const SizedBox(height: 6),
              OutlinedButton(
                key: const Key('turn-remove-construction'),
                onPressed: enabled
                    ? () => onPlan(planWithConstruction(state.plan, null))
                    : null,
                child: const Text('建設を計画から外す'),
              ),
            ],
          ),
        ),
      ],
      if (!state.isEnded) ...[
        const SizedBox(height: 12),
        Text(
          type == null ? 'ここに建てる地区' : '建て替える地区',
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        const Text(
          '矢印は、今回建てない場合 → 建てた場合の街の収支',
          style: TextStyle(fontSize: 12, color: hudSteelMuted),
        ),
        for (final candidate in TurnDistrictType.values)
          _districtOption(candidate, base),
      ],
    ];
  }

  Widget _effectLine(
    DoctrineEffect effect,
    PlotMultiplier? before,
    TurnDistrictType type,
  ) {
    final old = before?.type != type
        ? null
        : before!.effects.where((other) => other.id == effect.id).firstOrNull;
    final change = old == null || old.tier == effect.tier
        ? tierLabel(effect.tier)
        : '${tierLabel(old.tier)} → ${tierLabel(effect.tier)}';
    final notes = [
      if (effect.tier != DoctrineTier.none) formatBonus(effect.bonusPpm),
      ?missingText(effect, type),
    ];
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Text(
        '${doctrineName(effect.id)}  $change'
        '${notes.isEmpty ? '' : '（${notes.join('、')}）'}',
      ),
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
    return _OptionCard(
      icon: districtIcon(type),
      key: Key('turn-build-${type.name}'),
      selected: selected,
      onTap: enabled && after != null && !selected ? () => onPlan(plan) : null,
      title: [
        definition.name,
        if (after != null) formatMultiplier(after.outputPpm),
        if (selected) '計画中',
      ].join('  '),
      effects: [
        if (base != null && next != null) ...[
          for (final change in ledgerChanges(base, next))
            _ChangeChip(
              change.text,
              tone: change.isDeficit
                  ? HudMetricTone.warning
                  : change.isRise
                  ? HudMetricTone.positive
                  : HudMetricTone.neutral,
            ),
          if (shortagesText(next) case final text?)
            _ChangeChip(text, tone: HudMetricTone.warning)
          else if (base.shortages.isNotEmpty)
            const _ChangeChip('不足を解消', tone: HudMetricTone.positive),
        ],
      ],
      lines: after == null
          ? [issueText(preview.issue!)]
          : [
              '基本の生産：${baseOutputText(type, definition.outputOn(terrain))}',
              '基本の維持：${upkeepText(definition)}',
              if (before != null)
                '建て替え：${districtName(before.type)} '
                    '${formatMultiplier(before.outputPpm)} → '
                    '${definition.name} ${formatMultiplier(after.outputPpm)}',
            ],
    );
  }

  List<Widget> _doctrine() {
    final candidates = TurnResolver.doctrineCandidates(state);
    final next = state.scenario.doctrineTurns
        .where((turn) => turn > state.turn)
        .firstOrNull;
    return [
      if (candidates.isNotEmpty) ...[
        const HudHeading('ドクトリンを1つ選ぶ', '一度選ぶと、最後まで変えられません'),
        for (final id in candidates) _doctrineOption(id),
        if (state.plan.doctrineId == DoctrineId.compactCore) _centerPicker(),
        const SizedBox(height: 12),
      ],
      Text(
        '採用中のドクトリン',
        style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
      ),
      if (state.city.doctrines.isEmpty) const Text('まだありません'),
      for (final doctrine in state.city.doctrines) _ownedDoctrine(doctrine),
      const SizedBox(height: 8),
      if (next != null) Text('次に選べるのは$nextターン目です'),
      const Text('満額の地区が増えると効果が育ちます。途中の地区は数えません。'),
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
    return _OptionCard(
      icon: selected
          ? Icons.radio_button_checked
          : Icons.radio_button_unchecked,
      key: Key('turn-doctrine-${id.name}'),
      selected: selected,
      onTap: enabled && !selected ? () => onPlan(plan) : null,
      title: '${doctrineName(id)}${selected ? '  選択中' : ''}',
      lines: [
        doctrineCondition(id),
        doctrineBonusText(id),
        if (adopted == null || without == null)
          '中心を選ぶと、当てはまる地区と必要量がわかります'
        else ...[
          '今の計画では ${_countText(adopted.after, id)}',
          doctrineDemandText(without.ledger, adopted.report.ledger),
        ],
      ],
    );
  }

  Widget _centerPicker() {
    final center = state.plan.compactCenter;
    return HudCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            center == null
                ? '中心にする区画を地図で選んでください'
                : 'コンパクトの中心：${plotName(center)}',
          ),
          const SizedBox(height: 6),
          FilledButton(
            key: const Key('turn-set-center'),
            onPressed: enabled && center != selectedPlot
                ? () => onPlan(planWithCenter(state.plan, selectedPlot))
                : null,
            child: Text('${plotName(selectedPlot)}を中心にする'),
          ),
        ],
      ),
    );
  }

  Widget _ownedDoctrine(OwnedDoctrine doctrine) {
    final center = doctrine.centerPlot;
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: HudCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              '${doctrineName(doctrine.id)}（${doctrine.acquiredTurn}ターン目）',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            Text(doctrineCondition(doctrine.id)),
            Text(doctrineBonusText(doctrine.id)),
            if (center != null) Text('中心：${plotName(center)}'),
            Text(
              '${_countText(current, doctrine.id)}、'
              '効果の育ち${formatMultiplier(current.growthPpm[doctrine.id]!)}',
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _balance() {
    final report = forecast.report;
    if (report == null) {
      return [
        const HudHeading('今の街の収支', 'このまま続けた場合の1ターン分'),
        TurnLedgerView(ledger: TurnResolver.outlook(state.city)),
      ];
    }
    return [
      const HudHeading('このターンの見込み', '今の計画を確定した場合'),
      TurnLedgerView(ledger: report.ledger),
      const SizedBox(height: 14),
      const HudHeading('次のターンの見込み', 'その次に何も建てない場合'),
      TurnLedgerView(ledger: forecast.outlook!),
      const SizedBox(height: 14),
      TurnGoalView(forecast: forecast, state: state),
    ];
  }
}

class _OptionCard extends StatelessWidget {
  const _OptionCard({
    super.key,
    required this.icon,
    required this.title,
    required this.lines,
    required this.selected,
    required this.onTap,
    this.effects = const [],
  });
  final IconData icon;
  final String title;
  final List<String> lines;

  /// Shown first, because they are what options are compared by.
  final List<Widget> effects;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final color = selected
        ? hudAmberBright
        : onTap == null
        ? hudSteelMuted
        : hudTitanium;
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: MergeSemantics(
        child: Semantics(
          button: true,
          selected: selected,
          enabled: onTap != null,
          child: InkWell(
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 44),
              child: HudCard(
                selected: selected,
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 8,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        Icon(icon, size: 18, color: color),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            title,
                            style: TextStyle(
                              fontSize: 14,
                              fontWeight: FontWeight.w700,
                              color: color,
                            ),
                          ),
                        ),
                      ],
                    ),
                    if (effects.isNotEmpty)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Wrap(
                          spacing: 4,
                          runSpacing: 4,
                          children: effects,
                        ),
                      ),
                    for (final line in lines)
                      Text(
                        line,
                        style: const TextStyle(
                          fontSize: 12,
                          color: hudSteelMuted,
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// One changed figure. Its mark tells the same as its color.
class _ChangeChip extends StatelessWidget {
  const _ChangeChip(this.text, {required this.tone});
  final String text;
  final HudMetricTone tone;

  @override
  Widget build(BuildContext context) {
    final color = hudToneColor(tone);
    final style = TextStyle(
      fontSize: 12,
      height: 1.3,
      fontWeight: FontWeight.w700,
      color: color,
    );
    return DecoratedBox(
      decoration: BoxDecoration(
        color: switch (tone) {
          HudMetricTone.neutral => null,
          HudMetricTone.positive => hudEmeraldFill,
          HudMetricTone.warning => hudCoralFill,
        },
        border: Border.all(color: color.withValues(alpha: .4)),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (tone == HudMetricTone.warning)
              Icon(Icons.warning_amber_rounded, size: 14, color: color)
            else
              ExcludeSemantics(
                child: Text(
                  tone == HudMetricTone.positive ? '▲' : '▼',
                  style: style.copyWith(fontSize: 9),
                ),
              ),
            const SizedBox(width: 3),
            Flexible(child: Text(text, style: style)),
          ],
        ),
      ),
    );
  }
}
