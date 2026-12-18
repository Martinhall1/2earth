"""Analytic equal-mass, radial two-body approach in SI units."""
import math

from tools.timeline import D0, M, R, elapsed, speed


def sample(elapsed_s: float) -> dict:
    """Return separation, relative speed and centres at a time after release."""
    end = elapsed(2 * R)
    try:
        valid = math.isfinite(elapsed_s) and 0 <= elapsed_s <= end
    except (TypeError, OverflowError):
        valid = False
    if not valid:
        raise ValueError('elapsed_s outside spherical approach')
    if elapsed_s == 0:
        distance = D0
    elif elapsed_s == end:
        distance = 2 * R
    else:
        low, high = 2 * R, D0
        for _ in range(64):
            mid = (low + high) / 2
            if elapsed(mid) > elapsed_s:
                low = mid
            else:
                high = mid
        distance = (low + high) / 2
    return {
        'd_m': distance,
        'v_rel_m_s': speed(distance),
        'bodies': [
            {'id': 'A', 'xyz_m': [-distance / 2, 0, 0], 'mass_kg': M, 'spin_rad': 2 * math.pi * elapsed_s / 86400},
            {'id': 'B', 'xyz_m': [distance / 2, 0, 0], 'mass_kg': M, 'spin_rad': math.pi / 2 + 2 * math.pi * elapsed_s / 86400},
        ],
    }
