"""Cross-check with numerical integration of dt=dd/v, removing start singularity."""
import math
from timeline import D0, R, MU, M, elapsed, speed

assert elapsed(D0) == speed(D0) == 0
for n in (263, 100, 50, 20, 10, 5, 3, 2):
    d = n * R
    # d=D0-u^2. Midpoint quadrature, algebraically cancel u at u=0.
    step = math.sqrt(D0-d)/500000
    seconds = step * math.fsum(
        math.sqrt(D0*(D0-((i+0.5)*step)**2)/MU) for i in range(500000))
    assert abs(seconds-elapsed(d)) < 0.02
    assert math.isclose(speed(d)**2/4-MU/d, -MU/D0, rel_tol=1e-10)
    assert math.isclose((elapsed(d+10)-elapsed(d))/10, -1/speed(d), rel_tol=1e-4)
print("8 distances passed", elapsed(2*R)/86400, M*speed(2*R)**2/4)
