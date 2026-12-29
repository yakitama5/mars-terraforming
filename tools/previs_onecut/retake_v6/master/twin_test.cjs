const twinCrop = require('./twin_crop.js')
const assert = require('node:assert');

// 1. 中央
assert.deepStrictEqual(twinCrop(200, 100, [50, 50, 40, 20]), [
  [30, 40, 40, 20, 0, 0, 40, 20],
  [130, 40, 40, 20, 40, 0, 40, 20],
]);

// 2. 小数の中心を四捨五入 (30.5 -> 31, 40.4 -> 40)
assert.deepStrictEqual(twinCrop(200, 100, [50.5, 50.4, 40, 20]), [
  [31, 40, 40, 20, 0, 0, 40, 20],
  [131, 40, 40, 20, 40, 0, 40, 20],
]);

// 3. 奇数サイズ (29.5 -> 30, 39.5 -> 40)
assert.deepStrictEqual(twinCrop(200, 100, [50, 50, 41, 21]), [
  [30, 40, 41, 21, 0, 0, 41, 21],
  [130, 40, 41, 21, 41, 0, 41, 21],
]);

// 4. 左上端でクランプ
assert.deepStrictEqual(twinCrop(200, 100, [0, 0, 40, 20]), [
  [0, 0, 40, 20, 0, 0, 40, 20],
  [100, 0, 40, 20, 40, 0, 40, 20],
]);

// 5. 右下端でクランプ
assert.deepStrictEqual(twinCrop(200, 100, [100, 100, 40, 20]), [
  [60, 80, 40, 20, 0, 0, 40, 20],
  [160, 80, 40, 20, 40, 0, 40, 20],
]);

// 6. 片側全体と同じサイズ
assert.deepStrictEqual(twinCrop(200, 100, [10, 90, 100, 100]), [
  [0, 0, 100, 100, 0, 0, 100, 100],
  [100, 0, 100, 100, 100, 0, 100, 100],
]);

// 7. 奇数のwidth
assert.throws(() => twinCrop(201, 100, [50, 50, 40, 20]), RangeError);

// 8. 領域が片側の幅を超える
assert.throws(() => twinCrop(200, 100, [50, 50, 101, 20]), RangeError);

// 9. 有限でない中心
assert.throws(() => twinCrop(200, 100, [NaN, 50, 40, 20]), RangeError);

// 10. サイズが正の整数でない
assert.throws(() => twinCrop(200, 100, [50, 50, 40, 0]), RangeError);

console.log('all 10 tests passed');
