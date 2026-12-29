'use strict';

function makeFrameNav(rows, index) {
  if (!Array.isArray(rows)) throw new TypeError('rows must be an array');
  if (!Number.isInteger(index) || index < 0 || index >= rows.length) {
    throw new RangeError('index is out of range');
  }
  const members = new Map(); // group名 -> 元配列の添字(昇順)。Mapは初出順を保持
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (!r || !Number.isSafeInteger(r.k) || typeof r.group !== 'string') {
      throw new TypeError(`rows[${i}] must be {k: integer, group: string}`);
    }
    if (members.has(r.group)) members.get(r.group).push(i);
    else members.set(r.group, [i]);
  }
  const { k: now, group: active } = rows[index];
  // 完全な同点では先に見つけた(=添字が若い)方を残す
  const closer = (best, i) => {
    const d = Math.abs(rows[i].k - now) - Math.abs(rows[best].k - now);
    return d < 0 || (d === 0 && rows[i].k < rows[best].k) ? i : best;
  };
  const groups = Array.from(members, ([name, ids]) => ({
    name,
    count: ids.length,
    nearest: name === active ? index : ids.reduce(closer),
  }));
  const own = members.get(active);
  const pos = own.indexOf(index);
  return {
    groups,
    prev: pos > 0 ? own[pos - 1] : null,
    next: pos < own.length - 1 ? own[pos + 1] : null,
    ordinal: pos + 1,
    count: own.length,
    active,
  };
}
if (typeof module !== 'undefined') module.exports = makeFrameNav;
