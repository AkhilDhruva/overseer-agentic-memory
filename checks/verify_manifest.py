#!/usr/bin/env python3
"""Check this checkout against its recorded hashes.

Standard library only, and nothing in it is specific to one operating system.

    python checks/verify_manifest.py            check; exit 0 only if everything is as recorded
    python checks/verify_manifest.py -v         also list every file and its class
    python checks/verify_manifest.py --write    maintainers: rewrite checks/REPO_MANIFEST.sha256

Four things are checked.

1. Repository manifest (checks/REPO_MANIFEST.sha256)
   One sha256 for every file in this repository, computed from the bytes git stores.
   Every file in the checkout must match.

2. Anchored manifest (MANIFEST.sha256, timestamped 2026-07-14)
   The manifest of the original frozen bundle. It is never edited. The bundle was made on
   Windows, the stamp was taken before the paper's section-2 fix
   (ANCHOR_RECORD_2026-07-14.txt), and the datasets are not shipped, so not every entry
   equals the file here. Each entry must fall in one of these classes. Anything else is an
   error.

     identical              same bytes
     line endings only      same bytes once LF is written as CRLF, as it was in the bundle
     kept under a new name  the bundle's README.md is docs/BUNDLE_README.md here
     differs                listed in DIFFERS below; the bundle's version is not in this repository
     dataset not shipped    see DATA.md; a dataset you download must match its entry

3. Timestamp proofs (*.ots)
   Each proof must commit to the sha256 of the file it sits beside. Whether the proof is
   still pending or already carries a Bitcoin attestation is reported. The attestation
   itself is not verified here; the OpenTimestamps client does that.

4. Documented pins (docs/BUNDLE_README.md)
   The engine hash and the source-tree hash.
"""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_MANIFEST_REL = "checks/REPO_MANIFEST.sha256"
ANCHORED_REL = "MANIFEST.sha256"
ANCHORED_COPY_REL = "MANIFEST.sha256.ANCHORED-2026-07-14"
BUNDLE_README_REL = "docs/BUNDLE_README.md"

ENGINE_REL = "tkg_spine_v2.py"
ENGINE_SHA256 = "2bd6c2a3858c07255c37f2007ceeed12190f1e1e3dd132bf50817f3a95161ed0"
TREE_SHA256 = "cddc12eea99542d6d3fdd0b427df823d17fa9f5e55db5b717324ca3ddc96809a"

# Anchored entries whose file lives under another name in this repository.
RENAMED = {"README.md": "docs/BUNDLE_README.md"}

_PAPER = "differs from the stamped version; the anchor record says the stamp predates the paper's section-2 fix"
_LOG = "differs from the stamped version; the reason is not recorded in this repository"
# Anchored entries that are known to differ here. A file outside this list that differs is an error.
DIFFERS = {
    "paper/main.tex": _PAPER,
    "paper/main.bbl": _PAPER,
    "paper/main.pdf": _PAPER,
    "paper/references.bib": _PAPER,
    "verification/_fable5_dseries.txt": _LOG,
    "verification/_fable5_repro.txt": _LOG,
    "verification/_v3_bundle_selftest.txt": _LOG,
}

# Timestamp proofs and the files they commit to.
PROOFS = {
    "MANIFEST.sha256.ANCHORED-2026-07-14.ots": "MANIFEST.sha256.ANCHORED-2026-07-14",
    "ANCHOR_RECORD_2026-07-14.txt.ots": "ANCHOR_RECORD_2026-07-14.txt",
}
OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
OTS_SHA256_OP = 0x08
OTS_PENDING_TAG = bytes.fromhex("83dfe30d2ef90c8e")
OTS_BITCOIN_TAG = bytes.fromhex("0588960d73d71901")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def to_lf(data):
    return data.replace(b"\r\n", b"\n")


def to_crlf(data):
    return to_lf(data).replace(b"\n", b"\r\n")


def read(rel):
    return (ROOT / rel).read_bytes()


def exists(rel):
    return (ROOT / rel).is_file()


