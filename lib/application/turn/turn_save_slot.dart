/// The only save slots the turn-based game may open. They never overlap the
/// original game's `normal` and `development` slots.
const turnNormalSlot = 'turn_p1_normal';
const turnDevelopmentSlot = 'turn_p1_development';

String turnSaveSlot({required bool development}) =>
    development ? turnDevelopmentSlot : turnNormalSlot;
