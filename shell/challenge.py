"""Exercise both command lines on positive controls and distinct corruptions."""
import ast
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256, shake_256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from study import BAY, CASES, SMALL, cert, require, uniform


def physics(p):
    z = cert.solve(p)
    L, f = Q(p["span"]), Q(p["rise"], 100)
    H, A, D = z["thrust"], z["crown"], z["skew"]*L**2/8
    va, vb = z["va"], z["vb"]
    require(va+vb == z["mean"]*L and
            vb*L == (p["left"]+3*p["right"])*L**2/800, "global equilibrium")
    require(H == z["residual"] + z["tension"] and
            z["base_a"]+z["base_b"] == p["lateral"] and
            z["base_b"]-z["base_a"] == 1000*p["column_k"]*L*z["spread"],
            "load path and compatibility")
    require(15*p["rigidity"]*(z["spread"] - Q(p["heat"], 10000)) == 8*f*A,
            "spring work")
    # Pointwise envelope of the two quadratics.
    a, d = abs(A), abs(D)
    peak = (2*a+d)**2/(4*(a+d)) if a+d else 0
    require(z["peak"] == peak and z["membrane"] == (H > 0 and not (a or d)),
            "complete bending envelope")
    x = L*z["station"]
    M0 = va*x - Q(p["left"], 200)*x**2 + z["skew"]*max(0, x-L/2)**2
    require(M0 - H*4*f*x*(L-x)/L**2 == z["moment"], "peak section")
    for section, v, q, sign in (("a", va, p["left"], 1), ("b", vb, p["right"], -1)):
        # Match both polynomial coefficients from the local free body.
        require(v*L/2 - 2*f*H == 2*A+sign*D and
                Q(q, 800)*L**2 - f*H == A+sign*D, "local equilibrium")
        if H:
            require(H*(z["line_"+section]-3*f/4) == z["quarter_"+section], "line")
    mirror = cert.solve(p | dict(left=p["right"], right=p["left"], lateral=-p["lateral"]))
    require(mirror["va"] == vb and mirror["base_a"] == -z["base_b"] and
            all(z[k] == mirror[k] for k in ("peak", "thrust", "drift", "pass")), "reflection")
    if A and D:
        require(mirror["station"]+z["station"] == 1, "reflected peak")


BOUNDARIES = [
    (uniform(1060, tie_cap=48, lateral=52), ("tie_ok", "drift_ok", "base_ok")),
    (uniform(920, rigidity=135, bend_cap=3), ("bend_ok",)),
    (uniform(-100, anchor_cap=3), ("anchor_ok",)),
]


def positives():
    yield from (p for p, modes in CASES.values())
    yield from (p for p, keys in BOUNDARIES)
    for rise in range(1, 601):
        yield BAY | dict(rise=rise)
    for stiffness in range(1, 201):
        yield BAY | dict(column_k=stiffness)
    for tick in (1599, 1600, 1601):
        yield uniform(tick)
    yield uniform(0)
    yield SMALL | dict(left=500, right=-500)
    yield uniform(1600, rigidity=720)  # b=0
    yield uniform(500, rigidity=721)
    yield uniform(800)  # B equals intercept
    yield uniform(60, heat=5) | dict(left=120, right=0)  # opposite equal peaks
    for key, bounds in cert.LIMITS.items():
        for value in bounds:
            p = SMALL | {key: value}
            if key == "span":
                p["rise"] = min(25*value, p["rise"])
            if key == "rise":
                p["span"] = 32
            yield p
    # Reproducible differential probes, additional to the proofs.
    for i in range(256):
        block = shake_256(b"strip-v1" + i.to_bytes(2, "big")).digest(4*len(cert.LIMITS))
        p = {}
        for j, (key, (lo, hi)) in enumerate(cert.LIMITS.items()):
            if key == "rise":
                hi = 25*p["span"]
            n = int.from_bytes(block[4*j:4*j+4], "big")
            p[key] = lo + n % (hi-lo+1)
        yield p


def change(raw, key, new):
    before, sep, after = raw.partition(b"\n" + key.encode("ascii") + b"=")
    require(sep, key)
    result = before + sep + str(new).encode("ascii") + b"\n" + after.split(b"\n", 1)[1]
    require(result != raw, key)
    return result


