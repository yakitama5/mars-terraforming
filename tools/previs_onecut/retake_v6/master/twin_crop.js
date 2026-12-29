// 左右同じ画素で比較する。Claude Code Opus 5.6 が担当。
function twinCrop(width, height, box) {
  const isPosInt = (n) => Number.isSafeInteger(n) && n > 0;

  if (!isPosInt(width) || width % 2 !== 0) {
    throw new RangeError('width must be a positive even integer');
  }
  if (!isPosInt(height)) {
    throw new RangeError('height must be a positive integer');
  }
  if (!Array.isArray(box) || box.length !== 4) {
    throw new RangeError('box must be [centerX, centerY, w, h]');
  }

  const [cx, cy, w, h] = box;
  if (!Number.isFinite(cx) || !Number.isFinite(cy)) {
    throw new RangeError('box center must be finite numbers');
  }
  if (!isPosInt(w) || !isPosInt(h)) {
    throw new RangeError('box size must be positive integers');
  }

  const half = width / 2;
  // 片側の画像より大きい領域は、等倍では切り出せず拡大が必要になるため拒否
  if (w > half || h > height) {
    throw new RangeError('box exceeds the size of one half image');
  }

  // 左上座標を四捨五入し、サイズを保ったまま画像内へ収める
  // (中心が画像外でも有限値ならクランプする)
  const place = (center, size, limit) =>
    Math.min(Math.max(0, Math.round(center - size / 2)), limit - size);

  const x = place(cx, w, half);
  const y = place(cy, h, height);

  return [
    [x, y, w, h, 0, 0, w, h],
    [x + half, y, w, h, w, 0, w, h],
  ];
}

if (typeof module !== 'undefined' && module.exports) module.exports = twinCrop
