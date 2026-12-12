"""Delete or relax one witness equality at a time. Only temporary code is mutated."""
from fractions import Fraction
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
C_CHECK = "require(given.n == expected.n && given.d == expected.d);"
C_MUTANT = """
    const char *target = getenv("WITNESS_MUTATION");
    if (target && *target && !strcmp(key, target + 1)) {
        if (*target == '+') require(cmp(given, expected) >= 0);
        if (*target == '-') require(cmp(given, expected) <= 0);
    } else
        """ + C_CHECK


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError(f"mutation site changed: {old}")
    return source.replace(old, new)


def controls(raw):
    yield "", raw
    rows = raw.decode("ascii").splitlines(keepends=True)
    for i in range(16, len(rows)):  # skip version and 15 inputs
        key, token = rows[i].strip().split("=")
        q = Fraction(token)
        for sign, step in (("-", -1), ("+", 1)):
            value = Fraction(q.numerator + step, q.denominator)
            changed = rows[:i] + [f"{key}={value}\n"] + rows[i+1:]
            yield sign + key, "".join(changed).encode("ascii")


def exercise(target, source, binary, samples, paths):
    # The original must accept only the unmodified record. A mutant must
    # additionally accept precisely its one-sided (or two-sided) corruption.
    accept = {"", target}
    if target.startswith("*"):
        accept.update(sign + target[1:] for sign in "+-")
    namespace = {"__name__": "checker", "__file__": str(HERE / "verify.py")}
    exec(compile(source, namespace["__file__"], "exec"), namespace)
    for label, raw in samples.items():
        try:
            namespace["verify"](raw)
        except ValueError:
            ok = False
        else:
            ok = True
        if ok != (label in accept):
            raise RuntimeError(f"Python isolation failed at {target!r} on {label!r}")

    expected = b"".join(b"ACCEPT\n" if k in accept else b"REJECT\n" for k in samples)
    result = subprocess.run([binary, *paths], capture_output=True,
                            env={**os.environ, "WITNESS_MUTATION": target})
    if result.returncode != 1 or result.stderr or result.stdout != expected:
        raise RuntimeError(f"C isolation failed at {target!r}: {result.stderr!r}")


def build_mutant(tmp):
    # Compile one executable for all single-site variants.
    code = replace_once((HERE / "verify.c").read_text(encoding="utf-8"), C_CHECK, C_MUTANT)
    mutant = tmp / "mutant.c"
    mutant.write_text("#include <stdlib.h>\n" + code, encoding="utf-8")
    binary = tmp / "mutant"
    subprocess.run(["gcc", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror",
                    "-o", binary, mutant], check=True)
    return binary


def run(path, tmp, original, mutant):
    samples = dict(controls(path.read_bytes()))
    keys = [k[1:] for k in samples if k.startswith("+")]
    if len(keys) != 43:
        raise RuntimeError("missing witnesses")
    paths = [tmp / str(i) for i in range(len(samples))]
    for p, raw in zip(paths, samples.values()):
        p.write_bytes(raw)
    py = (HERE / "verify.py").read_text(encoding="utf-8")
    exercise("", py, original, samples, paths)
    for key in keys:
        for sign, condition in (("*", "False"), ("+", "given < expected"), ("-", "given > expected")):
            test = f"if ({condition} if key == {key!r} else given != expected):"
            variant = replace_once(py, "if given != expected:", test)
            exercise(sign + key, variant, mutant, samples, paths)
    n = 3 * len(keys)
    print(f"{len(keys)} witness equalities, deletion and both relaxations: Python {n}/{n}, C {n}/{n}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: isolate.py VALID.cert ORIGINAL_BINARY MUTANT_BINARY")
    with TemporaryDirectory() as directory:
        run(Path(sys.argv[1]), Path(directory), sys.argv[2], sys.argv[3])
