import '../../domain/turn/turn_resolver.dart';
import '../../domain/game_content.dart';

/// Wording and number display only. Every value is computed by the domain.

/// Shows a thousandth-based amount in tenths, always rounded toward negative
/// infinity: 24,999 stays below 25.0 and -1 is still visibly negative.
String formatTenths(int amount) {
  final tenths = (amount - amount % 100) ~/ 100;
  final digits = tenths.abs();
  return '${tenths < 0 ? '−' : ''}${digits ~/ 10}.${digits % 10}';
}

String formatBalance(int amount) => amount == 0
    ? '±0.0'
    : amount > 0
    ? '＋${formatTenths(amount)}'
    : formatTenths(amount);

String formatPeople(int amount) => '${formatTenths(amount)}万人';

/// Shortages round up, so that a real shortage never reads as 0.0.
String formatShortage(int amount) => formatTenths(amount + 99);

String formatMultiplier(int ppm, {int digits = 1}) {
  final unit = digits == 1 ? 100000 : 10000;
  final base = digits == 1 ? 10 : 100;
  final scaled = (ppm + unit ~/ 2) ~/ unit;
  return '×${scaled ~/ base}.${'${scaled % base}'.padLeft(digits, '0')}';
}

/// Two digits are used only when one would hide an actual difference.
String formatMultiplierChange(int before, int after) {
  if (before == after) return formatMultiplier(after);
  final short = (formatMultiplier(before), formatMultiplier(after));
  if (short.$1 != short.$2) return '${short.$1} → ${short.$2}';
  return '${formatMultiplier(before, digits: 2)} → '
      '${formatMultiplier(after, digits: 2)}';
}

/// A bonus added to the base multiplier, e.g. ＋0.44.
String formatBonus(int ppm) =>
    '＋${formatMultiplier(ppm, digits: 2).substring(1)}';

String formatPercent(int ppm) => '${ppm ~/ 10000}%';

/// How long a shrinking stock lasts; null when it is not shrinking.
String? formatTurnsLeft(int stock, int balance) =>
    balance >= 0 ? null : 'あと${stock ~/ -balance}ターン分';

String plotName(int index) => '区画${index + 1}';
String terrainName(CityDefinition city, int index) =>
    GameContent.terrainNames[city.terrainAt(index)]!;
String districtName(TurnDistrictType type) =>
    TurnGameContent.districts[type]!.name;
String doctrineName(DoctrineId id) => TurnGameContent.doctrines[id]!.name;

String tierName(DoctrineTier tier) => switch (tier) {
  DoctrineTier.full => '満額',
  DoctrineTier.partial => '途中',
  DoctrineTier.none => '不成立',
};
String tierSymbol(DoctrineTier tier) => switch (tier) {
  DoctrineTier.full => '◎',
  DoctrineTier.partial => '△',
  DoctrineTier.none => '－',
};
String tierLabel(DoctrineTier tier) => tier == DoctrineTier.none
    ? tierSymbol(tier)
    : '${tierSymbol(tier)} ${tierName(tier)}';

String doctrineCondition(DoctrineId id) {
  final definition = TurnGameContent.doctrines[id]!;
  final full = definition.fullAt;
  final partial = definition.partialAt;
  return switch (id) {
    DoctrineId.zoning => '同じ種類の地区が$full区画以上となり合うと満額、$partial区画で途中',
    DoctrineId.mixedUse => '違う種類の地区が$full種類以上となり合うと満額、$partial種類で途中',
    DoctrineId.greenBelt => 'となりの空き地が$full区画以上で満額、$partial区画で途中',
    DoctrineId.pipeline =>
      '前の工程の地区が$full区画以上となり合うと満額、$partial区画で途中。'
          '採氷と発電は居住・温室の、発電は採氷・工房の前の工程です',
    DoctrineId.geoFit => 'となりの同じ地形が$full区画以上で満額、$partial区画で途中',
    DoctrineId.compactCore => '選んだ中心の区画と、そのとなりが満額',
    DoctrineId.corridor => '地区が一直線に$full区画以上並ぶと満額、$partial区画で途中',
  };
}

