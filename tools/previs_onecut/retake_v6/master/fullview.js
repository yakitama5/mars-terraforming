// Claude Code Opus 5.6 に委任した、ローカル動画の等速再生検査。WebKitの非同期関数内で実行する。
async function observePlayback(video, limitMs) {
  if (!video || video.nodeName !== 'VIDEO') {
    throw new TypeError('video には HTMLVideoElement を指定してください');
  }
  if (!Number.isFinite(limitMs) || limitMs <= 0 || limitMs > 2147483647) {
    throw new RangeError('limitMs は 0 より大きく 2147483647 以下の数値にしてください');
  }

  // NaN / Infinity は JSON で表せないため null にする
  const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
  const t0 = performance.now();
  const sec = (t) => (t === null ? null : (t - t0) / 1000);

  const hasQuality = typeof video.getVideoPlaybackQuality === 'function';
  const hasRvfc =
    typeof video.requestVideoFrameCallback === 'function' &&
    typeof video.cancelVideoFrameCallback === 'function';

  const readQuality = () => {
    if (!hasQuality) return null;
    try {
      const q = video.getVideoPlaybackQuality();
      return { total: q.totalVideoFrames, dropped: q.droppedVideoFrames };
    } catch {
      return null;
    }
  };

  const enforceMute = () => {
    if (!video.muted) video.muted = true;
    if (video.volume !== 0) video.volume = 0; // iOS では volume の変更が無視される場合がある
  };

  const describeError = (e) => ({
    name: e && e.name ? String(e.name) : 'Error',
    code: num(e && e.code),
    message: e && e.message ? String(e.message) : String(e),
  });

  return new Promise((resolve) => {
    const events = { waiting: [], stalled: [], error: [] };
    const interference = []; // 計測中の一時停止・シーク・速度変更
    const listeners = [];
    const frames = {
      count: 0,
      firstMediaTime: null,
      lastMediaTime: null,
      maxPresentedFramesStep: null,
    };

    let phase = 'metadata'; // metadata -> seek -> starting -> playing -> ended
    let settled = false;
    let timer = null;
    let rvfcId = null;
    let prevPresented = null;
    let playCalledAt = null;
    let playingAt = null;
    let endedAt = null;
    let endedMediaTime = null;
    let qualityBase = null;

    const stamp = () => {
      const now = performance.now();
      return {
        elapsedSec: sec(now),
        sincePlayingSec: playingAt === null ? null : (now - playingAt) / 1000,
        mediaTime: num(video.currentTime),
      };
    };

    const on = (type, handler, capture = false) => {
      video.addEventListener(type, handler, capture);
      listeners.push([type, handler, capture]);
    };

    const finish = (status, error = null) => {
      if (settled) return;
      settled = true;

      const finishedAt = endedAt === null ? performance.now() : endedAt;
      const q = readQuality();
      const phaseAtFinish = phase;
      const mediaTimeAtFinish =
        endedMediaTime === null ? num(video.currentTime) : endedMediaTime;

      clearTimeout(timer);
      for (const [type, handler, capture] of listeners) {
        video.removeEventListener(type, handler, capture);
      }
      listeners.length = 0;
      if (rvfcId !== null) {
        video.cancelVideoFrameCallback(rvfcId);
        rvfcId = null;
      }
      enforceMute();
      video.pause();

      let quality = null;
      if (q) {
        // カウンターは要素の累積値なので、再生直前との差分を使う
        const usable =
          qualityBase !== null &&
          q.total >= qualityBase.total &&
          q.dropped >= qualityBase.dropped;
        quality = {
          totalVideoFrames: usable ? num(q.total - qualityBase.total) : null,
          droppedVideoFrames: usable ? num(q.dropped - qualityBase.dropped) : null,
          rawTotalVideoFrames: num(q.total),
          rawDroppedVideoFrames: num(q.dropped),
        };
      }

      resolve({
        ok: status === 'ended' && interference.length === 0,
        status, // ended | timeout | play_rejected | media_error | internal_error
        phase: phaseAtFinish,
        error,
        limitMs,
        duration: num(video.duration),
        mediaTimeAtFinish,
        elapsedSec: sec(finishedAt), // 関数開始から
        playCalledAtSec: sec(playCalledAt),
        playingAtSec: sec(playingAt),
        endedAtSec: sec(endedAt),
        playingToEndedSec:
          playingAt === null || endedAt === null ? null : (endedAt - playingAt) / 1000,
        events,
        interference,
        playbackQualitySupported: hasQuality,
        playbackQuality: quality,
        videoFrameCallbackSupported: hasRvfc,
        // step が 2 以上でもコールバック間引きの可能性があり、drop を意味しない
        videoFrameCallback: hasRvfc ? frames : null,
        settings: {
          muted: video.muted,
          volume: num(video.volume),
          playbackRate: num(video.playbackRate),
          loop: video.loop,
        },
      });
    };

    const failInternal = (e) => finish('internal_error', describeError(e));

    const onFrame = (_now, meta) => {
      rvfcId = null;
      if (settled) return;
      frames.count += 1;
      const mediaTime = num(meta.mediaTime);
      if (frames.firstMediaTime === null) frames.firstMediaTime = mediaTime;
      frames.lastMediaTime = mediaTime;
      const presented = num(meta.presentedFrames);
      if (presented !== null) {
        if (prevPresented !== null && presented >= prevPresented) {
          frames.maxPresentedFramesStep = Math.max(
            frames.maxPresentedFramesStep ?? 0,
            presented - prevPresented
          );
        }
        prevPresented = presented;
      }
      rvfcId = video.requestVideoFrameCallback(onFrame);
    };

    const startPlayback = () => {
      if (settled || phase === 'starting' || phase === 'playing') return;
      phase = 'starting';
      try {
        enforceMute();
        video.playbackRate = 1;
        video.loop = false;
        qualityBase = readQuality();
        if (hasRvfc) rvfcId = video.requestVideoFrameCallback(onFrame);
        playCalledAt = performance.now();
        const p = video.play();
        if (p && typeof p.catch === 'function') {
          p.catch((e) => finish('play_rejected', describeError(e)));
        }
      } catch (e) {
        failInternal(e);
      }
    };

    const rewind = () => {
      if (settled || phase !== 'metadata') return;
      phase = 'seek';
      try {
        if (video.currentTime === 0 && !video.seeking) {
          startPlayback();
        } else {
          video.currentTime = 0;
        }
      } catch (e) {
        failInternal(e);
      }
    };

    const recordInterference = (type) => {
      interference.push({ type, ...stamp() });
    };

    timer = setTimeout(() => {
      finish('timeout', {
        name: 'TimeoutError',
        code: null,
        message: `${limitMs}ms 以内に再生が完了しませんでした(段階: ${phase})`,
      });
    }, limitMs);

    on('loadedmetadata', rewind);
    on('seeked', () => {
      if (phase === 'seek' && !video.seeking) startPlayback();
    });
    on('playing', () => {
      if (phase !== 'starting') return;
      playingAt = performance.now();
      phase = 'playing';
    });
    on('waiting', () => {
      if (phase === 'playing') events.waiting.push(stamp());
    });
    on('stalled', () => {
      if (phase === 'playing') events.stalled.push(stamp());
    });
    on('pause', () => {
      // 終端到達時に自動発火する pause は除外
      if (phase === 'playing' && !video.ended) recordInterference('pause');
    });
    on('seeking', () => {
      if (phase === 'playing') recordInterference('seeking');
    });
    on('ratechange', () => {
      if (phase === 'playing' && video.playbackRate !== 1) {
        recordInterference('ratechange');
        video.playbackRate = 1;
      }
    });
    on('volumechange', enforceMute);
    on('emptied', () => {
      finish('media_error', {
        name: 'MediaEmptied',
        code: null,
        message: '計測中にメディアが破棄または再読み込みされました',
      });
    });

    // 子の <source> の error はバブリングしないため、キャプチャで受ける
    on(
      'error',
      (event) => {
        const fromVideo = event.target === video;
        const detail =
          fromVideo && video.error
            ? { ...describeError(video.error), name: 'MediaError' }
            : {
                name: fromVideo ? 'MediaError' : 'SourceError',
                code: null,
                message: 'メディアソースを読み込めませんでした',
              };
        events.error.push({ ...stamp(), ...detail });
        // 後続の <source> が試せる間は続行する
        if (fromVideo || video.networkState === 3) finish('media_error', detail);
      },
      true
    );

    on('ended', () => {
      if (phase !== 'playing' && phase !== 'starting') return;
      if (!video.ended) return;
      endedAt = performance.now();
      endedMediaTime = num(video.currentTime);
      phase = 'ended';
      // 最終フレームのコールバックが ended より遅れる場合があるため、一度だけ短く待つ
      clearTimeout(timer);
      timer = setTimeout(() => finish('ended'), 100);
    });

    try {
      enforceMute();
      video.pause();
      video.loop = false;
      video.playbackRate = 1;

      if (video.error) {
        const detail = { ...describeError(video.error), name: 'MediaError' };
        events.error.push({ ...stamp(), ...detail });
        finish('media_error', detail);
      } else if (video.networkState === 3) {
        finish('media_error', {
          name: 'NoSource',
          code: null,
          message: '再生可能なメディアソースがありません',
        });
      } else if (video.readyState >= 1) {
        rewind();
      } else {
        video.preload = 'auto'; // 未読込ならブラウザ自身の読み込みを促し loadedmetadata を待つ
      }
    } catch (e) {
      failInternal(e);
    }
  });
}

const report=await observePlayback(document.querySelector('video'),150000)
report.errors=window.testErrors
return JSON.stringify(report,null,2)
