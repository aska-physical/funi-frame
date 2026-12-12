"""Build in a temporary directory and compare all isolated verification runs."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shell"))
from isolate import build_mutant

MODES = (["-I", "-B"], ["-I", "-O", "-B"], ["-I", "-B", "-W", "error"])


def run(*args):
    p = subprocess.run(args, cwd=ROOT, capture_output=True)
    if p.returncode or p.stderr:
        raise RuntimeError((args, p.returncode, p.stdout, p.stderr))
    return p.stdout


def main(tmp):
    os.environ.update(CUDA_VISIBLE_DEVICES="", ASAN_OPTIONS="detect_leaks=1:halt_on_error=1",
                      UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    build = ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror"]
    san = ["-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
           "-fno-omit-frame-pointer", "-no-pie"]
    opt, checked, unit = (tmp / x for x in ("opt", "checked", "arithmetic"))
    run(*build, "-O3", "shell/verify.c", "-o", opt)
    run(*build, *san, "shell/verify.c", "-o", checked)
    run(*build, *san, "shell/arithmetic_test.c", "-o", unit)
    run(unit)
    mutant = build_mutant(tmp)
    streams = []
    for flags in MODES:
        py = [sys.executable, *flags]
        # Regenerate into a fresh tree. The checkout is read-only during replay.
        stage = tmp / f"src{len(streams)}"
        stage.mkdir()
        for name in ("study.py", "verify.py"):
            (stage / name).write_bytes((ROOT / "shell" / name).read_bytes())
        expected = run(*py, "shell/study.py")
        generated = run(*py, stage / "study.py", "--write")
        for path in (ROOT / "shell/cases").glob("*.cert"):
            if (stage / "cases" / path.name).read_bytes() != path.read_bytes():
                raise RuntimeError((path, "write drift"))
        if generated != expected:
            raise RuntimeError("generator stdout drift")
        challenge = run(*py, "shell/challenge.py", opt, checked)
        isolated = run(*py, "shell/isolate.py", "shell/cases/fold.cert", opt, mutant)
        streams.append(expected + challenge + isolated)
    if len(set(streams)) != 1:
        raise RuntimeError("isolated mode stdout drift")
    sys.stdout.write(streams[0].decode("ascii"))
    print("ASan + UBSan clean, three identical runs, stdout SHA-256", sha256(streams[0]).hexdigest())
    checks = run("sha256sum", "-c", "SHA256SUMS")
    print("SHA256SUMS OK,", len(checks.splitlines()), "files")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        main(Path(directory))