/// Both sides of a doctrine: the choice cannot be undone, so the rise in
/// consumption is always written next to the bonus.
String doctrineBonusText(DoctrineId id) {
  final bonus = formatBonus(TurnGameContent.doctrines[id]!.fullBonusPpm);
  final share = DoctrineEvaluator.consumptionSharePpm(id);
  return share == TurnGameContent.ppmScale
      ? '満額で倍率$bonus。電力・働き手・機材の消費も、生産と同じ割合で増えます'
      : '満額で倍率$bonus。電力・働き手・機材の消費の伸びは、'
            '増産分の${formatPercent(share)}に抑えられます';
}

/// How the plan's needs change once a doctrine is added to it.
String doctrineDemandText(TurnLedger without, TurnLedger adopted) =>
    '必要量：働き手 ${formatTenths(without.workersRequired)} → '
    '${formatPeople(adopted.workersRequired)}'
    '（住民 ${formatPeople(adopted.residentsBefore)}）、'
    '電力 ${formatTenths(without.powerDemand)} → '
    '${formatTenths(adopted.powerDemand)}';

/// One figure of the city without and with a building. Both sides come from
/// the domain as they are; only their order is compared here.
class LedgerChange {
  const LedgerChange._(this.label, this.from, this.to, this.before, this.after);
  final String label, before, after;
  final int from, to;

  bool get isRise => to > from;

  /// A shrinking stock or missing power, as in the status strip.
  bool get isDeficit => to < 0;

  String get text => '$label $before → $after';
}

/// What a building changes for the whole city, leaving out equal figures.
List<LedgerChange> ledgerChanges(TurnLedger base, TurnLedger next) {
  LedgerChange change(
    String label,
    int from,
    int to, [
    String Function(int) format = formatBalance,
  ]) => LedgerChange._(label, from, to, format(from), format(to));
  return [
    change(
      '定員',
      base.capacity,
      next.capacity,
      (amount) => '${formatTenths(amount)}万',
    ),
    change('水', base.waterBalance, next.waterBalance),
    change('食料', base.foodBalance, next.foodBalance),
    change('機材', base.equipmentBalance, next.equipmentBalance),
    change('電力', base.powerBalance, next.powerBalance),
  ].where((change) => change.before != change.after).toList();
}

String shortageName(TurnShortageKind kind) => switch (kind) {
  TurnShortageKind.workers => '働き手',
  TurnShortageKind.power => '電力',
  TurnShortageKind.water => '水',
  TurnShortageKind.food => '食料',
  TurnShortageKind.equipment => '機材',
};

/// Which supplies fall short; null when none does.
String? shortagesText(TurnLedger ledger) {
  final shortages = ledger.shortages;
  if (shortages.isEmpty) return null;
  return '${shortages.map((shortage) => shortageName(shortage.kind)).join('・')}'
      'が不足';
}

/// The reason as written by the storage, which may tell how to solve it.
String errorText(Object error) =>
    error is FormatException ? error.message : '$error';

/// What this district still lacks for the full bonus.
String? missingText(DoctrineEffect effect, TurnDistrictType type) {
  final missing = effect.missingForFull;
  if (missing == 0) return null;
  if (effect.id == DoctrineId.pipeline &&
      TurnGameContent.districts[type]!.upstream.isEmpty) {
    return '${districtName(type)}には前の工程がありません';
  }
  return switch (effect.id) {
    DoctrineId.zoning => 'あと$missing地区で満額',
    DoctrineId.mixedUse => 'あと$missing種類で満額',
    DoctrineId.greenBelt => '空き地があと$missing区画で満額',
    DoctrineId.pipeline => '前の工程があと$missing地区で満額',
    DoctrineId.geoFit => '同じ地形が$missing区画足りません',
    DoctrineId.compactCore => '中心から離れています',
    DoctrineId.corridor => '直線にあと$missing地区で満額',
  };
}

