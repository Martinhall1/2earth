"""Reference two-body trajectory. Run with Python 3, redirect stdout to CSV."""
import csv
import math
import sys

R = 6_371_000
MU = 3.986004418e14
D0 = 1000 * R
M = 5.9722e24


def elapsed(d):
    if not 2 * R <= d <= D0:
        raise ValueError("outside spherical approach")
    x = d / D0
    return math.sqrt(D0**3 / (4 * MU)) * (
        math.acos(math.sqrt(x)) + math.sqrt(x * (1 - x))
    )


def speed(d):
    return math.sqrt(4 * MU * (1 / d - 1 / D0))


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["d_R", "remaining_s", "v_rel_m_s", "tide_index_lunar",
                  "linear_solid_m_if_d_ge_10R"])
    for n in (1000, 263, 100, 50, 20, 10, 5, 3, 2):
        out.writerow([n, round(elapsed(2*R)-elapsed(n*R), 3),
                      round(speed(n*R), 3), round(81.3*(60.34/n)**3, 4),
                      round(0.608*R/n**3, 4) if n >= 10 else ""])
