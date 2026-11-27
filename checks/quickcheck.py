#!/usr/bin/env python3
"""Run every check that needs no dataset, in a scratch copy of this checkout.

    python checks/quickcheck.py           about half a minute
    python checks/quickcheck.py --full    adds the scale test, about a minute more
    python checks/quickcheck.py --keep    keep the scratch copy and print where it is

This script needs only the standard library, and nothing in it is specific to one operating
system. The checks it runs need numpy, scipy, pytest, hypothesis and z3-solver. Exit status:
0 if every check ran and printed its expected line, 1 if any check failed, 2 if a package is
missing.

Nothing here re-implements a check. Each one is a script that was already in this
repository. A check passes only when its script exits 0 AND prints the expected line below.
For most checks that line is also in a log of an earlier run kept under verification/, named
in the last column below. Where the last column is None, no earlier run is recorded in this
repository and the expected line is the script's own verdict line.

The checks run in a scratch copy because some of them rewrite their own log files, and a
checkout that has just been verified should stay byte-identical.

Dataset runs (verification/reproduce.sh and the full-scale runs) are not part of this. They
need files that are not shipped; see DATA.md.
"""

import argparse
import importlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (what it shows, arguments after the Python interpreter, line that must be printed,
#  log of an earlier run that holds the same line, or None)
CHECKS = [
    ("property tests (Hypothesis)", ["-m", "pytest", "-q", "tests", "-p", "no:cacheprovider"], "6 passed",
     "verification/02_math_verification.md"),
    ("code-to-claim probes", ["verification/phase1_probes.py"], "14/14 probes PASS",
     "verification/_fable5_repro.txt"),
    ("the tests catch injected bugs", ["verification/phase2_mutation_check.py"],
     "tests are NON-VACUOUS (catch injected bugs) and pass on real code", "verification/_phase2_mut.txt"),
    ("ablations", ["verification/phase5_ablations.py"], "ABLATIONS: -B PASS | -gap PASS",
     "verification/_phase5_out.txt"),
    ("extension battery", ["verification/fable5_extension.py"], "TOTAL: 21/21 PASS",
     "verification/_fable5_ext.txt"),
    ("adversarial battery", ["verification/d5_adversarial_battery.py"], "TOTAL: 6/6 PASS",
     "verification/_fable5_d5.txt"),
    ("engine guarantees", ["verify_spine_v2.py"], "ALL GUARANTEES HOLD", None),
    ("backbone theorem checks", ["verify_backbone.py"], "VERDICT: ALL THEOREM CHECKS PASS", None),
    ("application fidelity", ["verification/d7_application_fidelity.py"], "D7 application-fidelity: ALL PASS",
     "verification/_d7_out.txt"),
    ("Z3 check; T4 stays 'measured', not 'proven'", ["verification/d2_t4_z3.py"], "T4 label: MEASURED (strong)",
     "verification/_d2_z3_out.txt"),
]
FULL_CHECKS = [
    ("guarantees at scale (1,000,000 versions)", ["stress_large.py"], "13/13 checks pass", None),
]

# import name -> name to give pip
PACKAGES = [("numpy", "numpy"), ("scipy", "scipy"), ("pytest", "pytest"),
            ("hypothesis", "hypothesis"), ("z3", "z3-solver")]

SCRATCH_PREFIX = "overseer-quickcheck-"
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".hypothesis", ".venv", "venv", "env", "node_modules"}
SKIP_SUFFIXES = (".pyc", ".tsv")


def ignore(directory, names):
    skipped = []
    for name in names:
        # The scratch folder itself is skipped in case the temporary directory lies inside the checkout.
        if name in SKIP_DIRS or name.endswith(SKIP_SUFFIXES) or name.startswith(SCRATCH_PREFIX):
            skipped.append(name)
    return skipped


def tolerate_any_console():
    """A console that cannot show a character must not turn a report into a crash."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def version_of(module_name):
    try:
        module = importlib.import_module(module_name)
    except Exception:  # a broken install must not stop the report
        return "?"
    if module_name == "z3":
        try:
            return module.get_version_string()
        except Exception:
            return "?"
    return getattr(module, "__version__", "?")


def run(argv, cwd, env, limit):
    started = time.monotonic()
    try:
        done = subprocess.run(argv, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=limit)
        code, output = done.returncode, done.stdout
    except subprocess.TimeoutExpired as late:
        code, output = None, (late.stdout or b"")
    return code, output.decode("utf-8", "replace"), time.monotonic() - started


def main():
    parser = argparse.ArgumentParser(description="Run every check that needs no dataset.")
    parser.add_argument("--full", action="store_true", help="also run the scale test (about a minute more)")
    parser.add_argument("--keep", action="store_true", help="keep the scratch copy and print where it is")
    parser.add_argument("--timeout", type=int, default=900, help="seconds allowed per check (default 900)")
    args = parser.parse_args()
    tolerate_any_console()

    missing = [pip_name for module_name, pip_name in PACKAGES if importlib.util.find_spec(module_name) is None]
    if missing:
        print("Missing Python package(s): %s" % ", ".join(missing))
        print("Install them with:  pip install %s" % " ".join(pip_name for _, pip_name in PACKAGES))
        return 2

    print("Python %s | numpy %s | scipy %s | hypothesis %s | z3 %s" % (
        sys.version.split()[0], version_of("numpy"), version_of("scipy"),
        version_of("hypothesis"), version_of("z3")))

    holder = Path(tempfile.mkdtemp(prefix=SCRATCH_PREFIX))
    scratch = holder / "copy"
    shutil.copytree(str(ROOT), str(scratch), ignore=ignore)

    env = dict(os.environ)
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(scratch) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    checks = CHECKS + (FULL_CHECKS if args.full else [])
    failed = 0
    started = time.monotonic()
    unrecorded = 0
    for label, arguments, expected, earlier_log in checks:
        code, output, seconds = run([sys.executable] + arguments, scratch, env, args.timeout)
        passed = code == 0 and expected in output
        if earlier_log is None:
            unrecorded += 1
        if passed:
            print("PASS%s %-46s %-34s %5.1fs" % (" " if earlier_log else "*", label, expected[:34], seconds))
            continue
        failed += 1
        if code is None:
            reason = "did not finish in %d seconds" % args.timeout
        elif code != 0:
            reason = "exit status %d" % code
        else:
            reason = "expected line not printed: %s" % expected
        print("FAIL  %-46s %s" % (label, reason))
        absent = re.search(r"No module named '([^']+)'", output)
        if absent:
            print("      a Python module is missing: %s" % absent.group(1))
        for line in output.rstrip().splitlines()[-15:]:
            print("      | %s" % line)

    print()
    total = len(checks)
    print("%d of %d checks passed in %.0f seconds." % (total - failed, total, time.monotonic() - started))
    if unrecorded:
        print("* %d of them have no earlier run recorded under verification/; the line shown is the" % unrecorded)
        print("  script's own verdict.")
    print("They ran in a scratch copy; this checkout was not modified.")
    if not args.full:
        print("Not run: the scale test (add --full) and the dataset runs (see DATA.md).")
    else:
        print("Not run: the dataset runs (see DATA.md).")
    if args.keep:
        print("Scratch copy kept at: %s" % scratch)
    else:
        shutil.rmtree(str(holder), ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
