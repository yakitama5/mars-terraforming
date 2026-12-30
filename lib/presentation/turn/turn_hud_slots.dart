import 'package:flutter/material.dart';

import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';

enum TurnHudPopout { none, plot, doctrine, balance }

/// Later features take a slot here instead of a new place on the screen.
enum HudFeaturePhase { m1, m2Future }

enum HudNavSlotId {
  plot,
  doctrine,
  balance,
  research,
  diplomacy,
  transport,
  planets,
}

enum HudBadgeTone { emerald, amber, coral }

class HudNavSlot {
  const HudNavSlot({
    required this.id,
    required this.icon,
    required this.activeIcon,
    required this.label,
    required this.shortLabel,
    required this.semanticLabel,
    this.phase = HudFeaturePhase.m1,
    this.keyName,
    this.badgeText,
    this.badgeTone,
    this.badgeDescription,
  });

  final HudNavSlotId id;
  final IconData icon, activeIcon;
  final String label, shortLabel, semanticLabel;
  final HudFeaturePhase phase;
  final String? keyName;

  /// An empty text is shown as a dot. [badgeDescription] is read aloud.
  final String? badgeText;
  final HudBadgeTone? badgeTone;
  final String? badgeDescription;

  HudNavSlot withBadge(String text, HudBadgeTone tone, String description) =>
      HudNavSlot(
        id: id,
        icon: icon,
        activeIcon: activeIcon,
        label: label,
        shortLabel: shortLabel,
        semanticLabel: semanticLabel,
        phase: phase,
        keyName: keyName,
        badgeText: text,
        badgeTone: tone,
        badgeDescription: description,
      );
}

const _navSlots = [
  HudNavSlot(
    id: HudNavSlotId.plot,
    icon: Icons.apartment_outlined,
    activeIcon: Icons.apartment_rounded,
    label: '区画',
    shortLabel: '区画',
    semanticLabel: '区画と建設',
    keyName: 'turn-tab-plot',
  ),
  HudNavSlot(
    id: HudNavSlotId.doctrine,
    icon: Icons.auto_awesome_outlined,
    activeIcon: Icons.auto_awesome,
    label: 'ドクトリン',
    shortLabel: '方針',
    semanticLabel: '開発ドクトリン',
    keyName: 'turn-tab-doctrine',
  ),
  HudNavSlot(
    id: HudNavSlotId.balance,
    icon: Icons.analytics_outlined,
    activeIcon: Icons.analytics,
    label: '収支と目標',
    shortLabel: '収支',
    semanticLabel: '収支・備蓄・目標',
    keyName: 'turn-tab-balance',
  ),
];

/// Never shown unless the player asks for a preview of the reserved places.
const futureNavSlots = [
  HudNavSlot(
    id: HudNavSlotId.research,
    icon: Icons.account_tree_outlined,
    activeIcon: Icons.account_tree,
    label: '研究ツリー',
    shortLabel: '研究',
    semanticLabel: '研究ツリー',
    phase: HudFeaturePhase.m2Future,
    keyName: 'turn-future-research',
  ),
  HudNavSlot(
    id: HudNavSlotId.diplomacy,
    icon: Icons.handshake_outlined,
    activeIcon: Icons.handshake,
    label: '契約・外交',
    shortLabel: '外交',
    semanticLabel: '契約・外交',
    phase: HudFeaturePhase.m2Future,
    keyName: 'turn-future-diplomacy',
  ),
  HudNavSlot(
    id: HudNavSlotId.transport,
    icon: Icons.rocket_launch_outlined,
    activeIcon: Icons.rocket_launch,
    label: '輸送・発射窓',
    shortLabel: '輸送',
    semanticLabel: '輸送・発射窓',
    phase: HudFeaturePhase.m2Future,
    keyName: 'turn-future-transport',
  ),
  HudNavSlot(
    id: HudNavSlotId.planets,
    icon: Icons.public_outlined,
    activeIcon: Icons.public,
    label: '惑星切替',
    shortLabel: '惑星',
    semanticLabel: '惑星切替',
    phase: HudFeaturePhase.m2Future,
    keyName: 'turn-future-planets',
  ),
];

/// Every place on the rail, in order.
List<HudNavSlot> hudNavSlots({required bool includeFuture}) => [
  ..._navSlots,
  if (includeFuture) ...futureNavSlots,
];

