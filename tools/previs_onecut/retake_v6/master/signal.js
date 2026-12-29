/* Claude Code (Opus 5.6) が作成した操作グラフ。試写室の配色と目盛りを統合。 */
function signalGraph(host, data, seek) {
  const { first, last, min, max, traces = [] } = data, FPS = 30;
  const pins = (data.pins || []).filter(p => p.frame >= first && p.frame <= last);
  const FONT = '12px system-ui, sans-serif', T = 10, B = 24, R = 10;
  const frames = Math.max(1, last - first), span = (max - min) || 1;
  const digits = Math.max(0, Math.min(6, 2 - Math.floor(Math.log10(Math.abs(span)))));
  const num = (v, d) => String(+v.toFixed(d));
  const sec = f => ((f - 1) / FPS).toFixed(2) + '秒';
  const el = (tag, css, text, parent) => {
    const e = document.createElement(tag);
    e.style.cssText = css;
    if (text != null) e.textContent = text;
    if (parent) parent.append(e);
    return e;
  };
  const sv = (tag, attrs, parent, text) => {
    const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.append(e);
    return e;
  };
  host.replaceChildren();
  const root = el('div', `box-sizing:border-box;width:100%;min-width:0;max-width:980px;padding:10px;background:#111719;
    color:#ccd4d8;font:${FONT};line-height:1.5;overflow-wrap:anywhere;font-variant-numeric:tabular-nums;color-scheme:dark`, null, host);
  el('div', 'font-size:14px;font-weight:600', data.title, root);
  if (data.desc) el('div', 'color:#99a5ab', data.desc, root);
  if (data.unit) el('div', 'margin-top:6px;color:#99a5ab', '単位　' + data.unit, root);
  const svg = sv('svg', { role: 'img', 'aria-label': data.title || 'グラフ' }, root);
  svg.style.cssText = 'display:block;width:100%;height:160px';
  const range = el('input', 'display:block;box-sizing:border-box;margin:2px 0 6px;width:100%;accent-color:#8fa3ad', null, root);
  Object.assign(range, { type: 'range', min: first, max: last, step: 1, value: first });
  range.setAttribute('aria-label', 'フレーム選択');
  const rowCss = 'display:flex;flex-wrap:wrap;align-items:center;gap:4px 12px;margin-top:6px';
  const btnCss = `font:inherit;color:#ccd4d8;background:#1a2326;border:1px solid #344146;border-radius:3px;
    padding:3px 8px;max-width:100%;text-align:left;overflow-wrap:anywhere;white-space:normal;cursor:pointer`;
  const row = el('div', rowCss, null, root);
  const now = el('span', '', '', row);
  const go = el('button', btnCss, 'このコマへ移動', row);
  go.type = 'button';
  const legend = el('div', rowCss, null, root);
  const outs = traces.map(t => {
    const item = el('span', 'min-width:0;max-width:100%', null, legend);
    const mark = el('span', 'display:inline-block;width:12px;height:3px;margin-right:6px;vertical-align:middle', null, item);
    mark.style.backgroundColor = t.color;
    el('span', '', t.label + ' ', item);
    return el('span', 'font-weight:600', '', item);
  });
  const caption = data.notes ? el('div', 'margin-top:5px;color:#b4c6ce', '', root) : null;
  if (caption) caption.className = 'signal-note';
  let frame = first, width = 0, plot = null, scrub = null;
  const setFrame = f => {
    frame = Math.max(first, Math.min(last, Math.round(f)));
    range.value = frame;
    range.setAttribute('aria-valuetext', `フレーム ${frame}、${sec(frame)}`);
    now.textContent = `フレーム ${frame} / ${sec(frame)}`;
    if (caption) caption.textContent = data.notes[frame - first];
    traces.forEach((t, i) => {
      const v = t.values[frame - first];
      outs[i].textContent = Number.isFinite(v) ? num(v, Math.max(2, digits + 1)) : '—';
    });
    if (scrub) for (const k of ['x1', 'x2']) scrub.setAttribute(k, plot.x(frame));
  };
  const measure = () => {
    const w = Math.floor(svg.getBoundingClientRect().width);
    if (w < 1 || w === width) return; // 閉じたdetails内は幅0。展開時に再度呼ばれる
    width = w;
    const ticks = [max, (min + max) / 2, min].map(v => [v, num(v, digits)]);
    const ctx = document.createElement('canvas').getContext('2d');
    ctx.font = FONT;
    const L = Math.ceil(Math.max(...ticks.map(t => ctx.measureText(t[1]).width))) + 10;
    const pw = Math.max(1, w - L - R), ph = Math.round(Math.max(120, Math.min(240, w * 0.32)));
    const x = f => L + (f - first) / frames * pw, y = v => T + (max - v) / span * ph;
    plot = { x };
    svg.replaceChildren();
    svg.style.height = T + ph + B + 'px';
    for (const [v, s] of ticks) {
      sv('line', { x1: L, x2: L + pw, y1: y(v), y2: y(v), stroke: '#2a3539' }, svg);
      sv('text', { x: L - 6, y: y(v) + 4, 'text-anchor': 'end', fill: '#ccd4d8' }, svg, s);
    }
    [[0, 'start'], [0.5, 'middle'], [1, 'end']].forEach(([p, anchor]) => sv('text',
      { x: L + pw * p, y: T + ph + 18, 'text-anchor': anchor, fill: '#ccd4d8' }, svg, sec(first + (last - first) * p)));
    const vline = (f, stroke, dash) => sv('line',
      { x1: x(f), x2: x(f), y1: T, y2: T + ph, stroke, 'stroke-dasharray': dash }, svg);
    pins.forEach(p => vline(p.frame, '#66767e', '3 3'));
    // 入れ子svgで描画域外の値を切り取る
    const clip = sv('svg', { x: L, y: T - 2, width: pw, height: ph + 4, viewBox: `${L} ${T - 2} ${pw} ${ph + 4}`, overflow: 'hidden' }, svg);
    clip.style.cssText = `width:${pw}px;height:${ph+4}px`;
    for (const t of traces) {
      let d = '', pen = false;
      for (let f = first; f <= last; f++) {
        const v = t.values[f - first], ok = Number.isFinite(v);
        if (ok) d += `${pen ? 'L' : 'M'}${x(f).toFixed(2)} ${y(v).toFixed(2)}${pen ? '' : 'h0'}`;
        pen = ok; // 欠損値では線を切る
      }
      sv('path', { d, fill: 'none', stroke: t.color, 'stroke-width': 1.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, clip);
    }
    scrub = vline(frame, '#eef3f5', 'none');
    const hit = sv('rect', { x: L, y: T, width: pw, height: ph, fill: 'transparent' }, svg);
    hit.style.cursor = 'crosshair';
    hit.addEventListener('click', e => {
      const r = hit.getBoundingClientRect();
      setFrame(first + (e.clientX - r.left) / r.width * frames);
      seek(frame);
    });
    range.style.marginLeft = L - 8 + 'px'; // つまみの半幅を補正してグラフと揃える
    range.style.width = 'calc(100% - ' + (L + R - 16) + 'px)';
  };
  range.addEventListener('input', () => setFrame(+range.value));
  go.addEventListener('click', () => seek(frame));
  if (pins.length) {
    const list = el('div', rowCss, null, root);
    for (const p of pins) {
      const b = el('button', btnCss, `${p.label} ${sec(p.frame)}`, list);
      b.type = 'button';
      b.addEventListener('click', () => setFrame(p.frame));
    }
  }
  setFrame(first);
  measure();
  new ResizeObserver(measure).observe(root);
  return { measure, setFrame };
}
