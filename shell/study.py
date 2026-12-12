"""Generate and check the declared cases and prove the interval comparisons."""
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify as cert


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


# No fitted or measured parameters. See STUDY.md for origin and units.
SMALL = dict(span=6, rise=60, height=500, rigidity=180, tie_ea=6,
             column_k=1, heat=0, left=1600, right=1600, lateral=0,
             length=300, bend_cap=10, tie_cap=100, base_cap=50, anchor_cap=1)
BAY = dict(span=24, rise=135, height=545, rigidity=12268, tie_ea=1370,
           column_k=20, heat=0, left=4095, right=4095, lateral=100,
           length=300, bend_cap=50, tie_cap=2000, base_cap=400, anchor_cap=391)


def uniform(q, **changes):
    return SMALL | dict(left=q, right=q, **changes)


# Each row names all and only the expected failures.
CASES = {
    "bay": (BAY, ""),
    "heat": (BAY | dict(heat=4), ""),
    "snow": (BAY | dict(left=4695), "bend"),
    "rack": (BAY | dict(right=2895), "bend"),
    "wind": (BAY | dict(left=-1215, right=645), "bend"),
    "suction": (BAY | dict(left=-1279, right=-1279), "base"),
    "shallow": (BAY | dict(rise=68), "bend snap tie base"),
    "soft": (BAY | dict(column_k=9), "tie"),
    "stiff": (BAY | dict(column_k=22), "base"),
    "uniform": (uniform(700), ""),
    "half": (SMALL | dict(left=1400, right=0), "bend"),
    "mirror": (SMALL | dict(left=0, right=1400), "bend"),
    "before_fold": (uniform(1599), ""),
    "fold": (SMALL, "snap"),
    "skew_low": (SMALL | dict(left=1994, right=1206), "snap"),
    "skew_high": (SMALL | dict(left=1995, right=1205), "bend snap"),
    "tie": (uniform(1400, tie_cap=60), "tie"),
    "drift": (uniform(800, lateral=64, base_cap=60), "drift"),
    "coincident": (uniform(1325, height=300, tie_cap=60), ""),
    "membrane": (uniform(60, heat=5), ""),
    "slack": (uniform(-100), "anchor"),
    "arch": (uniform(700, length=700), "arch"),
    "column": (uniform(700, height=2, lateral=0), "column drift"),
}


def pi_squared():
    """Prove a Farey enclosure by alternating series and the Machin identity."""
    def atan(r):
        s = sum(Q((-1)**i, (2*i+1)*r**(2*i+1)) for i in range(40))
        return s, s + Q(1, 81*r**81)

    a, b = atan(5)
    c, d = atan(239)
    lo = cert.PI2_LO
    hi = Q(24634389529516017700457, 2495985505436975202129)
    require(lo < (16*a-4*d)**2 < (16*b-4*c)**2 < hi, "pi bounds")
    require(hi.numerator*lo.denominator - lo.numerator*hi.denominator == 1,
            "Farey determinant")
    # Denominator of H*ell^2/EI before cancellation, or of 12*V/(K*h).
    require(min(lo.denominator, hi.denominator) >
            max(8*13387000000*10000*1000000, 800*200000*3000), "Euler separation")


def bay_inputs():
    # Recover the rounded strip parameters directly from the dimensions.
    mass = (Q(70*1850, 1000) + Q(4*75*280*2150, 3*10**6) + 16
            + Q(4*(780*1600 + 1150*7800), 3*10**6))
    dead = mass*Q(980665, 10**8)*3
    I = Q(4*75*220**3 + 3000*70**3, 12)
    EI2 = (I*4700/10**9)**2 * 55
    ei = BAY["rigidity"]
    require((ei-Q(1, 2))**2 < EI2 < (ei+Q(1, 2))**2, "bay EI")
    require(round(Q(4*(780*195800+1150*165000), 10**6)) == BAY["tie_ea"], "bay EA")
    require(round(90*dead)-1860 == CASES["suction"][0]["left"], "factored uplift")
    require(round(100*dead) == 645 and 645 + 3*(750+400) == BAY["left"] == BAY["right"],
            "bay loads")