def attacks():
    raw = cert.encode(CASES["snow"][0])
    false_pass = change(raw, "pass", 1)
    for seed in (raw, false_pass):
        rows = seed.splitlines(keepends=True)
        for i, row in enumerate(rows):
            yield "omit", b"".join(rows[:i]+rows[i+1:])
            yield "duplicate", b"".join(rows[:i]+[row]+rows[i:])
            key, v = row.rstrip().decode("ascii").split("=")
            yield "respelled", seed.replace(row, f"{key}={v}.0\n".encode("ascii"))
    for name in ("snow", "wind", "fold", "membrane", "coincident"):
        p = CASES[name][0]
        good = cert.encode(p)
        for key, v in cert.solve(p).items():
            q = Q(v)
            for step in (-1, 1):
                yield "witness", change(good, key, Q(q.numerator+step, q.denominator))
    for key, (lo, hi) in cert.LIMITS.items():
        for v in (lo-1, hi+1, "1/2"):
            yield "domain", change(raw, key, v)
    yield "domain", change(raw, "rise", 601)
    for key in ("left", "peak", "pass"):
        for v in (2**127-1, 2**127, -(2**127), 2**128, -10**70, "1/"+str(2**127),
                  "9"*81, f"{2**126+1}/{2**126}", "8"*5000):
            yield "overflow", change(raw, key, v)
    for v in ("", "+1", "-0", "0001", "1e0", "NaN", "true", "0/2", "1/1", "2/2",
              "1/-2", "1/0", "1//2", "1_0", " 1", "1 ", "1\t", "1\r", "1\x00"):
        yield "syntax", change(raw, "pass", v)
    for broken in (b"", b"\n", b"null", raw[:-1], raw+b"\n", raw+b"\0", raw+b"unknown=1\n",
                   raw.replace(b"\n", b"\r\n"), raw.replace(b"shell=1", b"shell=2"),
                   raw.replace(b"left", b"Left"), b"\xff"+raw, raw+raw, b"0"*8193):
        yield "syntax", broken
    for good, keys in BOUNDARIES:
        for key in keys:
            require(cert.solve(good)[key] == 1, "closed boundary")
            yield "boundary", change(cert.encode(good), key, 0)


def trial(command, paths, verdicts):
    outcome = subprocess.run([*command, *paths], capture_output=True)
    require(outcome.returncode == int(False in verdicts) and not outcome.stderr,
            (command, outcome.returncode, outcome.stderr))
    rows = outcome.stdout.splitlines(keepends=True)
    require(len(rows) == len(verdicts), "output count")
    for path, ok, row in zip(paths, verdicts, rows):
        if row != (b"ACCEPT\n" if ok else b"REJECT\n"):
            raise RuntimeError((command, path, row, path.read_bytes()))
    return outcome.stdout


def run(binaries):
    for path in HERE.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        require(not any(isinstance(n, ast.Assert) or
                        (isinstance(n, ast.Constant) and type(n.value) in (float, complex))
                        for n in ast.walk(tree)), path)
    valid, bad = {}, {}
    for p in positives():
        physics(p)
        valid[cert.encode(p)] = True
    for category, raw in attacks():
        bad.setdefault(raw, category)
    require(not valid.keys() & bad.keys() and len(bad) >= 100, "control separation")
    flags = sys.orig_argv[1:sys.orig_argv.index(sys.argv[0])]
    commands = [[sys.executable, *flags, HERE / "verify.py"], *([b] for b in binaries)]
    with TemporaryDirectory() as folder:
        paths = []
        for i, raw in enumerate([*valid, *bad]):
            path = Path(folder) / str(i)
            path.write_bytes(raw)
            paths.append(path)
        # Recovery after errors and all-valid exit semantics are both required.
        results = []
        for cmd in commands:
            clean = trial(cmd, paths[:len(valid)], [True]*len(valid))
            mixed = trial(cmd, paths[len(valid):]+paths[:1], [False]*len(bad)+[True])
            results.append(clean+mixed)
        require(len(set(results)) == 1, "language parity")
    print("Distinct rejected certificates", dict(sorted(Counter(bad.values()).items())))
    print(f"Each verifier accepted {len(valid)}/{len(valid)} and rejected {len(bad)}/{len(bad)}")
    print("Verdict stream SHA-256", sha256(results[0]).hexdigest())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: challenge.py C_BINARY [SANITIZED_BINARY ...]")
    run(sys.argv[1:])