String specializationText(PlotMultiplier multiplier) {
  final count = multiplier.specializationCount;
  const start = TurnGameContent.specializationStartsAt;
  if (!multiplier.isSpecialized) return '特化インフラ  $count地区（$start地区で発動）';
  final bonus = DoctrineEvaluator.specializationFor(count);
  return '特化インフラ  $count地区で発動中'
      '（生産＋${formatPercent(bonus.outputBonusPpm)}、'
      '働き手・機材−${formatPercent(bonus.upkeepReductionPpm)}）';
}

String issueText(TurnPlanIssue issue) => switch (issue) {
  TurnPlanIssue.gameEnded =>
    '試作の${TurnGameContent.scenario.lastTurn - TurnGameContent.scenario.firstTurn + 1}ターンは終わりました',
  TurnPlanIssue.plotOutOfRange => 'この区画は選べません',
  TurnPlanIssue.terrainNotAllowed => '氷層か鉱床にだけ建てられます',
  TurnPlanIssue.districtLimitReached =>
    '地区は${TurnGameContent.scenario.districtLimit}までです。建て替えはできます',
  TurnPlanIssue.sameDistrictType => 'すでに同じ地区があります',
  TurnPlanIssue.doctrineNotOffered => 'このドクトリンは今回選べません',
  TurnPlanIssue.compactCenterInvalid => '中心の区画を選び直してください',
  TurnPlanIssue.doctrineRequired => 'ドクトリンを1つ選んでください',
  TurnPlanIssue.compactCenterRequired => 'コンパクトの中心にする区画を選んでください',
};

/// Cause and effect in one sentence.
String shortageText(TurnShortage shortage) {
  final amount = formatShortage(shortage.amount);
  final rate = formatPercent(shortage.ratePpm);
  return switch (shortage.kind) {
    TurnShortageKind.workers => '働き手が$amount万人足りず、採氷・温室・工房・発電の生産は$rateです',
    TurnShortageKind.power => '電力が$amount足りず、採氷・温室・工房の生産は$rateです',
    TurnShortageKind.water =>
      shortage.ratePpm < TurnGameContent.ppmScale
          ? '水が$amount足りず、温室の収穫は$rateです'
          : '水が$amount足りません',
    TurnShortageKind.food => '食料が$amount足りず、新しい入居が止まります',
    TurnShortageKind.equipment => '機材が$amount足りず、維持が滞っています（生産は変わりません）',
  };
}

String goalGapText(TurnGoalGap gap) => switch (gap) {
  TurnGoalGap.residents =>
    '住民が${formatPeople(TurnGameContent.scenario.goalResidents)}に届いていません',
  TurnGoalGap.water => '水の収支が赤字です',
  TurnGoalGap.food => '食料の収支が赤字です',
  TurnGoalGap.equipment => '機材の収支が赤字です',
  TurnGoalGap.power => '電力の収支が赤字です',
};

String get goalText =>
    '住民${formatPeople(TurnGameContent.scenario.goalResidents)}以上で、'
    '水・食料・機材・電力の収支がすべて0以上';

/// Building nothing is stated explicitly rather than left blank.
String constructionText(
  TurnConstruction? construction, {
  required TurnDistrictType? replaced,
}) {
  if (construction == null) return '今回は建設しない';
  final place = plotName(construction.plotIndex);
  final name = districtName(construction.type);
  return replaced == null
      ? '$placeに$nameを新設'
      : '$placeの${districtName(replaced)}を$nameへ建て替え';
}

String? doctrinePlanText(TurnPlan plan) {
  final id = plan.doctrineId;
  if (id == null) return null;
  final center = plan.compactCenter;
  return '${doctrineName(id)}を採用${center == null ? '' : '（中心は${plotName(center)}）'}';
}