/// The rail for one state, including what needs the player's attention.
List<HudNavSlot> turnNavSlots(
  TurnGameState state,
  TurnPlanIssue? issue,
  TurnLedger ledger,
) => [
  for (final slot in _navSlots)
    switch (slot.id) {
      HudNavSlotId.plot when state.plan.construction != null => slot.withBadge(
        '',
        HudBadgeTone.emerald,
        '建設の計画あり',
      ),
      HudNavSlotId.doctrine
          when !state.isEnded && (issue?.isIncomplete ?? false) =>
        slot.withBadge('!', HudBadgeTone.amber, '要選択。${issueText(issue!)}'),
      HudNavSlotId.balance when ledger.shortages.isNotEmpty => slot.withBadge(
        '!',
        HudBadgeTone.coral,
        '不足の警告あり',
      ),
      _ => slot,
    },
];

enum HudTopBadgeSlotId {
  turn,
  goal,
  residents,
  idleResidents,
  water,
  food,
  equipment,
  power,
  funds,
  launchWindow,
  rivals,
  atmosphere,
}

class HudTopBadgeSlot {
  const HudTopBadgeSlot({
    required this.id,
    required this.icon,
    required this.label,
    required this.value,
    required this.compactValue,
    this.deltaText,
    this.note,
    this.tone = HudMetricTone.neutral,
    this.phase = HudFeaturePhase.m1,
    this.semanticsLabel,
  });

  final HudTopBadgeSlotId id;
  final IconData icon;
  final String label, value;

  /// The figure alone, for the folded status strip beside its icon.
  final String compactValue;
  final String? deltaText, note;

  /// Colors the figure; the spoken label and the details also put it in words.
  final HudMetricTone tone;
  final HudFeaturePhase phase;
  final String? semanticsLabel;

  String get spokenLabel =>
      semanticsLabel ?? [label, value, ?deltaText, ?note].join('、');
}

const futureTopBadges = [
  HudTopBadgeSlot(
    id: HudTopBadgeSlotId.funds,
    icon: Icons.payments_outlined,
    label: '資金',
    value: '—',
    compactValue: '—',
    phase: HudFeaturePhase.m2Future,
  ),
  HudTopBadgeSlot(
    id: HudTopBadgeSlotId.launchWindow,
    icon: Icons.event_outlined,
    label: '発射窓',
    value: '—',
    compactValue: '—',
    phase: HudFeaturePhase.m2Future,
  ),
  HudTopBadgeSlot(
    id: HudTopBadgeSlotId.rivals,
    icon: Icons.flag_circle_outlined,
    label: 'ライバル',
    value: '—',
    compactValue: '—',
    phase: HudFeaturePhase.m2Future,
  ),
  HudTopBadgeSlot(
    id: HudTopBadgeSlotId.atmosphere,
    icon: Icons.cloud_outlined,
    label: '大気',
    value: '—',
    compactValue: '—',
    phase: HudFeaturePhase.m2Future,
  ),
];

/// Turn and goal, the first figures of the strip. They scroll with the rest.
List<HudTopBadgeSlot> turnProgressBadges(TurnGameState state) {
  final scenario = state.scenario;
  final met = state.goalFirstMetTurn;
  final turns = scenario.lastTurn - scenario.firstTurn + 1;
  final left = scenario.endedTurn - state.turn;
  return [
    HudTopBadgeSlot(
      id: HudTopBadgeSlotId.turn,
      icon: Icons.schedule_outlined,
      label: state.isEnded ? '全${turns}T' : '残$left',
      value: state.isEnded ? '終了' : 'T${state.turn}',
      compactValue: state.isEnded
          ? '終了'
          : 'T${state.turn}/${scenario.lastTurn}',
      semanticsLabel: state.isEnded
          ? '全$turnsターン終了'
          : '${state.turn}ターン目、残り$leftターン',
    ),
    HudTopBadgeSlot(
      id: HudTopBadgeSlotId.goal,
      icon: met == null ? Icons.outlined_flag : Icons.flag_rounded,
      label: '目標',
      value: met == null ? _people(scenario.goalResidents) : '達成 ✓',
      compactValue: met == null ? _people(scenario.goalResidents) : '✓',
      tone: met == null ? HudMetricTone.neutral : HudMetricTone.positive,
      semanticsLabel: '試作目標、$goalText、${met == null ? '未達' : '$metターン目に達成'}',
    ),
  ];
}

