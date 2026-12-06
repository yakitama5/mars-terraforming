"""Scene 2's acting beats and the timing of the existing look development."""

from bisect import bisect_right
from functools import lru_cache


DURATION = 26.5
# The acting cues below are on the 24 fps motion clock. The edit gives
# the opening more room and slows the close strike before resuming the run.
GRASS_HOLD = 193
TREMOR_START = 265
MAMMOTH_ENTRY = 313
MAMMOTH_CROSSES = 332
MAMMOTH_CLEAR = 351
PURSUE_FROM = 389
SIDE_VIEW = 441

# Map the existing grades and shader cues to the one-camera choreography.
# Hold the look through the grass pause and resume it at the entrance.
_LOOK_TIMES = (
    (1, 1), (69, 69), (119, 132), (145, 170), (166, GRASS_HOLD),
    (166, MAMMOTH_ENTRY), (182, 329), (201, MAMMOTH_CLEAR),
    (215, PURSUE_FROM), (245, SIDE_VIEW), (301, 480), (312, 492),
)
_TIMES_BY_FRAME = tuple((frame, look) for look, frame in _LOOK_TIMES)
_BEFORE_HOLD = tuple(pair for pair in _LOOK_TIMES if pair[1] != MAMMOTH_ENTRY)
_AFTER_HOLD = tuple(pair for pair in _LOOK_TIMES if pair[1] != GRASS_HOLD)


def _interpolate(points, at):
    i = min(len(points) - 2, max(0, bisect_right(points, (at, float("inf"))) - 1))
    start, value = points[i]
    end, next_value = points[i + 1]
    return value + (next_value - value) * (at - start) / (end - start)


def _integrated_ramp(frame, start, end):
    width = end - start
    t = min(1.0, max(0.0, (frame - start) / width))
    return width * (t**3 - 0.5 * t**4) + max(0.0, frame - end)


def screen_frame(motion):
    """Place a motion cue on the edit clock with eased speed changes."""
    elapsed = max(0.0, motion - 1.0)
    title_breath = (16.0 / 7.0) * (elapsed - _integrated_ramp(motion, 1, 15))
    opening = elapsed - _integrated_ramp(motion, 91, 127)
    passage = 0.50 * (_integrated_ramp(motion, 314, 320) - _integrated_ramp(motion, 336, 348))
    # Make room on the approach, then give the loaded sole a short hold
    # after contact. Resume the existing passage and pursuit on the same cue.
    lead = 1.025 * (_integrated_ramp(motion, 313.7, 314.7) - _integrated_ramp(motion, 316.7, 317.7))
    strike = 3.75 * (_integrated_ramp(motion, 321.85, 322.10) - _integrated_ramp(motion, 323.03, 323.28))
    held = lead + strike if motion < 323.28 else 7.5
    return motion + title_breath + opening + passage + held


@lru_cache(maxsize=4096)
def motion_frame(frame):
    """Sample a motion pose at an integer or fractional edit frame."""
    if frame <= 1.0:
        return frame
    if frame >= 492.0:
        return frame - 144.0
    if 251.0 <= frame <= 437.0:
        return frame - 124.0
    low, high = max(1.0, frame - 144.0), frame
    for _ in range(39):
        center = (low + high) * 0.5
        if screen_frame(center) < frame:
            low = center
        else:
            high = center
    return (low + high) * 0.5


def motion_keys(keys):
    return tuple((screen_frame(frame), value) for frame, value in keys)


def look_frame(frame):
    return _interpolate(_TIMES_BY_FRAME, motion_frame(frame))


def scene_frame(look):
    """Map a legacy art cue to the scene clock, using the start of the hold."""
    return screen_frame(_interpolate(_BEFORE_HOLD if look <= 166 else _AFTER_HOLD, look))


def look_keys(keys):
    """Retain the material or lighting value through the five-second hold."""
    if keys[0][0] > 166 or keys[-1][0] < 166:
        return tuple((scene_frame(frame), value) for frame, value in keys)
    earlier = [(scene_frame(frame), value) for frame, value in keys if frame < 166]
    later = [(scene_frame(frame), value) for frame, value in keys if frame > 166]
    held = next((value for frame, value in keys if frame == 166), None)
    if held is None:
        f0, a = next((f, value) for f, value in reversed(keys) if f < 166)
        f1, b = next((f, value) for f, value in keys if f > 166)
        blend = (166 - f0) / (f1 - f0)
        if isinstance(a, bool):
            held = a
        elif isinstance(a, (int, float)):
            held = a + blend * (b - a)
        else:
            held = tuple(x + blend * (y - x) for x, y in zip(a, b))
    return (*earlier, (screen_frame(GRASS_HOLD), held), (screen_frame(MAMMOTH_ENTRY), held), *later)