/// What one district contributes before any multiplier.
String baseOutputText(TurnDistrictType type, int output) => switch (type) {
  TurnDistrictType.residence => '定員 ${formatPeople(output)}',
  TurnDistrictType.iceMine => '水 ${formatTenths(output)}',
  TurnDistrictType.greenhouse => '食料 ${formatTenths(output)}',
  TurnDistrictType.workshop => '機材 ${formatTenths(output)}',
  TurnDistrictType.powerPlant => '電力 ${formatTenths(output)}',
};

String formatFine(int amount) =>
    '${amount ~/ 1000}.${'${amount % 1000 ~/ 10}'.padLeft(2, '0')}';

String upkeepText(TurnDistrictDefinition definition) => [
  if (definition.workers > 0) '働き手 ${formatFine(definition.workers)}万人',
  if (definition.powerDemand > 0) '電力 ${formatTenths(definition.powerDemand)}',
  '機材 ${formatTenths(definition.equipmentUpkeep)}',
].join('・');

/// How the plan affects districts other than the one being built.
String influenceText(TurnProjection projection) {
  final target = projection.report.plan.construction?.plotIndex;
  final up = <String>[], down = <String>[];
  for (final plot in projection.changedPlots) {
    final before = projection.before.plots[plot]?.outputPpm;
    if (plot == target || before == null) continue;
    (projection.after.plots[plot]!.outputPpm > before ? up : down).add(
      plotName(plot),
    );
  }
  if (up.isEmpty && down.isEmpty) return 'ほかの地区の倍率は変わりません';
  return [
    if (up.isNotEmpty) '${up.length}区画が上昇（${up.join('・')}）',
    if (down.isNotEmpty) '${down.length}区画が低下（${down.join('・')}）',
  ].join('、');
}

/// Luna's account of a finished turn. It only restates the stored report.
String reportText(TurnReport report, {required bool goalFirstMet}) {
  final ledger = report.ledger;
  String stock(String name, int before, int after) =>
      '$name ${formatTenths(before)} → ${formatTenths(after)}';
  return [
    if (report.plan.construction == null)
      '今回は建設しませんでした。'
    else
      '${constructionText(report.plan.construction, replaced: report.replacedType)}'
          'しました。',
    if (doctrinePlanText(report.plan) case final doctrine?) '$doctrineしました。',
    '住民 ${formatPeople(ledger.residentsBefore)} → '
        '${formatPeople(ledger.residentsAfter)}'
        '（定員 ${formatPeople(ledger.capacity)}）',
    [
      stock('水', ledger.stocksBefore.water, ledger.stocksAfter.water),
      stock('食料', ledger.stocksBefore.food, ledger.stocksAfter.food),
      stock('機材', ledger.stocksBefore.equipment, ledger.stocksAfter.equipment),
      '電力の収支 ${formatBalance(ledger.powerBalance)}',
    ].join('／'),
    if (ledger.shortages.isEmpty)
      '不足はありませんでした。'
    else
      for (final shortage in ledger.shortages) '${shortageText(shortage)}。',
    if (goalFirstMet)
      '試作目標を初めて満たしました。残りのターンも街づくりを続けられます。'
    else if (report.goalMet)
      '試作目標を満たした状態です。',
  ].join('\n');
}

String resultText(TurnGameState state, List<TurnGoalGap> gaps) {
  final met = state.goalFirstMetTurn;
  return [
    if (met != null) '試作目標は、$metターン目に初めて満たしました。' else '試作目標には届きませんでした。',
    '最後の街は、住民${formatPeople(state.city.residents)}、'
        '地区${state.city.districts.length}か所です。',
    if (gaps.isEmpty)
      '今の街も、試作目標を満たしています。'
    else
      '今の街で足りないところ：${gaps.map(goalGapText).join('、')}。',
    'お疲れさまでした、指揮官。',
  ].join('\n');
}