def bay_switches():
    # At the prescribed mean load, tension falls while base shear rises with K.
    B = Q(BAY["left"], 100)*72
    f = Q(BAY["rise"], 100)
    T, I = 1000*BAY["tie_ea"], BAY["rigidity"]
    spare = BAY["base_cap"] - Q(BAY["lateral"], 2)
    cap = BAY["tie_cap"]
    u, v, a = 8*f*B, 8*f*f*T + 15*I, 96*f*f
    low = (T*u/cap-v)/a
    high = spare*v/(12*u-spare*a)
    change = spare*T/(12*cap)
    require((low, change, high) == (Q(6890180, 729), Q(119875, 6), Q(2099856250, 95499)),
            "bay shear and tie thresholds")
    for K in range(1, 201):
        z = cert.solve(BAY | dict(column_k=K))
        require(z["pass"] == (low <= 1000*K <= high), "column range")

    # On [1.24,1.25] m both gap functions decrease strictly.
    for limit, tick in ((Q(cap, T), 1242948823931), (spare/240000, 1244269095233)):
        def gap(rise):
            return 8*B*rise-limit*(8*1610000*rise**2+15*I)
        require(gap(Q(tick, 10**12)) > 0 > gap(Q(tick+1, 10**12)), "rise root")
    for rise in range(1, 601):
        require(cert.solve(BAY | dict(rise=rise))["pass"] == (rise >= 125), "rise range")
    print(f"Bay K in [{low}, {high}] kN/m, tie/base switch at {change} kN/m.")


def switches():
    def failures(p):
        return failed(cert.solve(p))

    for w in range(1, 8):
        require(not failures(uniform(100*w)), "uniform baseline")
        # At fixed mean peak bending is monotone in absolute skew.
        require(failures(SMALL | dict(left=200*w, right=0)) ==
                ("bend" if w == 7 else ""), "minimal half load")
    for w in range(1, 17):
        require(failures(uniform(100*w)) == ("snap" if w == 16 else ""), "first fold")
    for w in range(1, 15):
        require(failures(uniform(100*w, tie_cap=60)) == ("tie" if w == 14 else ""),
                "minimal tie overload")
    for S in range(65):
        require(failures(uniform(800, lateral=S, base_cap=60)) ==
                ("drift" if S == 64 else ""), "minimal sway")
    fold = cert.solve(SMALL)
    require(fold["fold_lhs"] == fold["fold_rhs"] == 25 and
            fold["fold_z2"] == Q(9, 100), "tangent at positive rise")

    def gap(rho):
        a, d = fold["crown"], 72*rho
        return (2*a+d)**2 - 40*(a+d)

    lo, hi = Q(246418564148, 10**12), Q(246418564149, 10**12)
    require(Q(394, 1600) < lo < hi < Q(395, 1600) and gap(lo) < 0 < gap(hi),
            "snap/bending switch")
    for t in (5, 6, 7):
        p = uniform(100, tie_ea=t, height=300, tie_cap=60)
        z = cert.solve(p)
        wd, wt = Q(1, 100)/z["drift"], 60/z["tension"]
        require(wd == Q(16*t+63, 12) and wt == Q(16*t+63, 2*t),
                "drift/tie switch")
        tick = (100*min(wd, wt)) // 1
        require(not failures(p | dict(left=tick, right=tick)), "last compliant load")
        require(failures(p | dict(left=tick+1, right=tick+1)) ==
                {5: "drift", 6: "tie drift", 7: "tie"}[t], "first failure")
    print(f"Fold/bending skew switch in ({lo}, {hi}). Drift/tie switch at 6 MN.")
    print("First integer failures: half load mean 7, fold 16, tie 14 kN/m, lateral 64 kN.")


def failed(z):
    return " ".join(k[:-3] for k, v in z.items() if k.endswith("_ok") and not v)


def run(write=False):
    pi_squared()
    bay_inputs()
    switches()
    bay_switches()
    root = HERE / "cases"
    if write:
        root.mkdir(exist_ok=True)
    for name, (params, modes) in CASES.items():
        path = root / (name + ".cert")
        data = cert.encode(params)
        z = cert.solve(params)
        require(failed(z) == modes and z["pass"] == int(not modes), name)
        if write:
            path.write_bytes(data)
        saved = path.read_bytes()
        require(saved == data, f"certificate drift in {name}")
        cert.verify(saved)
        print(f"{name:12} H={z['thrust']} peak={z['peak']} x/L={z['station']} {modes or 'PASS'}")
    require(set(p.stem for p in root.glob("*.cert")) == set(CASES), "case list")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: study.py [--write]")
    run(bool(sys.argv[1:]))