def git(*args):
    """Output of a git command run in the repository, or None if git cannot answer."""
    try:
        done = subprocess.run(("git",) + args, cwd=str(ROOT), stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return done.stdout


def git_tracked():
    """Tracked file names, or None when this folder is not the top of a git checkout."""
    top = git("rev-parse", "--show-toplevel")
    if top is None:
        return None
    try:
        if not Path(top.decode("utf-8").strip()).resolve().samefile(ROOT):
            return None
    except OSError:
        return None
    out = git("ls-files", "-z")
    if out is None:
        return None
    return [name for name in out.decode("utf-8").split("\0") if name]


def parse_repo_manifest():
    entries = []
    for line in read(REPO_MANIFEST_REL).decode("utf-8").splitlines():
        if not line.strip():
            continue
        digest, _, rel = line.partition("  ")
        entries.append((digest, rel))
    return entries


def parse_anchored():
    entries = []
    for line in to_lf(read(ANCHORED_REL)).decode("utf-8").splitlines():
        if not line.strip():
            continue
        digest, _, name = line.partition(" ")
        rel = name.lstrip("*")
        if rel.startswith("./"):
            rel = rel[2:]
        entries.append((digest, rel))
    return entries


def check_repo_manifest(problems, verbose):
    """Returns True when files were found with converted line endings."""
    print("1. Repository manifest  (%s)" % REPO_MANIFEST_REL)
    if not exists(REPO_MANIFEST_REL):
        problems.append("%s is missing" % REPO_MANIFEST_REL)
        print("   MISSING")
        return False
    entries = parse_repo_manifest()
    same, endings, differ, missing = [], [], [], []
    for digest, rel in entries:
        if not exists(rel):
            missing.append(rel)
            continue
        data = read(rel)
        if sha256(data) == digest:
            same.append(rel)
        elif sha256(to_lf(data)) == digest:
            endings.append(rel)
        else:
            differ.append(rel)
    print("   %d of %d files match" % (len(same), len(entries)))
    if verbose:
        for rel in same:
            print("      ok  %s" % rel)
    if endings:
        print("   %d file(s) have the right content but Windows line endings:" % len(endings))
        for rel in endings[:10]:
            print("      %s" % rel)
        if len(endings) > 10:
            print("      ... and %d more" % (len(endings) - 10))
        print("   A tool rewrote LF as CRLF when these files were checked out or unpacked. This is what an")
        print("   older checkout made on Windows looks like. Nothing was tampered with, but the hashes")
        print("   cannot match. To repair a git checkout (or simply clone again):")
        print("      git config core.autocrlf false")
        print("      git checkout -- .")
        problems.append("%d file(s) had their line endings converted at checkout; see the repair above" % len(endings))
    for rel in differ:
        print("   CONTENT DIFFERS  %s" % rel)
        problems.append("content differs from the repository manifest: %s" % rel)
    for rel in missing:
        print("   MISSING          %s" % rel)
        problems.append("listed in the repository manifest but missing: %s" % rel)
    tracked = git_tracked()
    if tracked is not None:
        listed = set(rel for _, rel in entries)
        for rel in sorted(set(tracked) - listed - {REPO_MANIFEST_REL}):
            print("   NOT LISTED       %s" % rel)
            problems.append("tracked by git but not in the repository manifest: %s (maintainers: --write)" % rel)
    return bool(endings)


def check_anchored(problems, verbose):
    print("2. Anchored manifest    (%s, timestamped 2026-07-14)" % ANCHORED_REL)
    for rel in (ANCHORED_REL, ANCHORED_COPY_REL):
        if not exists(rel):
            problems.append("%s is missing" % rel)
            print("   MISSING  %s" % rel)
            return
    if read(ANCHORED_REL) == read(ANCHORED_COPY_REL):
        print("   %s is byte-identical to the stamped copy %s" % (ANCHORED_REL, ANCHORED_COPY_REL))
    else:
        print("   %s DIFFERS from the stamped copy %s" % (ANCHORED_REL, ANCHORED_COPY_REL))
        problems.append("%s differs from %s" % (ANCHORED_REL, ANCHORED_COPY_REL))
    classes = {"identical": [], "line endings only": [], "kept under a new name": [],
               "differs": [], "dataset not shipped": []}
    entries = parse_anchored()
    for digest, rel in entries:
        is_dataset = rel.endswith(".tsv")
        if not exists(rel):
            if is_dataset:
                classes["dataset not shipped"].append(rel)
            elif rel in RENAMED and exists(RENAMED[rel]) and sha256(read(RENAMED[rel])) == digest:
                classes["kept under a new name"].append(rel)
            else:
                print("   MISSING          %s" % rel)
                problems.append("in the anchored manifest but missing: %s" % rel)
            continue
        data = read(rel)
        if sha256(data) == digest:
            classes["identical"].append(rel)
        elif sha256(to_crlf(data)) == digest:
            classes["line endings only"].append(rel)
        elif rel in RENAMED and exists(RENAMED[rel]) and sha256(read(RENAMED[rel])) == digest:
            classes["kept under a new name"].append(rel)
        elif is_dataset:
            print("   DATASET DIFFERS  %s  (a download must match its anchored hash; see DATA.md)" % rel)
            problems.append("dataset present but different from the anchored manifest: %s" % rel)
        elif rel in DIFFERS:
            classes["differs"].append(rel)
        else:
            print("   UNEXPECTED       %s differs from its anchored entry and is not a known difference" % rel)
            problems.append("differs from the anchored manifest unexpectedly: %s" % rel)
    print("   %d entries:" % len(entries))
    for name in ("identical", "line endings only", "kept under a new name", "differs", "dataset not shipped"):
        members = classes[name]
        print("   %4d  %s" % (len(members), name))
        if name == "kept under a new name":
            for rel in members:
                print("            %s  ->  %s" % (rel, RENAMED[rel]))
        elif name == "differs":
            for rel in members:
                print("            %s  (%s)" % (rel, DIFFERS[rel]))
        elif name == "dataset not shipped" or verbose:
            for rel in members:
                print("            %s" % rel)


def check_proofs(problems):
    print("3. Timestamp proofs")
    for proof_rel, target_rel in sorted(PROOFS.items()):
        if not exists(proof_rel) or not exists(target_rel):
            problems.append("timestamp proof or its file is missing: %s" % proof_rel)
            print("   MISSING  %s" % proof_rel)
            continue
        proof = read(proof_rel)
        head = len(OTS_MAGIC)
        if not proof.startswith(OTS_MAGIC) or len(proof) < head + 34 or proof[head + 1] != OTS_SHA256_OP:
            problems.append("not a sha256 OpenTimestamps proof: %s" % proof_rel)
            print("   UNREADABLE  %s" % proof_rel)
            continue
        committed = proof[head + 2:head + 34].hex()
        if committed != sha256(read(target_rel)):
            problems.append("%s does not commit to %s" % (proof_rel, target_rel))
            print("   MISMATCH  %s does not commit to the sha256 of %s" % (proof_rel, target_rel))
            continue
        pending = proof.count(OTS_PENDING_TAG)
        bitcoin = proof.count(OTS_BITCOIN_TAG)
        if bitcoin:
            state = "carries a Bitcoin attestation; verify it with: ots verify %s" % proof_rel
        else:
            state = ("PENDING: %d calendar commitment(s) and no Bitcoin attestation in the file. "
                     "Complete it once with: ots upgrade %s" % (pending, proof_rel))
        print("   %s commits to the sha256 of %s" % (proof_rel, target_rel))
        print("      %s" % state)


def tree_hash(separator):
    names = sorted(path.name for path in ROOT.glob("*.py"))
    listing = "".join("%s%s%s\n" % (sha256(read(name)), separator, name) for name in names)
    return len(names), sha256(listing.encode("utf-8"))


def check_pins(problems):
    print("4. Documented pins      (%s)" % BUNDLE_README_REL)
    documented = read(BUNDLE_README_REL).decode("utf-8") if exists(BUNDLE_README_REL) else ""
    for label, value in (("engine hash", ENGINE_SHA256), ("source-tree hash", TREE_SHA256)):
        if value not in documented:
            problems.append("the %s %s is not in %s" % (label, value, BUNDLE_README_REL))
            print("   NOT DOCUMENTED  %s %s" % (label, value))
    if exists(ENGINE_REL) and sha256(read(ENGINE_REL)) == ENGINE_SHA256:
        print("   engine %s matches %s" % (ENGINE_REL, ENGINE_SHA256))
    else:
        problems.append("%s does not match its documented hash" % ENGINE_REL)
        print("   ENGINE DIFFERS  %s is not %s" % (ENGINE_REL, ENGINE_SHA256))
    count, windows_form = tree_hash(" *")
    _, unix_form = tree_hash("  ")
    if windows_form == TREE_SHA256:
        print("   source tree (%d top-level .py files) matches %s" % (count, TREE_SHA256))
    else:
        problems.append("the source-tree hash does not match its documented value")
        print("   SOURCE TREE DIFFERS  got %s, documented %s" % (windows_form, TREE_SHA256))
    print("      The documented shell line prints that value with the Windows sha256sum, which writes")
    print("      ' *' before each file name. On Linux and macOS the same line prints")
    print("      %s" % unix_form)
    print("      because sha256sum there writes two spaces. Same files, same hashes.")


def write_manifest():
    names = git_tracked()
    if names is None:
        sys.exit("--write needs git, run at the top of a checkout of this repository")
    lines = []
    for rel in sorted(names):
        if rel == REPO_MANIFEST_REL:
            continue
        blob = git("cat-file", "blob", ":" + rel)
        if blob is None:
            sys.exit("git could not read the stored bytes of %s" % rel)
        lines.append("%s  %s\n" % (sha256(blob), rel))
    (ROOT / REPO_MANIFEST_REL).write_bytes("".join(lines).encode("utf-8"))
    print("wrote %s: %d files, hashed from the bytes git stores" % (REPO_MANIFEST_REL, len(lines)))
    print("now: git add %s, then run this script without --write" % REPO_MANIFEST_REL)


def main():
    parser = argparse.ArgumentParser(description="Check this checkout against its recorded hashes.")
    parser.add_argument("-v", "--verbose", action="store_true", help="list every file and its class")
    parser.add_argument("--write", action="store_true",
                        help="maintainers: rewrite %s from the bytes git stores" % REPO_MANIFEST_REL)
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):  # a console that cannot show a character must not crash the report
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    if args.write:
        write_manifest()
        return 0
    problems = []
    converted = check_repo_manifest(problems, args.verbose)
    if converted:
        # Every later section would report the same converted files again, one by one.
        print("   Sections 2 to 4 were not run. Repair the line endings first, then run this again.")
    else:
        check_anchored(problems, args.verbose)
        check_proofs(problems)
        check_pins(problems)
    print()
    if problems:
        print("RESULT: FAIL, %d problem(s)" % len(problems))
        for item in problems:
            print("  - %s" % item)
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
