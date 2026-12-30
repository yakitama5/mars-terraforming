'use strict';
const get = id => document.getElementById(id);
const all = Array.from(document.querySelectorAll('article'));
const dialog = document.querySelector('dialog');
const pad = n => String(n).padStart(2, '0');
const stamp = s => pad(Math.floor(s / 60)) + ':' + pad(s % 60);
const duration = shot => Number(shot.dataset.duration);
const original = all.map(shot => shot.querySelector('p').textContent);
let shots, index, elapsed, timer, started;

function selectPlan(long) {
  get('short').setAttribute('aria-pressed', !long);
  get('long').setAttribute('aria-pressed', long);
  let time = 41;
  shots = [];
  for (const [i, shot] of all.entries()) {
    shot.hidden = !long && shot.hasAttribute('data-mars');
    if (shot.hidden) continue;
    const end = time + duration(shot);
    shot.querySelector('time').textContent = stamp(time) + ' – ' + stamp(end) + '　' + duration(shot) + '秒';
    if (shot.querySelector('span').textContent === '07') {
      get('peakTime').textContent = stamp(time) + ' – ' + stamp(end) + '　／　光がつながる目安 ' + stamp(time + 3);
    }
    shot.querySelector('p').textContent = long ? original[i]
      .replace('同じ針先の下が、乾いた紙に描いた月に替わる。揺れが消える。','軌道上の赤い点に、別の観測者が紙に残した月の白い点が重なる。')
      .replace('海図を横切る影で紙を替える。','針が浮くと穴に小さな明かりが宿る。') : original[i];
    shots.push(shot);
    time = end;
  }
  const seconds = time - 41;
  const offset = seconds * 30;
  get('extra').style.flexGrow = seconds;
  get('extra').textContent = '新規 ' + seconds + '秒';
  get('summary').textContent = (long ? 'B' : 'A') + '　全長 ' + stamp(106 + seconds) + ':04　／　' +
    (3184 + offset).toLocaleString('ja-JP') + 'コマ　／　挿入 ' + shots.length + 'カット　／　V8へ復帰 ' + stamp(time);
  get('timeline').textContent = '00:41 帆船　→　00:50 星と海図　→　' +
    (long ? '00:58 港と火星の観測　→　' : '') + stamp(time - 27) + ' 月の素描と望遠鏡　→　' +
    stamp(time - 18) + ' 山頂の発見　→　' + stamp(time - 9) + ' 満月';
  get('positions').textContent = '新規 G1231〜' + (1230 + offset) + '。旧 G1231 は新 G' + (1231 + offset) +
    ' に移る。第4章の開始は ' + stamp(46 + seconds) + ':04。以降の画と音は一緒に ' + seconds + ' 秒送る。';
}
function pause() {
  cancelAnimationFrame(timer);
  timer = null;
  get('toggle').textContent = '再生';
}
function frame() {
  elapsed = (performance.now() - started) / 1000;
  if (elapsed >= duration(shots[index])) {
    if (index < shots.length - 1) return show(index + 1, true);
    pause();
    get('toggle').textContent = '最初から再生';
    get('toggle').dataset.ended = 'yes';
    document.querySelector('progress').value = 1;
    return;
  }
  document.querySelector('progress').value = elapsed / duration(shots[index]);
  timer = requestAnimationFrame(frame);
}
function resume() {
  started = performance.now() - elapsed * 1000;
  get('toggle').textContent = '一時停止';
  timer = requestAnimationFrame(frame);
}
function show(i, autoplay = false) {
  if (i < 0 || i >= shots.length) return;
  pause();
  index = i;
  elapsed = 0;
  document.querySelector('progress').value = 0;
  get('toggle').dataset.ended = '';
  const shot = shots[i];
  get('screen').src = shot.querySelector('img').src;
  get('screen').alt = shot.querySelector('img').alt;
  get('activeTitle').textContent = shot.querySelector('h3').textContent;
  get('description').textContent = shot.querySelector('p').textContent;
  get('current').textContent = shot.querySelector('span').textContent + '　/　' + shot.querySelector('time').textContent;
  get('prev').disabled = i === 0;
  get('next').disabled = i === shots.length - 1;
  if (!dialog.open) dialog.showModal();
  if (autoplay) resume();
}
get('short').onclick = () => selectPlan(false);
get('long').onclick = () => selectPlan(true);
for (const shot of all) shot.querySelector('button').onclick = () => show(shots.indexOf(shot));
get('play').onclick = () => show(0, true);
get('prev').onclick = () => show(index - 1);
get('next').onclick = () => show(index + 1);
get('toggle').onclick = () => {
  if (get('toggle').dataset.ended) show(0, true);
  else if (timer) pause();
  else resume();
};
dialog.onkeydown = e => {
  if (e.key === 'ArrowLeft') show(index - 1);
  if (e.key === 'ArrowRight') show(index + 1);
};
get('close').onclick = () => dialog.close();
dialog.onclose = pause;
document.addEventListener('visibilitychange', () => { if (document.hidden && timer) pause(); });
selectPlan(false);
