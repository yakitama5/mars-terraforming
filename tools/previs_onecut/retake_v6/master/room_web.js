// Opus 5.6 が作成した再生・消音・照合関数。WKWebView.callAsyncJavaScript の関数本体。
async function exercise(spec) {
  const LIMIT = 7000, PLAY_LIMIT = 5000, fps = spec.fps, results = [];
  const guarded = ['play', 'playing', 'volumechange', 'loadedmetadata'];
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const media = () => [...document.querySelectorAll('video,audio')];
  const mute = m => { if (!m.muted) m.muted = true; if (m.volume !== 0) m.volume = 0; };
  const muteAll = () => media().forEach(mute);
  const guard = e => { if (e.target instanceof HTMLMediaElement) mute(e.target); };
  const find = s => { try { return document.querySelector(s); } catch { return null; } };
  const visible = el => {
    if (!el || !el.isConnected) return false;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0 || getComputedStyle(el).visibility !== 'visible') return false;
    for (let n = el; n; n = n.parentElement) if (Number(getComputedStyle(n).opacity) === 0) return false;
    return true;
  };
  const fileOf = v => {
    if (!v.currentSrc) return '';
    try { return decodeURIComponent(new URL(v.currentSrc, document.baseURI).pathname.split('/').pop()); }
    catch { return v.currentSrc; }
  };
  const audit = q => {
    const v = find(q.selector);
    if (!(v instanceof HTMLVideoElement)) return { selector: q.selector, ok: false, failed: ['missing'] };
    const duration = q.count / fps, time = q.index / fps;
    const checks = {
      ready: v.readyState >= 2, paused: v.paused, seeking: !v.seeking, mediaError: !v.error,
      duration: Math.abs(v.duration - duration) <= 0.2 / fps + 1e-6,
      currentTime: Math.abs(v.currentTime - time) <= 0.65 / fps + 1e-6,
      filename: fileOf(v) === q.filename,
      size: v.videoWidth === q.width && v.videoHeight === q.height
    };
    const failed = Object.keys(checks).filter(k => !checks[k]);
    return { selector: q.selector, ok: !failed.length, failed, readyState: v.readyState,
      paused: v.paused, seeking: v.seeking, ended: v.ended, errorCode: v.error ? v.error.code : null,
      duration: v.duration, expectedDuration: duration, currentTime: v.currentTime, expectedTime: time,
      filename: fileOf(v), expectedFilename: q.filename,
      size: [v.videoWidth, v.videoHeight], expectedSize: [q.width, q.height] };
  };
  // 条件が指定回数連続で成立するまで待つ
  const until = async (test, need, limit, message) => {
    const end = performance.now() + limit;
    for (let hits = 0; ;) {
      hits = test() ? hits + 1 : 0;
      if (hits >= need) return;
      if (performance.now() >= end) throw new Error(message);
      await sleep(40);
    }
  };
  const playCheck = async v => {
    const start = v.currentTime, end = performance.now() + PLAY_LIMIT;
    if (v.duration - start < 0.35) return { skipped: true, reason: '最終点付近' };
    let timer, advanced = 0;
    try {
      muteAll();
      const timeout = new Promise((_, no) => {
        timer = setTimeout(() => no(new Error('play()の待機timeout')), PLAY_LIMIT);
      });
      await Promise.race([Promise.resolve(v.play()), timeout]);
      while ((advanced = v.currentTime - start) < 0.10) {
        if (v.ended) throw new Error('0.10秒進む前に再生終了');
        if (v.error) throw new Error('再生中のmedia error: ' + v.error.code);
        if (performance.now() >= end) throw new Error('再生が進まずtimeout: ' + advanced);
        await sleep(15);
      }
    } finally { clearTimeout(timer); v.pause(); }
    v.currentTime = start; // 検査前の位置へ戻す
    await until(() => v.paused && !v.seeking && Math.abs(v.currentTime - start) <= 0.65 / fps,
      2, LIMIT, '再生後の停止・復帰timeout');
    return { skipped: false, advanced };
  };
  let label = '準備', targets = [];
  try {
    guarded.forEach(t => document.addEventListener(t, guard, true));
    muteAll();
    for (const c of spec.cases) {
      label = c.label; targets = c.videos;
      for (const selector of c.buttons) {
        await until(() => visible(find(selector)), 1, LIMIT, 'ボタンが非表示または不在: ' + selector);
        const button = find(selector);
        button.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' });
        if (button.disabled) throw new Error('ボタンが無効: ' + selector);
        muteAll(); button.click(); muteAll();
        await sleep(0);
      }
      await until(() => { muteAll(); return targets.every(q => audit(q).ok); }, 2, LIMIT, 'video照合timeout');
      const videos = targets.map(audit);
      const playback = targets.length ? await playCheck(find(targets[0].selector)) : null;
      results.push({ label, ok: true, videos, playback });
    }
    label = '終了検査（最終件: ' + label + '）';
    const errors = spec.error ? [...document.querySelectorAll(spec.error)].filter(visible) : [];
    if (errors.length) throw new Error('エラー表示: ' + errors.map(e => e.textContent.trim().slice(0, 200)).join(' | '));
    const root = document.documentElement;
    const width = Math.max(root.scrollWidth, document.body ? document.body.scrollWidth : 0);
    if (width > root.clientWidth + 1) throw new Error('水平はみ出し: ' + width + ' > ' + root.clientWidth);
    return results;
  } catch (cause) {
    const detail = { label, reason: String((cause && cause.message) || cause), videos: targets.map(audit) };
    throw Object.assign(new Error('exercise失敗: ' + JSON.stringify(detail)), detail);
  } finally {
    // 音を出さないためミュートは解除しない
    media().forEach(m => { mute(m); m.pause(); });
    guarded.forEach(t => document.removeEventListener(t, guard, true));
  }
}

const model = JSON.parse(document.getElementById('program').textContent);
const reel = (key, index) => {
  const isSmall = key === 'six' && model.trial;
  return {selector:'#'+key,width:isSmall?640:1280,height:isSmall?360:720,
          count:key==='six'?3456:3116,index,filename:decodeURIComponent(model[key].url.split('/').at(-1))};
};
const point = (n, c) => ['#chapters button:nth-child('+n+')','#cues button:nth-child('+c+')'];
const both = (label, buttons, a, b) => ({label,buttons,videos:[reel('six',a),reel('five',b)]});
const oldMode = '[data-mode="five"]';
const cases = [
  {label:'contact',buttons:point(2,4),videos:[reel('six',900)]},
  {label:'old',buttons:[oldMode,...point(2,4)],videos:[reel('five',900)]},
  both('motion',['[data-mode="split"]',...point(5,3)],2133,2084),
  both('tower',point(5,5),2477,2170),
  both('landing',point(6,2),2629,2289),
  {label:'moon',buttons:['[data-mode="six"]',...point(6,2)],videos:[reel('six',2629)]}
];
const results = await exercise({fps:30,error:'#notice',cases});
if(testErrors.length)throw new Error(JSON.stringify(testErrors));
return JSON.stringify({trial:model.trial,version:navigator.userAgent,results},null,2);
