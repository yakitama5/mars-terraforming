'use strict';
const makeFrameNav = require('./frame_nav.js');
// テスト: Nodeでのみ実行
if (typeof window === 'undefined' && typeof require === 'function') {
  const assert = require('node:assert/strict');
  const mk = (...a) => a.map(([k, group]) => ({ k, group }));
  const rows = mk([5, 'A'], [3, 'B'], [7, 'B'], [1, 'A'], [3, 'B'], [5, 'A']);
  // 1. 先頭 + 同点(3と7は等距離→早い3、重複する3は若い添字1)
  assert.deepEqual(makeFrameNav(rows, 0), {
    groups: [{ name: 'A', count: 3, nearest: 0 }, { name: 'B', count: 3, nearest: 1 }],
    prev: null, next: 3, ordinal: 1, count: 3, active: 'A',
  });
  // 2. 末尾 + 現グループは同時刻重複があっても現index
  const last = makeFrameNav(rows, 5);
  assert.deepEqual([last.prev, last.next, last.ordinal, last.groups[0].nearest], [3, null, 3, 5]);
  // 3. 前後は時刻順ではなく元配列順
  const mid = makeFrameNav(rows, 3);
  assert.deepEqual([mid.prev, mid.next, mid.ordinal], [0, 5, 2]);
  // 4. 現グループが先頭でなくてもgroupsは初出順
  assert.deepEqual(makeFrameNav(rows, 2).groups.map((g) => [g.name, g.nearest]), [['A', 0], ['B', 2]]);
  // 5. 同点では添字より時刻の早さを優先(負の時刻も可)
  assert.equal(makeFrameNav(mk([0, 'X'], [2, 'Y'], [-2, 'Y']), 0).groups[1].nearest, 2);
  // 6. 1枚だけ
  assert.deepEqual(makeFrameNav(mk([9, 'S']), 0), {
    groups: [{ name: 'S', count: 1, nearest: 0 }],
    prev: null, next: null, ordinal: 1, count: 1, active: 'S',
  });
  // 7. 全groupが空文字
  assert.deepEqual(makeFrameNav(mk([2, ''], [1, ''], [2, '']), 1), {
    groups: [{ name: '', count: 3, nearest: 1 }], prev: 0, next: 2, ordinal: 2, count: 3, active: '',
  });
  // 8. 凍結した入力でも動作(配列・要素を変更しない)
  const frozen = Object.freeze(rows.map((r) => Object.freeze({ ...r })));
  assert.deepEqual(makeFrameNav(frozen, 4), makeFrameNav(rows, 4));
  // 9. 不正なindex / 空配列
  for (const i of [-1, 6, 1.5, NaN, '0', undefined]) assert.throws(() => makeFrameNav(rows, i), RangeError);
  assert.throws(() => makeFrameNav([], 0), RangeError);
  // 10. 不正なrows
  for (const bad of [null, {}, [null], mk([1.5, 'A']), mk(['1', 'A']), mk([1, null])]) {
    assert.throws(() => makeFrameNav(bad, 0), TypeError);
  }
  console.log('all tests passed');
}
