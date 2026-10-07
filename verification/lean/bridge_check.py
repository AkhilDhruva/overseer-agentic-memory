"""
bridge_check.py — validates that the Lean model in T4_Injectivity.lean is a faithful
model of the engine's canonical serialization (CPython json.dumps).

Chain of custody for the machine-checked claim:
  CPython json.dumps  ==(this fuzz, 20,000 cases + adversarial vectors)==  python model
  python model        ==(line-by-line mirror + 5 shared vectors)========  Lean model
  Lean model          --(encode_injective, zero sorry)------------------  INJECTIVE

Run:  python verification/lean/bridge_check.py path/to/lean_vector_output.txt
"""
import json
import random
import sys

# ---- line-by-line mirror of the Lean definitions --------------------------

def hexDig(n):                    # lowercase hex digit codepoint
    return 48 + n if n < 10 else 87 + n

SHORT = {34: 34, 92: 92, 8: 98, 9: 116, 10: 110, 12: 102, 13: 114}

def escChar(c):
    if c in SHORT:
        return [92, SHORT[c]]
    if c < 32:
        return [92, 117, 48, 48, hexDig(c // 16), hexDig(c % 16)]
    return [c]

def esc(s):                       # s : list of codepoints
    out = []
    for c in s:
        out += escChar(c)
    return out

def jstr(s):
    return [34] + esc(s) + [34]

def items(L):
    if not L:
        return []
    if len(L) == 1:
        return jstr(L[0])
    return jstr(L[0]) + [44] + items(L[1:])

def S(string):
    return [ord(ch) for ch in string]

PRE = S('{"kind":"concept","label":')
MID = S(',"leaves":[')
SUFTAIL = S(',"schema":"TKG-Spine-v2"}')

def encode(label, leaves):
    return PRE + jstr(label) + MID + items(leaves) + [93] + SUFTAIL

# ---- ground truth: the engine's exact serialization -----------------------

def cpython_encode(label_str, leaves_strs):
    js = json.dumps({"schema": "TKG-Spine-v2", "kind": "concept",
                     "label": label_str, "leaves": leaves_strs},
                    sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return [ord(ch) for ch in js]

def cp(codepoints):
    return "".join(chr(c) for c in codepoints)

# ---- the 5 vectors shared with the Lean file -------------------------------

VECTORS = [
    (S("physics"), [S("aa"), S("bb")]),
    (S('he said "hi"\\'), [S("e5")]),
    ([31, 9, 10, 8, 12, 13, 0], []),
    (S("üñî😀"), [[128169], [20320, 22909]]),
    ([], [[]]),
]

def main():
    fails = 0

    # 1) shared vectors: python model == CPython json.dumps
    for i, (lab, lvs) in enumerate(VECTORS, 1):
        m = encode(lab, lvs)
        c = cpython_encode(cp(lab), [cp(x) for x in lvs])
        if m != c:
            fails += 1
            print(f"  [FAIL] vector v{i}: model != json.dumps")
        else:
            print(f"  [ok] v{i}: model == json.dumps ({len(m)} codepoints)")

    # 2) shared vectors: python model == Lean #eval output (if provided)
    if len(sys.argv) > 1:
        lean_lines = [ln.strip() for ln in open(sys.argv[1], encoding="utf-8")
                      if ln.strip() and ln.strip()[0].isdigit()]
        assert len(lean_lines) == len(VECTORS), \
            f"expected {len(VECTORS)} vector lines, got {len(lean_lines)}"
        for i, ((lab, lvs), ln) in enumerate(zip(VECTORS, lean_lines), 1):
            lean_v = [int(t) for t in ln.split(",")]
            if lean_v != encode(lab, lvs):
                fails += 1
                print(f"  [FAIL] vector v{i}: Lean output != python model")
            else:
                print(f"  [ok] v{i}: Lean #eval == python model")

    # 3) fuzz: 20,000 random cases, python model vs json.dumps
    rng = random.Random(0)
    pool = (list(range(0, 33)) + [34, 92, 47, 127, 0x2028, 0x2029] +
            [ord(ch) for ch in 'abcXYZ019{}[],:"\'\\'] +
            [0xE9, 0xFC, 0x4F60, 0x1F600, 0x1F4A9, 0x10FFFF - 1])
    surrogate_free = [c for c in pool if not (0xD800 <= c <= 0xDFFF)]
    for t in range(20_000):
        lab = [rng.choice(surrogate_free) for _ in range(rng.randint(0, 12))]
        lvs = [[rng.choice(surrogate_free) for _ in range(rng.randint(0, 8))]
               for _ in range(rng.randint(0, 5))]
        if encode(lab, lvs) != cpython_encode(cp(lab), [cp(x) for x in lvs]):
            fails += 1
            print(f"  [FAIL] fuzz case {t}: label={lab!r} leaves={lvs!r}")
            if fails > 5:
                break
    print(f"  fuzz: 20,000 random (label, leaves) cases vs json.dumps -> "
          f"{'ALL MATCH' if fails == 0 else f'{fails} MISMATCHES'}")

    # 4) sanity on the Lean source: no sorry/admit
    src = open(__file__.replace("bridge_check.py", "T4_Injectivity.lean"),
               encoding="utf-8").read()
    clean = ("sorry" not in src) and ("admit" not in src)
    print(f"  Lean source contains no sorry/admit: {clean}")
    if not clean:
        fails += 1

    print("BRIDGE:", "PASS" if fails == 0 else f"FAIL ({fails})")
    sys.exit(0 if fails == 0 else 1)

if __name__ == "__main__":
    main()
