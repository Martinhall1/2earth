"""Small, deterministic ground-view helpers for the T14B storyboard.

The module is intentionally Blender-independent so the timing and camera rules can
be tested in ordinary Python; ``build`` is the only function that touches bpy.
"""
import math

def ground_view(state, other=None):
    """Return a camera description following the local ground tangent."""
    a = state['bodies'][0]['xyz_m']; b = (other or state)['bodies'][-1]['xyz_m']
    n = [x / max(1.0, math.sqrt(sum(v*v for v in a))) for x in a]
    target = [a[i] / 6371000 for i in range(3)]
    pos = [target[i] + n[i] * .12 for i in range(3)]
    direction = [b[i] / 6371000 - target[i] for i in range(3)]
    return {'position': pos, 'target': [target[i] + direction[i] for i in range(3)],
            'horizon': n, 'coast_demo': True}

def validate_ground_view(view):
    if not view.get('coast_demo') or len(view.get('position', [])) != 3:
        raise ValueError('invalid ground view')
    return True
