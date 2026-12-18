"""Deterministic delayed tidal deformation, aligned with the world X axis."""
import math
from functools import lru_cache
from sim.orbit import sample
from tools.timeline import R, elapsed


@lru_cache(maxsize=16)
def _integrate(tau_s, step_s):
    start, end = elapsed(10 * R), elapsed(2 * R)
    times = [start]
    values = [0.608 / 1000]
    while times[-1] < end:
        t = times[-1]
        dt = min(step_s, end - t)
        d = sample(t)['d_m']
        q = values[-1]
        values.append(q + dt * (0.608 * (R / d) ** 3 - q) / tau_s)
        times.append(t + dt)
    return times, values


def at(elapsed_s, *, tau_s=806, step_s=1):
    if isinstance(tau_s, bool) or not isinstance(tau_s, (int, float)) or not math.isfinite(tau_s) or tau_s <= 0:
        raise ValueError('tau_s must be positive and finite')
    if isinstance(step_s, bool) or not isinstance(step_s, (int, float)) or not math.isfinite(step_s) or not 0 < step_s <= 5:
        raise ValueError('step_s must be in (0, 5]')
    result = sample(elapsed_s)
    d = result['d_m']
    start = elapsed(10 * R)
    if elapsed_s <= start:
        q = 0.608 * (R / d) ** 3
    else:
        import bisect
        times, values = _integrate(tau_s, step_s)
        i = bisect.bisect_right(times, elapsed_s) - 1
        if i == len(times) - 1:
            q = values[i]
        else:
            f = (elapsed_s - times[i]) / (times[i + 1] - times[i])
            q = values[i] + f * (values[i + 1] - values[i])
    a = R * (1 + q)
    b = R / math.sqrt(1 + q)
    skew = 0.0 if elapsed_s <= start else q * (R / d) * max(0, min(1, (10 * R - d) / (5 * R)))
    for body in result['bodies']:
        body['axes_m'] = [a, b, b]
        body['skew'] = skew
    return result
