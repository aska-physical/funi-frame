"""Exact certificates for an elastic parabolic strip and its two columns."""
from fractions import Fraction as Q
from pathlib import Path
import sys


# Ordered input units and their physical meanings are specified in STUDY.md.
LIMITS = {
    "span": (1, 32), "rise": (1, 800), "height": (1, 3000),
    "rigidity": (1, 1000000), "tie_ea": (1, 2000), "column_k": (1, 200),
    "heat": (0, 10), "left": (-50000, 50000), "right": (-50000, 50000),
    "lateral": (-100000, 100000), "length": (1, 1000),
    "bend_cap": (1, 1000000), "tie_cap": (1, 1000000),
    "base_cap": (1, 1000000), "anchor_cap": (1, 1000000),
}
PI2_LO = Q(24466227308244882182935, 2478947110133859041288)
MAX_BYTES = 8192


def validate(data):
    if list(data) != list(LIMITS):
        raise ValueError("input schema")
    for key, (lo, hi) in LIMITS.items():
        if type(data[key]) is not int or not lo <= data[key] <= hi:
            raise ValueError(key)
    if data["rise"] > 25 * data["span"]:
        raise ValueError("rise")


def extremum(a, d):
    """All endpoints and interior stationary points, ties to the left."""
    candidates = [(Q(0), Q(0)), (Q(1, 2), a), (Q(1), Q(0))]
    for side in (1, -1):
        slope, curvature = 2*a + side*d, a + side*d
        if curvature:
            t = slope / (2*curvature)
            if 0 < t < 1:
                x = t/2 if side == 1 else 1 - t/2
                candidates.append((x, t * (slope - curvature*t)))
    return max(candidates, key=lambda pair: (abs(pair[1]), -pair[0]))


def solve(p):
    validate(p)
    L, f, h = Q(p["span"]), Q(p["rise"], 100), Q(p["height"], 100)
    EI, tie, K = Q(p["rigidity"]), 1000*p["tie_ea"], 1000*p["column_k"]
    e, S, length = Q(p["heat"], 10000), Q(p["lateral"]), Q(p["length"], 100)
    w, d = Q(p["left"] + p["right"], 200), Q(p["left"] - p["right"], 200)
    va, vb = L*(2*w+d)/4, L*(2*w-d)/4
    B, D = w*L**2/8, d*L**2/8

    # Force method with the tie and both eave springs in parallel.
    E = tie + K*L/2
    drive = 8*f*B + 15*EI*e
    active = E if drive >= 0 else K*L/2
    H = active*drive / (8*active*f**2 + 15*EI)
    spread = H/active
    tension = tie*max(0, spread)
    R = H - tension
    sa, sb = S/2 - R, S/2 + R
    shear = max(abs(sa), abs(sb))
    drift = shear/(K*h)
    uplift = max(0, -va, -vb)

    A = B - H*f
    station, moment = extremum(A, D)
    peak = abs(moment)
    line = [(3*B+D)/4, B, (3*B-D)/4]
    ya, yc, yb = (v/H if H else 0 for v in line)
    arch, column = PI2_LO*EI/length**2, PI2_LO*K*h/12

    # Positive-rise fold of B(z) = intercept + b*z - c*z^3.
    intercept = 12*EI*f/L**2
    c = 8*E/(3*L**2)
    b = c*f**2 + E*e - 12*EI/L**2
    u = max(0, B - intercept)
    lhs = (b/u)**2 if b > 0 and u else 0
    rhs = 27*c/(4*b) if b > 0 else 0
    flags = {
        "bend_ok": peak <= p["bend_cap"],
        "snap_ok": b <= 0 or u == 0 or 4*b**3 > 27*c*u**2,
        "arch_ok": H < arch,
        "column_ok": max(va, vb) < column,
        "tie_ok": tension <= p["tie_cap"],
        "base_ok": shear <= p["base_cap"],
        "drift_ok": drift <= Q(1, 100),
        "anchor_ok": uplift <= p["anchor_cap"],
    }
    return {
        "mean": w, "skew": d, "va": va, "vb": vb, "restraint": E,
        "thrust": H, "spread": spread, "tension": tension, "residual": R,
        "base_a": sa, "base_b": sb, "foot_a": h*sa, "foot_b": h*sb,
        "drift": drift, "uplift": uplift,
        "crown": A, "quarter_a": (3*A+D)/4, "quarter_b": (3*A-D)/4,
        "station": station, "moment": moment, "peak": peak,
        "line_a": ya, "line_c": yc, "line_b": yb,
        "membrane": int(H > 0 and peak == 0),
        "euler_arch": arch, "euler_column": column,
        "intercept": intercept, "cubic": c, "linear": b,
        "fold_z2": max(0, b/(3*c)), "excess": u,
        "fold_lhs": lhs, "fold_rhs": rhs,
        **{key: int(ok) for key, ok in flags.items()}, "pass": int(all(flags.values())),
    }


def encode(data):
    fields = {"shell": 1, **data, **solve(data)}
    return "".join(f"{k}={v}\n" for k, v in fields.items()).encode("ascii")


def check(key, given, expected):
    if given != expected:
        raise ValueError(key)


def verify(raw_bytes):
    if len(raw_bytes) > MAX_BYTES:
        raise ValueError("size")
    lines = raw_bytes.decode("ascii").split("\n")
    if lines[0] != "shell=1" or lines[-1] or len(lines) < len(LIMITS)+2:
        raise ValueError("framing")

    data = {}
    for key, row in zip(LIMITS, lines[1:]):
        # A signed input has at most seven decimal digits.
        if len(row) > len(key)+9:
            raise ValueError(key)
        value = int(row.partition("=")[2])
        if row != f"{key}={value}":
            raise ValueError(key)
        data[key] = value

    results = solve(data)
    rows = lines[1+len(data):-1]
    if len(results) != len(rows):
        raise ValueError("witness count")
    for (key, expected), row in zip(results.items(), rows):
        token = row.partition("=")[2]
        if len(token) > 80:
            raise ValueError(key)
        n, sep, d = token.partition("/")
        if sep and int(d) <= 1:
            raise ValueError(key)
        given = Q(int(n), int(d) if sep else 1)
        if row != f"{key}={given}":
            raise ValueError(key)
        check(key, given, expected)


def main(paths):
    if not paths:
        return 2
    status = 0
    for path in paths:
        try:
            with Path(path).open("rb") as src:
                verify(src.read(MAX_BYTES+1))
        except (OSError, ValueError):
            print("REJECT")
            status = 1
        else:
            print("ACCEPT")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