/// Residents, stocks and power exactly as the domain calculated them.
List<HudTopBadgeSlot> turnStatusBadges(TurnGameState state, TurnLedger ledger) {
  final stocks = state.city.stocks;
  final workersShort = ledger.shortages.any(
    (shortage) => shortage.kind == TurnShortageKind.workers,
  );
  HudTopBadgeSlot stock(
    HudTopBadgeSlotId id,
    IconData icon,
    String label,
    int amount,
    int balance,
  ) => HudTopBadgeSlot(
    id: id,
    icon: icon,
    label: label,
    value: formatTenths(amount),
    compactValue: formatTenths(amount),
    deltaText: formatBalance(balance),
    note: formatTurnsLeft(amount, balance),
    tone: _tone(balance),
    semanticsLabel: [
      label,
      '備蓄${formatTenths(amount)}',
      '収支${formatBalance(balance)}',
      ?formatTurnsLeft(amount, balance),
    ].join('、'),
  );
  return [
    HudTopBadgeSlot(
      id: HudTopBadgeSlotId.residents,
      icon: Icons.people_outline,
      label: '住民',
      value: _people(state.city.residents),
      compactValue: _people(state.city.residents),
      note: '定員${_people(ledger.capacity)}',
      semanticsLabel:
          '住民、${formatPeople(state.city.residents)}、'
          '定員${formatPeople(ledger.capacity)}',
    ),
    HudTopBadgeSlot(
      id: HudTopBadgeSlotId.idleResidents,
      icon: Icons.engineering_outlined,
      label: '空住民',
      value: _people(ledger.idleResidents),
      compactValue: _people(ledger.idleResidents),
      tone: workersShort ? HudMetricTone.warning : HudMetricTone.neutral,
      semanticsLabel:
          '手の空いた住民、${formatPeople(ledger.idleResidents)}'
          '${workersShort ? '、働き手が不足' : ''}',
    ),
    stock(
      HudTopBadgeSlotId.water,
      Icons.water_drop_outlined,
      '水',
      stocks.water,
      ledger.waterBalance,
    ),
    stock(
      HudTopBadgeSlotId.food,
      Icons.eco_outlined,
      '食料',
      stocks.food,
      ledger.foodBalance,
    ),
    stock(
      HudTopBadgeSlotId.equipment,
      Icons.precision_manufacturing_outlined,
      '機材',
      stocks.equipment,
      ledger.equipmentBalance,
    ),
    HudTopBadgeSlot(
      id: HudTopBadgeSlotId.power,
      icon: Icons.bolt_outlined,
      label: '電力',
      value: formatTenths(ledger.powerGenerated),
      compactValue: formatTenths(ledger.powerGenerated),
      deltaText: formatBalance(ledger.powerBalance),
      note: ledger.powerBalance < 0 ? '不足' : null,
      tone: _tone(ledger.powerBalance),
      semanticsLabel:
          '電力、発電${formatTenths(ledger.powerGenerated)}、'
          '必要${formatTenths(ledger.powerDemand)}、'
          '収支${formatBalance(ledger.powerBalance)}'
          '${ledger.powerBalance < 0 ? '、不足' : ''}',
    ),
  ];
}

HudMetricTone _tone(int balance) => balance < 0
    ? HudMetricTone.warning
    : balance > 0
    ? HudMetricTone.positive
    : HudMetricTone.neutral;

String _people(int amount) => '${formatTenths(amount)}万';

IconData districtIcon(TurnDistrictType type) => switch (type) {
  TurnDistrictType.residence => Icons.home_work_outlined,
  TurnDistrictType.iceMine => Icons.ac_unit_outlined,
  TurnDistrictType.greenhouse => Icons.eco_outlined,
  TurnDistrictType.workshop => Icons.precision_manufacturing_outlined,
  TurnDistrictType.powerPlant => Icons.bolt_outlined,
};

String districtShortName(TurnDistrictType type) =>
    districtName(type).replaceAll('地区', '');

/// The doctrine choice of this turn survives a change of construction.
TurnPlan planWithConstruction(TurnPlan plan, TurnConstruction? construction) =>
    TurnPlan(
      construction: construction,
      doctrineId: plan.doctrineId,
      compactCenter: plan.compactCenter,
    );

/// The construction of this turn survives a change of the compact center.
TurnPlan planWithCenter(TurnPlan plan, int center) => TurnPlan(
  construction: plan.construction,
  doctrineId: DoctrineId.compactCore,
  compactCenter: center,
);
