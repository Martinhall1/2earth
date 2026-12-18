"""Find the first near-side contact before spherical intersection."""
from sim.shape import at
from tools.timeline import R, elapsed


def _gap(t, tau_s, step_s):
    state = at(t, tau_s=tau_s, step_s=step_s)
    return state['d_m'] - sum(b['axes_m'][0] * (1 + b['skew']) for b in state['bodies'])


def solve(*, tau_s=806, step_s=1):
    low, high = elapsed(10 * R), elapsed(2 * R)
    if not (_gap(low, tau_s, step_s) > 0 and _gap(high, tau_s, step_s) <= 0):
        raise ValueError('contact gap is not bracketed')
    for _ in range(64):
        mid = (low + high) / 2
        if _gap(mid, tau_s, step_s) > 0:
            low = mid
        else:
            high = mid
    if _gap(low, tau_s, step_s) > 1:
        raise ValueError('contact residual exceeds 1 m')
    return low
